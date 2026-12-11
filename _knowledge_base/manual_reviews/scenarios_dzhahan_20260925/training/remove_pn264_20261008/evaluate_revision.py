"""Verify PN withdrawal without changing earlier labels or model weights."""
from collections import Counter
import importlib.util
import json
from pathlib import Path
import sys

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('replay_helpers', T / 'early_entry260_and_chart307_20261007/check_260_revision.py')
p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)
from knowledge_bot.scenario_reviewed_h1_lp_veto import apply_reviewed_h1_lp_veto
from knowledge_bot.scenario_automatic_confirmation_zone import (
    select_automatic_confirmation_policy, apply_automatic_confirmation_selection,
    predict_with_automatic_confirmation_zone)


def write(name, value):
    (OUT / name).write_text(json.dumps(value, ensure_ascii=False, indent=2,
                                     allow_nan=False) + '\n', encoding='utf-8')


def main():
    baseline = p.read(OUT / 'source_checkpoint/TRAINING_STATE.json')
    changed_module = 'knowledge_bot/scenario_no_reaction_review.py'
    for name, digest in baseline['artifacts_sha256'].items():
        path = OUT / 'source_checkpoint' / name if name == 'NEXT_MODEL_TASKS.json' else T / name
        assert p.digest(path) == digest, name
    for name, digest in baseline['latest_continuation_code_sha256'].items():
        path = OUT / 'source_checkpoint/scenario_no_reaction_review.py' if name.replace('\\', '/') == changed_module else ROOT / name
        assert p.digest(path) == digest, name
    sources = {}

    def record(path):
        path = Path(path).resolve()
        sources[path.relative_to(ROOT).as_posix()] = p.digest(path)
        return path

    def read(path):
        return p.read(record(path))

    model = read(T / 'unified_setup_candidate/model.json')
    assert p.digest(T / 'unified_setup_candidate/model.json') == '519fe364caf607d4803540511b3f7afced20e41d925aeeb10cc3e16dc32013bd'
    states = [json.loads(line) for line in record(T / 'automatic_confirmation_zone_20261007/training_states.jsonl').read_bytes().splitlines()]
    case_list, _, provenance = p.load_prepared_cases(p.COLLECTION)
    cases = {c['scenario_id']: c for c in case_list}
    for group in ('source_sha256', 'review_sources_sha256'):
        for name, digest in provenance[group].items():
            assert p.digest(record(p.COLLECTION / name)) == digest, name
    saved = {(r['scenario_id'], r['cutoff_ms']): r['decisions']['automatic']
             for r in read(T / 'automatic_confirmation_zone_20261007/boundary_predictions.json')}
    paths = {
        'intraday_accumulation_review': 'direction_accumulation_reviews_20261002/review_inputs.json',
        'direction_prerequisite_review': 'direction_false_breakout_262_20261005/direction_review_inputs.json',
        'no_reaction_review': 'remove_pn264_20261008/review_inputs.json',
        'reverse_lp_atr_review': 'direction_entry_260_307_20261007/review_inputs.json',
        'h1_false_breakout_review': 'false_breakout_retest307_20261007/review_inputs.json'}
    reviews = {key: read(T / name) for key, name in paths.items()}
    old_review = read(T / 'no_reaction_264_20261006/review_inputs.json')['264']
    assert p.digest(record(p.COLLECTION / reviews['no_reaction_review']['264']['source_ref'])) == reviews['no_reaction_review']['264']['source_sha256']
    histories, bounds, ledgers, counts = {}, {}, {}, {}

    def context(sid, old=False):
        c = cases[sid]
        result = dict(market_symbol=c['market_symbol'], market_category=c['market_category'],
                      **{k: v.get(str(sid)) for k, v in reviews.items()})
        if old and sid == 264:
            result['no_reaction_review'] = old_review
        return result

    def ensure(sid, snapshot):
        if sid in histories:
            return
        c = cases[sid]
        histories[sid] = {tf: p.load_case_history(p.COLLECTION, c, tf) for tf in ('daily', 'hourly')}
        for tf in ('daily', 'hourly'):
            assert p.digest(record(p.COLLECTION / c[f'source_{tf}_cache'])) == c[f'source_{tf}_cache_sha256']
        bounds[sid] = snapshot['sides']['long']['confirmation']['level_bounds']
        kw = context(sid)
        kw.pop('reverse_lp_atr_review'); kw.pop('h1_false_breakout_review')
        ledgers[sid] = p.build_daily_prerequisite_ledger(histories[sid]['daily'], c['level'],
            c['signal_d1_open_time_ms'] + p.DAY, c['signal_d1_open_time_ms'], **kw)
        counts[sid] = p.count_prerequisites(ledgers[sid]['facts'], ledgers[sid]['context_known_at_ms'])

    def fast(sid, cutoff, event, features, snapshot, policy='at_confirmation'):
        c, h = cases[sid], histories[sid]
        common = (h['hourly'], c['level'], cutoff, c['signal_d1_open_time_ms'])
        kw = dict(level_bounds=bounds[sid], price_event=event)
        ledger = {**ledgers[sid], 'cutoff_ms': cutoff}
        assessment = counts[sid]
        base = p.execution_from_inputs(h['daily'], *common, model, features, snapshot, **kw)
        base = p.apply_prior_atr_chop(base, *common, **kw)
        base = p.apply_entry_revision(base, *common, **kw)
        base = p.apply_confirmation_zone_policy(base, *common, entry_policy=policy, **kw)
        base = p.apply_pre_daily_reclaim(base, *common, **kw)
        base = p.apply_daily_tie_confirmation(base, ledger, assessment, *common, level_bounds=bounds[sid])
        base = p.apply_reviewed_no_reaction_breakout(base, ledger, assessment, *common, **kw)
        base = {**base, 'daily_prerequisite_ledger': ledger, 'majority_registry_complete': False, 'candidate_promoted': False}
        base = p.apply_retained_chop_breakout(base, h['daily'], *common, entry_policy=policy, **kw)
        identity = dict(market_symbol=c['market_symbol'], market_category=c['market_category'])
        review = context(sid)
        base = p.apply_reviewed_reverse_lp_atr(base, h['daily'], *common, entry_policy=policy,
            reverse_lp_atr_review=review['reverse_lp_atr_review'], **identity, **kw)
        base = p.apply_full_h1_zone_tie(base, h['daily'], *common, **kw)
        return apply_reviewed_h1_lp_veto(base, h['daily'], *common,
            h1_false_breakout_review=review['h1_false_breakout_review'], **identity, **kw)

    def automatic(sid, cutoff, event, inputs):
        c, h = cases[sid], histories[sid]
        args = (h['hourly'], c['level'], cutoff, c['signal_d1_open_time_ms'])
        kw = dict(level_bounds=bounds[sid], price_event=event)
        raw = fast(sid, cutoff, event, *inputs)
        selection = select_automatic_confirmation_policy(raw, *args, **kw)
        result = raw if selection['selected_policy'] == 'at_confirmation' else fast(sid, cutoff, event, *inputs, policy=selection['selected_policy'])
        return apply_automatic_confirmation_selection(raw, result, selection, *args, **kw)

    def public(sid, cutoff, event, old=False):
        c, h = cases[sid], histories[sid]
        return predict_with_automatic_confirmation_zone(h['daily'], h['hourly'], c['level'], cutoff,
            c['signal_d1_open_time_ms'], model, level_bounds=bounds[sid], price_event=event, **context(sid, old))

    rows, parity, changes = [], [], []
    scores = {split: Counter() for split in ('train', 'validation', 'test')}
    for i, state in enumerate(sorted(states, key=lambda r: (r['scenario_id'], r['cutoff_ms']))):
        sid, cutoff = state['scenario_id'], state['cutoff_ms']
        ensure(sid, state['snapshot'])
        event = dict(price=state['snapshot']['last_closed_price'], observed_at_ms=cutoff)
        result = automatic(sid, cutoff, event, (state['features'], state['snapshot']))
        row = dict(scenario_id=sid, cutoff_ms=cutoff, utc=p.utc(cutoff), label=state['label'],
                   counts=counts[sid]['counts'], previous=saved[sid, cutoff], revised=p.describe(result))
        rows.append(row)
        if row['previous'] != row['revised']:
            changes.append(row)
        if sid in (103, 129, 145, 185, 195, 260, 262, 264, 273, 283, 307):
            assert public(sid, cutoff, event) == result, (sid, cutoff, 'public parity')
            parity.append(dict(scenario_id=sid, cutoff_ms=cutoff, phase='boundary'))
        score = scores[state['split']]
        score['states'] += 1
        if state['label'] in ('long', 'short'):
            score['positive_states'] += 1
            score['correct'] += result['action'] == state['label']
            score['opposite'] += result['action'] not in ('wait', state['label'])
        elif state['label'] == 'wait':
            score['verified_waits'] += 1
            score['signals_on_wait'] += result['execution_signal']
        else:
            score['unknown_not_scored'] += 1
        if (i + 1) % 500 == 0:
            print(f'Boundary {i + 1}/{len(states)}', flush=True)
    write('boundary_predictions.json', rows)
    write('boundary_report.json', dict(states=len(states), scenarios=len(cases), changes=changes, scores=scores))
    assert not changes, 'Unexpected action/clock change after symmetric PN premise withdrawal'
    current = ledgers[264]
    kw = context(264, old=True); kw.pop('reverse_lp_atr_review'); kw.pop('h1_false_breakout_review')
    c, h = cases[264], histories[264]
    previous = p.build_daily_prerequisite_ledger(h['daily'], c['level'], c['signal_d1_open_time_ms'] + p.DAY, c['signal_d1_open_time_ms'], **kw)
    assert counts[264]['counts'] == dict(long=1, short=1)
    old_counts = p.count_prerequisites(previous['facts'], previous['context_known_at_ms'])
    assert old_counts['counts'] == dict(long=2, short=2)
    assert {f['prerequisite_id'] for f in current['facts'] if f['confirmed']} == {'D1.false_breakout', 'D1.prior_approach_close_near_level'}
    write('daily_ledger_264.json', dict(previous=previous, revised=current, previous_counts=old_counts, revised_counts=counts[264]))
    source = p.verify_minutes(record(T / 'no_reaction_264_20261006/minutes/264.json'), c, h['hourly'])
    record(source['cache_path'])
    events = sorted([(b['open_time_ms'], 1, b['open']) for b in source['bars']] +
                    [(b['close_time_ms'], 0, b['close']) for b in source['bars']])
    previous_price = next(b['close'] for b in h['hourly'] if b['close_time_ms'] == source['start_ms'])
    cache, minute_rows, signals = {}, [], []
    memory = old_memory = None
    for at, _, price in events:
        cutoff = at // p.HOUR * p.HOUR
        event = dict(price=price, previous_price=previous_price, observed_at_ms=at)
        if cutoff not in cache:
            cache[cutoff] = p.build_inputs(h['daily'], h['hourly'], c['level'], cutoff, c['signal_d1_open_time_ms'], level_bounds=bounds[264])
        raw = automatic(264, cutoff, event, cache[cutoff])
        revised, memory = p.consume_once(raw, memory)
        old, old_memory = p.consume_once(public(264, cutoff, event, old=True), old_memory)
        assert p.describe(revised) == p.describe(old), (at, 'M1 decision changed')
        row = dict(utc=p.utc(at), observed_at_ms=at, price=price, decision=p.describe(revised))
        minute_rows.append(row)
        if revised['execution_signal']:
            signals.append(row)
        if revised['execution_signal'] or at == cutoff:
            assert public(264, cutoff, event) == raw
            parity.append(dict(scenario_id=264, observed_at_ms=at, phase='minute'))
        previous_price = price
    assert len(signals) == 1 and signals[0]['utc'] == '2026-04-22T02:11:00+00:00' and signals[0]['price'] == 634.1
    assert all(r['decision']['action'] != 'short' for r in minute_rows)
    write('minute_replay.json', dict(scenario_id=264, observations=len(events), signals=signals,
        decisions=minute_rows, earlier_public_v1_decisions_equal=True, H1_aggregate_verified=True,
        exact_exchange_fill_claimed=False))
    continuous = []
    for hour in range(31):
        cutoff = c['signal_d1_open_time_ms'] + p.DAY + hour * p.HOUR
        price = next(b['close'] for b in h['hourly'] if b['close_time_ms'] == cutoff)
        event = dict(price=price, observed_at_ms=cutoff)
        result, old = public(264, cutoff, event), public(264, cutoff, event, old=True)
        assert p.describe(result) == p.describe(old)
        if hour == 30:
            assert result['action'] == 'wait' and result['setup_expiry']['expired']
        continuous.append(dict(hours_after_D1=hour, utc=p.utc(cutoff), decision=p.describe(result)))
    write('continuous_30h.json', continuous)
    write('public_parity.json', parity)
    write('verification.json', dict(all_checks_passed=True, source_sha256=sources,
        script_sha256=p.digest(Path(__file__)), revised_module_sha256=p.digest(ROOT / changed_module),
        states=len(states), cases=len(cases), changed_boundary_actions=len(changes),
        boundary_public_parity=sum(r['phase'] == 'boundary' for r in parity),
        minute_public_parity=sum(r['phase'] == 'minute' for r in parity),
        minute_observations=len(events), continuous_30h_observations=len(continuous),
        old_and_new_public_264_decisions_equal=True, source_bound_reviews_still_required=True,
        author_PN_question_resolved=True, old_artifacts_preserved=len(baseline['artifacts_sha256']),
        unchanged_prior_code_files=len(baseline['latest_continuation_code_sha256']) - 1,
        changed_prior_module_archived=True, models_retrained=False, labels_changed=False,
        profitability_recomputed=False))
    print('Revision verified', flush=True)


if __name__ == '__main__':
    main()
