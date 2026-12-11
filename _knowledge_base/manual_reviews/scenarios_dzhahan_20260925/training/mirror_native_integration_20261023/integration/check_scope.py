"""Exact owner/constraint guards and availability checks; no selector replay."""
from run_replay import *
from dataclasses import replace

def main():
    sys.path[:0]=[str(ROOT),str(T/'level_chop_context_20261014'),str(T/'level_causal_lineage_20261014')]
    module('_mirror_scope_controls',STAGE/'candidate/__init__.py',True)
    d=importlib.import_module('_mirror_scope_controls.engine.level_discovery')
    g=importlib.import_module('_mirror_scope_controls.engine.level_structure')
    h=importlib.import_module('_mirror_scope_controls.engine.mirror_group_admission')
    data=read(SOURCE/'mirror_experiment/inputs.json')
    inv=read(SOURCE/'mirror_experiment/mirror_inventory.json')
    bars=[d.Bar(**b) for b in data['bars']];params=g.StructureParams(**data['structure_params'])
    checks={}
    cert=next(c for c in inv['certificates'] if c['foreign_context_evidence'])
    source=cert['foreign_context_evidence'][0];contact=source['suppressed_contacts'][0]
    key=(contact['timestamp'],contact['kind'],contact['price'])
    scoped=h.pair_params(params,cert,bars)
    checks['certified_exact_constraint_scoped']=key not in {tuple(c) for c in scoped.automatic_origin_exclusions}
    checks['original_params_not_mutated']=asdict(params)==data['structure_params']
    newowner=deepcopy(source);newowner['origin_known_index']+=1
    extra=replace(params,automatic_origin_events=tuple(params.automatic_origin_events)+(newowner,))
    guarded=h.pair_params(extra,cert,bars)
    checks['additional_owner_with_different_clock_keeps_guard']=key in {tuple(c) for c in guarded.automatic_origin_exclusions} and newowner in guarded.automatic_origin_events
    orphan=replace(params,automatic_origin_events=tuple(e for e in params.automatic_origin_events
        if not any((c['timestamp'],c['kind'],c['price'])==key for c in e['suppressed_contacts'])))
    checks['orphan_constraint_keeps_guard']=key in {tuple(c) for c in h.pair_params(orphan,cert,bars).automatic_origin_exclusions}
    manual=replace(params,excluded_contacts=(key,))
    checks['explicit_manual_guard_preserved']=h.pair_params(manual,cert,bars).excluded_contacts==(key,)
    future=deepcopy(source);future['known_index']=len(bars)+1
    extra=replace(params,automatic_origin_events=tuple(params.automatic_origin_events)+(future,))
    checks['later_owner_not_borrowed_from_old_certificate']=key in {tuple(c) for c in h.pair_params(extra,cert,bars).automatic_origin_exclusions}
    # Source identity is a test fixture only; no such inputs reach discovery.
    target=next(c for c in inv['certificates'] if c['price']==71805.2)
    own=inv['profiles_by_price'][str(target['price'])]
    proofs,refusals=h.later_ordinary_proofs(bars,params,data['atrs'],target,own)
    observed={(p['known_index']+data['global_offset'],p['contact']['kind']) for p in proofs}
    checks['March10_23_individually_proved_ordinary']={(504,'H'),(517,'H')}<=observed
    checks['March25_own_LP_never_ordinary']=(519,'H') not in observed
    proof=next(p for p in proofs if p['known_index']+data['global_offset']==517)
    late_source=deepcopy(proof['foreign_context_evidence'][0]);late_source['known_index']=proof['known_index']+1
    guarded=replace(params,automatic_origin_events=tuple(params.automatic_origin_events)+(late_source,))
    guarded_proofs,guarded_refusals=h.later_ordinary_proofs(bars,guarded,data['atrs'],target,own)
    checks['later_contact_future_owner_keeps_current_guard']=all(p['known_index']!=proof['known_index'] for p in guarded_proofs) and any(r.get('index')==proof['known_index'] and r['reason']=='additional_current_owner_not_in_closed_proof' for r in guarded_refusals)
    blocked=replace(params,excluded_contacts=((bars[proof['known_index']].open_time,'H',proof['contact']['price']),))
    manual_proofs,_=h.later_ordinary_proofs(bars,blocked,data['atrs'],target,own)
    checks['later_contact_manual_guard_preserved']=all(p['known_index']!=proof['known_index'] for p in manual_proofs)
    rows=read(OUT/'candidate/preselection.json');audit=read(OUT/'candidate/snapshot.json')['selection_audit']
    added=[r for r in rows if r['structure'].get('independent_mirror_formation')]
    checks['all89_preserve_foreign_evidence']=len(added)==89 and all(r['structure']['independent_mirror_formation']['foreign_context_evidence'] for r in added)
    checks['retimed_reaction_text_matches_index']=all(e['reaction_confirmed_time']==g.time_of(bars[e['reaction_confirmed_index']])
        for r in added for e in r['structure']['events'] if e.get('consumer_scope') and e.get('reaction_confirmed_index') is not None)
    checks['all_new_ordinary_availability_at_least_formation']=all(e['known_index']>=r['structure']['existence_known_index']
        for r in added for e in r['structure']['events'] if e.get('confirms_level'))
    newaudit=[a for a in audit if a.get('independent_mirror_formation')]
    checks['positive_body_evidence_not_backdated']=all(e['known_index']>=a['independent_mirror_formation']['formation_group']['known_index']
        for a in newaudit for e in a['origin_evidence']['body_strength_evidence'])
    checks['positive_reactions_not_backdated']=all(e['best']['known_index']>=a['independent_mirror_formation']['formation_group']['known_index']
        for a in newaudit for e in a['reaction_episodes'])
    checks['native_group_and_audit_global_coordinates']=all(
        a['independent_mirror_formation']['technical_price_endpoint']['index']==a['bsu_index']
        and a['independent_mirror_formation']['formation_group']['known_at_ms']==bars[a['independent_mirror_formation']['formation_group']['known_index']-data['global_offset']].open_time+86400000 for a in newaudit)
    checks['historical_certificates_do_not_bypass_current_owner_guard']=all(a['origin_evidence']['independent_mirror_group_admission'] is None and a['decision']!='kept' for a in newaudit if not a['origin_evidence']['mirror_group_current_pair_available'])
    checks['later_ordinary_clock_and_role_contract']=all(p['ordinary_on_own_closed_prefix'] and p['own_LP_converted_to_ordinary'] is False
        and p['prior_formation_known_index']<p['known_index']==p['contact']['index']==p['contact']['known_index']
        and p['contact']['role'] in ('touch','near_touch') and p['contact']['contact_rule']=='close_wick'
        for a in newaudit for p in a['later_ordinary_contact_certificates'])
    history=importlib.import_module('_mirror_scope_controls.engine.level_history')
    targetrow=next(r for r in rows if r['price']==target['price'])
    details=history.rebase_bar_indices(next(a for a in audit if a['price']==target['price']),-data['global_offset'])
    profile=targetrow['structure']
    witness=h.mirror_group_reinforcement(bars,profile,details)
    checks['group_support_without_single_origin_or_LP_bonus']=witness is not None and not details['origin_evidence']['original_foundation_valid'] and witness['numeric_strength_bonus']==0 and not witness['own_LP_required']
    absent=deepcopy(details);absent['origin_evidence']['separated_stopping_group']=None
    checks['mirror_alone_not_channel_exception']=h.mirror_group_reinforcement(bars,profile,absent) is None
    absent=deepcopy(details);absent['reaction_episodes']=[]
    checks['stops_without_native_reaction_not_exception']=h.mirror_group_reinforcement(bars,profile,absent) is None
    future=deepcopy(details)
    for ep in future['reaction_episodes']:ep['best']['known_index']=len(bars)
    checks['future_group_reaction_refused']=h.mirror_group_reinforcement(bars,profile,future) is None
    false=deepcopy(details);false['origin_evidence']['mirror_group_current_pair_available']=False
    checks['historical_only_group_not_channel_exception']=h.mirror_group_reinforcement(bars,profile,false) is None
    bad=deepcopy(profile);member=details['origin_evidence']['separated_stopping_group']['indices'][0];side=details['origin_evidence']['separated_stopping_group']['kind']
    bad['events'].append(dict(index=member,kind=side,indices=[member],entry_context_only=True,role='false_breakout'))
    checks['own_LP_member_refuses_group_exception']=h.mirror_group_reinforcement(bars,bad,details) is None
    other=deepcopy(profile);other['events'].append(dict(index=member,kind='L' if side=='H' else 'H',indices=[member],entry_context_only=True,role='false_breakout'))
    checks['opposite_kind_same_bar_not_whole_bar_veto']=h.mirror_group_reinforcement(bars,other,details)==witness
    def reflect(value,key=''):
        if isinstance(value,dict):return {k:reflect(v,k) for k,v in value.items()}
        if isinstance(value,list):return [reflect(v,key) for v in value]
        if key in ('kind','origin_kind','confirmation_kind') and value in ('H','L'):return 'L' if value=='H' else 'H'
        if key=='price' and type(value) in (int,float):return 300000-value
        return value
    reflected=h.mirror_group_reinforcement(bars,reflect(profile),reflect(details))
    checks['group_HL_symmetry']=reflected is not None and reflected['known_index']==witness['known_index'] and reflected['kind']!=witness['kind']
    for path in (Path(__file__),STAGE/'candidate/engine/mirror_group_admission.py'):bind(path)
    save(OUT/'scope_checks.json',dict(checks=checks,all_checks_passed=all(checks.values()),source_hashes=HASHES))
    print(checks,flush=True)

if __name__=='__main__':main()
