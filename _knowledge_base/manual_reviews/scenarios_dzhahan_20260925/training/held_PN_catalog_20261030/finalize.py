"""Activate the verified research catalog only; retain all source/runtime guards."""
from datetime import datetime,timezone
from common import *

def main():
    assert not (OUT/'completion_report.json').exists()
    verification=read(OUT/'verification.json')
    mechanism=read(OUT/'mechanism_review/report.json')
    review=read(OUT/'integration_review.json')
    causal=read(OUT/'causal_review/report.json')
    assert verification['all_integration_checks_passed']
    assert mechanism['all_checks_passed'] and review['all_checks_passed']
    assert causal['all_checks_passed']
    for result in [verification,mechanism,review,causal]:assert_bindings(result.get('source_hashes',{}))
    for path in [OUT/'result',OUT/'prefix_replay/dec18',OUT/'prefix_replay/dec17']:
        public=read(path/'public_report.json')
        assert public['all_regression_checks_passed'];assert_bindings(public['source_hashes'])
    runtime=read(OUT/'runtime_before.json');protected=read(OUT/'protected_inputs.json')
    assert_bindings(runtime);assert_bindings(protected)
    sources=read(OUT/'candidate_before.json')
    after={p.relative_to(OUT/'candidate').as_posix():sha(p) for p in (OUT/'candidate').rglob('*.py')}
    assert {p for p,h in sources.items() if after.get(p)!=h}=={'engine/formation_catalog.py','engine/level_discovery.py'}
    assert set(after)-set(sources)=={'engine/held_PN_limit_group.py'}
    current=read(OUT/'result/public_report.json')
    assert current['working_count']==19 and current['raw_count']==687
    assert not read(OUT/'causal_credit_acceptance.json')['causal_credit_passed']
    now=datetime.now(timezone.utc).isoformat();stage=OUT.name
    progress=dict(id=stage,updated_utc=now,status='verified_generic_held_PN_catalog_active',
        report=f'{stage}/README.md',candidate=f'{stage}/candidate',result=f'{stage}/result',
        verification=f'{stage}/verification.json',mechanism_review=f'{stage}/mechanism_review/report.json',
        integration_review=f'{stage}/integration_review.json',
        temporal_group_85211_known_at_ms=1766016000000,held_PN_catalog_connected=True,
        current_working_count=19,current_raw_count=687,working_selection_changed=False,
        new_current_PN_proof_prices=current['new_PN_proof_prices'],
        v38_pass=True,source_roles_pass=True,historical_catalog_area_coverage_pass=True,
        causal_credit_passed=False,causal_prototype=f'{stage}/causal_review/prototype.py',
        causal_prototype_wired=False,causal_review=f'{stage}/causal_review/report.json',
        runtime194_unchanged=True,display_adapter_supports_new_PN_schema=False,
        pending_questions=[],all385_semantically_reviewed=False,
        model_retrained=False,profitability_recalculated=False,overall_goal_complete=False)
    next_actions=[
        dict(id='correct_Apr20_reaction_credit',status='bounded_native_partition_verified_generic_collateral_pending',
             task='Продолжить causal_review: проверить причинную атрибуцию поздних обычных касаний по существовавшим тогда границам, затем отдельной версией подключить и проверить все принятые/отвергнутые уровни. Сохранять обычные касания и отдельный residual; не объявлять mirror existence доказательством всей будущей реакции.',
             source=progress['causal_review'],active_gate=f'{stage}/causal_credit_acceptance.json'),
        dict(id='extend_catalog_display_PN_held_schema',status='pending',
             task='Добавить проверенное чтение нового типа доказательства в отдельный просмотрщик каталога и обновить manifest; сохранить запрет автоматического входа. Сейчас UI использует прежний проверенный архив.'),
        dict(id='continue_full_source_level_quality_review',status='in_progress',
             task='Продолжить смысловую сверку385 записей, сравнительную силу и перенос на другие истории;26 ранних БСУ/областей отказа остаются неустановленными. Спрашивать только новые конкретные неясности после проверки базы и сохранённых объяснений.')]
    save(OUT/'completion_report.json',progress);save(OUT/'next_actions.json',next_actions)
    save(OUT/'runtime_after.json',runtime)
    save(OUT/'questions.json',dict(pending=[],newly_asked=[],reason='Author explanations already sufficient for this bounded integration.'))
    note=(
        'BTC, 30 октября 2026: собственная лимитная группа подключена к общему каталогу.\n'
        f'Продолжение {stage}/README.md. Новый active research candidate/result: {stage}. '
        'Общий PN-chop перебор, без авторских цен/дат, на закрытии17декабря2025 находит группу '
        '24ноября/16–17декабря85211.1; днём раньше этой полной группы нет. На Dec18 также доказана109453.4 '
        '(11–12октября,2ноября); это геометрическое основание, не авторское одобрение рабочего уровня. '
        'Текущий701D1 прогон сохраняет все старые snapshotполя,687raw,19working,PNграф и прежние доказательства '
        'каталога; новый currentPNсертификат109453.4.54проверки механизма,3свежих публичных прогона,v38,роли '
        'и прежнее покрытие областей проходят. Новые группы не входят в скоринг/ближайшие уровни/ТВХ. '
        'Индексы корректно переносятся один раз; fullhistory используется только для проверки владельца PN. '
        'Апрельская ошибка ещё НЕ исправлена в active: gateFAIL. Отдельный causal_review нашёл реальную '
        'границу85150, известную до20апреля, и условный residual0.735920ATR<старых2.0; ordinarytouch/Dec1 '
        'сохраняются.22техническихпроверкиPASS, но причинная гипотеза не подключена и требует collateral '
        'проверки до общей интеграции.194runtimeфайла/модель прежние. UIкаталог по старому manifest: адаптер '
        'новойPNсхемы ещё не подключён. Следующее: причинная атрибуция поздних касаний, адаптер просмотра '
        'и дальнейшая полная сверка уровней. Вопросов автору пока нет; не повторять уже отвеченные. '
        'Все385записей,обучение,доходность и общая цель не завершены.\n')
    agents=ROOT/'AGENTS.md';text=agents.read_text(encoding='utf-8');first,rest=text.split('\n',1)
    agents.write_text(first+'\n\n'+note+'\n'+rest.lstrip('\n'),encoding='utf-8')
    handoff=ROOT/'TRAINING_HANDOFF.md';handoff.write_text(note+'\n'+handoff.read_text(encoding='utf-8'),encoding='utf-8')
    for name in ['TRAINING_STATE.json','NEXT_MODEL_TASKS.json']:
        path=T/name;state=read(path)
        state.update(updated_utc=now,overall_goal_complete=False,latest_held_PN_catalog_progress=progress,
            current_level_research_candidate=f'{stage}/candidate',current_level_experimental_candidate=f'{stage}/candidate',
            current_level_research_snapshot=f'{stage}/result/snapshot.json',
            current_level_working_selection=f'{stage}/result/working_selection.json',
            current_level_author_evaluation=f'{stage}/result/author_evaluation.json',
            current_level_source_typed_role_evaluation=f'{stage}/role_evaluation/report.json',
            current_level_catalog_author_coverage=f'{stage}/catalog_coverage.json',
            current_level_causal_credit_evaluation=f'{stage}/causal_credit_acceptance.json',
            current_level_causal_credit_expected_failure=True,
            current_level_pending_held_PN_group_prototype_wired=True,
            current_level_held_PN_group_catalog=f'{stage}/candidate/engine/held_PN_limit_group.py',
            current_level_held_PN_group_verification=f'{stage}/verification.json',
            current_level_pending_causal_credit_prototype=progress['causal_prototype'],
            current_level_pending_causal_credit_prototype_wired=False,
            current_level_v38_constraints_pass=True,current_level_native_satisfies_all_current_constraints=False,
            current_level_native_constraints_scope='v38, reviewed catalog areas and Dec17 temporal formation pass; Apr20 causal credit remains unresolved',
            current_level_selection_hypothesis_status='verified_extended_formation_catalog_research_active',
            current_level_catalog_display_is_latest_research_snapshot=False,
            current_level_catalog_display_PN_schema_supported=False,
            current_level_author_bar_review=f'{stage}/README.md',current_level_author_bar_questions=f'{stage}/questions.json',
            current_level_pending_author_question=None,current_level_pending_author_questions=[],
            current_next_action=next_actions[0]['task'],
            current_standing_instructions_sha256=sha(agents),current_handoff_sha256=sha(handoff))
        state['current_level_role_evaluator_arguments']={'--snapshot':f'{stage}/result/snapshot.json',
            '--preselection':f'{stage}/result/preselection.json',
            '--working-evaluation':f'{stage}/result/author_evaluation.json','--output-dir':'<new-stage>/role_evaluation'}
        state['current_level_causal_credit_evaluator_arguments']={'--snapshot':f'{stage}/result/snapshot.json',
            '--raw':f'{stage}/result/preselection.json','--output':'<new-stage>/causal_credit_acceptance.json'}
        ids={a['id'] for a in next_actions}|{'integrate_native_PN_chop_held_group_catalog'}
        old=[a for a in state.get('current_next_actions',[]) if a.get('id') not in ids]
        state['current_next_actions']=next_actions+[progress]+old
        for task in state.get('tasks',[]):
            if task.get('id')=='reanalyze_all_author_levels_ultra_with_primary_KB':
                task.update(status='in_progress_temporal_group_integrated_causal_strength_remaining',latest_progress=progress)
        save(path,state)
    save(OUT/'state_after_hashes.json',{rel(p):sha(p) for p in [agents,handoff,T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json',ROOT/'.gitignore']})
    assert_bindings(runtime);assert_bindings(protected)
    save(OUT/'manifest.json',{rel(p):sha(p) for p in sorted(OUT.rglob('*'))
         if p.is_file() and '__pycache__' not in p.parts and p.name!='manifest.json'})
    print('Verified research catalog activated; runtime194 unchanged; Apr20 remains unresolved.')

if __name__=='__main__':main()
