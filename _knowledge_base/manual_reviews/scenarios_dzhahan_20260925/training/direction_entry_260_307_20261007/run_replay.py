"""Compare the source-reviewed reverse-LP route with the frozen latest runtime."""
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
import json
import sys

ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'knowledge_bot').is_dir())
sys.path.insert(0, str(ROOT))
from knowledge_bot.align_scenario_market import COLLECTION, digest
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.prepare_market_training import DAY, HOUR
from knowledge_bot.train_market_scenario_models import load_prepared_cases
from knowledge_bot.train_corrected_action_candidate import execute
from knowledge_bot.scenario_pre_daily_reclaim import apply_pre_daily_reclaim
from knowledge_bot.scenario_daily_prerequisite_ledger import build_daily_prerequisite_ledger
from knowledge_bot.scenario_prerequisite_majority import count_prerequisites
from knowledge_bot.scenario_daily_tie_confirmation import apply_daily_tie_confirmation
from knowledge_bot.scenario_no_reaction_breakout import apply_reviewed_no_reaction_breakout
from knowledge_bot.scenario_retained_chop_breakout import apply_retained_chop_breakout, predict_with_retained_chop_breakout
from knowledge_bot.scenario_reviewed_reverse_lp_atr import apply_reviewed_reverse_lp_atr, predict_with_reviewed_reverse_lp_atr
from knowledge_bot.scenario_entry_execution import consume_once
from knowledge_bot.evaluate_observed_entry_candidate import verify_minutes
from knowledge_bot.scenario_hourly_atr import closed_hourly_atr

OUT = Path(__file__).resolve().parent
T = OUT.parent


def read(p):
    return json.loads(p.read_text(encoding='utf-8'))


