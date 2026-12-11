"""Apply dated BTC channel reviews and measure spacing at the last closed D1."""
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
from math import isclose
from pathlib import Path
import sys

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in T.parents if (p/'knowledge_bot').is_dir())
sys.path.insert(0, str(ROOT))
from knowledge_bot.scenario_author_atr import closed_author_atr, SOURCE_PATH, SOURCE_SHA256

DAY = 86_400_000
MARKET = dict(exchange='bybit', market='linear', symbol='BTCUSDT', interval='1d')


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def spacing_at_close(bars, asof):
    # The saved snapshot can fall after midnight. Exclude the open daily bar.
    cutoff = (asof // DAY) * DAY
    return closed_author_atr(bars, cutoff, interval_ms=DAY)


def dated_decision(prefs, channel, bounds, market, asof):
    matches = [d for d in prefs['author_working_channel_decisions']
               if d['as_of_ms'] == asof and d['channel'] == channel and d['display_prices'] == bounds
               and all(d[key] == value for key, value in market.items())]
    if len(matches) > 1:
        raise ValueError('Ambiguous author decision')
    return matches[0] if matches else None


def main():
    prior = T/'author_81787_same_boundary_20261130'
    prefs = read(OUT/'source_preferences_v50.json')
    earlier_prefs = read(prior/'source_preferences_v49.json')
    assert prefs['author_asset_spacing_rules'] == earlier_prefs['author_asset_spacing_rules']
    assert prefs['author_same_level_representatives'] == earlier_prefs['author_same_level_representatives']
    assert prefs['parent_binding']['sha256'] == digest(prior/'source_preferences_v49.json')
    assert digest(ROOT/SOURCE_PATH) == SOURCE_SHA256
    ref = prefs['author_same_level_representatives'][-1]['observed']['market_source']
    market_file = ROOT/ref['path']
    assert digest(market_file) == ref['sha256']
    bars = [dict(b, close_time_ms=b['open_time_ms']+DAY) for b in read(market_file)['bars']]
    earlier = read(prior/'reviewed_frames.json')['frames']
    outputs = deepcopy(earlier)
    atr_audit = {}
    for date, f in outputs.items():
        asof = f['as_of_ms']
        atr = spacing_at_close(bars, asof)
        old = spacing_at_close(bars, asof-DAY)
        assert isclose(old['value'],f['ATR'],rel_tol=1e-12)
        bounds = f['historical_channel_bounds']
        lower, upper = bounds
        native_upper = f['market_upper_reference']
        decision = dated_decision(prefs, 'C02', bounds, MARKET, asof)
        chart = f['reviewed_chart_levels']
        prices = {r['display_price'] for r in chart}
        gap = upper - lower
        ratio = gap/atr['value']
        f.update(prior_selector_ATR=f['ATR'], ATR=atr['value'],gap_points=gap,gap_ATR=ratio,
                 ATR_as_of_close_ms=atr['as_of_close_time_ms'], market_endpoint_gap_points=native_upper-lower)
        need_choice = f['upper_observed_by_cutoff'] and lower in prices and ratio < 1
        f['working_comparison_needed'] = need_choice
        f['reviewed_working_in_channel'] = None if need_choice else [p for p in (lower,native_upper) if p in prices]
        if decision:
            assert decision['working_for_entry_search']==bounds and decision['retain_pair_even_if_under_one_ATR']
            assert f['upper_observed_by_cutoff'] and lower in prices
            assert native_upper not in prices and upper not in prices  # Already in the upstream catalog only on this frame.
            source = prefs['sources'][decision['author_source_id']]
            assert digest(ROOT/source['path']) == source['sha256']
            assert read(ROOT/source['path'])['quote'] == source['quote']
            chart.append(dict(display_price=upper, market_group_price=native_upper,
                              author_source_id=decision['author_source_id'], role='upper_channel_boundary'))
            f.update(reviewed_working_in_channel=bounds,working_comparison_needed=False,
                     author_decision=decision['id'])
        atr_audit[date] = dict(previous_spacing_ATR=old['value'], last_closed_ATR=atr['value'],
            evaluated_bar_UTC=datetime.fromtimestamp(atr['evaluated_bar_open_time_ms']/1000,timezone.utc).date().isoformat(),
            branch=atr['branch'], slot_ranges=[dict(day=datetime.fromtimestamp(s['selected_bar_open_time_ms']/1000,timezone.utc).date().isoformat(),
                high_low=s['range']) for s in atr['slots']], author_price_gap=gap, gap_ATR=ratio)
    target=outputs['2025-12-25']
    assert target['reviewed_working_in_channel']==[81787,85211] and target['gap_ATR']>1
    assert isclose(target['ATR'],2980.70) and isclose(target['prior_selector_ATR'],3525.02)
    # Cross-check the Pine replacement branch against the individual exchange bars.
    slots = atr_audit['2025-12-25']['slot_ranges']
    assert [s['day'] for s in slots] == ['2025-12-23', '2025-12-22', '2025-12-22', '2025-12-22', '2025-12-19']
    assert isclose(target['ATR'],(2353.8 + 3*2743.9 + 4318.0)/5)
    assert {82055.6,86113.6}.isdisjoint(r['display_price'] for r in target['reviewed_chart_levels'])
    assert sum('author_decision' in f for f in outputs.values())==1
    cutoff=target['as_of_ms']
    assert spacing_at_close([b for b in bars if b['close_time_ms']<=cutoff],cutoff)==spacing_at_close(bars,cutoff)
    assert not dated_decision(prefs,'C02',[81787,85211],dict(MARKET,symbol='ETHUSDT'),cutoff)
    assert not dated_decision(prefs,'other',[81787,85211],MARKET,cutoff)
    frozen = read(T/'catalog_neighbor_contrasts_20261130/frames.json')['frames']['2025-12-25']
    proof = next(g for g in frozen['groups'] if g['price']==target['market_upper_reference'])
    assert target['ATR'] < frozen['atr']  # All surviving comparisons are in the frozen evidence.
    near = [p for p in frozen['native_working'] if abs(p-proof['price']) < target['ATR']]
    evidence = {r['other']:r['prefer_group_in_pair'] for r in proof['comparisons']}
    assert near == [86113.6] and evidence[near[0]]
    spacing_recheck = dict(scope='existing_Dec25_native_working_set_and_proved_group',
        group_at=proof['price'],within_one_last_closed_ATR=near,prior_pair_preferred_group=evidence[near[0]],
        original_lower_mark=82055.6, gap_to_original_lower_mark_ATR=(proof['price']-82055.6)/target['ATR'],
        canonical_lower=81787, full_native_selection_recomputed=False)
    result = dict(frames=outputs, ATR_review=atr_audit,scope='retrospective_author_review_at_last_closed_D1',
                  December_spacing_recheck=spacing_recheck,previous_native_selection_recomputed=False,
                  market_sha256=ref['sha256'], Pine_sha256=SOURCE_SHA256)
    (OUT/'reviewed_frames.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('Verified five dated frames and scope of the one author decision.')


if __name__=='__main__':
    main()
