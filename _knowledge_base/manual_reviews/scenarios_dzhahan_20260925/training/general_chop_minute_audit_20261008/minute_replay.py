"""Actual public M1-open replay, before/after the general chop rule.

All predictions are full public calls. Processes isolate independent cases;
there is no monkey patch, feature cache, fabricated WAIT, fill or PnL model.
Writes only minute_* artifacts in this new stage and its minute_data directory.
"""
from __future__ import annotations

import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed
from copy import deepcopy
from datetime import datetime, timezone
import gzip
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import sys
import time

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
U = T/'automatic_reaction_context_20261008'
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

HOUR = 3_600_000
DAY = 86_400_000
MINUTE = 60_000
IDS = (37, 38, 201, 250, 376, 387)
MODEL_SHA = 'f25776cc4013b8bda642b6c601bf712f889c175c7a4725654c1fea1ee4662bd5'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def utc(at):
    return datetime.fromtimestamp(at/1000, timezone.utc).isoformat()


def write(path, value):
    assert Path(path).is_relative_to(OUT)
    with Path(path).open('x', encoding='utf-8') as f:
        json.dump(value, f, ensure_ascii=False, indent=2, allow_nan=False)
        f.write('\n')


def assert_sources(sources):
    for name, expected in sources.items():
        assert sha(ROOT/name) == expected, ('source_changed', name)


class Inputs:
    def __init__(self):
        from knowledge_bot.active_scenario_model import load_active_model
        self.sources = {}
        self.code = {p.relative_to(ROOT).as_posix(): sha(p)
                     for p in (ROOT/'knowledge_bot').glob('*.py')}
        self.code[Path(__file__).relative_to(ROOT).as_posix()] = sha(__file__)
        proof = self.load(U/'automatic_chop_verification.json')
        assert proof['all_checks_passed']
        for name, expected in proof['code_sha256'].items():
            if name.startswith('knowledge_bot/'):
                self.record(ROOT/name, expected)
        state = self.load(U/'source_checkpoint/TRAINING_STATE.json')
        self.old_reviews = {key: self.load(T/name) for key, name in
                            state['current_context_review_inputs'].items()}
        self.reviews = deepcopy(self.old_reviews)
        self.reviews['reverse_lp_atr_review'] = self.load(U/'review_inputs.json')
        assert self.reviews['reverse_lp_atr_review'] == {}
        assert set(self.reviews['daily_direction_review']) == {'307'}
        for mapping in self.old_reviews.values():
            for review in mapping.values():
                if review.get('source_ref'):
                    p = ROOT/review['source_ref']
                    if not p.exists():
                        p = T.parent/review['source_ref']
                    self.record(p, review['source_sha256'])
        self.record(T/'ACTIVE_SCENARIO_MODEL.json')
        self.record(T/'d1_tie260_quarantine_20261008/model.json', MODEL_SHA)
        self.model = load_active_model()
        assert self.model['feature_schema'] == 'joint_closed_context_author_ATR_003percent_v2'
        assert self.model['fitting_states'] == 427 and 260 not in self.model['fitted_scenario_ids']
        self.cases = {x['scenario_id']: x for x in [json.loads(s) for s in
            self.record(T/'market_v2/cases.jsonl').read_text(encoding='utf-8').splitlines()]}
        states = [json.loads(s) for s in self.record(T/state['latest_training_label_view']['path']).read_text(encoding='utf-8').splitlines()]
        assert len(states) == 2433
        assert all(x['label'] == 'unlabelled' for x in states if x['scenario_id'] == 260)
        self.bounds = {}
        for s in states:
            b = s['snapshot']['sides']['long']['confirmation']['level_bounds']
            assert self.bounds.setdefault(s['scenario_id'], b) == b
        path = self.record(U/'source_checkpoint/scenario_author_daily_atr.py',
            state['latest_continuation_code_sha256']['knowledge_bot/scenario_author_daily_atr.py'])
        spec = importlib.util.spec_from_file_location('knowledge_bot._minute_before_general_author_wrapper', path)
        self.frozen = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.frozen)
        self.histories = {}

    def record(self, path, expected=None):
        path = Path(path).resolve()
        assert path.is_relative_to(ROOT)
        actual = sha(path)
        assert expected is None or actual == expected, (str(path), actual, expected)
        self.sources[path.relative_to(ROOT).as_posix()] = actual
        return path

    def load(self, path):
        return read(self.record(path))

    def history(self, sid):
        from knowledge_bot.align_scenario_market import COLLECTION
        from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
        if sid not in self.histories:
            c = self.cases[sid]
            self.histories[sid] = {tf: load_case_history(COLLECTION, c, tf) for tf in ('daily', 'hourly')}
            for tf in self.histories[sid]:
                self.record(COLLECTION/c[f'source_{tf}_cache'], c[f'source_{tf}_cache_sha256'])
        return self.histories[sid]

    def predict(self, sid, cutoff, event, *, previous=False, history=None):
        from knowledge_bot.active_scenario_model import predict_active_scenario
        c = self.cases[sid]
        h = self.history(sid) if history is None else history
        reviews = self.old_reviews if previous else self.reviews
        kwargs = dict(level_bounds=self.bounds[sid], price_event=event,
            market_symbol=c['market_symbol'], market_category=c['market_category'],
            **{key: values.get(str(sid)) for key, values in reviews.items()})
        args = (h['daily'], h['hourly'], c['level'], cutoff, c['signal_d1_open_time_ms'])
        if previous:
            return self.frozen.predict_with_author_daily_atr(*args, self.model, **kwargs)
        result = predict_active_scenario(*args, **kwargs)
        assert result['active_model']['model_sha256'] == MODEL_SHA
        assert result['active_model']['legacy_fallback_used'] is False
        return result