def write(name, v):
    (OUT / name).write_text(json.dumps(v, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')


def utc(at):
    return datetime.fromtimestamp(at / 1000, timezone.utc).isoformat()


def describe(d):
    return {k: d.get(k) for k in ('action', 'predicted_direction', 'chosen_direction',
        'selected_setup', 'reason', 'execution_signal', 'setup_cycle', 'setup_expiry')}


def main():
    initial_code = {p.relative_to(ROOT).as_posix(): digest(p) for p in (ROOT / 'knowledge_bot').glob('*.py')}
    initial_code[Path(__file__).relative_to(ROOT).as_posix()] = digest(Path(__file__))
    checkpoint = read(OUT / 'source_checkpoint/TRAINING_STATE.json')
    for name, expected in checkpoint['artifacts_sha256'].items():
        p = OUT / 'source_checkpoint' / name if name == 'NEXT_MODEL_TASKS.json' else T / name
        assert digest(p) == expected, name
    for name, expected in checkpoint['latest_continuation_code_sha256'].items():
        assert digest(ROOT / name) == expected, name
    model_path = T / 'unified_setup_candidate/model.json'
    assert digest(model_path) == '519fe364caf607d4803540511b3f7afced20e41d925aeeb10cc3e16dc32013bd'
    model = read(model_path)
    cases = {c['scenario_id']: c for c in load_prepared_cases(COLLECTION)[0]}
    states_path = T / 'confirmation_distance_20261002/training_states.jsonl'
    states = [json.loads(line) for line in states_path.read_bytes().splitlines()]
    assert len(states) == 2433 and len(cases) == 404
    reverse = read(OUT / 'review_inputs.json')
    for review in reverse.values():
        assert digest(ROOT / review['source_ref']) == review['source_sha256']
        for name, expected in read(ROOT / review['source_ref'])['source_sha256'].items():
            assert digest(ROOT / name) == expected
    reviews = {k: read(T / p) for k, p in {
        'intraday_accumulation_review': 'direction_accumulation_reviews_20261002/review_inputs.json',
        'direction_prerequisite_review': 'direction_false_breakout_262_20261005/direction_review_inputs.json',
        'no_reaction_review': 'no_reaction_264_20261006/review_inputs.json'}.items()}
    policies = {int(k): v for k, v in read(T / 'confirmation_distance_20261002/report.json')['explicit_policies'].items()}
    saved = {(r['scenario_id'], r['cutoff_ms']): r['candidate'] for r in read(T / 'retained_chop_181_20261007/boundary_predictions.json')}
    hist, ledger, majority, bounds_by_id = {}, {}, {}, {}
    rows, parity, changes, bad, recovered = [], [], [], [], []
    summary = {s: Counter() for s in ('train', 'validation', 'test')}

    def kwargs(sid):
        return {**{k: v.get(str(sid)) for k, v in reviews.items()},
            'market_symbol': cases[sid]['market_symbol'], 'market_category': cases[sid]['market_category']}

    def old_fast(s):
        sid, at = s['scenario_id'], s['cutoff_ms']
        c, h = cases[sid], hist[sid]
        bounds = s['snapshot']['sides']['long']['confirmation']['level_bounds']
        event = dict(price=s['snapshot']['last_closed_price'], observed_at_ms=at)
        base = execute(c, h, s, model, policies.get(sid, 'at_confirmation'))
        base = apply_pre_daily_reclaim(base, h['hourly'], c['level'], at, c['signal_d1_open_time_ms'], level_bounds=bounds, price_event=event)
        base = apply_daily_tie_confirmation(base, ledger[sid], majority[sid], h['hourly'], c['level'], at, c['signal_d1_open_time_ms'], level_bounds=bounds)
        base = apply_reviewed_no_reaction_breakout(base, ledger[sid], majority[sid], h['hourly'], c['level'], at, c['signal_d1_open_time_ms'], level_bounds=bounds, price_event=event)
        base = {**base, 'daily_prerequisite_ledger': {**ledger[sid], 'cutoff_ms': at}, 'majority_registry_complete': False, 'candidate_promoted': False}
        return apply_retained_chop_breakout(base, h['daily'], h['hourly'], c['level'], at, c['signal_d1_open_time_ms'],
            entry_policy=policies.get(sid, 'at_confirmation'), level_bounds=bounds, price_event=event)

    def apply(base, sid, at, event):
        c, h = cases[sid], hist[sid]
        return apply_reviewed_reverse_lp_atr(base, h['daily'], h['hourly'], c['level'], at, c['signal_d1_open_time_ms'],
            entry_policy=policies.get(sid, 'at_confirmation'), level_bounds=bounds_by_id[sid], price_event=event,
            reverse_lp_atr_review=reverse.get(str(sid)), market_symbol=c['market_symbol'], market_category=c['market_category'])

    def public(predictor, sid, at, event, candidate=False):
        c, h = cases[sid], hist[sid]
        extra = {'reverse_lp_atr_review': reverse.get(str(sid))} if candidate else {}
        return predictor(h['daily'], h['hourly'], c['level'], at, c['signal_d1_open_time_ms'], model,
            entry_policy=policies.get(sid, 'at_confirmation'), level_bounds=bounds_by_id[sid], price_event=event, **kwargs(sid), **extra)

    for i, s in enumerate(sorted(states, key=lambda r: (r['scenario_id'], r['cutoff_ms']))):
        sid, at = s['scenario_id'], s['cutoff_ms']
        c = cases[sid]
        if sid not in hist:
            hist[sid] = {tf: load_case_history(COLLECTION, c, tf) for tf in ('daily', 'hourly')}
            ledger[sid] = build_daily_prerequisite_ledger(hist[sid]['daily'], c['level'], c['signal_d1_open_time_ms'] + DAY,
                c['signal_d1_open_time_ms'], **kwargs(sid))
            majority[sid] = count_prerequisites(ledger[sid]['facts'], ledger[sid]['context_known_at_ms'])
            bounds_by_id[sid] = s['snapshot']['sides']['long']['confirmation']['level_bounds']
        event = dict(price=s['snapshot']['last_closed_price'], observed_at_ms=at)
        previous = old_fast(s)
        assert describe(previous) == saved[sid, at], (sid, at, 'frozen mismatch')
        current = apply(previous, sid, at, event)
        row = dict(scenario_id=sid, split=s['split'], cutoff_ms=at, utc=utc(at), label=s['label'],
            previous=describe(previous), candidate=describe(current), rule=current.get('reviewed_reverse_lp_atr'))
        rows.append(row)
        if previous['action'] != current['action']:
            changes.append(row)
        if sid in (145, 181, 185, 195, 260, 264, 283, 307, 312, 323) or previous['action'] != current['action']:
            actual = public(predict_with_reviewed_reverse_lp_atr, sid, at, event, True)
            assert describe(actual) == describe(current), (sid, at, 'public mismatch')
            parity.append(dict(scenario_id=sid, cutoff_ms=at, identical=True))
        cnt = summary[s['split']]
        cnt['states'] += 1
        label = s['label']
        if label in ('long', 'short'):
            cnt['positive_labels'] += 1
            cnt['previous_correct'] += previous['action'] == label
            cnt['candidate_correct'] += current['action'] == label
            if previous['action'] == label and current['action'] != label or current['action'] not in ('wait', label):
                bad.append(row)
            if previous['action'] != label and current['action'] == label:
                recovered.append(row)
        elif label == 'wait':
            cnt['verified_waits'] += 1
            if current['execution_signal']:
                bad.append(row)
        else:
            cnt['unlabelled_states_not_scored'] += 1
        assert current['setup_expiry'] == previous['setup_expiry']
        if (i + 1) % 400 == 0:
            print(f'Compared {i + 1}/{len(states)} boundaries', flush=True)
    write('boundary_predictions.json', rows)
    write('public_executor_parity.json', parity)
    write('boundary_report.json', dict(scenario_count=len(cases), state_count=len(states), summary=summary,
        changes=changes, lost_or_wrong_or_premature=bad, recovered=recovered, public_parity_checks=len(parity),
        regression_acceptance_passed=not bad, weights_retrained=False, new_labels_created=False,
        frozen_model_sha256=digest(model_path), labels_sha256=digest(states_path), test_used_for_fitting=False,
        supervised_test_review_is_not_blind_validation=True, automatic_no_reaction_detector=False,
        original_30h_expiry_preserved=True, exact_fill_assumed=False))
    assert not bad, 'boundary regressions'

    # Recheck the prior thirteen targeted observations, including genuine H1
    # closes and clearly separated artificial ATR probes; no probes are fills.
    focused = []
    for old in read(T / 'retained_chop_181_20261007/focused_checks.json')['rows']:
        sid, at = old['scenario_id'], old['closed_H1_cutoff_ms']
        event = dict(price=old['price'], observed_at_ms=old['observed_at_ms'])
        previous = public(predict_with_retained_chop_breakout, sid, at, event)
        assert previous['action'] == old['action']
        current = apply(previous, sid, at, event)
        focused.append(dict(scenario_id=sid, cutoff_ms=at, utc=utc(at), event=event,
            quote_kind=old['quote_kind'], quote_is_historical_observation=old['quote_is_historical_observation'],
            timestamp_is_placeholder_not_actual_hit_time=old['timestamp_is_placeholder_not_actual_hit_time'],
            previous=describe(previous), candidate=describe(current), rule=current.get('reviewed_reverse_lp_atr')))
        if sid != 307:
            assert describe(current) == describe(previous)
        elif at % DAY == 6 * HOUR:
            assert current['action'] == ('long' if old['timestamp_is_placeholder_not_actual_hit_time'] else 'wait')
    write('focused_checks.json', dict(rows=focused, all_assertions_passed=True,
        synthetic_quotes_are_not_historical_fills=True))

    minute_rows = []
    for sid in (185, 307):
        c, h = cases[sid], hist[sid]
        path = OUT / f'minutes/{sid}.json'
        data = verify_minutes(path, c, h['hourly'])
        memories = {'previous': None, 'candidate': None}
        events = {'previous': [], 'candidate': []}
        all_changes, count = [], 0
        prior = next(b['close'] for b in h['hourly'] if b['close_time_ms'] == data['start_ms'])
        for b in data['bars']:
            for at, price in ((b['open_time_ms'], b['open']), (b['close_time_ms'], b['close'])):
                if at >= data['end_ms_exclusive']:
                    continue
                cutoff = at // HOUR * HOUR
                event = dict(price=price, previous_price=prior, observed_at_ms=at)
                previous = public(predict_with_retained_chop_breakout, sid, cutoff, event)
                current = apply(previous, sid, cutoff, event)
                count += 1
                if previous['action'] != current['action']:
                    all_changes.append(dict(at=at, utc=utc(at), price=price, previous=previous['action'], candidate=current['action']))
                for name, decision in (('previous', previous), ('candidate', current)):
                    final, memories[name] = consume_once(decision, memories[name])
                    if final['execution_signal']:
                        events[name].append(dict(observed_at_ms=at, utc=utc(at), price=price,
                            action=final['action'], setup=final['selected_setup'], setup_cycle=final['setup_cycle'],
                            reason=final['reason'], ATR=closed_hourly_atr(h['hourly'], cutoff)['value'],
                            distance_from_level=abs(price - c['level']),
                            known_review_at_ms=reverse[str(sid)]['known_at_ms']))
                prior = price
            if b['close_time_ms'] % HOUR == 0:
                print(f'Minute replay {sid}: {utc(b["close_time_ms"])}', flush=True)
        minute_rows.append(dict(scenario_id=sid, source_sha256=digest(path), observations=count,
            events=events, changed_observations=all_changes, intraminute_high_low_not_used=True,
            quote_source='historical_M1_open_and_close', exact_tick_time_or_order_fill_verified=False,
            original_30h_clock_preserved=True))
    write('minute_replay.json', dict(cases=minute_rows))
    sources = {states_path.relative_to(ROOT).as_posix(): digest(states_path),
        model_path.relative_to(ROOT).as_posix(): digest(model_path),
        (OUT / 'review_inputs.json').relative_to(ROOT).as_posix(): digest(OUT / 'review_inputs.json')}
    code = {}
    for module in list(sys.modules.values()):
        path = getattr(module, '__file__', None)
        if path and Path(path).resolve().is_relative_to(ROOT / 'knowledge_bot') and Path(path).suffix == '.py':
            path = Path(path).resolve()
            code[path.relative_to(ROOT).as_posix()] = digest(path)
    code[Path(__file__).relative_to(ROOT).as_posix()] = digest(Path(__file__))
    assert all(digest(ROOT / name) == expected for name, expected in initial_code.items()), 'code changed during replay'
    write('verification.json', dict(source_sha256=sources, code_sha256=code,
        artifacts_sha256={n: digest(OUT / n) for n in ('boundary_predictions.json', 'public_executor_parity.json',
            'boundary_report.json', 'focused_checks.json', 'minute_replay.json')},
        all_assertions_passed=True, automatic_orders_allowed=False))
    print(json.dumps(dict(summary=summary, changes=len(changes), recovered=[r['scenario_id'] for r in recovered],
        minute_events=[dict(scenario_id=r['scenario_id'], events=r['events']) for r in minute_rows])), flush=True)


if __name__ == '__main__':
    main()
