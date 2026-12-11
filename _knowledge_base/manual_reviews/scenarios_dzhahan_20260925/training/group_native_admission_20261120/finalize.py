"""Persist a fully replayed research candidate and its remaining review scope."""
from datetime import datetime,timezone
from common import *


def main():
    assert not (OUT/'completion_report.json').exists()
    verification=read(OUT/'public_result/verification.json')
    gates=read(OUT/'public_result/gate_summary.json')
    review=read(OUT/'public_result/final_review.json')
    assert verification['all_checks_passed'] and gates['all_required_checks_passed'] and review['all_checks_passed']
    for report in (verification,gates,review):assert_bindings(report['source_hashes'])
    runtime=read(OUT/'runtime_before.json');protected=read(OUT/'protected_inputs.json')
    assert_bindings(runtime);assert_bindings(protected)
    questions=read(OUT/'questions.json')
    pending=questions.get('pending',[])
    stage=OUT.name;now=datetime.now(timezone.utc).isoformat()
    progress=dict(id=stage,updated_utc=now,status='full_candidate_verified_new_group_quality_review_pending',
        report=f'{stage}/README.md',preferences=rel(PREFS),
        active_research_candidate=f'{ACTIVE.name}/candidate_confirmations',
        evaluated_candidate=f'{stage}/candidate_validated',evaluated_snapshot=f'{stage}/public_result/snapshot.json',
        candidate_promoted=False,closed_bars_supplied=701,candidates_replayed=687,
        full_PN_recomputed=True,raw_geometry_recomputed=True,
        own_strength_all687_unchanged=True,own_scores_all687_unchanged=True,
        trial_working_count=verification['working_count'],trial_added=verification['added'],trial_removed=verification['removed'],
        author_v42_pass=True,historical_J0242_gate_pass=True,exact81787_identity_gate_pass=True,
        causal_credit_gate_pass=True,typed_role_gate_pass=True,
        legacy_catalog_missing_area_ids=gates['legacy_catalog_missing_area_ids'],
        existing_alias_and_PN_schema_reconciliation_pass=True,
        newly_selected_91227_author_quality_confirmed=False,
        native_reaction_changes=review['changed_native_identities'],
        all_prior_contact_roles_and_independent_strength_preserved=True,
        explicit_price_date_rules_added=False,model_retrained=False,profitability_recalculated=False,
        runtime_file_count=len(runtime),runtime_changed=[],pending_author_questions=pending,
        all385_semantically_reviewed=False,overall_goal_complete=False)
    actions=[
        dict(id='resolve_new91227_group_quality_and_transition',status='in_progress',
            task='Сверить новую91227,7 (Low17Nov2025, зеркалоHigh29Nov2025, последующиеJanкасания) '
                 'с ответом автора и продолжить причинную проверку Jan23→Feb1. Не переносить '
                 'отказ90597 или соседней91158,8 на эту группу без доказательства. '
                 'Не приписывать весь спад послеJan29 её самостоятельной реакции.'),
        dict(id='retain_validated_two_route_fixes',status='verified_in_research_candidate',
            task='candidate_validated иpublic_result прошли свежий701D1/PN/687raw и6контрактов; '
                 'trial19линий,90597/J0242 исключены,81787сохранён. candidate_final — '
                 'первыйv2replay, где отдельно найден и исправленcacheinputguard; использоватьv3изcandidate_validated. '
                 'Активныйcandidate_confirmations пока прежний; не объявлятьtrialфинальноодобренным.'),
        dict(id='expand_source_group_review',status='remaining',
            task='Продолжить остальные исторические группы и монеты с исходными пояснениями автора. '
                 'v42 и один контрактJ0242 не равны семантической проверке всех385разборов. '
                 'КаталогM04/M05 сверять по уже подтверждённым aliases и PN-схеме; исходныйFAILне скрывать.'),
        dict(id='return_to_scenarios_training_and_returns',status='remaining',
            task='После качества уровней вернуться к оставшимся сценариям, обучению с авторскимATR '
                 'и проверке доходности. В этом этапе модели и торговый runtime не изменялись.')]
    save(OUT/'completion_report.json',progress);save(OUT/'next_actions.json',actions)
    summary=(f'BTC, 20 ноября 2026: {stage} — новый полный кандидат проверен, новая группа требует разбора.\n'
        f'См.{stage}/README.md; candidate_validated/public_result. Свежий701D1+PN и687raw: '
        'геометрия/ПН/каталог и всеown-strength/own-score прежние. Trial20→19: удалены90597 '
        'и115750/J0242, добавлена91227,7;81787 иостальныеконтролисохранены. v42/J0242/81787/'
        'April20/roles PASS; старыйcatalogreaderFAILM04/M05 сохранён и отдельно сверён по прежним '
        'aliases/PNschema. Качество каналов отделено от собственных касаний; историческая реакция '
        '90597 отделена после повторного пробоя более сильной границы с двумяpriorсрезами. '
        'Новыхчисловыхпорогов/ценовыхзапретов нет. Cache semantic inputguardv3 проверен; '
        'первыйcandidate_final/v2непринимать. 91227,7 ранее явноunknown, не переноситьотказ91158,8; '
        'реакцияJan23→Feb1 дополнительно проверяется, вопросавтора вquestions.json. '
        'Активный author_touch_entry_quality_20261120/candidate_confirmations пока прежний. '
        '194runtimeфайла прежние, модели/доходность не пересчитаны, все385семантическинепроверены.\n\n')
    agents=ROOT/'AGENTS.md';first,rest=agents.read_text(encoding='utf-8').split('\n',1)
    agents.write_text(first+'\n\n'+summary+rest.lstrip('\n'),encoding='utf-8')
    handoff=ROOT/'TRAINING_HANDOFF.md';handoff.write_text(summary+handoff.read_text(encoding='utf-8'),encoding='utf-8')
    for filename in ('TRAINING_STATE.json','NEXT_MODEL_TASKS.json'):
        path=T/filename;state=read(path)
        assert state['current_level_research_candidate']==f'{ACTIVE.name}/candidate_confirmations'
        state.update(updated_utc=now,overall_goal_complete=False,
            latest_BTC_group_native_admission_progress=progress,
            current_level_latest_evaluated_candidate=f'{stage}/candidate_validated',
            current_level_latest_evaluated_snapshot=f'{stage}/public_result/snapshot.json',
            current_level_latest_evaluated_gates=f'{stage}/public_result/gate_summary.json',
            current_level_latest_evaluated_candidate_promoted=False,
            current_next_action=actions[0]['task'],current_next_actions=actions,
            current_standing_instructions_sha256=sha(agents),current_handoff_sha256=sha(handoff),
            current_level_pending_author_question=pending[0] if pending else None,
            current_pending_author_level_review=dict(status='awaiting_author' if pending else 'no_pending_questions',
                questions=f'{stage}/questions.json',pending_ids=pending,independent_work_can_continue=True))
        for task in state.get('tasks',[]):
            if task.get('id') in ('reanalyze_all_author_levels_ultra_with_primary_KB',
                'causal_channel_accumulation_reaction_attribution','audit_independent_or_combined_level_foundations'):
                task.update(status='in_progress_new_group_quality_review',latest_progress=progress,
                    latest_report=f'{stage}/README.md',current_next_action=actions[0]['task'],
                    current_remaining_work=actions,pending_author_questions=pending)
        save(path,state)
    assert_bindings(runtime);assert_bindings(protected)
    save(OUT/'runtime_after.json',{p:sha(ROOT/p) for p in runtime})
    save(OUT/'state_after_hashes.json',{rel(p):sha(p) for p in
        [agents,handoff,T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json',ROOT/'.gitignore']})
    save(OUT/'manifest.json',{rel(p):sha(p) for p in OUT.rglob('*')
        if p.is_file() and p.name!='manifest.json' and '__pycache__' not in p.parts})
    print(json.dumps({k:v for k,v in progress.items() if k not in ('preferences',)},ensure_ascii=False),flush=True)


if __name__=='__main__':main()
