"""One source-bound Apr20 causal probe. No selector/PN701 replay or input edits."""
from copy import deepcopy
from dataclasses import replace
import hashlib
import importlib
import importlib.util
import json
from pathlib import Path
import sys
import time
from types import SimpleNamespace

sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
T=ROOT/'_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training'
ACTIVE=T/'formation_catalog_20261029/candidate'
BOUND={}
def read(path):
    data=path.read_bytes();BOUND[path.relative_to(ROOT).as_posix()]=hashlib.sha256(data).hexdigest()
    return json.loads(data.decode('utf-8-sig'))
def save(name,data):
    (OUT/name).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def rebase(value,offset,key=''):
    if isinstance(value,dict):return {k:rebase(v,offset,k) for k,v in value.items()}
    if isinstance(value,list):return [rebase(v,offset,'index' if key.endswith('indices') else key) for v in value]
    if type(value) is int and (key=='index' or key.endswith('_index')):return value+offset
    return value


def main():
    started=time.perf_counter()
    sys.path[:0]=[str(ROOT),str(T/'level_chop_context_20261014'),str(T/'level_causal_lineage_20261014')]
    name='_bounded_Apr20_causal_probe'
    spec=importlib.util.spec_from_file_location(name,ACTIVE/'__init__.py',submodule_search_locations=[str(ACTIVE)])
    package=importlib.util.module_from_spec(spec);sys.modules[name]=package;spec.loader.exec_module(package)
    d=importlib.import_module(name+'.engine.level_discovery');s=importlib.import_module(name+'.engine.level_selection')
    evidence_module=importlib.import_module(name+'.engine.level_evidence_strength')
    spec=importlib.util.spec_from_file_location(name+'.engine.causal_mirror_probe',OUT/'prototype.py')
    probe=importlib.util.module_from_spec(spec);sys.modules[spec.name]=probe;spec.loader.exec_module(probe)
    v=read(T/'author_88560_choice_20261029/source_preferences_v38.json')
    case=next(x for x in v['author_directional_reaction_attribution_reviews'] if x['id']=='A20261020_BREAKOUT_NOT_LOWER_WICK_STRENGTH_2025-04-20')
    author=read(T/'breakout_strength_attribution_20261020/author_reply.json')
    previous=read(T/'breakout_strength_attribution_20261020/mechanism_review.json')
    source_review=read(T/'breakout_strength_attribution_20261020/source_review.json')
    primary_contexts=[]
    for context in source_review['primary_contexts'][:2]:
        path=ROOT/context['path'];data=path.read_bytes()
        BOUND[path.relative_to(ROOT).as_posix()]=hashlib.sha256(data).hexdigest()
        lines=data.decode('utf-8-sig').splitlines()
        exact='\n'.join(lines[context['line_start']-1:context['line_end']])
        primary_contexts.append(dict(path=context['path'],sha256=BOUND[context['path']],
            line_start=context['line_start'],line_end=context['line_end'],exact_context=exact,
            source_hash_matches=context['sha256']==BOUND[context['path']],
            supports=context['supports'],does_not_establish=context['does_not_establish']))
    snapshot=read(T/'formation_catalog_20261029/result/snapshot.json')
    raw=read(T/'formation_catalog_20261029/result/preselection.json')
    market=read(ROOT/case['observation']['source_path'])
    prior_snapshot=read(T/'level_quality_resume_20261030/prefix_replay/2025-04-19/snapshot.json')
    row=next(x for x in raw if x['price']==case['reviewed_level']['price'])
    audit=next(x for x in snapshot['selection_audit'] if x['price']==row['price'])
    rows=[x for x in market['bars'] if x['open_time_ms']+86400000<=snapshot['as_of_ms']]
    bars=[d.Bar(x['open_time_ms'],x['open'],x['high'],x['low'],x['close'],0.) for x in rows]
    offset=snapshot['breakout_attribution']['working_offset'];local=bars[offset:];profile=row['structure']
    global_contact=case['contact_index_global'];contact=next(x for x in profile['events'] if x['index']+offset==global_contact and x['kind']==case['contact_kind'])
    contexts={(x['index']-offset,x['kind']):{k:rebase(v,-offset,k) for k,v in x.items() if k not in ('index','kind')} for x in audit['stopping_contacts']}
    dp=d.DiscoveryParams();near=importlib.import_module(name+'.engine.detector_prototype').BREAKOUT_CLOSE_NEAR_LEVEL_ATR
    contact_close_ms=case['observation']['actual_close_time_ms']
    boundaries,diagnostic=probe.boundaries_before_contact(bars,global_contact,contact['kind'],row['price'],contact['atr'],dp,near,as_of_ms=contact_close_ms)
    print('Fresh prefix complete',diagnostic['closed_count'],'seeds',diagnostic['seed_count'],'proofs',len(boundaries),flush=True)
    base=s.ordinary_departures(local,row['price'],profile['events'],dp,contexts=contexts)
    adapter=probe.ConditionalMirrorPartition(bars,boundaries,offset=offset,close_near_atr=near,as_of_ms=snapshot['as_of_ms'])
    trial=s.ordinary_departures(local,row['price'],profile['events'],dp,contexts=contexts,attribution=adapter)
    level=SimpleNamespace(price=row['price'],bsu_index=row['bsu_index'],bsu_time=row['bsu_time'],inflection_check=row['inflection_check'])
    runs=rebase(audit['interaction_chopping']['runs'],-offset)
    base_evidence=evidence_module.origin_evidence(local,level,profile,contexts,base,dp,runs)
    trial_evidence=evidence_module.origin_evidence(local,level,profile,contexts,trial,dp,runs,attribution=adapter)
    no_boundary=probe.ConditionalMirrorPartition(bars,[],offset=offset,close_near_atr=near,as_of_ms=snapshot['as_of_ms'])
    no_proof_result=s.ordinary_departures(local,row['price'],profile['events'],dp,contexts=contexts,attribution=no_boundary)
    applied=[dict(contact_index=k[0],end_index=k[1],**v) for k,v in adapter.applied.items()]
    checks={
        'baseline_actual_ordinary_consumer_matches_frozen_audit':rebase(base,offset)==audit['reaction_episodes'],
        'baseline_body_credit_matches_frozen_audit':rebase(base_evidence['body_strength_evidence'],offset)==audit['origin_evidence']['body_strength_evidence'],
        'closed_boundary_proofs_available_before_disputed_contact':bool(boundaries) and all(b['verification_known_index']<global_contact and max(b['proof_indices'])<=b['known_index']<global_contact for b in boundaries),
        'all_boundary_quotes_are_actual_precontact_wicks':all(b['price']==getattr(bars[b['origin_index']],'high' if b['origin_kind']=='H' else 'low') for b in boundaries),
        'no_future_Nov2025_endpoint_used':all(b['origin_index']<global_contact for b in boundaries),
        'partition_applied_in_actual_native_ordinary_consumer':bool(applied),
        'Apr20_positive_episode_removed_by_unchanged_minimum':not any(x['best']['index']==contact['index'] for x in trial),
        'dependent_Apr20_ordinary_reaction_body_credit_removed':not any(x['index']==contact['index'] and 'ordinary_reaction' in x['sources'] for x in trial_evidence['body_strength_evidence']),
        'other_episodes_unchanged':trial==[x for x in base if x['best']['index']!=contact['index']],
        'ordinary_contact_role_preserved':contact['role']=='near_touch' and contact['confirms_level'] is True,
        'no_proof_preserves_original_credit':no_proof_result==base,
        'native_minimum_not_modified':dp.working_min_reaction_atr==d.DiscoveryParams().working_min_reaction_atr,
        'precontact_only_owner_replay':diagnostic['closed_count']==global_contact,
        'primary_context_hashes_match_frozen_source_review':all(c['source_hash_matches'] for c in primary_contexts),
    }
    selected=applied[-1]['boundary'] if applied else None
    if selected:
        manual=replace(dp,excluded_contacts=((bars[selected['origin_index']].open_time,selected['origin_kind'],selected['price']),))
        rejected,_=probe.boundaries_before_contact(bars,global_contact,contact['kind'],row['price'],contact['atr'],manual,near,as_of_ms=contact_close_ms)
        checks['manual_seed_restriction_removes_that_boundary']=not any(b['origin_index']==selected['origin_index'] and b['origin_kind']==selected['origin_kind'] for b in rejected)
    future=deepcopy(boundaries)
    for b in future:b['known_index']=global_contact+1
    future_adapter=probe.ConditionalMirrorPartition(bars,future,offset=offset,close_near_atr=near,as_of_ms=snapshot['as_of_ms'])
    checks['future_boundary_does_not_change_credit']=s.ordinary_departures(local,row['price'],profile['events'],dp,contexts=contexts,attribution=future_adapter)==base
    old_contact=deepcopy(contact);old_contact['known_index']+=1
    checks['delayed_contact_is_not_silently_enabled']=adapter.adjust(old_contact,contexts[(contact['index'],contact['kind'])],row['price'],contact['index']+1,contact['atr'],{}) is None
    early=probe.ConditionalMirrorPartition(bars,boundaries,offset=offset,close_near_atr=near,as_of_ms=contact_close_ms)
    checks['next_close_partition_not_available_at_contact_close']=early.adjust(contact,contexts[(contact['index'],contact['kind'])],row['price'],contact['index']+1,contact['atr'],{}) is None
    try:
        probe.boundaries_before_contact(bars,global_contact,contact['kind'],row['price'],contact['atr'],dp,near,as_of_ms=contact_close_ms-1)
        checks['unclosed_contact_screen_refused']=False
    except ValueError:
        checks['unclosed_contact_screen_refused']=True
    gate_path=T/'level_quality_resume_20261030/strength_review/causality_gate/evaluate.py'
    spec=importlib.util.spec_from_file_location('_frozen_causal_acceptance',gate_path)
    gate=importlib.util.module_from_spec(spec);sys.modules[spec.name]=gate;spec.loader.exec_module(gate)
    original_gate=gate.evaluate(snapshot,raw,v,market)
    conditional_snapshot=deepcopy(snapshot)
    changed=next(x for x in conditional_snapshot['selection_audit'] if x['price']==row['price'])
    changed['reaction_episodes']=rebase(trial,offset)
    changed['origin_evidence']['body_strength_evidence']=rebase(trial_evidence['body_strength_evidence'],offset)
    changed['origin_evidence']['own_reactions']=rebase(trial_evidence['own_reactions'],offset)
    conditional_gate=gate.evaluate(conditional_snapshot,raw,v,market)
    checks['frozen_active_gate_still_fails']=not original_gate['all_checks_passed'] and original_gate['selection_passed']
    checks['conditional_actual_consumer_components_pass_unchanged_gate']=conditional_gate['all_checks_passed']
    for path in [OUT/'prototype.py',Path(__file__),gate_path,T/'level_causal_lineage_20261014/own_mirror_foundation.py',*ACTIVE.rglob('*.py')]:
        BOUND[path.relative_to(ROOT).as_posix()]=hashlib.sha256(path.read_bytes()).hexdigest()
    checks['source_inputs_unchanged']=all(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h for p,h in BOUND.items())
    residual=max((x['partition'] for x in applied),key=lambda x:x['adjusted_distance_atr']) if applied else None
    original_end=case['observation']['baseline_episode']['end_index']
    original_end_partition=next((x['partition'] for x in applied if x['end_index']==original_end),None)
    prior_selected=next((a for a in prior_snapshot['selection_audit'] if selected and a['price']==selected['price']),None)
    report=dict(schema='bounded_Apr20_closed_mirror_partition_probe_v1',all_checks_passed=all(checks.values()),checks=checks,
        source_hashes=BOUND,source_case_id=case['id'],author_quote=author['verbatim'],primary_contexts=primary_contexts,elapsed_seconds=round(time.perf_counter()-started,3),
        boundary_scan=diagnostic,selected_boundary=selected,selected_boundary_previous_closed_working_audit=({k:prior_selected.get(k) for k in ('price','bsu_index','decision','reasons','strength_score')} if prior_selected else None),
        native_consumer=dict(baseline_episodes=rebase(base,offset),conditional_episodes=rebase(trial,offset),
            baseline_body_credit=rebase(base_evidence['body_strength_evidence'],offset),conditional_body_credit=rebase(trial_evidence['body_strength_evidence'],offset),
            retained_ordinary_contact=rebase(contact,offset),unchanged_minimum_reaction_ATR=dp.working_min_reaction_atr,
            maximum_preserved_residual_partition=residual,partition_at_source_baseline_best_end=original_end_partition),
        unchanged_source_gate=dict(original=original_gate,conditional_components_only=conditional_gate,
            scalar_score_and_full_selection_not_recomputed=True,gate_contract_changed=False),
        implementation_findings=[
            'Current BreakoutAttribution enumerates level BSUs, then requires the adjacent PN/LP/origin screen. It never discovers the Apr20 late near_touch as an attribution subject.',
            'Its boundary producer covers confirmed inflection anchors only. An ordinary mirrored historical quote is outside that bounded boundary family.',
            'The isolated probe enumerates actual prior wicks near the contact close, reproduces native PN guards before contact, and verifies unchanged ordinary mirror witnesses. No later quote or teacher price enters this producer.',
            'Conditional use of the existing close-cross partition preserves movement up to the boundary; the unchanged reaction minimum decides whether that residual qualifies. Body evidence is recomputed through the native consumer.',
        ],
        rejected_shortcuts_not_repeated=[
            'No author-rounded 85211 quote or later November2025 exact quote is passed to boundary discovery.',
            'No unconditional low-to-long veto and no blanket own-chop episode cap.',
            'No deletion of the ordinary contact, no removal of all foreign masks, and no nearest-working-neighbor substitution.',
            'No subtract-only-first-next-bar shortcut: the unchanged existing partition also separates further positive continuation, while retaining negative steps.',
        ],
        limitations=[
            'This is a conditional causal hypothesis, not an activated generic correction. Existence of a currently chopped mirror level alone does not prove causal ownership of the whole next move.',
            'Selected historical quote is not an exact author-assigned 85211 price or a working-quality approval. Its Apr19 working rejection is retained.',
            'The existing close-near ATR heuristic is reused; it is not asserted as a newly supplied author attribution threshold.',
            'No full selector population or all accepted-reaction collateral suite was run. Current scores, working selection, catalog, and runtime remain unchanged.',
            'Native evidence consumer here uses the saved target profile and stopping contexts with default numerical parameters. Baseline episode/body equality bounds this target-only diagnostic; no full parameter replay claim.',
            'The conditional adapter is only a one-contact diagnostic and does not replace the existing attribution object in production. Its lookup is not a universal delayed-contact guard; a future composite consumer must preserve the existing chain lookup and conservative refusal logic.',
            'Full-prefix ordinary mirror producer trusts the existing native lineage resolver. It does not solve every historical boundary family or earliest-discovery problem.',
        ],
        next_implementation_plan=[
            'Keep the current PN/LP chain path. Add a separate late-ordinary-contact proposal path only after this mirror-boundary hypothesis passes collateral review.',
            'Cache fresh native boundary proof by the contact closed prefix, using actual earlier H/L quotes and all manual/foreign guards; never source prices from current selected lines.',
            'Evaluate the existing directional close-cross and partition per physical reaction endpoint. Preserve actual reaction end versus delayed proof availability; unavailable attribution context remains conservative.',
            'Use the same correction in ordinary_departures and both own-origin consumers so removed reaction cannot leave a derived body bonus. Preserve raw ordinary contact and native foreign roles.',
            'Before integration, run source-gated target regression plus accepted mirror/held/PN/inflection reactions, H/L symmetry, delayed59081, ownLP/foreign-owner, earlier-prefix and new-contact controls. If collateral cannot distinguish ordinary rebound from other-boundary breakout, retain this as a diagnostic and specify the unresolved causal criterion.',
        ])
    save('boundary_evidence.json',dict(certificates=boundaries,diagnostic=diagnostic,applied=applied))
    BOUND[(OUT/'boundary_evidence.json').relative_to(ROOT).as_posix()]=hashlib.sha256((OUT/'boundary_evidence.json').read_bytes()).hexdigest()
    save('report.json',report)
    print(json.dumps({'all_checks_passed':report['all_checks_passed'],'checks':len(checks),'selected_price':selected['price'] if selected else None,'residual_ATR':residual['adjusted_distance_atr'] if residual else None,'failed':[k for k,v in checks.items() if not v]},ensure_ascii=False),flush=True)
    return 0 if report['all_checks_passed'] else 1

if __name__=='__main__':raise SystemExit(main())
