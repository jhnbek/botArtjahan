"""Old PN coordinate versus current-window area evidence; never modifies candidates."""
from pathlib import Path
from types import SimpleNamespace
from math import isclose
import hashlib
import importlib.util
import json
import sys

sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;STAGE=OUT.parent;T=STAGE.parent;REPO=T.parents[3]
BASE=T/'neighbor_structure_20261029';C=BASE/'candidate'
sys.path[:0]=[str(REPO),str(T/'level_chop_context_20261014')]
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
spec=importlib.util.spec_from_file_location('old_pn_diagnostic',C/'__init__.py',submodule_search_locations=[str(C)])
m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m)
from old_pn_diagnostic.pn import paranormal_observation
from old_pn_diagnostic.engine.level_structure import level_profile,StructureParams,atr_series,confirming_contact
from old_pn_diagnostic.engine.level_history import daily_level_history

full_path=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
snap=load(BASE/'result/snapshot.json');raw=load(BASE/'result/preselection.json')
source_bars=load(full_path)['bars']
ohlc=[b for b in source_bars if b['open_time_ms']+86400000<=snap['as_of_ms']]
bars=[SimpleNamespace(open_time=b['open_time_ms'],**{k:b[k] for k in ['open','high','low','close','volume']}) for b in ohlc]
hist=load(BASE/'result/historical_PN_context.json');res=hist['full_history_resolution']
node=next(n for n in res['nodes'] if n['origin']['price']==89828 and n['origin']['kind']=='H')
p=StructureParams();atrs=atr_series(bars,14)
profile=level_profile(bars,89828,20,'H',p,atrs)
pn=paranormal_observation(bars,20,interval_ms=86400000)
recent,window=daily_level_history(bars,interval='1d',as_of_ms=snap['as_of_ms'])
checks={}
def check(k,v):checks[k]=bool(v)
check('exact_Nov11_high89828',ohlc[20]['open_time'][:10]=='2024-11-11' and bars[20].high==89828)
check('only701_closed_bars_used',len(bars)==701 and all(b.open_time+86400000<=snap['as_of_ms'] for b in bars))
check('PN_true_with_prior_author_scale',pn['confirmed'] is True and isclose(pn['scale']['value'],3527.8))
check('PN_reproduces_on_own_closed_prefix',paranormal_observation(bars[:21],20,interval_ms=86400000)==pn)
check('PN_scale_never_uses_subject_or_future',all(t<=bars[20].open_time for t in pn['scale']['source_close_times_ms']))
check('full_ledger_same_PN_proof',node['origin']['PN']==pn)
check('high_endpoint_pending_before_projection',node['status']=='pending' and node['reason']=='no_eligible_later_ordinary_confirmation' and node['attempts']==[])
check('high_endpoint_not_retained',not any(r['price']==89828 for r in res['retained_origins']))
check('same_bar_low_is_separate_retained_endpoint',any(r['price']==80267.8 and r['index']==20 and r['kind']=='L' for r in res['retained_origins']))
ordinary=[e for e in profile['events'] if e.get('confirms_level')]
check('own_only_profile_has_no_later_ordinary_contact',len(ordinary)==1 and ordinary[0]['index']==20)
check('active_raw_has_no_exact89828',not any(r['price']==89828 for r in raw))
check('active_90025_is_different_origin',next(r for r in raw if r['price']==90025)['bsu_time'][:10]=='2025-11-27')
check('window_remains_18months549bars_offset152',window['months']==18 and window['start_index']==152 and len(recent)==549)

def observation(i,kind):
    bar=bars[i];value=getattr(bar,'high' if kind=='H' else 'low');gap=abs(value-89828)
    sign=1 if kind=='H' else -1
    roles=[{k:e.get(k) for k in ['role','kind','indices','known_index','entry_context_only','confirms_level']} for e in profile['events'] if e['index']==i]
    return dict(global_ordinal=i,date=ohlc[i]['open_time'][:10],kind=kind,wick=value,gap_price=gap,
        gap_ATR=gap/atrs[i],gap_price_fraction=gap/89828,author_ATR=atrs[i],
        within_close_wick_ATR=gap<=p.touch_atr*atrs[i],within_close_wick_price=gap<=89828*p.touch_price_fraction,
        within_extended_ATR=gap<=p.confirmed_near_touch_atr*atrs[i],within_extended_price=gap<=89828*p.confirmed_near_price_fraction,
        open_close_hold_contact_side=sign*(bar.open-89828)<=0 and sign*(bar.close-89828)<=0,
        native_confirming_contact=confirming_contact(bars,i,89828,kind,p,atrs),native_own_events=roles,
        ordinary_eligibility_note=('own LP/chop cannot be an ordinary confirmation' if roles else
            'no ordinary event; inspect existing distance/side predicates, not a declaration that the author area is absent'))

nearest=sorted((abs(getattr(b,'high' if kind=='H' else 'low')-89828),i,kind)
               for i,b in enumerate(bars) if i>20 for kind in ['H','L'])[:18]
