"""Measure inference dependence on explicit reviews, without fitting or changing rules."""
from collections import Counter
from datetime import datetime, timezone
import importlib.util
import json
from pathlib import Path
import shutil
import sys

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


p = module('context_replay_helpers', T / 'early_entry260_and_chart307_20261007/check_260_revision.py')
from knowledge_bot.scenario_reviewed_h1_lp_veto import apply_reviewed_h1_lp_veto, predict_with_reviewed_h1_lp_veto


def write(name, value):
    (OUT / name).write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')


def main():
    checkpoint = OUT / 'source_checkpoint'
    checkpoint.mkdir(exist_ok=True)
    for source in (T/'TRAINING_STATE.json', T/'NEXT_MODEL_TASKS.json', ROOT/'TRAINING_HANDOFF.md'):
        target = checkpoint/source.name
        if not target.exists():
            shutil.copyfile(source, target)
    previous = p.read(checkpoint/'TRAINING_STATE.json')
    sources = {}

    def record(path):
        path = Path(path).resolve()
        sources[path.relative_to(ROOT).as_posix()] = p.digest(path)
        return path

    def read(path):
        return p.read(record(path))

    for name, digest in previous['artifacts_sha256'].items():
        path = checkpoint/name if name == 'NEXT_MODEL_TASKS.json' else T/name
        assert p.digest(path) == digest, name
    for name, digest in previous['latest_continuation_code_sha256'].items():
        assert p.digest(ROOT/name) == digest, name
    model = read(T/'unified_setup_candidate/model.json')
    states = [json.loads(line) for line in record(T/'confirmation_distance_20261002/training_states.jsonl').read_bytes().splitlines()]
    cases_list, _, provenance = p.load_prepared_cases(p.COLLECTION)
    cases = {c['scenario_id']: c for c in cases_list}
    for group in ('source_sha256', 'review_sources_sha256'):
        for name, digest in provenance[group].items():
            assert p.digest(record(p.COLLECTION/name)) == digest, name
    saved = {(r['scenario_id'], r['cutoff_ms']): r['candidate']
             for r in read(T/'false_breakout_retest307_20261007/boundary_predictions.json')}
    reviews = {key: read(T/name) for key, name in {
        'intraday_accumulation_review': 'direction_accumulation_reviews_20261002/review_inputs.json',
        'direction_prerequisite_review': 'direction_false_breakout_262_20261005/direction_review_inputs.json',
        'no_reaction_review': 'no_reaction_264_20261006/review_inputs.json',
        'reverse_lp_atr_review': 'direction_entry_260_307_20261007/review_inputs.json',
        'h1_false_breakout_review': 'false_breakout_retest307_20261007/review_inputs.json',
    }.items()}

    def verify_review(node):
        if isinstance(node, dict):
            if 'source_ref' in node and 'source_sha256' in node and isinstance(node['source_sha256'], str):
                matches = {str((base/node['source_ref']).resolve()) for base in (ROOT, p.COLLECTION, T)
                           if (base/node['source_ref']).is_file()}
                assert len(matches) == 1, (node['source_ref'], matches)
                assert p.digest(record(Path(matches.pop()))) == node['source_sha256'], node['source_ref']
            for value in node.values():
                verify_review(value)
        elif isinstance(node, list):
            for value in node:
                verify_review(value)
    verify_review(reviews)
    policies = {int(k): v for k, v in read(T/'confirmation_distance_20261002/report.json')['explicit_policies'].items()}
    histories, bounds, ledgers, counts = {}, {}, {}, {}
    modes = ('reviewed', 'without_context_reviews', 'without_explicit_policy', 'without_both')
    parity = []

    def context(sid, mode):
        c = cases[sid]
        result = dict(market_symbol=c['market_symbol'], market_category=c['market_category'])
        if mode not in ('without_context_reviews', 'without_both'):
            result.update({key: value.get(str(sid)) for key, value in reviews.items()})
        return result

    def policy(sid, mode):
        return 'at_confirmation' if mode in ('without_explicit_policy', 'without_both') else policies.get(sid, 'at_confirmation')

    def ensure(sid, snapshot=None):
        if sid in histories:
            return
        c = cases[sid]
        histories[sid] = {tf: p.load_case_history(p.COLLECTION, c, tf) for tf in ('daily', 'hourly')}
        for tf in ('daily', 'hourly'):
            assert p.digest(record(p.COLLECTION/c[f'source_{tf}_cache'])) == c[f'source_{tf}_cache_sha256']
        snapshot = snapshot or next(s['snapshot'] for s in states if s['scenario_id'] == sid)
        bounds[sid] = snapshot['sides']['long']['confirmation']['level_bounds']
        for key in ('reviewed', 'without_context_reviews'):
            kwargs = context(sid, key)
            kwargs.pop('reverse_lp_atr_review', None)
            kwargs.pop('h1_false_breakout_review', None)
            ledger = p.build_daily_prerequisite_ledger(histories[sid]['daily'], c['level'], c['signal_d1_open_time_ms']+p.DAY, c['signal_d1_open_time_ms'], **kwargs)
            ledgers[sid, key] = ledger
            counts[sid, key] = p.count_prerequisites(ledger['facts'], ledger['context_known_at_ms'])

    def fast(sid, cutoff, event, features, snapshot, mode):
        c, h = cases[sid], histories[sid]
        common = (h['hourly'], c['level'], cutoff, c['signal_d1_open_time_ms'])
        kwargs = dict(level_bounds=bounds[sid], price_event=event)
        review = context(sid, mode)
        selected_policy = policy(sid, mode)
        key = 'without_context_reviews' if mode in ('without_context_reviews', 'without_both') else 'reviewed'
        ledger = {**ledgers[sid, key], 'cutoff_ms': cutoff}
        assessment = counts[sid, key]
        base = p.execution_from_inputs(h['daily'], *common, model, features, snapshot, **kwargs)
        base = p.apply_prior_atr_chop(base, *common, **kwargs)
        base = p.apply_entry_revision(base, *common, **kwargs)
        base = p.apply_confirmation_zone_policy(base, *common, entry_policy=selected_policy, **kwargs)
        base = p.apply_pre_daily_reclaim(base, *common, **kwargs)
        base = p.apply_daily_tie_confirmation(base, ledger, assessment, *common, level_bounds=bounds[sid])
        base = p.apply_reviewed_no_reaction_breakout(base, ledger, assessment, *common, **kwargs)
        base = {**base, 'daily_prerequisite_ledger': ledger, 'majority_registry_complete': False, 'candidate_promoted': False}
        base = p.apply_retained_chop_breakout(base, h['daily'], *common, entry_policy=selected_policy, **kwargs)
        identity = dict(market_symbol=c['market_symbol'], market_category=c['market_category'])
        base = p.apply_reviewed_reverse_lp_atr(base, h['daily'], *common, entry_policy=selected_policy,
            reverse_lp_atr_review=review.get('reverse_lp_atr_review'), **identity, **kwargs)
        base = p.apply_full_h1_zone_tie(base, h['daily'], *common, **kwargs)
        return apply_reviewed_h1_lp_veto(base, h['daily'], *common,
            h1_false_breakout_review=review.get('h1_false_breakout_review'), **identity, **kwargs)

    def public(sid, cutoff, event, mode):
        c, h = cases[sid], histories[sid]
        return predict_with_reviewed_h1_lp_veto(h['daily'], h['hourly'], c['level'], cutoff,
            c['signal_d1_open_time_ms'], model, entry_policy=policy(sid, mode),
            level_bounds=bounds[sid], price_event=event, **context(sid, mode))

    changed, ledger_rows, boundary_rows = [], [], []
    totals = {mode: {split: Counter() for split in ('train', 'validation', 'test')} for mode in modes}
    for i, state in enumerate(sorted(states, key=lambda s: (s['scenario_id'], s['cutoff_ms']))):
        sid, cutoff = state['scenario_id'], state['cutoff_ms']
        ensure(sid, state['snapshot'])
        event = dict(price=state['snapshot']['last_closed_price'], observed_at_ms=cutoff)
        decisions = {}
        for mode in modes:
            equivalent = None
            if mode in ('without_explicit_policy', 'without_both') and sid not in policies:
                equivalent = 'without_context_reviews' if mode == 'without_both' else 'reviewed'
            if mode in ('without_context_reviews', 'without_both') and not any(str(sid) in r for r in reviews.values()):
                equivalent = 'without_explicit_policy' if mode == 'without_both' else 'reviewed'
            decisions[mode] = decisions[equivalent] if equivalent in decisions else fast(sid, cutoff, event, state['features'], state['snapshot'], mode)
            d = decisions[mode]
            assert d['setup_expiry'] == decisions['reviewed']['setup_expiry']
            counter = totals[mode][state['split']]
            counter['states'] += 1
            if state['label'] in ('long', 'short'):
                counter['positive_labels'] += 1
                counter['correct_boundary_actions'] += d['action'] == state['label']
                counter['opposite_boundary_actions'] += d['action'] not in ('wait', state['label'])
            elif state['label'] == 'wait':
                counter['verified_wait_labels'] += 1
                counter['signals_on_verified_wait'] += d['execution_signal']
            else:
                counter['unlabelled_not_scored'] += 1
        assert p.describe(decisions['reviewed']) == saved[sid, cutoff], (sid, cutoff, 'reviewed replay mismatch')
        row = dict(scenario_id=sid, split=state['split'], cutoff_ms=cutoff, utc=p.utc(cutoff), label=state['label'],
                   decisions={mode: p.describe(d) for mode, d in decisions.items()})
        boundary_rows.append(row)
        if any(p.describe(d) != p.describe(decisions['reviewed']) for d in decisions.values()):
            changed.append(row)
            for mode, d in decisions.items():
                assert public(sid, cutoff, event, mode) == d, (sid, cutoff, mode, 'public parity')
                parity.append(dict(scenario_id=sid, cutoff_ms=cutoff, mode=mode, exact_match=True))
        if (i+1) % 400 == 0:
            print(f'Boundary {i+1}/{len(states)}', flush=True)
    for sid in sorted(cases):
        if any(str(sid) in r for r in reviews.values()):
            ledger_rows.append(dict(scenario_id=sid, reviews=[k for k, r in reviews.items() if str(sid) in r],
                reviewed=counts[sid, 'reviewed'], without_reviews=counts[sid, 'without_context_reviews'],
                reviewed_ledger=ledgers[sid, 'reviewed'], without_reviews_ledger=ledgers[sid, 'without_context_reviews']))
    write('boundary_predictions.json', boundary_rows)
    write('boundary_changes.json', changed)
    write('daily_context_dependencies.json', ledger_rows)
    write('boundary_summary.json', dict(states=len(states), scenarios=len(cases), modes=totals,
        changed_scenario_ids=sorted({r['scenario_id'] for r in changed}), changed_states=len(changed),
        exact_public_parity_checks=len(parity), unlabelled_changes_not_errors=True))
    print('Boundary complete; replaying minute observations', flush=True)
    minute_results = []
    for sid in (260, 307, 185):
        ensure(sid)
        c, h = cases[sid], histories[sid]
        path = record(T/f'direction_entry_260_307_20261007/minutes/{sid}.json')
        source = p.verify_minutes(path, c, h['hourly'])
        record(source['cache_path'])
        events = sorted([(b['open_time_ms'], 1, b['open']) for b in source['bars']] +
                        [(b['close_time_ms'], 0, b['close']) for b in source['bars']])
        previous_price = next(b['close'] for b in h['hourly'] if b['close_time_ms'] == source['start_ms'])
        cache, memory = {}, {mode: None for mode in modes}
        emitted = {mode: [] for mode in modes}
        minute_changes = []
        for at, _, price in events:
            cutoff = at//p.HOUR*p.HOUR
            event = dict(price=price, previous_price=previous_price, observed_at_ms=at)
            if cutoff not in cache:
                cache[cutoff] = p.build_inputs(h['daily'], h['hourly'], c['level'], cutoff, c['signal_d1_open_time_ms'], level_bounds=bounds[sid])
            decisions = {}
            for mode in modes:
                equivalent = 'without_context_reviews' if mode == 'without_both' else 'reviewed'
                d = decisions[equivalent] if mode in ('without_explicit_policy', 'without_both') else fast(sid, cutoff, event, *cache[cutoff], mode)
                decisions[mode] = d
                consumed, memory[mode] = p.consume_once(d, memory[mode])
                if consumed['execution_signal']:
                    emitted[mode].append(dict(utc=p.utc(at), observed_at_ms=at, price=price, decision=p.describe(consumed)))
                    assert public(sid, cutoff, event, mode) == d
                    parity.append(dict(scenario_id=sid, observed_at_ms=at, mode=mode, exact_match=True))
            if p.describe(decisions['reviewed']) != p.describe(decisions['without_both']):
                minute_changes.append(dict(utc=p.utc(at), price=price, decisions={mode:p.describe(d) for mode,d in decisions.items()}))
            previous_price = price
        minute_results.append(dict(scenario_id=sid, observations=len(events), emitted_per_side=emitted,
            first_per_original_D1_level={mode:rows[:1] for mode,rows in emitted.items()}, changed_observations=minute_changes,
            source_start_ms=source['start_ms'], source_end_ms=source['end_ms_exclusive'], opens_closes_only=True))
        print(f'Minute {sid} complete', flush=True)
    write('minute_replay.json', minute_results)
    write('public_executor_parity.json', parity)
    for name, digest in previous['latest_continuation_code_sha256'].items():
        assert p.digest(ROOT/name) == digest, name
    write('verification.json', dict(updated_utc=datetime.now(timezone.utc).isoformat(), all_checks_passed=True,
        states=len(states), cases=len(cases), previous_artifacts_preserved=len(previous['artifacts_sha256']),
        previous_code_preserved=len(previous['latest_continuation_code_sha256']), source_sha256=sources,
        script_sha256=p.digest(Path(__file__)), exact_public_parity_checks=len(parity),
        runtime_modified=False, model_retrained=False, candidate_promoted=False,
        test_cases_previously_reviewed_not_blind_validation=True, order_fills_assumed=False))
    print('Complete', flush=True)


if __name__ == '__main__':
    main()
