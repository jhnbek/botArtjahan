"""Saved-ledger inventory and bounded guards; no PN/discovery/selection run."""
from copy import deepcopy
from pathlib import Path
from collections import Counter,defaultdict
import hashlib
import importlib.util
import json
from ledger_proposal import build_foreign_role_ledger,context_for_profile

OUT=Path(__file__).resolve().parent
T=OUT.parent.parent
ROOT=next(p for p in OUT.parents if (p/'AGENTS.md').exists())
BASE=T/'limit_group_quality_20261023/result'
BINDINGS={}


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def digest(value):return hashlib.sha256(json.dumps(value,sort_keys=True).encode()).hexdigest()
def bind(path):BINDINGS[path.relative_to(ROOT).as_posix()]=sha(path)
def read(path):bind(path);return json.loads(path.read_text(encoding='utf-8'))
def write(name,value):(OUT/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


def main():
    bind(Path(__file__));bind(OUT/'ledger_proposal.py')
    snapshot=read(BASE/'snapshot.json');raw=read(BASE/'preselection.json')
    fullsource=read(T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')
    pn=read(BASE/'historical_PN_context.json');resolution=pn['full_history_resolution']
    count=resolution['closed_count'];full=fullsource['bars'][:count];offset=152;local=full[offset:]
    profiles=[x['structure'] for x in raw];before=digest([full,local,resolution,profiles])
    args=dict(full_bars=full,local_bars=local,offset=offset,resolution=resolution,as_of_ms=snapshot['as_of_ms'],profiles=profiles)
    ledger=build_foreign_role_ledger(**args)
    checks={'all_inputs_immutable':before==digest([full,local,resolution,profiles])}
    target=next(p for p in profiles if p.get('price')==88560.1)
    target_context=context_for_profile(ledger,target)
    assoc=next(x for x in target_context['associations'] if x['contact']['full_bar_ordinal']==162)
    checks['J53_exact_return_High_owned_by_known_prewindow_parent']=assoc['owner']['price']==85007.7 and assoc['event']['role']=='false_breakout_two_bar' and assoc['owner']['full_parent_ordinal']==131
    checks['J53_context_origin_not_later_contact']=assoc['contact']['relation_to_technical_origin']=='technical_origin'
    checks['full_known_event_no_later_than_contact_close']=all(x['known_at_ms']<=x['contact']['closed_at_ms'] and x['known_at_ms']<=snapshot['as_of_ms'] for x in ledger['associations'])
    checks['no_permission_for_strength_or_veto']=all(not x['strength_change_authorized'] and not x['origin_veto_authorized'] and not x['ordinary_role_changed'] for x in ledger['associations'])
    fixture=deepcopy(args)
    fixture['profiles']=[deepcopy(target)]
    fixture['resolution']={**deepcopy(resolution),'retained_origins':[deepcopy(next(p for p in resolution['retained_origins'] if p['index']==131 and p['price']==85007.7))],
        'events':[deepcopy(next(e for e in resolution['events'] if e['index']==161 and e['origin_price']==85007.7))]}
    def rejected(name,change):
        value=deepcopy(fixture);change(value)
        try:result=build_foreign_role_ledger(**value);passed=not result['associations'];reason=[x['reason'] for x in result['refusals']]
        except ValueError as error:passed=True;reason=[str(error)]
        checks[name]=passed;return reason
    reasons={}
    reasons['orphan']=rejected('orphan_parent_refused',lambda a:a['resolution'].update(retained_origins=[]))
    reasons['wrong_wick']=rejected('wrong_suppressed_wick_refused',lambda a:a['resolution']['events'][0]['suppressed_contacts'][1].update(price=88560.2))
    reasons['wrong_timestamp']=rejected('wrong_suppressed_time_refused',lambda a:a['resolution']['events'][0]['suppressed_contacts'][1].update(timestamp=0))
    reasons['wrong_profile']=rejected('wrong_native_profile_price_refused',lambda a:a['profiles'][0].update(price=88560.2))
    reasons['bad_native_time']=rejected('malformed_native_contact_time_refused',lambda a:a['profiles'][0]['events'][0].update(time='bad'))
    reasons['missing_native_time']=rejected('missing_native_contact_time_refused',lambda a:a['profiles'][0]['events'][0].pop('time'))
    reasons['PNtruthy']=rejected('nonboolean_PN_confirmation_refused',lambda a:a['resolution']['retained_origins'][0]['PN'].update(confirmed='false'))
    reasons['early_prefix']=rejected('proof_before_confirmation_close_refused',lambda a:a['resolution']['retained_origins'][0]['evidence'].update(prefix_checks=[{'closed_count':132,'cutoff_ms':full[131]['open_time_ms']+86400000,'contact_found':True}]))
    reasons['pending_completion']=rejected('future_parent_completion_refused',lambda a:a['resolution']['retained_origins'][0]['evidence'].update(context_completion_known_index=163))
    reasons['unresolved']=rejected('blocked_resolution_refused',lambda a:a['resolution'].update(blocked_external_late_reclassification=True))
    reasons['future_asof']=rejected('future_event_at_asof_refused',lambda a:a.update(as_of_ms=full[162]['open_time_ms']))
    reasons['old_resolution']=rejected('event_after_resolution_cutoff_refused',lambda a:a['resolution'].update(as_of_ms=full[162]['open_time_ms']))
    def own_LP(a):a['profiles'][0]['events'][0].update(role='false_breakout',confirms_level=False,entry_context_only=True)
    reasons['ownLP']=rejected('nonordinary_own_entry_not_relabelled',own_LP)
    def bad_window(a):a['local_bars'][10]['high']+=1
    # deepcopy preserves shared full/local dict aliases; make independent local first.
    def bad_window_separate(a):a['local_bars']=deepcopy(a['local_bars']);bad_window(a)
    reasons['window']=rejected('wrong_local_window_identity_refused',bad_window_separate)
    prefix=deepcopy(fixture);prefix.update(full_bars=full[:163],local_bars=full[offset:163],as_of_ms=full[162]['open_time_ms']+86400000)
    prefix_result=build_foreign_role_ledger(**prefix)
    checks['conditional_closed_prefix_J53_association_matches_current']=prefix_result['associations']==build_foreign_role_ledger(**fixture)['associations']
    checks['prefix_is_not_earliest_engine_claim']=prefix_result['scope']['conditional_prefix_evidence_using_current_retained_ledger'] and not prefix_result['scope']['earliest_historical_engine_availability_claimed']
    multi=defaultdict(list)
    for row in ledger['associations']:multi[row['profile_price'],row['contact']['full_bar_ordinal'],row['contact']['kind']].append(row)
    groups=[rows for rows in multi.values() if len({(x['owner']['full_parent_ordinal'],x['owner']['kind']) for x in rows})>1]
    checks['multiple_real_owners_retained']=bool(groups)
    duplicated=deepcopy(fixture);duplicated['resolution']['events']*=2
    checks['duplicate_identical_event_deduplicated']=build_foreign_role_ledger(**duplicated)['associations']==build_foreign_role_ledger(**fixture)['associations']
    rebase_path=T/'limit_group_quality_20261023/candidate/engine/level_history.py';bind(rebase_path)
    spec=importlib.util.spec_from_file_location('_ledger_native_rebase',rebase_path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    rebased=module.rebase_bar_indices(target_context,offset)
    moved=next(x for x in rebased['associations'] if x['contact']['full_bar_ordinal']==162)
    checks['native_rebase_moves_only_contact_coordinate']=moved['contact']['index']==162 and moved['owner']==assoc['owner'] and moved['event']==assoc['event']
    def safe_keys(value,inside_contact=False):
        if isinstance(value,dict):
            return all(not (k.endswith('_index') or k.endswith('_indices') or k=='indices' or k=='index' and not inside_contact)
                       and safe_keys(v,k=='contact') for k,v in value.items())
        if isinstance(value,list):return all(safe_keys(x,inside_contact) for x in value)
        return True
    checks['global_namespace_has_no_recursive_rebase_keys']=safe_keys(ledger)
    checks['prewindow_parent_has_no_negative_local_coordinate']=assoc['owner']['full_parent_ordinal']==131 and assoc['contact']['index']==10 and 'index' not in assoc['owner']
    checks['empty14_profiles_preserved']=ledger['inventory']['unstructured_profiles_preserved_without_annotation']==14
    checks['resolved_deferred_parent_not_blanket_rejected']=any(x['owner']['full_parent_ordinal'] in {83,58,489,494,471} for x in ledger['associations'])
    checks['LP2_first_bar_role_not_backdated']=any(r['reason']=='foreign_role_not_known_by_contact_close_or_asof' for r in ledger['refusals'])
    selected={r['price'] for r in snapshot['selection_audit'] if r['decision']=='kept'}
    audits={r['price']:r for r in snapshot['selection_audit']}
    origin_records=[]
    for row in ledger['associations']:
        if row['contact']['relation_to_technical_origin']!='technical_origin' or row['owner']['window_relation']!='prewindow':continue
        audit=audits[row['profile_price']]
        later=[e for e in audit['reaction_episodes'] if e['best']['index']>row['contact']['full_bar_ordinal']]
        origin_records.append(dict(association=row,currently_selected=row['profile_price'] in selected,
            later_native_reaction_episodes=later,origin_evidence=audit['origin_evidence'],
            current_working_score=audit['strength_score'],current_decision=audit['decision']))
    origin_summary=dict(associations=len(origin_records),unique_profiles=len({x['association']['profile_price'] for x in origin_records}),
        roles=dict(Counter(x['association']['event']['role'] for x in origin_records)),
        selected_prices=sorted({x['association']['profile_price'] for x in origin_records if x['currently_selected']}),
        rows=origin_records,automatic_veto_or_scalar_change_proposed=False)
    write('ledger_inventory.json',ledger);bind(OUT/'ledger_inventory.json')
    write('technical_origin_inventory.json',origin_summary);bind(OUT/'technical_origin_inventory.json')
    source101333=T/'local_level_revision_20261020/author_reply.json';reply=read(source101333)
    report=dict(schema='read_only_fullPN_contact_ledger_proposal_review_v1',all_checks_passed=all(checks.values()),checks=checks,
        source_hashes=BINDINGS,inventory=ledger['inventory'],technical_origin_summary={k:v for k,v in origin_summary.items() if k!='rows'},
        actual_J53_association=assoc,negative_control_refusals=reasons,
        multiowner_example=groups[0] if groups else [],
        integration=dict(module='ledger_proposal.py',function='build_foreign_role_ledger',
            attach_helper='context_for_profile(ledger, profile)',
            target='level.structure[historical_foreign_contact_context] before raw capture/selection; caller-owned native integration',
            preserve_refusals_with_associations=True,full_global_coordinates='*_ordinal / *_ordinals',
            native_contact_coordinate='contact.index; rebase_bar_indices verified',
            no_engine_integration_done_here=True,score_and_selection_unchanged_by_module=True,
            no_selector_PN_or_discovery_run=True),
        source101333=dict(path=source101333.relative_to(ROOT).as_posix(),verbatim=reply['verbatim'],
            working_selection=False,foundation_existence=None,author_contact_count_not_verified=True),
        limitations=['Current retained-PN subset is not complete across all foundation types or historical working selections.',
            'Association known_at_ms describes the foreign role; native own-contact admission may become available later and has a separate clock.',
            'Invalid or after-contact owners are retained as refusals, not proof of ordinary-role invalidity.',
            'The inventory supplies provenance only; independent reaction ownership/long-tail/group exceptions require a separate consumer contract.'],
        research_selection_promotion_authorized=False)
    write('ledger_report.json',report)
    print(json.dumps(dict(all_checks_passed=report['all_checks_passed'],checks=len(checks),inventory=ledger['inventory'],
        technical_origins=report['technical_origin_summary'],report_sha256=sha(OUT/'ledger_report.json')),ensure_ascii=False))
    if not report['all_checks_passed']:raise AssertionError([k for k,v in checks.items() if not v])


if __name__=='__main__':main()