def minute_path(sid):
    return OUT/'minute_data/250_1m.json' if sid == 250 else U/'retry_data'/f'{sid}_1m.json'


def validate_minutes(x, sid):
    c = x.cases[sid]
    start = c['signal_d1_open_time_ms']+DAY
    end = start+30*HOUR
    doc = x.load(minute_path(sid))
    assert doc['symbol'] == c['market_symbol'] and doc['category'] == c['market_category']
    assert doc['interval'] == '1m' and doc['coverage_complete']
    assert doc['bar_count'] == len(doc['bars'])
    bars = [b for b in doc['bars'] if start <= b['open_time_ms'] < end]
    assert [b['open_time_ms'] for b in bars] == list(range(start, end, MINUTE))
    assert all(b['close_time_ms'] == b['open_time_ms']+MINUTE and b['closed'] for b in bars)
    h = {b['open_time_ms']: b for b in x.history(sid)['hourly']}
    checks = []
    for hour in range(30):
        chunk = bars[hour*60:(hour+1)*60]
        actual = dict(open=chunk[0]['open'], high=max(b['high'] for b in chunk),
            low=min(b['low'] for b in chunk), close=chunk[-1]['close'])
        expected = h[start+hour*HOUR]
        assert all(math.isclose(actual[k], expected[k], rel_tol=1e-12, abs_tol=0) for k in actual), (sid, hour, actual, expected)
        checks.append(dict(hour=hour, open_time_ms=start+hour*HOUR, OHLC_equal=True))
    return bars, checks


def prepare(fetch):
    x = Inputs()
    p = minute_path(250)
    c = x.cases[250]
    start = c['signal_d1_open_time_ms']+DAY
    request = dict(scenario_id=250, symbol=c['market_symbol'], category=c['market_category'],
        interval='1m', start_ms=start, end_ms_exclusive=start+30*HOUR,
        bars=1800, read_only=True, outcomes_requested=False)
    if not (OUT/'minute_data_request.json').exists():
        write(OUT/'minute_data_request.json', request)
    if not p.exists():
        if not fetch:
            print(json.dumps(dict(missing=request, command='--prepare --fetch')), flush=True)
            return
        from knowledge_bot.scenario_bybit_history import BybitHistoryClient
        p.parent.mkdir(exist_ok=True)
        client = BybitHistoryClient(cache_dir=p.parent/'cache', timeout=20, retries=2)
        doc = client.fetch_range(c['market_symbol'], '1m', start, start+30*HOUR, category=c['market_category'])
        write(p, doc)
    rows = []
    for sid in IDS:
        bars, checks = validate_minutes(x, sid)
        rows.append(dict(scenario_id=sid, symbol=x.cases[sid]['market_symbol'],
            category=x.cases[sid]['market_category'], minute_bars=len(bars),
            M1_H1_aggregation_checks=checks, source=minute_path(sid).relative_to(ROOT).as_posix()))
    assert_sources(x.sources)
    write(OUT/'minute_data_verification.json', dict(all_checks_passed=True, records=rows,
        case_count=6, actual_minute_opens=10800, M1_H1_aggregation_checks=180,
        source_sha256=x.sources, code_sha256=x.code,
        no_data_or_sources_modified=True, five_cached_78h_histories_restricted_to_original_30h=True))
    print('Data verified: 6 cases, 10800 M1 opens, 180 M1/H1 aggregates.', flush=True)


