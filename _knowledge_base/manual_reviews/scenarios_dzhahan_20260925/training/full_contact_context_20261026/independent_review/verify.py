"""Independent bounded ledger tests on saved bars/profiles; no PN/selector replay."""
import ast
import copy
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path
from probe import T, OUT, ROOT, read, load, fixture, target, parent, event

DAY=86400000
HELPER=T/'author_62810_accumulation_20261026/J53_review/ledger_proposal.py'
HISTORY=T/'full_contact_context_20261026/candidate/engine/level_history.py'

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'))

def main():
    helper=load(HELPER,'independent_ledger')
    f=fixture(); checks=[]
    def check(name,ok,detail=None):
        checks.append(dict(name=name,passed=bool(ok),detail=detail))
    def result_for(mutate):
        x=copy.deepcopy(f);mutate(x)
        return helper.build_foreign_role_ledger(**x)
    def reject(name,mutate,allow_value_error=False):
        try:
            r=result_for(mutate)
            check(name,not target(r),r['inventory']['refusals_by_reason'])
        except ValueError as exc:
            check(name,allow_value_error,str(exc))
        except Exception as exc:
            check(name,False,dict(exception=type(exc).__name__,message=str(exc)))

    original=canon(f); r=helper.build_foreign_role_ledger(**f)
    a=target(r)[0]
    check('valid_J53_exact_association',len(target(r))==1)
    check('all_inputs_unchanged',original==canon(f))
    check('J53_full_parent_precedes_window',a['owner']['full_parent_ordinal']==131 and a['owner']['full_known_ordinal']==132 and a['owner']['window_relation']=='prewindow')
    check('J53_LP2_return_closed_clock',a['event']['full_bar_ordinals']==[161,162] and a['event']['full_known_ordinal']==162 and a['known_at_ms']==1743638400000)
    check('J53_contact_exact_identity',a['contact']['index']==10 and a['contact']['full_bar_ordinal']==162 and a['contact']['observed_price']==88560.1)
    check('no_native_or_working_vote',all(a[k] is False for k in ['ordinary_role_changed','strength_change_authorized','origin_veto_authorized']) and a['owner']['author_working_selection_claimed'] is False)
    check('repeated_call_deterministic',r==helper.build_foreign_role_ledger(**f))

    reject('malformed_native_time_refused',lambda x:x['profiles'][0]['events'][0].update(time='invalid'))
    reject('missing_native_time_refused',lambda x:x['profiles'][0]['events'][0].pop('time'))
    reject('foreign_profile_quote_identity_refused',lambda x:x['profiles'][0].update(price=88560.2))
    reject('foreign_profile_time_identity_refused',lambda x:x['profiles'][0].update(bsu_time='2025-04-01T00:00:00+00:00'))
    reject('native_contact_quote_identity_refused',lambda x:x['profiles'][0]['events'][0].update(price=88560.2))
    reject('native_future_known_contact_refused',lambda x:x['profiles'][0]['events'][0].update(known_index=len(x['local_bars'])))
    reject('own_LP_not_ordinary',lambda x:x['profiles'][0]['events'][0].update(role='false_breakout'))
    reject('entry_only_not_ordinary',lambda x:x['profiles'][0]['events'][0].update(entry_context_only=True))
    reject('nonconfirming_contact_not_ordinary',lambda x:x['profiles'][0]['events'][0].update(confirms_level=False))
    reject('parent_orphan_refused',lambda x:x['resolution'].update(retained_origins=[]))
    reject('ambiguous_parent_refused',lambda x:x['resolution']['retained_origins'].append(copy.deepcopy(parent(x))))
    reject('parent_PN_false_refused',lambda x:parent(x)['PN'].update(confirmed=False))
    reject('parent_PN_truthy_string_refused',lambda x:parent(x)['PN'].update(confirmed='false'))
    reject('withdrawn_parent_refused',lambda x:parent(x).update(lineage_status='withdrawn'))
    reject('parent_known_clock_mismatch_refused',lambda x:parent(x).update(known_at_ms=parent(x)['known_at_ms']-1))
    reject('parent_time_malformed_refused',lambda x:parent(x).update(time='invalid'))
    reject('parent_confirmation_LP_refused',lambda x:parent(x)['evidence']['confirmation'].update(role='false_breakout'))
    reject('parent_confirmation_quote_mismatch_refused',lambda x:parent(x)['evidence']['confirmation'].update(price=85023.5))
    reject('prefix_before_confirmation_refused',lambda x:parent(x)['evidence'].update(prefix_checks=[dict(closed_count=132,cutoff_ms=x['full_bars'][131]['open_time_ms']+DAY,contact_found=True)]))
    reject('missing_prefix_proof_refused',lambda x:parent(x)['evidence'].update(prefix_checks=[]))
    reject('inconsistent_pending_LP2_refused',lambda x:parent(x)['evidence'].update(contact_LP2_resolution_deferred=True))
    reject('future_context_completion_refused',lambda x:parent(x)['evidence'].update(context_completion_known_index=163))
    reject('blocked_resolution_refused',lambda x:x['resolution'].update(blocked_external_late_reclassification=True),True)
    reject('missing_resolution_cutoff_refused',lambda x:x['resolution'].pop('as_of_ms'),True)
    reject('resolution_asof_before_event_refused',lambda x:x['resolution'].update(as_of_ms=x['full_bars'][161]['open_time_ms']+DAY))
    reject('subject_asof_one_ms_before_return_close_refused',lambda x:x.update(as_of_ms=x['full_bars'][162]['open_time_ms']+DAY-1))
    exact=result_for(lambda x:x.update(as_of_ms=x['full_bars'][162]['open_time_ms']+DAY))
    check('subject_asof_exact_return_close_available',len(target(exact))==1)
    reject('suppressed_price_mismatch_refused',lambda x:next(c for c in event(x)['suppressed_contacts'] if c['index']==162).update(price=88560.2))
    reject('suppressed_timestamp_mismatch_refused',lambda x:next(c for c in event(x)['suppressed_contacts'] if c['index']==162).update(timestamp=0))
    reject('event_known_timestamp_mismatch_refused',lambda x:event(x).update(known_at_ms=event(x)['known_at_ms']-1))
    reject('event_participant_mismatch_refused',lambda x:event(x).update(participating_indices=[162]))
    reject('LP2_missing_return_refused',lambda x:event(x).pop('return_index'))
    reject('LP2_wrong_return_refused',lambda x:event(x).update(return_index=161))
    reject('event_unknown_role_refused',lambda x:event(x).update(role='ordinary'))
    reject('foreign_event_HL_identity_mismatch_refused',lambda x:event(x).update(kind='L'))
    def first_bar(x):
        c=next(c for c in event(x)['suppressed_contacts'] if c['index']==161)
        p=x['profiles'][0]; p.update(price=c['price'],bsu_index=9,bsu_time=c['time'])
        p['events']=[dict(index=9,kind='H',price=c['price'],time=c['time'],known_index=9,role='touch',confirms_level=True,entry_context_only=False)]
    first=result_for(first_bar)
    check('LP2_first_bar_cannot_use_return_proof',not first['associations'] and first['inventory']['refusals_by_reason'].get('foreign_role_not_known_by_contact_close_or_asof',0)>0)
    def prefix_at_return(x):
        x['full_bars']=x['full_bars'][:163];x['local_bars']=x['local_bars'][:11]
        x['as_of_ms']=x['full_bars'][-1]['open_time_ms']+DAY
        x['profiles'][0]['events']=x['profiles'][0]['events'][:1]
    prefix=result_for(prefix_at_return)
    check('closed_return_prefix_reproduces_J53',target(prefix)==target(exact))
    def later_own_known(x):
        x['profiles'][0]['events'][0]['known_index']=11
    later=result_for(later_own_known)
    la=target(later)[0]
    check('foreign_clock_distinct_from_later_native_contact_clock',la['known_at_ms']==1743638400000 and la['contact']['native_known_at_ms']==1743724800000)

    tree=ast.parse(HISTORY.read_text(encoding='utf-8-sig'))
    fn=next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=='rebase_bar_indices')
    ns={};exec(compile(ast.Module(body=[fn],type_ignores=[]),str(HISTORY),'exec'),ns)
    rebased=ns['rebase_bar_indices'](r,152)
    def erase_contact_indices(x):
        if isinstance(x,dict):return {k:erase_contact_indices(v) for k,v in x.items() if k!='index'}
        if isinstance(x,list):return [erase_contact_indices(v) for v in x]
        return x
    check('native_recursive_rebase_changes_only_contact_index',erase_contact_indices(r)==erase_contact_indices(rebased) and target(rebased)[0]['contact']['index']==162)
    def unsafe_keys(x):
        found=[]
        if isinstance(x,dict):
            for k,v in x.items():
                if k.endswith('_index') or k.endswith('_indices') or k=='indices':found.append(k)
                found.extend(unsafe_keys(v))
        elif isinstance(x,list):
            for v in x:found.extend(unsafe_keys(v))
        return found
    check('no_global_coordinates_have_native_rebase_suffix',not unsafe_keys(r),unsafe_keys(r))
    context=helper.context_for_profile(r,f['profiles'][0])
    context['associations'][0]['owner']['price']=0
    check('profile_context_is_deep_copy',target(r)[0]['owner']['price']==85007.7)
    duplicate=result_for(lambda x:x['resolution']['events'].append(copy.deepcopy(event(x))))
    check('duplicate_source_event_deduplicated',duplicate['associations']==r['associations'])
    def mismatched_local(x):
        x['local_bars']=copy.deepcopy(x['local_bars'])
        x['local_bars'][0]['high']+=1
    reject('window_identity_mismatch_failclosed',mismatched_local,True)
    reject('invalid_offset_failclosed',lambda x:x.update(offset=True),True)

    full=copy.deepcopy(f);full['profiles']=[x['structure'] for x in read(T/'limit_group_quality_20261023/result/preselection.json')]
    ledger=helper.build_foreign_role_ledger(**full)
    expected_inventory=dict(profile_count=687,ordinary_contacts_examined=2636,
        unstructured_profiles_preserved_without_annotation=14,association_count=646,matching_profiles=304,
        distinct_contacts=187,distinct_parents=45,associations_by_parent_scope={'within_working_window':134,'prewindow':512},
        refusals_by_reason={'foreign_role_not_known_by_contact_close_or_asof':24})
    check('all687_inventory_expected',all(ledger['inventory'][k]==v for k,v in expected_inventory.items()),ledger['inventory'])
    # Independent identity join. Every actual source proof is valid; only its
    # contact-time availability differs. No helper validation code is reused.
    expected=set();joins=defaultdict(list)
    for e in full['resolution']['events']:
        for c in e['suppressed_contacts']:joins[(c['index'],c['kind'])].append(e)
    def identity(pp,po,gi,kind,e):
        return (pp,po,gi,kind,e['origin_index'],e['origin_kind'],e['origin_price'],e['role'],e['known_index'],tuple(e['indices']))
    for p in full['profiles']:
        if not p:continue
        for c in p['events']:
            if not c.get('confirms_level') or c.get('entry_context_only'):continue
            gi=c['index']+152
            for e in joins[(gi,c['kind'])]:
                if e['known_index']<=gi:
                    expected.add(identity(p['price'],p['bsu_index']+152,gi,c['kind'],e))
    actual={(a['profile_price'],a['profile_full_origin_ordinal'],a['contact']['full_bar_ordinal'],a['contact']['kind'],
             a['owner']['full_parent_ordinal'],a['owner']['kind'],a['owner']['price'],a['event']['role'],
             a['event']['full_known_ordinal'],tuple(a['event']['full_bar_ordinals'])) for a in ledger['associations']}
    check('independent_all_owner_join_exact',actual==expected,dict(expected=len(expected),actual=len(actual),missing=len(expected-actual),extra=len(actual-expected)))
    counts=Counter((a['profile_price'],a['contact']['full_bar_ordinal'],a['contact']['kind']) for a in ledger['associations'])
    check('multiple_concurrent_owners_not_first_match_only',max(counts.values())>1,dict(max_owners=max(counts.values()),multi_owner_contacts=sum(v>1 for v in counts.values())))
    check('all_resolved_deferred_parent_proofs_preserved',{58,83,471,489,494} <= {a['owner']['full_parent_ordinal'] for a in ledger['associations']})
    check('all_native_H_and_L_contacts_supported',{a['contact']['kind'] for a in ledger['associations']}=={'H','L'})
    check('technical_origin_vs_confirmation_roles_explicit',{a['contact']['relation_to_technical_origin'] for a in ledger['associations']}=={'technical_origin','later_contact','earlier_or_opposite_contact'})
    check('all_foreign_roles_known_at_subject_close',all(a['event']['known_at_ms']<=a['contact']['closed_at_ms'] for a in ledger['associations']))
    check('all_parent_proofs_precede_foreign_event',all(a['owner']['full_known_ordinal']<a['event']['full_bar_ordinal'] for a in ledger['associations']))
    check('retained_subset_not_global_or_earliest_claim',ledger['scope']['conditional_prefix_evidence_using_current_retained_ledger'] is True and ledger['scope']['earliest_historical_engine_availability_claimed'] is False and ledger['scope']['source_scope_complete_for_all_foundation_types'] is False)
    artifacts=[HELPER,HISTORY,Path(__file__),OUT/'probe.py',OUT/'probe_results.json',
        T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json',
        T/'contact_62810_resume_20261026/priority_experiment/result/historical_PN_context.json',
        T/'limit_group_quality_20261023/result/preselection.json']
    report=dict(schema='independent_full_contact_ledger_controls_v1',all_checks_passed=all(c['passed'] for c in checks),
        check_count=len(checks),checks=checks,actual_inventory=ledger['inventory'],
        source_hashes={str(p.relative_to(ROOT)).replace('\\','/'):sha(p) for p in artifacts},
        scope='Saved full PN resolution/profiles; no PN or selector recomputation; initial probe_results are historical pre-guard failures, not final verdict.',
        no_candidate_or_runtime_edits=True)
    (OUT/'verification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(all_checks_passed=report['all_checks_passed'],check_count=len(checks),failed=[c for c in checks if not c['passed']]),ensure_ascii=False,indent=2))

if __name__=='__main__':main()
