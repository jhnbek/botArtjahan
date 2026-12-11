"""Run only after source/integration GO: actual public M1 replay for case38.

Comparison baselines are immutable saved predictions, not a rerun through new
dependencies. New author-context overlays are caller reviews, never case IDs
inside production logic. This script changes no model, label, rule or order.
"""
from __future__ import annotations

import argparse
from collections import Counter
from copy import deepcopy
import gzip
import json
from pathlib import Path
import sys
import time

OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(OUT))
sys.dont_write_bytecode = True
from minute_replay import (Inputs, ROOT, T, U, MODEL_SHA, HOUR, DAY, MINUTE,
    sha, read, write, utc, assert_sources, validate_minutes, check_decision, describe)


class CurrentInputs(Inputs):
    """Public-only inputs; old-runtime proof is a historical artifact reference."""
    def __init__(self):
        from knowledge_bot.active_scenario_model import load_active_model
        self.sources = {}
        self.code = {p.relative_to(ROOT).as_posix(): sha(p)
            for p in (ROOT/'knowledge_bot').glob('*.py')}
        for path in (Path(__file__), OUT/'minute_replay.py'):
            self.code[path.relative_to(ROOT).as_posix()] = sha(path)
        baseline = self.load(OUT/'minute_verification.json')
        assert baseline['all_checks_passed'] and baseline['model_sha256'] == MODEL_SHA
        helper_path = OUT/'minute_replay.py'
        self.record(helper_path, baseline['code_sha256'][helper_path.relative_to(ROOT).as_posix()])
        for name, value in baseline['artifacts_sha256'].items():
            self.record(OUT/name, value)
        state = self.load(U/'source_checkpoint/TRAINING_STATE.json')
        self.reviews = {key: self.load(T/name) for key, name in
            state['current_context_review_inputs'].items()}
        self.reviews['reverse_lp_atr_review'] = self.load(U/'review_inputs.json')
        assert self.reviews['reverse_lp_atr_review'] == {}
        assert set(self.reviews['daily_direction_review']) == {'307'}
        self.overlays = {}
        for key, name in (
                ('direction_prerequisite_review', 'direction_review_inputs.json'),
                ('intraday_accumulation_review', 'accumulation_review_inputs.json')):
            overlay = self.load(OUT/name)
            assert isinstance(overlay, dict) and isinstance(overlay.get('38'), dict)
            for sid, item in overlay.items():
                if sid != '38':
                    assert self.reviews[key].get(sid) == item, ('unrelated_review_change', key, sid)
            self.reviews[key] = {**self.reviews[key], **overlay}
            self.overlays[key] = dict(path=(OUT/name).relative_to(ROOT).as_posix(), sha256=sha(OUT/name))
        for mapping in self.reviews.values():
            for review in mapping.values():
                if review.get('source_ref'):
                    path = ROOT/review['source_ref']
                    if not path.exists():
                        path = T.parent/review['source_ref']
                    self.record(path, review['source_sha256'])
        self.record(T/'ACTIVE_SCENARIO_MODEL.json')
        self.record(T/'d1_tie260_quarantine_20261008/model.json', MODEL_SHA)
        self.model = load_active_model()
        assert self.model['feature_schema'] == 'joint_closed_context_author_ATR_003percent_v2'
        assert self.model['fitting_states'] == 427 and 260 not in self.model['fitted_scenario_ids']
        self.cases = {c['scenario_id']: c for c in [json.loads(line) for line in
            self.record(T/'market_v2/cases.jsonl').read_text(encoding='utf-8').splitlines()]}
        labels = [json.loads(line) for line in self.record(T/state['latest_training_label_view']['path']).read_text(encoding='utf-8').splitlines()]
        assert len(labels) == 2433
        assert all(s['label'] == 'unlabelled' for s in labels if s['scenario_id'] == 260)
        self.bounds = {}
        for s in labels:
            b = s['snapshot']['sides']['long']['confirmation']['level_bounds']
            assert self.bounds.setdefault(s['scenario_id'], b) == b
        self.histories = {}


def identity(s):
    return None if s is None else (s['at_ms'], s['price'], s['action'])


