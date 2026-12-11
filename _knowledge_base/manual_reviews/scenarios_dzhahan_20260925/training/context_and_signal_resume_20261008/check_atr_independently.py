"""Read-only Decimal translation of the author's Pine source, independently of project ATR."""
from datetime import datetime, timezone
from decimal import Decimal, getcontext
from pathlib import Path
import hashlib
import json
import sys

OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
sys.path.insert(0, str(ROOT))
from knowledge_bot.align_scenario_market import COLLECTION
from knowledge_bot.train_market_scenario_models import load_prepared_cases
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history

getcontext().prec = 40
D = lambda value: Decimal(str(value))
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
date = lambda timestamp: datetime.fromtimestamp(timestamp / 1000, timezone.utc).date().isoformat()


def independent_pine_trace(bars):
    ranges, accepted, output = [], [], []
    atr, display_date = Decimal(0), None
    for index, bar in enumerate(bars):
        width = D(bar['high']) - D(bar['low'])
        ranges.append(width)
        window = ranges[max(0, index - 4):index + 1]
        valid = len(window) == 5 and all(x > 0 for x in window)
        mean = sum(window) / Decimal(5) if len(window) == 5 else None
        if valid:
            atr, display_date = mean, date(bar['open_time_ms'])
        current_accepted = atr * D('.5') <= width <= atr * D('1.5')
        accepted.append(current_accepted)
        slots = []
        if index >= 1 and accepted[index - 1]:
            for offset in range(1, 6):
                if index - offset < 0:
                    raise ValueError('insufficient_filtered_prefix')
                chosen = offset if accepted[index - offset] else next(
                    j for j in range(offset, 0, -1) if accepted[index - j])
                slots.append(dict(slot_offset=offset,
                    nominal_date=date(bars[index - offset]['open_time_ms']),
                    selected_date=date(bars[index - chosen]['open_time_ms']),
                    selected_range=ranges[index - chosen], substituted=chosen != offset,
                    source_closed_at_ms=bars[index - chosen]['close_time_ms']))
            atr = sum(slot['selected_range'] for slot in slots) / Decimal(5)
            display_date = date(bars[index - 1]['open_time_ms'])
            branch = 'filtered_previous_five_slots_with_repetition'
        else:
            branch = 'current_inclusive_rolling_mean_fallback' if valid else 'prior_value_carry'
        output.append(dict(date=date(bar['open_time_ms']), atr=atr, own_range=width,
            own_five_mean_for_filter=mean, accepted=current_accepted,
            previous_accepted=accepted[index - 1] if index else None,
            filter_lower=mean * D('.5') if valid else None,
            filter_upper=mean * D('1.5') if valid else None,
            slots=slots, branch=branch, pine_display_date=display_date,
            current_OHLC_participates_in_atr=branch == 'current_inclusive_rolling_mean_fallback'))
    return output