def describe(r):
    keys = ('action', 'execution_signal', 'predicts_entry', 'predicted_direction', 'chosen_direction',
        'selected_setup', 'reason', 'observed_at_ms', 'decision_time_ms', 'setup_cycle',
        'duplicate_signal_suppressed', 'fill_confirmed')
    q = {k: r.get(k) for k in keys}
    a = r.get('automatic_chop_atr') or {}
    q['automatic_chop_status'] = a.get('status')
    q['automatic_chop_quote'] = a.get('quote_comparison')
    q['D1_counts'] = (r.get('prerequisite_majority') or {}).get('counts')
    q['D1_chosen_direction'] = (r.get('prerequisite_majority') or {}).get('chosen_direction')
    q['automatic_confirmation_policy'] = (r.get('automatic_confirmation_zone_selection') or {}).get('selected_policy')
    q['setup_expiry'] = r.get('setup_expiry')
    return q


def check_decision(r, c, cutoff, at):
    assert r['observed_at_ms'] == at and r['decision_time_ms'] == cutoff
    e = r['setup_expiry']
    assert e['setup_known_at_ms'] == c['signal_d1_open_time_ms']+DAY
    assert e['deadline_ms'] == c['signal_d1_open_time_ms']+DAY+30*HOUR
    assert r['automatic_order_execution_allowed'] is False and r['research_only'] is True
    if r['execution_signal']:
        assert at < e['deadline_ms'] and r['action'] in ('long', 'short')
        chosen = r['prerequisite_majority']['chosen_direction']
        assert chosen is None or r['action'] == chosen
    if r['execution_signal'] and r['selected_setup'] == 'automatic_tied_D1_chop_ATR':
        a = r['automatic_chop_atr']
        q = a['quote_comparison']
        counts = a['prerequisite_counts']
        assert counts['long'] > 0 and counts['long'] == counts['short']
        assert q['threshold_met'] and q['band_held'] and q['H1_ATR_known_at_ms'] == cutoff
        assert q['observed_at_ms'] == at and q['distance_H1_ATR'] >= 1-1e-12
        assert a['ongoing_H1_high_low_used_for_signal'] is False
        assert (r.get('automatic_confirmation_zone_selection') or {}).get('selected_policy') != 'after_full_H1_zone'