def brief(s):
    return None if s is None else {k: s[k] for k in ('utc', 'at_ms', 'price', 'action', 'selected_setup')}


def check_context(r):
    majority = r['prerequisite_majority']
    assert majority['counts'] == {'long': 2, 'short': 1}, majority['counts']
    assert majority['chosen_direction'] == 'long'
    votes = majority['votes']
    assert not any(v['prerequisite_id'] == 'D1.close_at_extreme' and v['direction'] == 'long' for v in votes), 'Accumulation does not bypass strict body/wick criterion'
    assert not any('paranormal' in v['prerequisite_id'].lower() for v in votes), 'No PN-dependent pullback vote in this author-reviewed context'
    if r['execution_signal']:
        assert r['action'] == 'long'
        assert r['selected_setup'] != 'automatic_tied_D1_chop_ATR', 'Positive untied2:1 cannot use tied-D1 route'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run-after-integration-go', action='store_true')
    args = parser.parse_args()
    if not args.run_after_integration_go:
        print('Prepared only. Requires source/integration GO before --run-after-integration-go.', flush=True)
        return
    from knowledge_bot.scenario_entry_execution import consume_once
    x = CurrentInputs()
    sid = 38
    c = x.cases[sid]
    start = c['signal_d1_open_time_ms']+DAY
    bars, checks = validate_minutes(x, sid)
    old = x.load(OUT/'minute_case_38.json')
    with gzip.open(x.record(OUT/old['quote_file'], old['quote_sha256']), 'rt', encoding='utf-8') as f:
        old_quotes = [json.loads(line) for line in f]
    assert len(old_quotes) == len(bars) == 1800
    memory, signals, rows = None, [], []
    counts = Counter()
    selected = {}
    started = time.perf_counter()
    for i, (b, comparison) in enumerate(zip(bars, old_quotes)):
        at, price = b['open_time_ms'], b['open']
        cutoff = at-at % HOUR
        assert (comparison['at_ms'], comparison['observed_M1_open']) == (at, price)
        raw = x.predict(sid, cutoff, dict(price=price, observed_at_ms=at))
        check_decision(raw, c, cutoff, at)
        check_context(raw)
        emitted, memory = consume_once(raw, memory)
        raw_desc, emitted_desc = describe(raw), describe(emitted)
        row = dict(at_ms=at, utc=utc(at), actual_M1_open=price, cutoff_ms=cutoff,
            before_general=comparison['before'], published_general_before_author_context=comparison['current'],
            after_author_context=dict(raw=raw_desc, consumed=emitted_desc))
        for variant, value in (('before_general', comparison['before']),
                ('published_general_before_author_context', comparison['current'])):
            counts[variant+'_raw_action_changes'] += (value['raw']['action'], value['raw']['execution_signal']) != (raw['action'], raw['execution_signal'])
            counts[variant+'_consumed_action_changes'] += (value['consumed']['action'], value['consumed']['execution_signal']) != (emitted['action'], emitted['execution_signal'])
        counts['new_raw_signals'] += raw['execution_signal']
        counts['new_duplicate_signals_suppressed'] += emitted['duplicate_signal_suppressed']
        counts['opposite_H1_candidates_blocked_by_D1_guard'] += bool((raw.get('daily_direction_guard') or {}).get('blocked_existing_signal'))
        rows.append(row)
        if emitted['execution_signal']:
            signals.append(dict(utc=utc(at), at_ms=at, price=price, action=emitted['action'],
                selected_setup=emitted['selected_setup'], decision=raw, signal_is_not_fill=True))
            print(f"Current38 {utc(at)} {price} {emitted['action']} {emitted['selected_setup']}", flush=True)
        if at in (start, start+3*HOUR, start+7*HOUR+9*MINUTE, start+18*HOUR):
            selected[utc(at)] = dict(price=price, raw=raw)
        if (i+1) % 100 == 0:
            elapsed = time.perf_counter()-started
            print(f'Current38 {i+1}/1800; {elapsed:.1f}s; ETA {elapsed/(i+1)*(1800-i-1):.1f}s', flush=True)
    deadline = start+30*HOUR
    history = x.history(sid)
    price = next(b['close'] for b in history['hourly'] if b['close_time_ms'] == deadline)
    expiry = x.predict(sid, deadline, dict(price=price, observed_at_ms=deadline))
    check_context(expiry)
    check_decision(expiry, c, deadline, deadline)
    assert expiry['action'] == 'wait' and not expiry['execution_signal'] and not expiry['setup_expiry']['active']
    at = start+7*HOUR+9*MINUTE
    cutoff = at-at % HOUR
    reference = selected[utc(at)]
    poisoned = deepcopy(history)
    for tf, interval in (('daily', DAY), ('hourly', HOUR)):
        for b in poisoned[tf]:
            if b['open_time_ms']+interval > cutoff:
                for key in ('open', 'high', 'low', 'close'):
                    b[key] = 'future_payload_must_not_be_read'
    poison_result = x.predict(sid, cutoff, dict(price=reference['price'], observed_at_ms=at), history=poisoned)
    assert poison_result == reference['raw']
    prefix = {tf: [b for b in history[tf] if b['open_time_ms']+interval <= cutoff]
        for tf, interval in (('daily', DAY), ('hourly', HOUR))}
    prefix_result = x.predict(sid, cutoff, dict(price=reference['price'], observed_at_ms=at), history=prefix)
    assert prefix_result == reference['raw']
    assert_sources(x.sources)
    assert_sources(x.code)
    quote_path = OUT/'minute_38_author_context_quotes.jsonl.gz'
    with gzip.open(quote_path, 'xt', encoding='utf-8') as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False, separators=(',', ':'), allow_nan=False)+'\n')
    before_first = old['first_chronological_signal']
    report = dict(schema='author_reviewed_D1_context38_public_M1_replay_v1', scenario_id=38,
        symbol=c['market_symbol'], category=c['market_category'], level=c['level'],
        original_permission_ms=start, original_deadline_ms=deadline, records=1800,
        actual_current_public_calls=1803, no_reexecution_of_historical_baselines=True,
        D1_counts={'long': 2, 'short': 1}, partial_D1_registry_not_complete_checklist=True,
        original_D1_chosen_direction='long', original_model_sha256=MODEL_SHA,
        first_chronological_signals=dict(before_general=brief(before_first['before']),
            published_general_before_author_context=brief(before_first['current']),
            after_author_context=brief(signals[0] if signals else None)),
        first_per_side=dict(before_general={k: brief(v) for k, v in old['first_signal_per_side']['before'].items()},
            published_general_before_author_context={k: brief(v) for k, v in old['first_signal_per_side']['current'].items()},
            after_author_context={side: brief(next((s for s in signals if s['action'] == side), None)) for side in ('long', 'short')}),
        signals=signals, counts=dict(counts), selected_observations=selected, final_memory=memory,
        overlays=x.overlays, expiry=describe(expiry), M1_H1_checks=checks,
        quote_file=quote_path.name, quote_sha256=sha(quote_path),
        elapsed_seconds=time.perf_counter()-started, signals_are_not_fills=True,
        model_labels_or_old_results_modified=False, profitability_not_evaluated=True,
        exact_first_tick_not_claimed='First sampled actual M1 open only.',
        case38_correction_not_generalized_to_unreviewed_cases=True,
        causality=dict(future_OHLC_poison_full_output_equal=True, closed_prefix_full_output_equal=True),
        all_checks_passed=True)
    report_path = OUT/'minute_38_author_context_report.json'
    write(report_path, report)
    write(OUT/'minute_38_author_context_verification.json', dict(all_checks_passed=True,
        model_sha256=MODEL_SHA, current_full_public_calls=1803, observed_M1_opens=1800,
        code_sha256=x.code, source_sha256=x.sources,
        artifacts_sha256={quote_path.name: sha(quote_path), report_path.name: sha(report_path)},
        strict_SHORT_block=True, extreme_close_LONG_not_added_by_accumulation=True,
        positive_tie_route_not_used_for_untied_D1=True, original30h_expiry=True,
        unchanged_old_artifacts=True, separate_new_consume_once_memory=True))
    print(json.dumps(dict(complete=True, report_sha256=sha(report_path),
        first=report['first_chronological_signals'], counts=dict(counts))), flush=True)


if __name__ == '__main__':
    main()
