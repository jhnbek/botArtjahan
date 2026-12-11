"""Bind frozen source, cheap independent controls, and root's fresh public replay."""
import ast
import copy
import hashlib
import json
from pathlib import Path
from probe import T, OUT, ROOT, read

S=OUT.parent
BASE=T/'limit_group_quality_20261023'
J=T/'author_62810_accumulation_20261026/J53_review'

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(p):return p.relative_to(ROOT).as_posix()
def strip_context(value):
    if isinstance(value,dict):return {k:strip_context(v) for k,v in value.items() if k!='historical_foreign_contact_context'}
    if isinstance(value,list):return [strip_context(v) for v in value]
    return value

def main():
    controls=read(OUT/'verification.json'); public=read(S/'public_report.json'); source=read(J/'ledger_report.json')
    old_raw=read(BASE/'result/preselection.json'); raw=read(S/'result/preselection.json')
    old_snapshot=read(BASE/'result/snapshot.json'); snapshot=read(S/'result/snapshot.json')
    author=read(S/'result/author_evaluation.json')
    checks=[];bound={}
    def bind(p):bound[rel(p)]=sha(p)
    def check(name,ok,detail=None):checks.append(dict(name=name,passed=bool(ok),detail=detail))
    def source_bindings(name,report):
        failures=[p for p,h in report['source_hashes'].items() if not (ROOT/p).exists() or sha(ROOT/p)!=h]
        check(name,not failures,dict(binding_count=len(report['source_hashes']),mismatches=failures))
    source_bindings('independent_control_source_bindings_current',controls)
    source_bindings('source_ledger_report_bindings_current',source)
    source_bindings('fresh_public_bindings_current',public)
    check('independent60_controls_pass',controls['all_checks_passed'] and controls['check_count']==60)
    check('source29_controls_pass',source['all_checks_passed'] and all(source['checks'].values()))
    check('fresh_full_public_all_checks_pass',public['all_checks_passed'] and all(public['checks'].values()),public['checks'])
    check('whole_snapshot_unchanged_after_removing_only_added_context',strip_context(snapshot)==old_snapshot)
    check('all687_native_profiles_unchanged_after_removing_only_context',strip_context(raw)==old_raw and len(raw)==687)
    check('all687_native_audit_scores_decisions_unchanged',strip_context(snapshot['selection_audit'])==old_snapshot['selection_audit'])
    check('full_author_evaluation_pass_not_truncated_summary',author['passes_all_author_constraints'])
    check('fresh_full_PN_resolution_unchanged',read(S/'result/historical_PN_context.json')==read(BASE/'result/historical_PN_context.json'))
    check('full701_local549_closed_counts',snapshot['closed_D1_count']==701 and public['checks']['closed701_and_local549'])
    check('exact20_working_set_unchanged',public['working_before']==20 and public['working_after']==20 and not public['added_working'] and not public['removed_working'])
    check('candidate_helper_is_reviewed_frozen_proposal',(S/'candidate/engine/historical_foreign_contact_context.py').read_bytes()==(J/'ledger_proposal.py').read_bytes())
    changed=[];added=[];missing=[]
    for p in (S/'candidate').rglob('*.py'):
        before=BASE/'candidate'/p.relative_to(S/'candidate')
        if not before.exists():added.append(p.relative_to(S/'candidate').as_posix())
        elif p.read_bytes()!=before.read_bytes():changed.append(p.relative_to(S/'candidate').as_posix())
    for p in (BASE/'candidate').rglob('*.py'):
        if not (S/'candidate'/p.relative_to(BASE/'candidate')).exists():missing.append(p.relative_to(BASE/'candidate').as_posix())
    check('only_helper_plus_discovery_attachment_changed',changed==['engine/level_discovery.py'] and added==['engine/historical_foreign_contact_context.py'] and not missing,dict(changed=changed,added=added,missing=missing))
    # Exact source removal verifies the surrounding discovery/selection flow.
    before=(BASE/'candidate/engine/level_discovery.py').read_text(encoding='utf-8-sig')
    after=(S/'candidate/engine/level_discovery.py').read_text(encoding='utf-8-sig')
    begin=after.index('    # Preserve full-history owner context separately from native contact roles.')
    end=after.index('    if observation_audit is not None:',begin)
    check('discovery_delta_only_reviewed_attachment_block',after[:begin]+after[end:]==before)
    check('metadata_attached_before_native_selection',begin<after.index('select_working_levels(',begin))
    all_contexts=[p['structure']['historical_foreign_contact_context'] for p in raw if p.get('structure')]
    associations=[a for c in all_contexts for a in c['associations']]
    check('all673_structured_profiles_have_diagnostic_context',len(all_contexts)==673)
    check('native_inventory_matches_independent646',len(associations)==646 and len({a['profile_price'] for a in associations})==304 and sum(a['owner']['window_relation']=='prewindow' for a in associations)==512)
    target=next(p['structure']['historical_foreign_contact_context'] for p in raw if p['price']==88560.1)
    rows=[a for a in target['associations'] if a['contact']['full_bar_ordinal']==162 and a['owner']['full_parent_ordinal']==131]
    a=rows[0]
    check('actual_integrated_J53_parent_LP2_and_identity',len(rows)==1 and a['contact']['index']==10 and a['contact']['relation_to_technical_origin']=='technical_origin' and a['event']['full_bar_ordinals']==[161,162] and a['event']['full_known_ordinal']==162 and a['owner']['price']==85007.7)
    check('native_formation_availability_not_invented',all(a['contact']['historical_profile_availability_established'] is False for a in associations))
    check('all_associations_have_no_strength_veto_or_role_permission',all(a['ordinary_role_changed'] is False and a['strength_change_authorized'] is False and a['origin_veto_authorized'] is False for a in associations))
    # Inspect actual public serialization: all source ordinals retain their
    # original full-history values after the public API rebases local indices.
    serialized=[]
    def walk(x):
        if isinstance(x,dict):
            if x.get('association_role')=='ordinary_own_contact_with_separate_foreign_PN_context':serialized.append(x)
            for v in x.values():walk(v)
        elif isinstance(x,list):
            for v in x:walk(v)
    walk(snapshot)
    by_id={a['association_id']:a for a in associations}
    check('serialized_public_context_has_global_contact_and_preserved_ordinals',bool(serialized) and all(a['association_id'] in by_id and a['owner']==by_id[a['association_id']]['owner'] and a['event']==by_id[a['association_id']]['event'] and a['contact']['index']==a['contact']['full_bar_ordinal'] for a in serialized),dict(serialized_association_count=len(serialized)))
    checks_paths=[OUT/'verification.json',OUT/'verify.py',OUT/'probe.py',OUT/'probe_results.json',Path(__file__),
        J/'report.json',J/'ledger_report.json',J/'ledger_proposal.py',J/'ledger_inventory.json',J/'technical_origin_inventory.json',
        S/'public_report.json',S/'scope.json',S/'run_public.py',S/'context_inventory.json',
        S/'result/snapshot.json',S/'result/preselection.json',S/'result/author_evaluation.json',S/'result/working_selection.json',S/'result/historical_PN_context.json',
        BASE/'result/snapshot.json',BASE/'result/preselection.json',BASE/'result/historical_PN_context.json',
        S/'candidate/engine/historical_foreign_contact_context.py',S/'candidate/engine/level_discovery.py',S/'candidate/engine/level_history.py',
        T/'author_62810_accumulation_20261026/source_preferences_v34.json',T/'foreign_contact_scope_20261014/author_instruction.json']
    for p in checks_paths:bind(p)
    report=dict(schema='independent_full_contact_context_native_review_v1',all_checks_passed=all(c['passed'] for c in checks),
        check_count=len(checks),checks=checks,source_hashes=bound,
        recommendation='Accept this bounded research change as diagnostic metadata only, provided the frozen bindings remain current. No reaction-credit, origin-veto, working-selection or production change is authorized by the ledger.',
        review_scope=dict(saved_bars_and_profiles=True,source_proof_validation=True,independent_source_join=True,actual_integrated_serialization=True,
            independently_recomputed_full_PN=False,root_fresh_full_PN_replay_reviewed=True,full_source_coverage_claimed=False),
        J53=dict(profile_price=88560.1,full_contact_ordinal=162,contact_date='2025-04-02',parent_price=85007.7,
            full_parent_ordinal=131,full_parent_known_ordinal=132,LP2_full_ordinals=[161,162],foreign_role_known_at_ms=1743638400000,
            original_author_label='Existing exact J53 rejection; this metadata does not create, replace or generalize the author label.',
            causality='Parent proof precedes the LP2. Return-bar association is known at Apr3 00:00UTC; first-bar ownership is not backdated.',
            association_scope='The exact contact participates in foreign PN context while its existing own ordinary role is preserved.'),
        inventory=controls['actual_inventory'],
        initial_findings='Historical probe_results.json records the initial defensive proof failures. The frozen helper fixes them; verification.json is the final 60-control result. Resolved deferred-LP2 parents remain eligible after their recorded completion.',
        limitations=[
            'All owners means every exact eligible owner in the supplied current retained PN resolution, not every possible non-PN/manual/limit/mirror foundation.',
            'Conditional prefix proof validates saved clocks; it is not an independent replay of earliest historical engine discovery or profile availability.',
            'A foreign LP/chop association alone neither vetoes an independent own contact nor deducts or allocates reaction strength. J53 reaction attribution remains separate work.',
            'Full native behavior is unchanged: 687 candidates, 20 working lines, all working scores and v34 constraints. This does not resolve the rejected reaction-phase or priority experiments.',
            'Top-level invalid full-resolution/window inputs fail closed with ValueError; valid native malformed contact timestamps are recorded as refusals.',
            'No numerical threshold, trade outcome, price exception, ATR change, manual label transfer or mandatory continuous holding was introduced.'
        ],frozen_candidate_or_state_edited_by_reviewer=False,production_promoted=False,overall_goal_complete=False)
    (OUT/'review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(all_checks_passed=report['all_checks_passed'],checks=len(checks),failed=[c for c in checks if not c['passed']],sha256=sha(OUT/'review.json')),ensure_ascii=False,indent=2))

if __name__=='__main__':main()