def run_case(sid):
    from knowledge_bot.scenario_entry_execution import consume_once
    x = Inputs()
    start_time = time.perf_counter()
    c = x.cases[sid]
    permission = c['signal_d1_open_time_ms']+DAY
    bars, checks = validate_minutes(x, sid)
    memories = {'before': None, 'current': None}
    signals = {'before': [], 'current': []}
    counts = Counter()
    rows = []
    for i, b in enumerate(bars):
        at, price = b['open_time_ms'], b['open']
        cutoff = at-at % HOUR
        event = dict(price=price, observed_at_ms=at)
        pair = {}
        for variant in ('before', 'current'):
            raw = x.predict(sid, cutoff, event, previous=variant == 'before')
            check_decision(raw, c, cutoff, at)
            consumed, memories[variant] = consume_once(raw, memories[variant])
            pair[variant] = dict(raw=describe(raw), consumed=describe(consumed))
            counts[variant+'_raw_signals'] += bool(raw['execution_signal'])
            counts[variant+'_suppressed_duplicates'] += bool(consumed['duplicate_signal_suppressed'])
            if consumed['execution_signal']:
                signals[variant].append(dict(utc=utc(at), at_ms=at, price=price,
                    action=consumed['action'], selected_setup=consumed['selected_setup'],
                    decision=raw, signal_is_not_fill=True))
                print(f"Signal {sid} {variant} {utc(at)} {price} {consumed['action']} {consumed['selected_setup']}", flush=True)
        before, after = pair['before'], pair['current']
        raw_changed = (before['raw']['action'], before['raw']['execution_signal']) != (after['raw']['action'], after['raw']['execution_signal'])
        emitted_changed = (before['consumed']['action'], before['consumed']['execution_signal']) != (after['consumed']['action'], after['consumed']['execution_signal'])
        if before['raw']['execution_signal']:
            assert before['raw']['action'] == after['raw']['action'] and after['raw']['execution_signal'], ('existing_signal_lost', sid, at)
        counts['raw_action_changes'] += raw_changed
        counts['consumed_action_changes'] += emitted_changed
        rows.append(dict(at_ms=at, utc=utc(at), observed_M1_open=price, cutoff_ms=cutoff, **pair,
            raw_action_changed=raw_changed, consumed_action_changed=emitted_changed))
        if (i+1) % 100 == 0:
            elapsed = time.perf_counter()-start_time
            print(f'Progress {sid}: {i+1}/1800 pairs; {elapsed:.1f}s; ETA {elapsed/(i+1)*(1800-i-1):.1f}s', flush=True)
    # Expiry is a separate known H1-close quote, not an additional M1 observation.
    deadline = permission+30*HOUR
    price = next(b['close'] for b in x.history(sid)['hourly'] if b['close_time_ms'] == deadline)
    expiry_checks = {}
    for variant in ('before', 'current'):
        r = x.predict(sid, deadline, dict(price=price, observed_at_ms=deadline), previous=variant == 'before')
        check_decision(r, c, deadline, deadline)
        assert not r['execution_signal'] and r['action'] == 'wait' and not r['setup_expiry']['active']
        expiry_checks[variant] = describe(r)
    assert_sources(x.sources)
    assert_sources(x.code)
    target = OUT/f'minute_quotes_{sid}.jsonl.gz'
    with gzip.open(target, 'xt', encoding='utf-8') as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False, separators=(',', ':'), allow_nan=False)+'\n')
    side_first = {variant: {side: next((s for s in items if s['action'] == side), None)
        for side in ('long', 'short')} for variant, items in signals.items()}
    result = dict(scenario_id=sid, symbol=c['market_symbol'], category=c['market_category'],
        level=c['level'], level_bounds=x.bounds[sid], split=c['split'], permission_ms=permission,
        original_deadline_ms=deadline, minute_observations=1800, public_current_calls=1801,
        frozen_wrapper_calls=1801, sampled_quote='actual M1 open', counts=dict(counts),
        signals=signals, first_signal_per_side=side_first,
        first_chronological_signal={k: v[0] if v else None for k, v in signals.items()},
        final_consume_once_memory=memories, both_sides_tracked=True,
        expiry_checks=expiry_checks, M1_H1_checks=checks,
        quote_file=target.name, quote_sha256=sha(target), source_sha256=x.sources,
        code_sha256=x.code, elapsed_seconds=time.perf_counter()-start_time,
        signals_are_not_fills=True, profitability_evaluated=False,
        independent_consume_once_per_variant=True, feature_cache_or_global_patch_used=False,
        all_checks_passed=True)
    if sid == 38:
        match = next(r for r in rows if r['at_ms'] == permission+7*HOUR+9*MINUTE)
        result['case38_actual_0709_quote'] = match
    write(OUT/f'minute_case_{sid}.json', result)
    print(f'Complete {sid}: {dict(counts)}', flush=True)
    return result


