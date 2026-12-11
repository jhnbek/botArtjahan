"""Reproduce the supplied ATR source without altering trained features or signals.

The calculation in pine_trace is translated from ATR_Tradingview.txt,
copyright dmdman, Mozilla Public License 2.0: https://mozilla.org/MPL/2.0/.
The supplied source and attribution are preserved alongside this file.
Only numerical historical-bar semantics are reproduced; no TradingView run,
UI formatting, mintick rounding or realtime execution is claimed.
"""
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import random
import sys

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True
from knowledge_bot.align_scenario_market import COLLECTION
from knowledge_bot.train_market_scenario_models import load_prepared_cases
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.scenario_hourly_atr import closed_hourly_atr

DAY, HOUR = 86_400_000, 3_600_000


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def utc(at):
    return datetime.fromtimestamp(at / 1000, timezone.utc).isoformat()


def write(name, data):
    (OUT / name).write_text(json.dumps(data, ensure_ascii=False, indent=2,
                                     allow_nan=False) + '\n', encoding='utf-8')


def pine_trace(bars, cutoff, interval, *, length=5, lower=.5, upper=1.5, filtered=True):
    """Literal bar-by-bar numerical port, keeping cdn BEFORE filtered atr assignment.

    Warmup starts with the source's var atr1=0, not an invented initial mean.
    A ten-positive-bar suffix at default settings makes the last value
    independent of that truncated-history initialization.
    Future OHLC is filtered out before validation and never read.
    """
    if length < 1 or not (0 < lower <= upper) or interval <= 0:
        raise ValueError('invalid ATR parameters')
    bars = [b for b in bars if b['close_time_ms'] <= cutoff]
    if not bars or bars[-1]['close_time_ms'] != cutoff:
        raise ValueError('missing closed observation at cutoff')
    atr, date, selected, passing, ranges, result = 0., None, [], [], [], []
    for i, b in enumerate(bars):
        if b['close_time_ms'] - b['open_time_ms'] != interval:
            raise ValueError('wrong timeframe')
        if i and bars[i-1]['close_time_ms'] != b['open_time_ms']:
            raise ValueError('history gap or order')
        if any(isinstance(b[k], bool) or not math.isfinite(b[k]) or b[k] <= 0
               for k in ('open', 'high', 'low', 'close')):
            raise ValueError('invalid price')
        if not b['low'] <= min(b['open'], b['close']) <= max(b['open'], b['close']) <= b['high']:
            raise ValueError('invalid OHLC')
        ranges.append(b['high'] - b['low'])
        warm = i + 1 >= length and all(v > 0 for v in ranges[i-length+1:i+1])
        raw = sum(ranges[i-length+1:i+1]) / length if i + 1 >= length else None
        branch = 'carry_previous_atr_or_startup_zero'
        if warm:
            atr, date = raw, b['open_time_ms']
            selected = list(range(i-length+1, i+1))
            branch = 'raw_current_window'
        passing.append(not filtered or lower * atr <= ranges[i] <= upper * atr)
        if i and passing[i-1]:
            selected = []
            for offset in range(1, length+1):
                # Pine `for i2 = i1 to 1` decrements: closest newer passing slot.
                index = next(i-j for j in range(offset, 0, -1)
                             if i-j >= 0 and passing[i-j])
                selected.append(index)
            atr = sum(ranges[j] for j in selected) / length
            date = bars[i-1]['open_time_ms']
            branch = 'prior_filtered_slots_with_replacement'
        result.append(dict(open_time_ms=b['open_time_ms'], close_time_ms=b['close_time_ms'],
            open_utc=utc(b['open_time_ms']), atr=atr, raw_mean=raw,
            passes_own_filter=passing[i], branch=branch, indicator_date_ms=date,
            source_slots=[dict(open_utc=utc(bars[j]['open_time_ms']),
                               open_time_ms=bars[j]['open_time_ms'], range=ranges[j])
                          for j in selected],
            previous_close_move_ATR_percent=(abs(b['close']-bars[i-1]['close']) / atr * 100)
                if i and atr else None,
            positive_suffix_removes_initialization_dependency=(i+1 >= 2*length and
                all(v > 0 for v in ranges[i-2*length+1:i+1]))))
    return result


def synthetic(ranges):
    return [dict(open_time_ms=i*HOUR, close_time_ms=(i+1)*HOUR,
                 open=100., low=100., high=100.+v, close=100.+v/2)
            for i, v in enumerate(ranges)]