nearest_observations=[observation(i,kind) for gap,i,kind in nearest]
jan=[observation(i,'L') for i in range(443,450)]
check('January10_12_are_not_native_ordinary_contacts',all(x['native_confirming_contact'] is None for x in jan if 445<=x['global_ordinal']<=447))
check('January10_12_bars_fully_above89828',all(bars[i].low>89828 for i in [445,446,447]))
check('January8_9_are_own_chop',all(any(e['role']=='chop' for e in x['native_own_events']) for x in jan if x['global_ordinal'] in [443,444]))
check('nearest18_have_no_ordinary_confirmation',all(x['native_confirming_contact'] is None for x in nearest_observations))
for i in [445,446,447]:
    check(f'January_{i}_future_rise_does_not_turn_gap_into_contact',confirming_contact(bars[:i+1],i,89828,'L',p,atrs[:i+1]) is None)
departures=dict(close12=bars[447].close,close13=bars[448].close,close14=bars[449].close,
    close12_to13=bars[448].close-bars[447].close,close12_to14=bars[449].close-bars[447].close,
    quote_to_close13=bars[448].close-89828,quote_to_close14=bars[449].close-89828,
    Jan13_PN=paranormal_observation(bars,448,interval_ms=86400000),Jan14_PN=paranormal_observation(bars,449,interval_ms=86400000),
    no_quantified_trade_or_PnL_claim=True,no_ordinary_contact_reaction_fabricated=True)
check('sharp_Jan13_14_growth_observed',departures['close12_to13']>0 and departures['close12_to14']>departures['close12_to13'])
old_nodes=[n for n in res['nodes'] if n['origin']['index']<152]
inventory=dict(total_pre_window_PN_endpoints=len(old_nodes),statuses={s:sum(n['status']==s for n in old_nodes) for s in sorted({n['status'] for n in old_nodes})},
    full_retained_pre_window=sum(r['index']<152 for r in res['retained_origins']),projected_retained=len(hist['retained_origins']))
check('historic_seed_inventory_complete_for_saved_PN_graph',inventory['total_pre_window_PN_endpoints']==34 and inventory['full_retained_pre_window']==18)

primary=REPO/'knowledge/catalog/lectures/d2af887d151ae7ce0efdca090f3c9c1cdc71200e6afa760f64582f1b57e3fcdf/source_unit-0001.md'
lines=primary.read_text(encoding='utf-8-sig').splitlines()
paths=[full_path,BASE/'result/snapshot.json',BASE/'result/preselection.json',BASE/'result/working_selection.json',BASE/'result/historical_PN_context.json',
    C/'pn.py',C/'author_scale.py',REPO/'knowledge_bot/paranormal_scale.py',primary,
    T/'mirror_native_integration_20261023/author_independent_foundations.json',T/'separated_holding_rule_20261022/author_reply.json',Path(__file__)]
paths += [C/'engine'/name for name in ['level_history.py','level_discovery.py','level_structure.py','historical_PN_context.py','historical_PN_lineage.py',
    'historical_foreign_contact_context.py','historical_mirror_relation.py','independent_mirror_certificate.py','independent_limit_foundation.py',
    'fresh_retest_context.py','independent_limit_clock.py','mirror_confirmation_evidence.py']]
