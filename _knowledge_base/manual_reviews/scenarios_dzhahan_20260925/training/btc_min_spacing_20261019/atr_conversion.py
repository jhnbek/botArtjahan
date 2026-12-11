"""Convert the requested BTC3.5% spacing with the supplied causal author ATR.

Writes only atr_conversion.json beside this file. No detector/model changes,
network requests, PN discovery or working selection are performed.
"""
from copy import deepcopy
from datetime import datetime,timezone
from decimal import Decimal
import hashlib
import json
from math import isclose
from pathlib import Path
import sys

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
ROOT=next(p for p in HERE.parents if (p/'knowledge_bot').is_dir())
sys.path.insert(0,str(ROOT))
from knowledge_bot.scenario_author_atr import closed_author_atr,SOURCE_PATH,SOURCE_SHA256,METHOD

DAY=86_400_000
RAW=HERE.parent/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
PINE=ROOT/SOURCE_PATH
PORT=ROOT/'knowledge_bot/scenario_author_atr.py'

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def iso(t):return datetime.fromtimestamp(t/1000,timezone.utc).isoformat()
def stamp(s):return int(datetime.fromisoformat(s+'T00:00:00+00:00').timestamp()*1000)

def main():
    raw=json.loads(RAW.read_text(encoding='utf-8-sig'))
    # Saved source close_time_ms is not the actual D1 close boundary. Construct
    # the true close from UTC bar open plus one day before invoking the API.
    rows=[{'open_time_ms':b['open_time_ms'],'close_time_ms':b['open_time_ms']+DAY,
           **{k:b[k] for k in ('open','high','low','close')}} for b in raw['bars']]
    byopen={b['open_time_ms']:b for b in rows}
    prices=[Decimal('104203.9'),Decimal('107432.6')]
    second_price=Decimal('100688')
    cutoffs=[('main_May15_at_open','2025-05-15',0),('main_May15_after_close','2025-05-15',DAY),
             ('second_May12_at_open','2025-05-12',0),('second_May12_after_close','2025-05-12',DAY),
             ('separate_Aug29_at_open','2025-08-29',0),('separate_Aug29_after_close','2025-08-29',DAY)]
    results=[];checks=[]
    checks.append({'name':'supplied_Pine_source_SHA_exact','passed':sha(PINE)==SOURCE_SHA256})
    checks.append({'name':'reference_prices_match_exact_raw_wicks','passed':
        byopen[stamp('2025-05-15')]['high']==float(prices[0]) and byopen[stamp('2025-08-29')]['low']==float(prices[1])
        and byopen[stamp('2025-05-12')]['low']==float(second_price)})
    for key,date,shift in cutoffs:
        case_prices=[second_price] if key.startswith('second_') else prices
        cutoff=stamp(date)+shift
        calculated=closed_author_atr(rows,cutoff,interval_ms=DAY)
        history=[{**byopen[t],'open_UTC':iso(t),'actual_close_UTC':iso(t+DAY),
                  'range':byopen[t]['high']-byopen[t]['low']} for t in calculated['source_history_open_times_ms']]
        slots=[{**s,'nominal_bar_open_UTC':iso(s['nominal_bar_open_time_ms']),
                'selected_bar_open_UTC':iso(s['selected_bar_open_time_ms']),
                'selected_bar_actual_close_UTC':iso(s['selected_bar_close_time_ms']),
                'selected_high':byopen[s['selected_bar_open_time_ms']]['high'],
                'selected_low':byopen[s['selected_bar_open_time_ms']]['low']} for s in calculated['slots']]
        conversions=[{'reference_price':float(price),'percentage':3.5,
            'USD_distance_exact_decimal':str(price*Decimal('0.035')),
            'USD_distance':float(price*Decimal('0.035')),
            'distance_in_author_ATR':float(price*Decimal('0.035'))/calculated['value']} for price in case_prices]
        checks.append({'name':key+'_selected_ranges_reproduce_ATR','passed':isclose(sum(s['range'] for s in slots)/5,calculated['value'],rel_tol=1e-12)})
        checks.append({'name':key+'_no_unclosed_source_bar','passed':all(b['close_time_ms']<=cutoff for b in history)
            and all(s['selected_bar_close_time_ms']<=cutoff for s in slots)})
        # In-memory causal control: future OHLC is deliberately invalid. The
        # API must exclude it by the true close timestamp without reading OHLC.
        poisoned=[deepcopy(b) if b['close_time_ms']<=cutoff else {'close_time_ms':b['close_time_ms'],
            'open_time_ms':b['open_time_ms'],'open':None,'high':None,'low':None,'close':None} for b in rows]
        checks.append({'name':key+'_future_OHLC_excluded','passed':closed_author_atr(poisoned,cutoff,interval_ms=DAY)==calculated})
        results.append({'id':key,'subject_date_UTC':date,
            'scope':'main_requested_period' if key.startswith('main_') else ('second_discussed_origin' if key.startswith('second_') else 'separate_neighbor_origin_context'),
            'as_of_UTC':iso(cutoff),'as_of_ms':cutoff,'subject_bar_closed':shift==DAY,
            'evaluated_last_closed_bar_open_UTC':iso(calculated['evaluated_bar_open_time_ms']),
            'author_ATR_USD':calculated['value'],'conversions':conversions,
            'source_history_last_ten_closed_bars':history,'accepted_ranges_trace':slots,
            'accepted_ranges_semantics':'Exact five Pine-selected slots, including repeated source bars. In the raw-mean fallback branch a selected slot can fail the filter; selected does not then mean filter-passing.',
            'author_ATR_complete_trace':calculated})
    sources={p.relative_to(ROOT).as_posix():sha(p) for p in (Path(__file__),RAW,PINE,PORT)}
    report={'schema':'BTC_min_spacing_author_ATR_conversion_v1','symbol':'BTCUSDT','exchange':'bybit',
        'timeframe':'1D','requested_spacing_percent':3.5,
        'main_period':'2025-05-15','second_discussed_period':'2025-05-12','method':METHOD,
        'exact_rule':{'range':'High-Low, not True Range/Wilder ATR','period':5,
            'filter':'Inclusive50% through150% of each bar own five-range mean.',
            'previous_filter_passes':'Use five prior slots; replace each failed slot by the nearest newer passing bar up to the immediately previous bar. Repeated ranges are preserved.',
            'previous_filter_fails':'Keep the current inclusive last-five raw mean, as the supplied Pine does.',
            'closed_bar_semantics':'Evaluate the last closed bar at the supplied cutoff. At May15 open only history through May14 close is eligible. After May15 close the May15 OHLC is eligible, while prior-slot filtering may still omit that bar.',
            'minimum_valid_history':'Ten consecutive closed positive-range bars; no invented zero-range/startup fallback.',
            'stop_multiplier_applied':False,'rounding_applied_before_conversion':False},
        'source_close_field_policy':'Use actual D1 close=open_time_ms+86400000; ignore stored source close_time_ms convention.',
        'reference_price_scope':'May15 and Aug29 cases use104203.9 and107432.6 as scalar bases.107432.6 belongs to the later Aug29 origin; its May15 scalar conversion is not a claim that this future origin was known on May15. May12 is a separate discussed origin and uses only its exact Low100688, independently verified in the saved raw history.',
        'results':results,'checks':checks,'all_checks_passed':all(c['passed'] for c in checks),
        'interpretation':'A3.5% price-distance rule has a date-dependent ATR equivalent. August ATR is separate context and is never substituted into the May calculation.',
        'selection_rule_changed':False,'runtime_changed':False,'source_hashes':sources}
    (HERE/'atr_conversion.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps({'all_checks_passed':report['all_checks_passed'],'checks':len(checks),
        'Pine_SHA256':sha(PINE),'results':[{'id':r['id'],'author_ATR_USD':r['author_ATR_USD'],
            'conversions':r['conversions'],'selected_dates_and_ranges':[(s['selected_bar_open_UTC'][:10],s['range']) for s in r['accepted_ranges_trace']]} for r in results]},indent=2))

if __name__=='__main__':main()
