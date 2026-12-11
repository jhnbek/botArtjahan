"""Bounded existing-helper probe; no discovery, PN rerun or selector mutation."""
from pathlib import Path
from copy import deepcopy
from datetime import datetime, timezone
import hashlib, importlib, importlib.util, inspect, json, sys, time

OUT = Path(__file__).resolve().parent
T = OUT.parent.parent
ROOT = next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE = T/'author_90422_rejection_20261123'
PREFIX = T/'level_group_coverage_20261123/historical_availability/2025-12-17'
MARKET = T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
HASHES = {}
INITIAL_REASONS = {'no_confirmed_structural_basis','explicit_user_rejection',
    'no_fast_strong_reaction','weak_price_origin','insufficient_clean_confirmations','unresolved_chop'}

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def bind(p): HASHES[p.relative_to(ROOT).as_posix()] = sha(p)
def read(p):
    bind(p)
    return json.loads(p.read_text('utf-8-sig'))
def save(name, obj):
    (OUT/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n','utf-8')
def digest(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def main():
    snapshot=read(PREFIX/'snapshot.json'); raw=read(PREFIX/'preselection.json')
    verification=read(PREFIX/'verification.json')
    market=read(MARKET)['bars']
    records={r['price']:r for r in snapshot['selection_audit']}
    raw_by_price={r['price']:r for r in raw}
    eligible={price:r for price,r in records.items() if not INITIAL_REASONS.intersection(r['reasons'])}
    missing=[price for price in eligible if not raw_by_price[price]['structure']]
    profiles=[deepcopy(raw_by_price[price]['structure']) for price in eligible
              if raw_by_price[price]['structure'].get('strong')]
    source_native={p['price']:deepcopy(p) for p in profiles}
    # attach_channels appends its own observations. Remove only its output fields
    # on copies, rather than treating previously pruned observations as new input.
    for p in profiles: p['channels']=[]
    before=deepcopy(profiles)
    path=BASE/'candidate'
    sys.path[:0]=[str(ROOT),str(T/'level_chop_context_20261014'),str(T/'level_causal_lineage_20261014')]
    name='_closed_channel_pair_probe'
    spec=importlib.util.spec_from_file_location(name,path/'__init__.py',submodule_search_locations=[str(path)])
    package=importlib.util.module_from_spec(spec);sys.modules[name]=package;spec.loader.exec_module(package)
    discovery=importlib.import_module(name+'.engine.level_discovery')
    structure=importlib.import_module(name+'.engine.level_structure')
    observed=[b for b in market if b['open_time_ms']+86400000<=snapshot['as_of_ms']]
    bars=[discovery.Bar(b['open_time_ms'],b['open'],b['high'],b['low'],b['close'],0.) for b in observed]
    params=discovery.structure_params(discovery.DiscoveryParams(working_selection=True))
    atrs=structure.atr_series(bars,params.atr_period)
    subject=records[115749.]
    threshold=subject['strength_score']
    lines,start=inspect.getsourcelines(structure.attach_channels)
    pair_line=next(start+i for i,s in enumerate(lines) if s.strip()=='episodes=[]')
    global_line=next(start+i for i,s in enumerate(lines) if s.strip()=='selected_channels=[]')
    unpruned=[];pre_global=[]
    def trace(frame,event,arg):
        if frame.f_code is not structure.attach_channels.__code__: return None
        if event=='line' and frame.f_lineno==pair_line:
            local=frame.f_locals;lo=local['lower']['price'];hi=local['upper']['price']
            candidates=local['candidates']
            if candidates and lo<subject['price']<hi:
                relevant=[c for c in candidates if c['start_index']<=369<=c['end_index']]
                unpruned.append({'lower':lo,'upper':hi,'candidate_count_before_pair_overlap':len(candidates),
                    'best_before_pair_overlap':deepcopy(max(candidates,key=lambda c:c['score'])),
                    'best_covering_Oct26':deepcopy(max(relevant,key=lambda c:c['score'])) if relevant else None})
        if event=='line' and frame.f_lineno==global_line:
            pre_global.extend(deepcopy(list(frame.f_locals['candidates'].values())))
        return trace
    started=time.perf_counter()
    sys.settrace(trace)
    try: structure.attach_channels(bars,profiles,params,atrs)
    finally: sys.settrace(None)
    seconds=round(time.perf_counter()-started,3)
    after={p['price']:p for p in profiles}
    def invariant(p): return {k:v for k,v in p.items() if k not in ('channels','strength_score')}
    selected={(c['lower'],c['upper'],c['start_index'],c['end_index']):c for p in profiles for c in p['channels']}
    def dated(index):
        b=bars[index]
        return {'index':index,'date':datetime.fromtimestamp(b.open_time/1000,timezone.utc).date().isoformat(),
                'open':b.open,'high':b.high,'low':b.low,'close':b.close}
    def proof(channel):
        out=deepcopy(channel)
        out['visits']=[{**visit,**dated(visit['index'])} for visit in channel['visits']]
        out['boundaries']=[]
        for price,kind in ((channel['lower'],'L'),(channel['upper'],'H')):
            profile=source_native[price];record=records[price]
            events=[e for e in profile['events'] if e['kind']==kind and e['role'] in ('touch','near_touch','long_tail_rejection')
                    and channel['start_index']<=e.get('known_index',e['index'])<=channel['end_index']]
            out['boundaries'].append({'price':price,'origin_index':profile['bsu_index'],
                'origin_bar':dated(profile['bsu_index']),'qualified_index':profile['qualified_index'],
                'native_initial_admission':True,'own_score':record['strength_score'],
                'native_admission_score':record['native_admission_strength_score'],
                'final_decision':record['decision'],'final_reasons':record['reasons'],
                'boundary_events':events,'strictly_stronger_own_score_than_subject':record['strength_score']>threshold})
        return out
    relevant=[c for c in pre_global if c['lower']<subject['price']<c['upper']]
    stronger=[c for c in relevant if all(records[c[k]]['strength_score']>threshold for k in ('lower','upper'))]
    for row in unpruned:
        row['lower_own_score']=records[row['lower']]['strength_score']
        row['upper_own_score']=records[row['upper']]['strength_score']
        row['both_stronger_than_subject']=min(row['lower_own_score'],row['upper_own_score'])>threshold
    upper_bounds=sorted([{'price':price,'own_score':r['strength_score'],'source_native_profile_available':bool(raw_by_price[price]['structure'])}
                        for price,r in eligible.items() if price>subject['price']],key=lambda r:-r['own_score'])
    # Read-only fallback-profile gap cannot change the negative score bound:
    # all pre-channel eligible upper origins, including unavailable profiles,
    # already have a strictly lower saved own score than the subject.
    eligibility_rows=[{'price':p,'origin_index':r['bsu_index'],'origin_time':r['bsu_time'],
        'own_score':r['strength_score'],'native_admission_score':r['native_admission_strength_score'],
        'final_decision':r['decision'],'final_reasons':r['reasons'],
        'native_profile_available':bool(raw_by_price[p]['structure']),
        'native_strong':raw_by_price[p]['structure'].get('strong')} for p,r in eligible.items()]
    for p in sorted(path.rglob('*.py')): bind(p)
    bind(Path(__file__))
    checks={'closed_input_exact':len(bars)==421==snapshot['closed_D1_count'],
        'snapshot_upstream_verification_passed':verification['all_checks_passed'],
        'source_records_cover_preselection_exactly':set(records)==set(raw_by_price),
        'native_profiles_unchanged_except_copied_channel_outputs':all(invariant(p)==invariant(after[p['price']]) for p in before),
        'source_profiles_remain_exact':all(source_native[p]['events']==raw_by_price[p]['structure']['events'] for p in source_native),
        'known_indices_within_closed_prefix':all(e.get('known_index',e['index'])<len(bars) for p in before for e in p['events']),
        'pre_overlap_observation_captured':bool(pre_global),
        'no_eligible_upper_boundary_stronger_than_subject':all(r['own_score']<=threshold for r in upper_bounds),
        'no_raw_pair_with_both_own_scores_stronger':not any(r['both_stronger_than_subject'] for r in unpruned),
        'no_pre_global_pair_with_both_own_scores_stronger':not stronger,
        'bound_sources_unchanged':all(sha(ROOT/p)==h for p,h in HASHES.items())}
    save('eligible_native_origins.json',eligibility_rows)
    save('geometric_pairs_before_overlap.json',unpruned)
    save('pre_global_channels.json',[proof(c) for c in relevant])
    save('selected_channels.json',list(selected.values()))
    save('report.json',{'schema':'existing_native_channel_pair_probe_v1','as_of_ms':snapshot['as_of_ms'],
        'subject':{'price':subject['price'],'own_score':threshold,'native_score':subject['native_admission_strength_score']},
        'raw_count':len(raw),'pre_channel_eligible_count':len(eligible),'profile_input_count':len(profiles),
        'missing_native_profiles_not_reconstructed':missing,'pre_global_channel_count':len(pre_global),
        'subject_enclosing_pair_count_before_pair_overlap':len(unpruned),
        'subject_enclosing_channel_count_before_global_overlap':len(relevant),
        'stronger_pair_count':len(stronger),'upper_eligible_score_bounds':upper_bounds,
        'eligibility_contract':'Reconstruct initial eligibility from absence of the six source-level initial rejection reasons. Later filters only process this eligible list and never revive initially rejected origins; source audit identifies this set. This does not recreate unavailable fallback profiles.',
        'profile_preparation_scope':'Saved preselection native profiles are copied. The later recovered-limit preparation changes reaction-confirmed clocks, not attach_channels event roles/kinds/indices/known indices or origin/qualification clocks. No missing native profile is replaced by the independent own profile.',
        'channel_contract':'Exact frozen attach_channels, same default StructureParams channel windows30/60/90 and minimum-inside0.60; only copy channels reset before call. Python trace observes pair candidates before pair overlap and deduplicated channels before global overlap. No nearest/maximum-score endpoint transplant.',
        'conclusion':'Falsified: no pre-channel eligible upper origin above115749 has an own score greater than12.329401276459016. Consequently no alternate geometrically valid channel pair can have both boundaries stronger in the requested symmetric own-score comparison. This remains true for the two unavailable fallback native profiles.',
        'scope_limit':'This is a negative feasibility diagnostic, not a new selection algorithm or proof of all historical quality. The complete selector/PN pipeline was not rerun; native subject quality and exceptions were not modified.',
        'source_native_profile_hashes':{str(k):digest(v) for k,v in source_native.items()},
        'checks':checks,'all_checks_passed':all(checks.values()),'seconds':seconds,
        'engine_discovery_runs':0,'source_hashes':HASHES})
    print(json.dumps({'checks':checks,'eligible':len(eligible),'profiles':len(profiles),'pairs':len(unpruned),'stronger_pairs':len(stronger),'seconds':seconds}))

if __name__=='__main__': main()
