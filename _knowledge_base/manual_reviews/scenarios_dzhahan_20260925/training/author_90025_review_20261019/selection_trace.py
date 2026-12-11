"""Exact saved-price/role trace; no native discovery or PN graph run."""
from copy import deepcopy
from datetime import datetime, timezone
import ast
import hashlib
import importlib
import importlib.util
import json
from pathlib import Path
import sys

sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
T=ROOT/'_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training'
C=T/'mirror_availability_20261016'
bindings={}
def bind(path):
    bindings[path.relative_to(ROOT).as_posix()]=hashlib.sha256(path.read_bytes()).hexdigest()
    return path
def read(path): return json.loads(bind(path).read_text(encoding='utf-8-sig'))
def utc(ms): return datetime.fromtimestamp(ms/1000,timezone.utc).isoformat()
def function(path,name):
    text=bind(path).read_text(encoding='utf8'); node=next(n for n in ast.parse(text).body
        if isinstance(n,ast.FunctionDef) and n.name==name)
    return {'path':path.relative_to(ROOT).as_posix(),'first_line':node.lineno,
            'last_line':node.end_lineno,'sha256':bindings[path.relative_to(ROOT).as_posix()]}

def main():
    market=read(T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')['bars']
    rows=read(C/'result/preselection.json'); snap=read(C/'result/snapshot.json')
    audit={x['price']:x for x in snap['selection_audit']}; raw={r['price']:r for r in rows}
    offset=audit[90025.]['bsu_index']-raw[90025.]['bsu_index']
    new=read(OUT/'result/snapshot.json'); newaudit={x['price']:x for x in new['selection_audit']}
    experiment=read(OUT/'bounded_retest_experiment.json')
    reply=read(OUT/'author_reply.json')
    journal=bind(ROOT/'_knowledge_base/user_level_feedback.jsonl').read_text(encoding='utf8').splitlines()
    history={'J108':json.loads(journal[107]),'J149':json.loads(journal[148]),'J150':json.loads(journal[149])}
    oldreview=read(ROOT/'_knowledge_base/manual_reviews/strong_levels_review_20260923/review.json')
    sys.path[:0]=[str(ROOT),str(T/'level_chop_context_20261014')]
    name='_exact_90025_trace'
    spec=importlib.util.spec_from_file_location(name,C/'candidate/__init__.py',submodule_search_locations=[str(C/'candidate')])
    pkg=importlib.util.module_from_spec(spec);sys.modules[name]=pkg;spec.loader.exec_module(pkg)
    d=importlib.import_module(name+'.engine.level_discovery')
    s=importlib.import_module(name+'.engine.level_structure')
    sel=importlib.import_module(name+'.engine.level_selection')
    bars=[d.Bar(x['open_time_ms'],x['open'],x['high'],x['low'],x['close'],0.) for x in market
          if x['open_time_ms']+86400000<=snap['as_of_ms']][offset:]
    atrs=s.atr_series(bars,14); params=s.StructureParams()
    dates=['2025-11-27','2025-11-28','2025-11-29','2025-11-30','2026-01-11','2026-01-12']
    confirmations=[]
    for date in dates:
        globalindex=next(i for i,x in enumerate(market) if x['open_time'].startswith(date))
        local=globalindex-offset; bar=market[globalindex]; atr=atrs[local]
        events=[e for e in raw[90025.]['structure']['events'] if e['index']==local]
        gap=bar['low']-90025.;tail=(min(bar['open'],bar['close'])-bar['low'])/atr
        confirmation=s.confirming_contact(bars,local,90025.,'L',params,atrs)
        confirmations.append({'date_UTC':date,'global_index':globalindex,'local_index':local,
            'OHLC':{k:bar[k] for k in ('open','high','low','close')},'ATR':atr,
            'closed_available_UTC':utc(bar['open_time_ms']+86400000),
            'low_gap_to_90025':gap,'low_gap_ATR':abs(gap)/atr,'tail_ATR':tail,
            'normal_price_limit':90025.*params.touch_price_fraction,
            'extended_price_limit':90025.*params.confirmed_near_price_fraction,
            'within_normal_distance':abs(gap)<=90025.*params.touch_price_fraction and abs(gap)/atr<=params.touch_atr,
            'within_extended_distance':abs(gap)<=90025.*params.confirmed_near_price_fraction and abs(gap)/atr<=params.confirmed_near_touch_atr,
            'saved_ordinary_contact':any(e.get('confirms_level') for e in events),
            'plain_geometry_contact':confirmation,'saved_events':events,
            'named_in_latest_four_date_subset':date not in ('2025-11-30','2026-01-11')})
    def finite_priority(profile):
        return ['positive_infinity' if x==float('inf') else x for x in s.profile_priority(profile)]
    nearby={}
    for price in (90025.,90068.,90071.3,90589.8,90599.9):
        r=raw[price]; a=audit[price]; p=r['structure']
        nearby[str(price)]={'automatic_identity':{k:r[k] for k in ('price','bsu_index','bsu_time','source','basis_tags')},
            'global_bsu_index':a['bsu_index'],'original_foundation_valid':a['origin_evidence']['original_foundation_valid'],
            'baseline_decision':{k:a[k] for k in ('decision','reasons','strength_score','representative_price') if k in a},
            'raw_structural_priority':finite_priority(p),'precise_mirror':p.get('precise_mirror'),
            'structural_strength_score':p['strength_score'],'channels':p['channels'],
            'same_zone_with_90599_9_if_both_eligible':s.same_price_zone(p,raw[90599.9]['structure'],params)}
    contact=next(e for e in raw[90025.]['structure']['events'] if e['index']==295 and e.get('confirms_level'))
    context=experiment['target']['after']['reaction_episodes'][0]['best']['stopping_context']
    prefix=[]
    for last in (295,296,297):
        entries=[e for e in raw[90025.]['structure']['events'] if e.get('entry_context_only')
                 and e['known_index']<=last and max(e.get('indices',[e['index']]))<=last]
        episodes=sel.ordinary_departures(bars[:last+1],90025.,[contact,*entries],d.DiscoveryParams(),
                                         contexts={(295,'L'):context})
        prefix.append({'last_global_index':last+offset,'closed_cutoff_UTC':utc(bars[last].open_time+86400000),
                       'ordinary_departure_available':bool(episodes),'episodes_local_indices':episodes})
    sources=[]
    for lecture,unit,start,end,scope in (
        ('21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290','0001',35,95,'Precise opposite contacts reinforce mirror; closer/more same-side hits reinforce limit. No new numeric threshold.'),
        ('83a8e3f4243c508cee12c083f8a7aa508c4d4938b520b97991a9b745f3cd9a37','0003',223,245,'Daily example: old chop followed by a complete nonpiercing bar, then later return can be reconsidered.'),
        ('1650b5e63e59bd818a8ce3e8d83297c4ad6d5685f8a143cd8008aaa9823d399e','0001',79,91,'H1 example explicitly permits either side; supporting symmetry, not a D1 score formula.'),
        ('70ed711006c5d8f5a994be9450227b5e47ba37417760d0a24e7be5c841b35777','0001',317,349,'Held limit can exist before later movement; no universal mandatory own-fast-reaction rule.')):
        path=bind(ROOT/'knowledge/catalog/lectures'/lecture/('source_unit-'+unit+'.md'))
        sources.append({'path':path.relative_to(ROOT).as_posix(),'lines':[start,end],'scope':scope})
    code=[function(C/'candidate/engine/level_selection.py',name) for name in
          ('stopping_contexts','ordinary_departures','select_working_levels')]
    code += [function(C/'candidate/engine/level_structure.py',name) for name in
             ('confirming_contact','held_near_contact_support','same_price_zone','profile_priority')]
    code += [function(OUT/'candidate/engine/fresh_retest_context.py',name) for name in
             ('prior_original_foundations','recover_fresh_retests')]
    checks=[{'name':'exact90025_already_one_native_raw_origin','passed':sum(r['price']==90025. for r in rows)==1
             and raw[90025.]['source']=='auto_discovery'},
        {'name':'four_named_extrema_exact','passed':[x['OHLC']['low'] for x in confirmations if x['named_in_latest_four_date_subset']]==[90025.,90151.9,90071.3,90068.]},
        {'name':'actual_initial_refusal_precedes_samearea_and_spacing','passed':audit[90025.]['reasons']==['no_fast_strong_reaction']},
        {'name':'old_explicit_price_amendment_retains_six_confirmations','passed':history['J149']['replacement_price']==90025 and history['J150']['price']==90025 and len(history['J150']['human_confirmation_bars'])==6},
        {'name':'new_candidate_selects90025','passed':newaudit[90025.]['decision']=='kept'},
        {'name':'first_local_departure_prefix_is_after_Jan13_close','passed':[x['ordinary_departure_available'] for x in prefix]==[False,True,True]}]
    assert all(x['passed'] for x in checks)
    bind(Path(__file__))
    report={'schema':'author90025_exact_selection_trace_v1','latest_reply':reply,
        'summary':{'exact_native_raw_present':True,'raw_count':len(rows),'baseline_native_origin':'Low27Nov2025/90025',
            'author_new_BSU_assigned':False,'actual_baseline_rejection':'no_fast_strong_reaction',
            'own_held_limit_valid':True,'baseline_selected_neighbor':90599.9,
            'root_cause':'Jan12 ordinary rejection-tail context is erased by Jan8/9 formation_chop despite Jan10/11 complete separation.',
            'narrow_generic_candidate_result':'Only working90599.9 replaced by90025; 25lines; previous10exact constraints unchanged; Apr6negative unresolved.'},
        'historical_author_records':history,'old_L11_source_bound':True,
        'author_scope':'New four-date subset does not revoke Nov30/Jan11 confirmations recorded in J108/J150/L11. Native LowNov27 identity is observed algorithm output, not a newly invented author BSU.',
        'confirmations':confirmations,'baseline_nearby_candidates':nearby,
        'baseline90025_audit':audit[90025.],
        'selection_explanation':[
            '90025 never reaches same-area or spacing in baseline; its original held-limit foundation is valid but no eligible fast reaction survives.',
            '90068 Jan12 does have an own clean hold with Jan11 and fast reaction, but later loses same_area_qualified_origin to90599.9.',
            'Jan11 misses the normal0.15%price bound at90025, its0.1068ATRtail fails the extended0.2ATR requirement, and no prior normal held contact exists in that current same-side episode. It is still a full separating bar; no contact tolerance is expanded.',
            'Nov30 fails existing extended distance geometry. This is machine-role coverage, not an author rejection or revocation.',
            '90599.9 wins90589.8 by the preexisting channel+1 structural tie-break; its working strength is actually lower. Channel17/30 vs18/30 diagnostic remains valid but is not the90025 admission cause.',
            'After independent ordinary Jan12 reaction is restored,90025 wins existing same-area priority through earlier precise-mirror evidence; no priority/spacing threshold changed.'],
        'causal_local_departure_prefix_checks':prefix,
        'causality_scope':'First available departure in supplied fixed-contact prefix is Jan13close/Jan14UTC; final best3.665259ATR is knownJan14close/Jan15UTC. Neither is claimed as earliest actual whole-engine discovery.',
        'primary_source_scope':sources,'code_evidence':code,
        'generic_change':'Separately proven original own foundation known before ordinary retest; full separating bar after prior chop; held side maintained; existing rejection tail and ordinary departure required. Preserve all old chop/LP roles and exact origin.',
        'engineering_not_author_formula':True,'no_price_date_override':True,
        'Apr6_still_unresolved':True,'production_promotion_allowed':False,
        'checks':checks,'all_checks_passed':all(x['passed'] for x in checks),'source_hashes':bindings}
    (OUT/'selection_trace.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps({'trace_checks':len(checks),'all_passed':report['all_checks_passed'],'departure_prefixes':[(x['closed_cutoff_UTC'],x['ordinary_departure_available']) for x in prefix]}))

if __name__=='__main__': main()