def self_checks():
    # Rejected old slot is repeated, not replaced by an extra older unique bar.
    bars = synthetic([10.]*4 + [10., 10., 30., 10., 10., 10.])
    x = pine_trace(bars, 10*HOUR, HOUR)[-1]
    assert [s['range'] for s in x['source_slots']] == [10.]*5
    assert len({s['open_time_ms'] for s in x['source_slots']}) == 4
    # A rejected immediately previous bar selects the raw CURRENT five.
    bars = synthetic([10.]*8 + [100., 10.])
    x = pine_trace(bars, 10*HOUR, HOUR)[-1]
    assert x['branch'] == 'raw_current_window' and x['atr'] == 28.
    # Disabled filter still uses prior slots, not current SMA.
    assert pine_trace(synthetic([10.]*9+[50.]), 10*HOUR, HOUR, filtered=False)[-1]['atr'] == 10.
    # Startup and zero-range are ported explicitly, not silently replaced.
    assert pine_trace(synthetic([10.]*5), 5*HOUR, HOUR)[0]['atr'] == 0.
    assert pine_trace(synthetic([0.]*10), 10*HOUR, HOUR)[-1]['atr'] == 0.
    base = synthetic([10.]*10)
    assert pine_trace(base, 10*HOUR, HOUR) == pine_trace(base + [dict(close_time_ms=11*HOUR)], 10*HOUR, HOUR)
    rng = random.Random(262)
    parity = 0
    for _ in range(250):
        b = synthetic([rng.uniform(.1, 100.) for _ in range(30)])
        x = pine_trace(b, 30*HOUR, HOUR)[-1]
        y = closed_hourly_atr(b, 30*HOUR)
        assert math.isclose(x['atr'], y['value'], rel_tol=1e-12)
        assert sorted(s['open_time_ms'] for s in x['source_slots']) == sorted(y['selected_bar_open_times_ms'])
        parity += 1
    return dict(targeted_checks=6, random_positive_history_H1_parity=parity)


def prior_tr14(bars, index):
    # Current daily directional convention: prior ranges, excluding subject D1.
    prior = []
    for j in range(max(0, index-14), index):
        b = bars[j]
        previous = bars[j-1]['close'] if j else b['open']
        prior.append(max(b['high']-b['low'], abs(b['high']-previous), abs(b['low']-previous)))
    return sum(prior) / len(prior)


