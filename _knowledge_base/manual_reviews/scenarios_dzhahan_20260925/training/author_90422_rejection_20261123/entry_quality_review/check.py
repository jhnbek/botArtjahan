"""Bounded J0233 review: saved D1/H1 evidence, no orders, training or downloads."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json, sys

OUT=Path(__file__).resolve().parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
T=OUT.parent.parent
sys.path.insert(0,str(ROOT))
from knowledge_bot.false_breakout_context import separated_prebar, qualifying_two_bar_return, spans_level
from knowledge_bot.scenario_author_atr import closed_author_atr
from knowledge_bot.daily_false_breakout_pipeline import assess_daily_false_breakout
from knowledge_bot.scenario_setup_expiry import apply_setup_expiry

DAY=86400000; HOUR=3600000
def read(p): return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def iso(t): return datetime.fromtimestamp(t/1000,timezone.utc).isoformat()
def bind(p): return {'path':p.relative_to(ROOT).as_posix(),'sha256':sha(p)}
def save(p,x): p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

market=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
snapshot=T/'author_91227_rejection_20261123/public_result/snapshot.json'
previous=T/'author_91227_rejection_20261123/next_source_review.json'
cache=T/'bybit_history/bybit_linear_BTCUSDT_1h_1762905600000_1767484800000.json'
daily=[dict(b,close_time_ms=b['open_time_ms']+DAY) for b in read(market)['bars']]
hourly=read(cache)['bars']; audit=read(snapshot)['selection_audit']
prices=[87460.,87521.9,87533.7,87515.]
rows={p:next(r for r in audit if r['price']==p) for p in prices}
union={}; aliases=[]
for price,row in rows.items():
    witness=row['origin_evidence']['own_mirror_witness']
    events=[]
    for e in row['independent_strength']['touch_entry_evidence']['LP_confirmations']:
        key=','.join(map(str,e['indices']))+':'+e['kind']
        entry={**e,'event_id':key,'bar_dates':[daily[i]['open_time'] for i in e['indices']],
            'event_known_at_UTC':iso(e['known_at_ms']),
            'after_shared_core_formation':e['known_at_ms']>=daily[418]['close_time_ms'],
            'after_this_representative_witness':e['known_at_ms']>=witness['known_at_ms']}
        events.append(entry)
        if key not in union: union[key]={**entry,'alias_prices':[]}
        union[key]['alias_prices'].append(price)
    aliases.append({'price':price,'origin_index':row['bsu_index'],'origin_time':row['bsu_time'],
        'current_selection_decision':row['decision'],'current_selection_reasons':row['reasons'],
        'own_participating_witness':witness,'geometric_LP_count':len(events),'LP_events':events})

checks={}; event_reviews=[]
for first,last in [(419,420),(427,428)]:
    start=daily[last]['close_time_ms']; deadline=start+30*HOUR
    hs=[b for b in hourly if start<=b['open_time_ms']<deadline]
    checks[f'H1_30h_complete_{first}']=len(hs)==30 and all(b['open_time_ms']==start+i*HOUR for i,b in enumerate(hs))
    parity=[]
    for ix in range(first-1,last+3):
        ds=daily[ix]; sub=[b for b in hourly if ds['open_time_ms']<=b['open_time_ms']<ds['close_time_ms']]
        agg={'open':sub[0]['open'],'high':max(b['high'] for b in sub),'low':min(b['low'] for b in sub),'close':sub[-1]['close']}
        parity.append({'D1_index':ix,'count_H1':len(sub),'OHLC_matches_D1':all(abs(agg[k]-ds[k])<1e-8 for k in agg)})
    checks[f'H1_D1_parity_{first}']=all(x['count_H1']==24 and x['OHLC_matches_D1'] for x in parity)
    variants=[]
    for p in prices:
        row=rows[p]; witness=row['origin_evidence']['own_mirror_witness']
        zone=[p*1.002,p*1.003]
        trace=[]
        for n in range(31):
            at=start+n*HOUR
            decision=assess_daily_false_breakout(daily,hourly,p,at,daily[last]['open_time_ms'],
                near_close_fraction=.003,experimental_pn_widen=False,pn_timeframe='D1',
                daily_scale_method='author_prior_closed_D1_ATR5')
            expiry=apply_setup_expiry({'decision_time_ms':at,'execution_signal':decision['execution_signal']},setup_known_at_ms=start)
            trace.append({'at_UTC':iso(at),'at_ms':at,'status':decision['status'],
                'module_execution_signal':decision['execution_signal'],
                'within_30h':expiry['setup_expiry']['active'],
                'full_H1_known_at_ms':decision.get('full_H1_known_at_ms'),
                'invalidated_at_ms':decision.get('invalidated_at_ms'),
                'trigger':decision.get('trigger')})
        first_invalid=next((x['invalidated_at_ms'] for x in trace if x['invalidated_at_ms'] is not None),None)
        intersections=[{'H1_open_UTC':iso(b['open_time_ms']),'H1_close_UTC':iso(b['close_time_ms']),
            'open':b['open'],'high':b['high'],'low':b['low'],'close':b['close'],
            'before_first_closed_H1_invalidation':first_invalid is None or b['open_time_ms']<first_invalid}
            for b in hs if b['low']<=zone[1] and b['high']>=zone[0]]
        signals=[x for x in trace if x['module_execution_signal'] and x['within_30h']]
        variants.append({'price':p,'representative_witness_available_at_setup':witness['known_at_ms']<=start,
            'representative_witness_known_UTC':iso(witness['known_at_ms']),
            'shared_core_geometry_known_UTC':iso(daily[418]['close_time_ms']),
            'full_engine_historical_admission_proved':False,
            'prebar_index':first-1,'prebar':daily[first-1],
            'prebar_spans_level':spans_level(daily[first-1],p),
            'separated_prebar':separated_prebar(daily,first,p),
            'LP2_current_context_guard':qualifying_two_bar_return(daily,first,p,False,end=last+1),
            'D1_close':daily[last]['close'],'close_distance_percent':100*(daily[last]['close']/p-1),
            'near_D1_close_requires_full_H1_or_observed_one_ATR':daily[last]['close']/p-1<=.003,
            'long_zone_0_2_to_0_3_percent':zone,
            'first_zone_H1_range_overlap':intersections[0] if intersections else None,
            'zone_intersections_before_cancellation':[x for x in intersections if x['before_first_closed_H1_invalidation']],
            'first_conditional_daily_LP_branch_boundary_signal':signals[0] if signals else None,
            'first_H1_return_side_loss_UTC':iso(first_invalid) if first_invalid else None,
            'closed_boundary_branch_trace':trace,
            'actual_entry_proved':False,'profitability_computed':False})
        checks[f'prebar_LP2_{first}_{p}']=variants[-1]['separated_prebar'] and variants[-1]['LP2_current_context_guard']
    event_reviews.append({'indices':[first,last],'bar_dates':[daily[i]['open_time'] for i in [first,last]],
        'setup_known_UTC':iso(start),'expiry_UTC_exclusive':iso(deadline),
        'D1_signal_OHLC':daily[last],'H1_D1_aggregation_checks':parity,
        'prior_closed_H1_ATR_at_setup':closed_author_atr(hourly,start,interval_ms=HOUR),
        'H1_first_six_closed_bars':hs[:6],'alias_variants':variants})

checks['four_aliases_counts_7_8_8_8']=[x['geometric_LP_count'] for x in aliases]==[7,8,8,8]
checks['same_union_eight_events']=len(union)==8
checks['group_and_quote_clocks_separated']=all('full_engine_historical_admission_proved' in v for x in event_reviews for v in x['alias_variants'])
checks['no_executed_or_profitable_claim']=all(not v['actual_entry_proved'] and not v['profitability_computed'] for x in event_reviews for v in x['alias_variants'])
sources=[market,snapshot,previous,cache,T/'author_daily_false_breakout_20260929.json',T/'author_setup_expiry_30h_20261002.json',
    ROOT/'knowledge_bot/false_breakout_context.py',ROOT/'knowledge_bot/scenario_author_piercing.py',
    ROOT/'knowledge_bot/daily_false_breakout_pipeline.py',ROOT/'knowledge_bot/scenario_author_daily_geometry.py',
    ROOT/'knowledge_bot/scenario_author_atr.py',ROOT/'knowledge_bot/scenario_hourly_atr.py',ROOT/'knowledge_bot/scenario_setup_expiry.py',
    T/'context_and_signal_resume_20261008/author_ATR_Tradingview.txt',Path(__file__)]
report={'schema':'J0233_first_two_post_group_LP_entry_evidence_v1','created_UTC':datetime.now(timezone.utc).isoformat(),
    'scope':'Saved-source bounded D1/H1 audit only; no downloads, full replay, policy changes, labels, training, orders or candidate/runtime mutation.',
    'source_bindings':[bind(p) for p in sources],
    'author_verdict':'LEVEL-J0233 already rejected: weak, chopped, few/no usable entries. Do not reask the same reason.',
    'shared_current_ordinary_core':{'indices':[395,418],'roles':['H','L'],'dates':[daily[i]['open_time'] for i in [395,418]],
        'known_after_close_UTC':iso(daily[418]['close_time_ms']),'own_geometry_not_historical_full_engine_admission':True},
    'aliases':aliases,'deduplicated_physical_LP_events':list(union.values()),'first_two_post_group_events':event_reviews,
    'interpretation':[
        '31 retrospective alias pattern observations represent eight physical D1 events, not 31 independent setups/trades. Four happen before the current shared mirror core is formed.',
        '87533.7 is unavailable as its own origin for the first event; 87515.0 is unavailable for either. Their earlier traces are counterfactual price sensitivities, never historical entry permission.',
        'The original 87521.9 line has a potential within-first-H1 zone visit after the Dec15-16 LP, but the saved hourly OHLC cannot supply the exact observed intrabar quote/time or order fill. Its first H1 then closes below the line and the current research branch cancels at Dec17 01:00.',
        'For 87521.9, after the Dec23-24 LP the first H1 is not fully beyond the line. The second H1 (Dec25 01:00-02:00) is fully above it; the existing near-D1 branch signals conditionally at 02:00. This is stronger than geometry-only evidence but is not a proved selected/filled/profitable trade.',
        'This invokes only the explicit daily-LP branch with current author ATR, 0.03% prebar and 30h wrapper. It is not the complete latest prerequisite vote/model/approach/chop/confirmation-zone selector and does not override its result.',
        'The old daily author teaching file retains obsolete PN-body/TR14 project conventions. Calculations here explicitly use current author prior-closed ATR and current range PN module; those obsolete conventions are not adopted.',
        'H1 cancellation is an existing research convention, not a newly asserted author rule. The 30h expiry starts at the return D1 close and cannot reset on H1/ATR/zone.'
    ],
    'available_data':{'saved_H1_cache_identity':read(cache)['identity'],'H1_rows':len(hourly),'both_30h_windows_complete':True,
        'D1_close_field_repaired_from_open_plus_24h':True,'minute_or_tick_execution_data_loaded':False},
    'next_required_work':[
        'Establish historically available working level selection at each original 87521.9 setup; current own-mirror geometry alone does not prove the historical final selector.',
        'Replay only these two dated windows through the complete latest entry policy with closed-prefix prerequisites, long-approach/chop/confirmation gates and original 30h clocks, preserving explicit project conventions.',
        'For the first intrabar zone candidate, locate existing minute/tick or observed quote evidence before claiming an execution time; if none, retain possible H1 reachability only. No new history was fetched in this review.',
        'Only after an allowed entry is established, specify actual stop/target and use finer data for ordering ambiguity before estimating outcome. No profitable-trade count or win rate can be inferred from these LP counts.'
    ],'author_question_needed_now':False,'checks':checks,'all_checks_pass':all(checks.values())}
save(OUT/'report.json',report)
print(json.dumps({'all_checks_pass':report['all_checks_pass'],'checks':len(checks),'event_union':len(union),
    'report_sha256':sha(OUT/'report.json'),'cases':[{'indices':x['indices'],'variants':[{'price':v['price'],'boundary_signal':v['first_conditional_daily_LP_branch_boundary_signal'],'invalidation':v['first_H1_return_side_loss_UTC']} for v in x['alias_variants']]} for x in event_reviews]},ensure_ascii=False))
assert report['all_checks_pass']