def targeted():
    x = Inputs()
    c = x.cases[38]
    bars, _ = validate_minutes(x, 38)
    at = c['signal_d1_open_time_ms']+DAY+7*HOUR+9*MINUTE
    price = next(b['open'] for b in bars if b['open_time_ms'] == at)
    results = {}
    for variant in ('before', 'current'):
        results[variant] = x.predict(38, at-at % HOUR, dict(price=price, observed_at_ms=at), previous=variant == 'before')
    assert results['current']['execution_signal'] and results['current']['action'] == 'long'
    assert not results['before']['execution_signal']
    # Full future payload poisoning: observed timestamps remain authoritative.
    history = x.history(38)
    poisoned = deepcopy(history)
    for tf, interval in (('daily', DAY), ('hourly', HOUR)):
        for b in poisoned[tf]:
            if b['open_time_ms']+interval > at-at % HOUR:
                for k in ('open', 'high', 'low', 'close'):
                    b[k] = 'future_payload_must_not_be_read'
    poison = x.predict(38, at-at % HOUR, dict(price=price, observed_at_ms=at), history=poisoned)
    assert poison == results['current']
    c195 = x.cases[195]
    permission = c195['signal_d1_open_time_ms']+DAY
    zone = []
    # Real H1 closes across the original first day, including known far close.
    for b in x.history(195)['hourly']:
        at195 = b['close_time_ms']
        if not permission <= at195 <= permission+30*HOUR:
            continue
        r = x.predict(195, at195, dict(price=b['close'], observed_at_ms=at195))
        check_decision(r, c195, at195, at195)
        a = r.get('automatic_confirmation_zone_selection') or {}
        if a.get('selected_policy') == 'after_full_H1_zone':
            assert r['selected_setup'] != 'automatic_tied_D1_chop_ATR'
            zone.append(dict(at_ms=at195, utc=utc(at195), quote=b['close'], action=r['action'],
                selection=a, automatic_status=(r.get('automatic_chop_atr') or {}).get('status')))
    assert zone, 'No real195 zone obligations observed'
    assert_sources(x.sources)
    assert_sources(x.code)
    write(OUT/'minute_targeted_checks.json', dict(all_checks_passed=True,
        case38_actual_0709=dict(at_ms=at, utc=utc(at), price=price, predictions=results),
        case38_future_OHLC_poison_full_output_equal=True,
        case195_zone_obligations=zone, case195_zone_checks=len(zone),
        source_sha256=x.sources, code_sha256=x.code,
        no_case38_label_changes=True, first_chronological_signal_requires_full_replay=True))
    print('Targeted38 07:09 actual quote: before WAIT, current LONG; future poison parity;195 zone preserved.', flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--prepare', action='store_true')
    p.add_argument('--fetch', action='store_true')
    p.add_argument('--targeted', action='store_true')
    p.add_argument('--run', action='store_true')
    p.add_argument('--workers', type=int, default=3)
    args = p.parse_args()
    OUT.mkdir(exist_ok=True)
    if args.prepare:
        prepare(args.fetch)
    if args.targeted:
        targeted()
    if not args.run:
        return
    proof = read(OUT/'minute_data_verification.json')
    assert proof['all_checks_passed']
    assert_sources(proof['source_sha256'])
    assert_sources(proof['code_sha256'])
    started = time.perf_counter()
    completed = []
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        futures = {pool.submit(run_case, sid): sid for sid in IDS}
        for f in as_completed(futures):
            completed.append(f.result())
    completed.sort(key=lambda r: r['scenario_id'])
    sources, code, artifacts = {}, {}, {}
    for r in completed:
        sources.update(r['source_sha256']); code.update(r['code_sha256'])
        artifacts[f"minute_case_{r['scenario_id']}.json"] = sha(OUT/f"minute_case_{r['scenario_id']}.json")
        artifacts[r['quote_file']] = r['quote_sha256']
    assert_sources(sources); assert_sources(code)
    artifacts['minute_data_verification.json'] = sha(OUT/'minute_data_verification.json')
    if (OUT/'minute_targeted_checks.json').exists():
        artifacts['minute_targeted_checks.json'] = sha(OUT/'minute_targeted_checks.json')
    overview = []
    def brief(s):
        return None if s is None else {k: s[k] for k in ('utc', 'price', 'action', 'selected_setup')}
    for r in completed:
        overview.append(dict(scenario_id=r['scenario_id'], symbol=r['symbol'], level=r['level'],
            first_chronological={k: brief(v) for k, v in r['first_chronological_signal'].items()},
            first_per_side={k: {side: brief(s) for side, s in values.items()} for k, values in r['first_signal_per_side'].items()},
            counts=r['counts']))
    write(OUT/'minute_summary.json', dict(schema='general_chop_actual_M1_30h_comparison_v1',
        records=overview, cases=6, excluded_case260_not_replayed=True,
        actual_M1_open_observations=10800, current_public_calls=10806, frozen_wrapper_calls=10806,
        total_full_pipeline_calls_excluding_targeted=21612,
        chronological_first_distinct_from_first_per_side=True,
        old_raw_executable_actions_preserved=True, all_original30h_expiries_verified=True,
        one_emission_per_original_D1_level_side_cycle=True, signals_not_fills=True,
        author_reviewed_examples_not_blind_test=True, labels_models_runtime_unchanged=True,
        profitability_or_retry_study=False, elapsed_seconds=time.perf_counter()-started))
    artifacts['minute_summary.json'] = sha(OUT/'minute_summary.json')
    write(OUT/'minute_verification.json', dict(all_checks_passed=True,
        model_sha256=MODEL_SHA, cases=list(IDS), actual_M1_open_observations=10800,
        M1_H1_aggregation_checks=180, original30h_expiry_checks=12,
        code_sha256=code, source_sha256=sources, artifacts_sha256=artifacts,
        isolated_processes_no_global_patch=True, full_public_no_feature_cache=True,
        root_owned_state_checkpoint_not_modified=True))
    print(json.dumps(dict(complete=True, cases=6, pairs=10800,
        elapsed_seconds=time.perf_counter()-started, summary_sha256=sha(OUT/'minute_summary.json'))), flush=True)


if __name__ == '__main__':
    main()
