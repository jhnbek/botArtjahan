"""Save the explicit research verdict and verified display continuation."""
from datetime import datetime,timezone
from common import *


def main():
    assert not (OUT/'completion_report.json').exists()
    decision=read(OUT/'final_decision.json')
    trial=read(OUT/'trial_report.json')
    mechanism=read(OUT/'mechanism_review/report.json')
    independent=read(OUT/'independent_review/report.json')
    diagnosis=read(OUT/'mechanism_review/regression_diagnosis.json')
    display=read(OUT/'display_verification.json')
    display_tests=read(OUT/'display_review/report.json')
    promote=decision['promote_research_candidate']
    assert type(promote) is bool and decision['collateral_review_completed'] is True
    assert mechanism['all_checks_passed'] and display['all_checks_passed'] and display_tests['all_checks_passed']
    if promote:
        assert trial['all_required_trial_checks_passed'] and independent['all_checks_passed']
    assert diagnosis['all_checks_passed']
    if not promote:
        assert independent['promote_candidate'] is False and diagnosis['candidate_acceptable'] is False
    for report in (trial,mechanism,independent,diagnosis,display,display_tests):
        assert_bindings(report.get('source_hashes',{}))
    runtime=read(OUT/'runtime_before.json');protected=read(OUT/'protected_inputs.json')
    assert_bindings(runtime,ALLOWED_RUNTIME);assert_bindings(protected)
    runtime_after={p:sha(ROOT/p) for p in runtime}
    runtime_changes=[p for p,h in runtime.items() if runtime_after[p]!=h]
    assert set(runtime_changes)==ALLOWED_RUNTIME
    active=OUT if promote else BASE
    snapshot=read(active/'result/snapshot.json')
    assert read(OUT/'display_manifest.json')['snapshot']==dict(path=rel(active/'result/snapshot.json'),sha256=sha(active/'result/snapshot.json'))
    now=datetime.now(timezone.utc).isoformat();stage=OUT.name
    progress=dict(id=stage,updated_utc=now,
        status='verified_late_contact_research_active' if promote else 'late_contact_trial_not_promoted_display_updated',
        report=f'{stage}/README.md',trial=f'{stage}/trial_report.json',
        decision=f'{stage}/final_decision.json',independent_review=f'{stage}/independent_review/report.json',
        regression_diagnosis=f'{stage}/mechanism_review/regression_diagnosis.json',
        checks=dict(mechanism=len(mechanism['checks']),independent=len(independent['checks']),
                    diagnosis=len(diagnosis['checks']),display_tests=display_tests['tests']['count']),
        active_candidate=f'{active.name}/candidate',research_candidate_promoted=promote,
        current_working_count=len(snapshot['formation_catalog']['native_working_records']),
        current_proved_group_count=len(snapshot['formation_catalog']['proved_formation_records']),
        current_pending_count=len(snapshot['formation_catalog']['pending_candidates']),
        raw_count=687,collateral_summary=trial['collateral_summary'],
        trial_all_required_checks_passed=trial['all_required_trial_checks_passed'],
        causal_credit_active_fixed=promote,display_new_PN_schema_supported=True,
        display_manifest=f'{stage}/display_manifest.json',display_report=f'{stage}/display_verification.json',
        runtime_changed=runtime_changes,runtime_guard=f'{stage}/runtime_after.json',
        pending_questions=decision.get('pending_questions',[]),
        all385_semantically_reviewed=False,model_retrained=False,profitability_recalculated=False,
        production_strategy_promoted=False,overall_goal_complete=False)
    actions=decision['next_actions']
    save(OUT/'next_actions.json',actions)
    save(OUT/'questions.json',dict(pending=progress['pending_questions'],newly_asked=[],
        reason='Existing author corrections and primary knowledge checked before adding questions.'))
    save(OUT/'completion_report.json',progress);save(OUT/'runtime_after.json',runtime_after)
    note=decision['handoff_note'].strip()+'\n'
    agents=ROOT/'AGENTS.md';first,rest=agents.read_text(encoding='utf-8').split('\n',1)
    agents.write_text(first+'\n\n'+note+'\n'+rest.lstrip('\n'),encoding='utf-8')
    handoff=ROOT/'TRAINING_HANDOFF.md'
    handoff.write_text(note+'\n'+handoff.read_text(encoding='utf-8'),encoding='utf-8')
    for name in ('TRAINING_STATE.json','NEXT_MODEL_TASKS.json'):
        path=T/name;state=read(path)
        state.update(updated_utc=now,overall_goal_complete=False,
            latest_late_contact_attribution_progress=progress,
            current_level_latest_causal_trial=f'{stage}/trial_report.json',
            current_level_latest_causal_trial_decision=f'{stage}/final_decision.json',
            current_level_catalog_display_manifest=f'{stage}/display_manifest.json',
            current_level_catalog_display_report=f'{stage}/display_verification.json',
            current_level_catalog_display_PN_schema_supported=True,
            current_level_catalog_display_is_latest_research_snapshot=True,
            current_level_runtime_guard_baseline=f'{stage}/runtime_after.json',
            current_level_author_bar_review=f'{stage}/README.md',
            current_level_author_bar_questions=f'{stage}/questions.json',
            current_level_pending_author_questions=progress['pending_questions'],
            current_level_pending_author_question=progress['pending_questions'][0] if progress['pending_questions'] else None,
            current_next_action=actions[0]['task'],current_next_actions=actions,
            current_standing_instructions_sha256=sha(agents),current_handoff_sha256=sha(handoff))
        if promote:
            state.update(current_level_research_candidate=f'{stage}/candidate',
                current_level_experimental_candidate=f'{stage}/candidate',
                current_level_research_snapshot=f'{stage}/result/snapshot.json',
                current_level_working_selection=f'{stage}/result/working_selection.json',
                current_level_author_evaluation=f'{stage}/result/author_evaluation.json',
                current_level_source_typed_role_evaluation=f'{stage}/role_evaluation/report.json',
                current_level_catalog_author_coverage=f'{stage}/catalog_coverage.json',
                current_level_causal_credit_evaluation=f'{stage}/causal_credit_acceptance.json',
                current_level_causal_credit_expected_failure=False,
                current_level_pending_causal_credit_prototype=f'{stage}/candidate/engine/late_contact_attribution.py',
                current_level_pending_causal_credit_prototype_wired=True,
                current_level_v38_constraints_pass=True,
                current_level_native_satisfies_all_current_constraints=True,
                current_level_native_constraints_scope='Reviewed v38 labels, typed roles, catalog coverage and Apr20 causal credit; not all source records or generalization.',
                current_level_selection_hypothesis_status='verified_late_contact_attribution_research_active')
            state['current_level_role_evaluator_arguments']={'--snapshot':f'{stage}/result/snapshot.json',
                '--preselection':f'{stage}/result/preselection.json',
                '--working-evaluation':f'{stage}/result/author_evaluation.json','--output-dir':'<new-stage>/role_evaluation'}
            state['current_level_causal_credit_evaluator_arguments']={'--snapshot':f'{stage}/result/snapshot.json',
                '--raw':f'{stage}/result/preselection.json','--output':'<new-stage>/causal_credit_acceptance.json'}
        else:
            state.update(current_level_unaccepted_candidate=f'{stage}/candidate',
                current_level_unaccepted_working_selection=f'{stage}/result/working_selection.json',
                current_level_unaccepted_evaluation=f'{stage}/result/author_evaluation.json',
                current_level_unaccepted_candidate_review=f'{stage}/independent_review/report.json')
            rejected=state.setdefault('current_level_rejected_experiments',[])
            rejected.append(dict(candidate=f'{stage}/candidate',report=f'{stage}/final_decision.json',
                reason='A weak structural mirror can strip reaction from a stronger accepted level and restore a rejected neighbor.'))
        for task in state.get('tasks',[]):
            if task.get('id') in ('reanalyze_all_author_levels_ultra_with_primary_KB','audit_independent_or_combined_level_foundations'):
                task.update(status='in_progress_source_quality_review',latest_progress=progress,
                    latest_report=f'{stage}/README.md',current_next_action=actions[0]['task'],
                    current_remaining_work=actions,pending_author_questions=progress['pending_questions'])
        save(path,state)
    assert_bindings(runtime,ALLOWED_RUNTIME);assert_bindings(protected)
    save(OUT/'state_after_hashes.json',{rel(p):sha(p) for p in (agents,handoff,T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json',ROOT/'.gitignore')})
    save(OUT/'manifest.json',{rel(p):sha(p) for p in sorted(OUT.rglob('*'))
        if p.is_file() and '__pycache__' not in p.parts and p.name!='manifest.json'})
    print('Research promoted:',promote,'; verified display connected; old artifacts and strategy runtime preserved.')


if __name__=='__main__':main()