def main():
    original = Path('C:/Users/User/Downloads/ATR_Tradingview.txt')
    copied = OUT / 'author_ATR_Tradingview.txt'
    assert sha(original) == sha(copied)
    case = next(c for c in load_prepared_cases(COLLECTION)[0] if c['scenario_id'] == 262)
    cache = COLLECTION / case['source_daily_cache']
    assert sha(cache) == case['source_daily_cache_sha256']
    bars = load_case_history(COLLECTION, case, 'daily')
    indexed = {date(bar['open_time_ms']): i for i, bar in enumerate(bars)}
    rows = {row['date']: row for row in independent_pine_trace(bars)}
    index = indexed['2026-05-28']
    level, origin = D(case['level']), D(bars[indexed['2026-05-26']]['open'])
    distance = origin - level
    assert rows['2026-05-28']['atr'] == D('14.64')
    assert [s['selected_date'] for s in rows['2026-05-28']['slots']] == [
        '2026-05-27', '2026-05-26', '2026-05-25', '2026-05-24', '2026-05-24']
    assert rows['2026-05-24']['branch'] == 'current_inclusive_rolling_mean_fallback'
    assert rows['2026-05-24']['atr'] == D('17.22')
    prefix = bars[:index + 1]
    assert independent_pine_trace(prefix)[-1] == rows['2026-05-28']
    poison = [dict(b) for b in prefix]
    poison[-1].update(open=648.3, high=100000, low=1, close=500)
    assert independent_pine_trace(poison)[-1]['atr'] == D('14.64')
    next_open = bars[index]['close_time_ms']
    next_day = dict(open_time_ms=next_open, close_time_ms=next_open + 86400000,
        open=bars[index]['close'], high=bars[index]['close'], low=bars[index]['close'], close=bars[index]['close'])
    after_close = independent_pine_trace(prefix + [next_day])[-1]
    assert after_close['atr'] == D('16.22') == rows['2026-05-29']['atr']
    fallback_index = indexed['2026-05-24']
    fallback_poison = [dict(b) for b in bars[:fallback_index + 1]]
    fallback_poison[-1].update(high=1000, low=1)
    assert independent_pine_trace(fallback_poison)[-1]['atr'] != D('17.22')

    def prior_tr14(i):
        return sum(max(D(bars[j]['high']) - D(bars[j]['low']),
            abs(D(bars[j]['high']) - D(bars[j - 1]['close'])),
            abs(D(bars[j]['low']) - D(bars[j - 1]['close']))) for j in range(i - 14, i)) / Decimal(14)

    oldpath = OUT.parent / 'automatic_d1_context_20261008/daily_observations.json'
    old = next(row['observation'] for row in json.loads(oldpath.read_text(encoding='utf8')) if row['scenario_id'] == 262)
    comparisons = []
    for day in ['2026-05-26', '2026-05-27', '2026-05-28']:
        prior = prior_tr14(indexed[day])
        assert abs(float(prior) - next(b['prior_TR14'] for b in old['bars'] if b['date_utc'] == day)) < 1e-10
        comparisons.append(dict(atr_chart_bar_date=day, pine_atr=rows[day]['atr'],
            path_in_pine_atr=distance / rows[day]['atr'], old_prior_TR14=prior,
            path_in_old_prior_TR14=distance / prior))
    three = [bars[indexed[day]] for day in ['2026-05-26', '2026-05-27', '2026-05-28']]
    assert all(b['close'] < b['open'] for b in three)
    assert all(b['low'] > case['level'] for b in three[:2]) and three[-1]['low'] <= case['level']
    source_lines = copied.read_text(encoding='utf8').splitlines()
    evidence = [dict(lines=[start, end], quote='\n'.join(source_lines[start - 1:end]))
        for start, end in [(6, 10), (43, 60), (67, 91)]]
    paths = [copied, cache, oldpath, ROOT / 'AGENTS.md', OUT / 'pending_author_questions.json']
    report = dict(schema='independent_supplied_Pine_ATR_D1_review_v1', scenario_id=262,
        market_symbol=case['market_symbol'], level=level,
        scope='Read-only independent Decimal reproduction. No scenario_hourly_atr call, trading-rule changes or relabelling.',
        source_sha256={**{p.relative_to(ROOT).as_posix(): sha(p) for p in paths}, str(original): sha(original)},
        script_sha256=sha(Path(__file__)), primary_code_evidence=evidence,
        methodology=dict(length=5, upper_deviation_fraction='1.5', lower_deviation_fraction='0.5',
            bar_filter=True, price_range='High-Low, not True Range or Wilder RMA',
            historical_filter='Each historical bar uses its OWN then-current inclusive five-range mean.',
            slot_repetition='Rejected offsets search toward offset1, taking the nearest newer accepted bar. Slots can repeat; these are not five distinct accepted bars.',
            fallback='If cdn1[1] is false and current five ranges are positive, atr1 remains CURRENT-inclusive mean and can change intrabar. Missing/zero windows carry the prior var value.',
            rounding='Label fFormat and sl fRound use syminfo.mintick. Underlying ATR remains unrounded.'),
        on_28May=rows['2026-05-28'], after_28May_close=dict(**after_close,
            known_at_ms=next_open, no_29May_future_OHLC_used=True),
        trace=[rows[day] for day in sorted(rows) if '2026-05-19' <= day <= '2026-05-29'],
        three_red_bars=[{k: b[k] for k in ('open_time_ms', 'close_time_ms', 'open', 'high', 'low', 'close')} for b in three],
        author_path=dict(origin='open26May, not high25May or high26May', origin_price=origin,
            target='saved blue level', target_price=level, path_price=distance,
            shortfall_to_two_ATR_on28May=2 * D('14.64') - distance,
            strictly_reaches_two_unrounded_ATR_on28May=distance >= 2 * D('14.64'),
            net_three_body_price=origin - D(three[-1]['close']), origin_to_final_low=origin - D(three[-1]['low']),
            level_first_touched_D1_date='2026-05-28', intraday_touch_time_unknown_from_D1=True,
            all_three_red_bars_known_at_ms=next_open, three_red_D1_is_not_proof_of_no_intrabar_pullback=True),
        denominator_comparison=comparisons,
        old_close_run_extremum=dict(origin='high25May', price=D(bars[indexed['2026-05-25']]['high']),
            old_prior_TR14=prior_tr14(indexed['2026-05-25']),
            old_extremum_path_in_prior_TR14=(D(bars[indexed['2026-05-25']]['high']) - level) / prior_tr14(indexed['2026-05-25']),
            not_the_author_selected_three_red_open=True),
        SL_discrepancy=dict(description_reported_by_parent='10%', description_not_in_Pine_source=True,
            exact_Pine_expression=next(line for line in source_lines if line.startswith('sl =')),
            default_fraction='0.2 = 20%', raw_SL_at20percent=D('14.64') * D('.2'),
            raw_SL_at10percent=D('14.64') * D('.1'), actual_output_tick_rounded=True,
            does_not_change_ATR=True, user_chart_input_override_unknown=True),
        all_checks_passed=True, checks=[
            'download_and_saved_source_SHA_equal', 'exact28May_ATR_and_five_slot_dates',
            'fallback24May17.22', '28May_prefix_invariance', '28May_current_OHLC_poison_invariance',
            '29May_open16.22_without_future_OHLC', 'independent_priorTR14_matches_saved26to28May',
            'three_red_bars_and_first_level_touch_date', 'fallback24May_changes_with_current_OHLC'],
        conclusions=[
            '28May ATR14.64 gives path1.996369166..., approximately2 but strictly below2 without an authorized tolerance.',
            'Freezing at first red open26May uses14.82; requesting28May and freezing26May are distinct denominators.',
            'At29May open the closed-data value is16.22. Do not backdate it to the28May approach.',
            'PriorTR14 is a different numerical convention; the old1.55 uses18.8 at26May, not the supplied script.',
            'No automatic D1 detector, tolerance or stop rule was introduced.'])
    path = OUT / 'atr_independent_review.json'
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2, default=str, allow_nan=False) + '\n', encoding='utf8')
    print(json.dumps(dict(report=str(path), sha256=sha(path), comparisons=comparisons,
                         path_price=distance, shortfall_to_two_ATR=2 * D('14.64') - distance), indent=2, default=str))


if __name__ == '__main__':
    main()