direct=STAGE/'author_reply.json'
direct_source=load(direct) if direct.exists() else None
if direct.exists():paths.append(direct)
report=dict(schema='historical_PN89828_mechanism_diagnostic_v1',all_checks_passed=all(checks.values()),checks=checks,
    source_hashes={f.relative_to(REPO).as_posix():sha(f) for f in paths},direct_source=direct_source,
    author_statement_binding=('author_reply.json' if direct.exists() else 'parent task message only; exact verbatim reply not yet on disk; no reconstructed quotation'),
    runtime_or_candidate_changed=False,full_PN_or_selector_rerun=False,activation_recommended=False,
    original_PN=dict(global_ordinal=20,kind='H',price=89828.0,OHLC=ohlc[20],PN=pn,range=bars[20].high-bars[20].low,
        range_over_prior_ATR=(bars[20].high-bars[20].low)/pn['scale']['value'],
        scale_available_at_ms=bars[20].open_time,PN_available_after_close_ms=bars[20].open_time+86400000,
        body_vs_ATR=abs(bars[20].close-bars[20].open)/pn['scale']['value'],class_uses_full_range_not_body=True),
    current_gap=dict(window=window,historical_node=node,old_endpoint_inventory=inventory,
        missing_before_window_projection=True,not_only_lookback_gap=True,ordinary_confirmation_count_after_origin=0,
        projected_retained_only_recovery_would_not_recover89828=True,exact_quote89828_not90025_alias=True),
    nearest18_later_wicks=nearest_observations,January=jan,departure=departures,
    OHLC=[dict(global_ordinal=i,**ohlc[i]) for i in list(range(10,28))+list(range(440,451))],
    existing_tolerances=dict(close_wick_ATR=p.touch_atr,close_wick_price_fraction=p.touch_price_fraction,
        close_wick_price_cap=89828*p.touch_price_fraction,extended_ATR=p.confirmed_near_touch_atr,
        extended_price_fraction=p.confirmed_near_price_fraction,extended_price_cap=89828*p.confirmed_near_price_fraction,
        changed=False,author_confirmation_of_these_engineering_contact_caps_claimed=False),
    source_limits=dict(post_chop_primary=dict(path=primary.relative_to(REPO).as_posix(),line_start=197,line_end=221,quote='\n'.join(lines[196:221]),
        interpretation='An existing level can become tradable after a bar stops chopping it; the source does not provide a numeric underreach tolerance or redefine every separated bar as a wick contact.'),
        separate_PN_foundation_source='mirror_native_integration_20261023/author_independent_foundations.json: PN,mirror,limit can be independent; the retained PN subset is not a universal existence definition.',
        January_consolidation_is_author_qualitative_validation_not_native_exact_contact=True,
        no_new_197_or240_point_tolerance=True,no_universal_continuous_holding_requirement=True),
    recovery_proposal=dict(status='typed_inventory_then_general_candidate_adapter; not implemented',
        steps=['Enumerate full closed-history PN endpoints without price/date labels, keeping retained,pending,suppressed states distinct. A PN bar class alone is not full working admission.',
            'Expose old origins in a typed historical quote inventory with immutable full ordinal,wick,exactprice,time,PN known clock and all-owner lineage; do not project pre-window origins into negative local indices.',
            'For pending endpoints without an ordinary confirmation, keep any source-supported consolidation/recovery as a separate typed area-validation witness. Do not change LP/chop into ordinary contacts or fabricate a BSU atJan12.',
            'Require a general independently validated rule for choosing the relevant post-chop area and actual departure; enumerate confounding old PN quotes and known negatives before admitting it as working strength.',
            'Preserve the18-month local bars and ATR. Evaluate historical provenance on full closed bars, local interactions on the unchanged549-bar window, and label the coordinate namespaces separately.',
            'Use a dedicated historical-origin adapter: current Level/selector assume bsu_index references the local array and exact origin wick. An old origin cannot be inserted by assigning index20 to a local March2025 bar or by inventing a newJan12 price origin.',
            'Any confirmation/quality availability is max(PNclose,all-ownerproof,recovery-observationclose,departureclose). January growth must not create aNovember working-admission claim.'],
        reusable_patterns=[dict(module='historical_PN_context.py',reuse='full closed provenance resolver and exact origin/time checks',limit='project_retained_origins intentionally skips pre-window origins and will not admit a pendingH89828'),
            dict(module='historical_foreign_contact_context.py',reuse='full ordinal namespace and closed-time/all-owner audit',limit='metadata only; no formation or selection proof'),
            dict(module='independent_mirror_certificate.py / independent_limit_foundation.py',reuse='separate technical price endpoint,group proof and availability; explicit owner guards',limit='require actual ordinary contacts;Jan10–12 at89828 do not satisfy them'),
            dict(module='fresh_retest_context.py',reuse='old valid foundation plus post-chop separation and no retrospective origin fabrication',limit='requires a current ordinary contact;cannot directly consume these noncontacts'),
            dict(module='independent_limit_clock.py',reuse='physical departure end separate from delayed evidence availability; attribution applicability guard',limit='do not enable outside an independently validated supported-area certificate'),
            dict(module='mirror_confirmation_evidence.py',reuse='qualitative postformation validation separate from formation,ordinarycount andPnL',limit='existing contract expects independent mirror certificate and ownLP;newPN-area role needs its own justified contract')],
        required_controls=['original exact old High versus same-bar Low','pending versus retained versus suppressed PN','insufficient prior ATR history','future close or deferred LP2 proof','foreign/current owner conflict','missing or malformed timestamps','same quote at a later origin is not replacement author identity','context from prewindow parent does not become negative local BSU','newly added old candidates cannot rewrite current ATR or expand548/549barhistory','nearby old PN prices share the same January move:do not credit it to all of them'],
        unresolved='The current native contact rules yield zero late ordinary contacts for89828. General post-chop supported-area validation is a new semantic role, not a tiny threshold fix. Exact historical quote admission and working-strength attribution must be evaluated separately.'),
    recommendation='Record exact old PN coordinate and author-supported January area now; preserve native pending/noordinary diagnostics. Do not simply widen proximity, alias90025 to89828,or inject prewindow seed into local BSU indexing.')
OUT.mkdir(parents=True,exist_ok=True)
(OUT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(dict(all_checks_passed=report['all_checks_passed'],checks=len(checks),failed=[k for k,v in checks.items() if not v],source_bindings=len(paths),direct_reply_bound=direct.exists(),PN=pn['confirmed'],ordinary_late=0)))
if not report['all_checks_passed']:raise SystemExit(1)