def main():
    checks = self_checks()
    sources = {}
    def record(path):
        path = Path(path)
        sources[path.relative_to(ROOT).as_posix()] = sha(path)
    source = OUT / 'author_ATR_Tradingview.txt'
    assert sha(source) == 'ffad76a1d327e0d4e19f44f4b304f05cac88ff844cde1e9eef8e479da4d01512'
    record(source)
    for name in ('knowledge_bot/scenario_hourly_atr.py',
                 'knowledge/catalog/lectures/9377d3ab8d3e5f2af6180dedba667dfacc6f6d7cc8077915c95c579c69ebe277/source_unit-0003.md',
                 'knowledge_bot/scenario_daily_prerequisite_ledger.py'):
        record(ROOT / name)
    cases, _, provenance = load_prepared_cases(COLLECTION)
    for group in ('source_sha256', 'review_sources_sha256'):
        for path, digest in provenance[group].items():
            assert sha(COLLECTION/path) == digest
            record(COLLECTION/path)
    rows, focus, h1_checks, causal_checks = [], {}, 0, 0
    for c in cases:
        histories = {tf: load_case_history(COLLECTION, c, tf) for tf in ('daily', 'hourly')}
        for tf in histories:
            path = COLLECTION / c[f'source_{tf}_cache']
            assert sha(path) == c[f'source_{tf}_cache_sha256']
            record(path)
        cutoff = c['signal_d1_open_time_ms'] + DAY
        daily = [b for b in histories['daily'] if b['close_time_ms'] <= cutoff]
        trace = pine_trace(daily, cutoff, DAY)
        actual = trace[-1]
        assert actual['positive_suffix_removes_initialization_dependency']
        assert pine_trace(daily + [dict(close_time_ms=cutoff+DAY)], cutoff, DAY)[-1] == actual
        causal_checks += 1
        old = prior_tr14(daily, len(daily)-1)
        body = abs(daily[-1]['close']-daily[-1]['open'])
        rows.append(dict(scenario_id=c['scenario_id'], old_prior_TR14=old,
            supplied_ATR_at_signal_D1_close=actual['atr'],
            ratio_new_to_old=actual['atr']/old,
            illustrative_body_1_6_old=body >= 1.6*old,
            illustrative_body_1_6_new=body >= 1.6*actual['atr'],
            branch=actual['branch'], new_value_is_not_an_adopted_PN_vote=True))
        if c['scenario_id'] in (262, 264):
            sample = daily[-4:]
            selected_trace = trace[-4:]
            item = dict(level=c['level'], daily_bars=sample, supplied_indicator=selected_trace,
                        old_prior_TR14_by_bar=[prior_tr14(daily, len(daily)-4+i) for i in range(4)])
            if c['scenario_id'] == 262:
                reds = daily[-3:]
                assert all(b['close'] < b['open'] for b in reds)
                item.update(author_three_red_dates=[utc(b['open_time_ms']) for b in reds],
                    first_red_open=reds[0]['open'], distance_first_red_open_to_level=reds[0]['open']-c['level'],
                    distance_ATR_on_May28=(reds[0]['open']-c['level'])/actual['atr'],
                    distance_ATR_old_at_first_red_open=(reds[0]['open']-c['level'])/prior_tr14(daily,len(daily)-3),
                    strict_ge_2_using_unrounded_level_and_ATR=(reds[0]['open']-c['level']) >= 2*actual['atr'],
                    rounding_to_2_is_descriptive_not_new_threshold_tolerance=True)
            else:
                item['author_PN_withdrawal_preserved'] = True
            focus[str(c['scenario_id'])] = item
        # Ten hourly decision boundaries per case; compare existing closed-H1 port.
        hourly = histories['hourly']
        for end in [b['close_time_ms'] for b in hourly if b['close_time_ms'] <= cutoff][-10:]:
            x = pine_trace(hourly, end, HOUR)[-1]
            y = closed_hourly_atr(hourly, end)
            assert math.isclose(x['atr'], y['value'], rel_tol=1e-12)
            h1_checks += 1
    write('atr_corpus_comparison.json', dict(schema='supplied_ATR_scale_diagnostic_v1',
        scope='404 signal-D1 scale comparisons; does not rescore votes, entries, model features or profits', rows=rows))
    report = dict(schema='author_ATR_source_verification_v1',
        source_sha256=sources, source_license='MPL-2.0, copyright dmdman',
        supplied_defaults=dict(length=5, filter=True, lower=.5, upper=1.5, stop_fraction=.2),
        author_requested_stop_fraction=.1, stop_rule_changed=False,
        primary_KB_context=dict(path='knowledge/catalog/lectures/9377d3ab8d3e5f2af6180dedba667dfacc6f6d7cc8077915c95c579c69ebe277/source_unit-0003.md',
            line_ranges=[[563,571],[583,587],[601,611],[625,635]],
            interpretation='High-Low five days, filter50/150, stop reference10percent, closed bars; current movement starts at previous close.'),
        settings_used='Supplied file defaults; actual saved chart overrides were not provided.',
        focus=focus, self_checks=checks, closed_H1_parity_checks=h1_checks,
        causal_D1_future_ignored_checks=causal_checks, cases=len(rows),
        changed_D1_scale_count=sum(not math.isclose(r['old_prior_TR14'],r['supplied_ATR_at_signal_D1_close'],rel_tol=1e-12) for r in rows),
        illustrative_PN_threshold_crossing_ids=[r['scenario_id'] for r in rows if r['illustrative_body_1_6_old'] != r['illustrative_body_1_6_new']],
        indicator_previous_bar_means_yesterday_only_on_D1=True,
        current_bar_fallback_can_change_intrabar=True,
        adopted_execution_ATR_still_frozen_at_last_closed_H1=True,
        run_in_TradingView=False, exact_display_format_reproduced=False,
        trained_features_changed=False, model_weights_changed=False, runtime_votes_changed=False,
        migration_required_before_global_D1_replacement=True,
        general_D1_long_approach_detector_enabled=False,
        limits=['The full-history port starts at the available cache. Reported decisions have a positive ten-bar suffix, eliminating startup dependence.',
                'Historical D1 close value and prior-D1 freeze are distinct. The May28 filtered branch uses only earlier bars and is stable intraday.',
                'The 1.996369 ratio is approximately2, strictly below2; do not invent a numerical tolerance or equate the author three-bar interpretation to an automatic >=2 rule.',
                'Daily scale comparison is not a new backtest and does not authorize a new PN264 premise.'])
    write('atr_verification.json', report)
    print(json.dumps({k:report[k] for k in ('cases','closed_H1_parity_checks','causal_D1_future_ignored_checks','changed_D1_scale_count','illustrative_PN_threshold_crossing_ids')},ensure_ascii=False))
    print(json.dumps(focus['262'],ensure_ascii=False,indent=2))


if __name__ == '__main__':
    main()
