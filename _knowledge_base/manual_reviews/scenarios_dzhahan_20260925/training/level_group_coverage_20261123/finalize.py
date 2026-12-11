"""Save source coverage and historical gaps without changing the level engine."""
from common import *
from datetime import datetime, timezone


def main():
    assert not (OUT/'completion_report.json').exists()
    baseline=read(OUT/'baseline.json')
    validate(baseline['source_hashes'])
    validate(read(OUT/'frozen_baseline.json'))
    runtime=read(OUT/'runtime_before.json');validate(runtime)
    selected=read(OUT/'selected_source_review/report.json')
    catalog=read(OUT/'catalog_reader_review/report.json')
    coverage=read(OUT/'catalog_reader_review/current.json')
    source_group=read(OUT/'J0233_group_review/report.json')
    history=read(OUT/'selected_source_review/historical_availability_review.json')
    assert all(r['all_checks_passed'] for r in (selected,catalog,source_group,history))
    assert len(history['runs'])==2
    assert selected['scope']['selected_groups_semantically_reviewed']==18
    assert coverage['schema']=='source_bound_multi_schema_catalog_coverage_v2'
    assert coverage['evaluation_valid'] and coverage['represented_catalog_area_count']==16
    assert coverage['represented_working_area_count']==15 and coverage['missing_working_area_ids']==['M08']
    for report in (selected,catalog,coverage,source_group,history):
        validate(report['source_hashes'])
    for folder in ('catalog_reader_review','J0233_group_review'):
        manifest=read(OUT/folder/'artifact_manifest.json')
        for path,item in manifest.get('files',manifest).items():
            # Both agent manifests bind files relative to their own directory.
            digest=item['sha256'] if isinstance(item,dict) else item
            assert sha(OUT/folder/path)==digest, path
    historical_gaps=[]
    for date in ('2025-12-17','2025-12-25'):
        gate_path=OUT/'selected_source_review'/f'J0242_{date}.json'
        gate=read(gate_path);validate(gate['source_hashes'])
        assert gate['all_input_checks_passed'] and not gate['passes_current_review_gate']
        assert [r['price'] for r in gate['selected_historical_group_conflicts']]==[115749.0]
        historical_gaps.append({'as_of_UTC':date+'T00:00:00Z','report':rel(gate_path),
            'source_id':'LEVEL-J0242','selected_price':115749.0,'origin':'2025-10-12 H',
            'current_source_review_gate_pass':False,'new_author_question_required':False,
            'scope':'Same dated historical core; applicability and historical native quality must be reconciled. Not a price blacklist.'})
    availability=read(OUT/'historical_availability/report.json')
    assert availability['schema']=='J0233_closed_daily_level_availability_two_dates_v1'
    validate(availability['source_hashes'])
    assert len(availability['results'])==8 and not any(r['selected'] for r in availability['results'])
    assert {(r['as_of_UTC'],r['price']) for r in availability['results']}=={
        (date+'T00:00:00Z',price) for date in ('2025-12-17','2025-12-25')
        for price in (87460.0,87521.9,87533.7,87515.0)}
    gap_path=OUT/'selected_source_review/gap_review.json'
    gap=read(gap_path)
    assert gap['root_group_semantic_gap_remains'] is True
    assert gap['future_subject_reaction_used'] is False and gap['new_author_question_required'] is False
    for fact in ('reaction_episodes','native_admission_strength_score','strength_score','interaction_chopping'):
        assert gap['subject_native_facts_exact_across_earlier_and_current_asof']['115749.0'][fact] is True
    validate(gap['source_hashes'])
    stage=OUT.name;now=datetime.now(timezone.utc).isoformat()
    actions=[
        {'id':'reconcile_historical_J0242_selection','status':'remaining_known_source_conflict',
         'task':'Продолжить selected_source_review/gap_review.json: на закрытой истории17/25декабря выбран115749/High12октября с ядром J0242. Его реакция26октября→4ноября и собственные баллы одинаковы с текущим снимком; меняются соседние границы и маскирование подтверждения22мая более ранней опорой20января, отсутствующей в текущем рабочем окне. Проверить общий потребитель силы границ канала: ordinary маскированная сила против независимой силы группы, причинно доступной в каждом срезе. В отдельном кандидате проверить согласованное сравнение на обоих декабрьских срезах и полном наборе прежних требований; не удалять старый контекст и не переносить нынешний канал назад. Причины автора известны, нового вопроса нет. Сохранять historical FAIL до проверенного исправления; без ценового запрета и новых порогов.'},
        {'id':'expand_remaining_source_groups','status':'in_progress',
         'task':'Продолжать оставшиеся группы уровней и монеты по source_inventory.json и первичной базе. 385 единиц — 246 событий журнала,108 структурированных разборов,31 этап; это не385 уникальных уровней и не процент завершения. Проверенные18 выбранных линий не закрывают остальные группы.26 прежних удалений без доказанных даты/объекта остаются неопределёнными. Новые вопросы задавать по конкретным барам, если причина не найдена в сохранённых ответах.'},
        {'id':'J0233_further_scope_review','status':'bounded_availability_complete_broader_scope_remaining',
         'task':'J0233: четыре текущих представителя не выбраны; два проверенных декабрьских старта также не допускают эту группу. Условные LONG из прежнего прогона с заданной линией не считать сделками. Новый датированный мост — audit-only; учитывать дополнительный контакт21сентября2026 у87460 отдельно. Не переносить отказ на87680 или новую самостоятельную формацию. Эти два старта не доказывают отсутствие уровня на всех остальных часах/датах.'},
        {'id':'return_to_scenarios_training_and_returns','status':'deferred_until_level_quality_review',
         'task':'После уровня продолжить сохранённые сценарии, обучение с авторским ATR и оценку доходности. Текущий этап не меняет входы, торговую модель или статистику сделок.'}]
    progress={'id':stage,'updated_utc':now,'status':'source_audit_complete_historical_quality_gap_open',
        'report':f'{stage}/README.md','active_level_candidate':baseline['active_level_candidate'],
        'preference_source':baseline['preference_source'],'engine_changed':False,'model_retrained':False,
        'production_promoted':False,'profitability_recalculated':False,'new_numeric_rules':False,
        'current_selected_group_count':18,'current_selected_source_review_pass':True,
        'source_units_indexed':385,'source_units_are_distinct_levels':False,'all385_semantically_reviewed':False,
        'required_catalog_areas':16,'represented_catalog_areas':16,'represented_working_areas':15,
        'catalog_only_area_ids':['M08'],'catalog_reader_updated':True,'old_catalog_failures_preserved':True,
        'J0233_group_source_review_audit_only':True,'J0233_closed_daily_prefix_count':2,
        'J0233_selected_in_checked_prefixes':False,'historical_J0242_gaps':historical_gaps,
        'historical_all_author_constraints_pass':False,'runtime_file_count':len(runtime),'runtime_changed':[],
        'pending_author_questions':[],'overall_goal_complete':False}
    save(OUT/'completion_report.json',progress);save(OUT/'next_actions.json',actions)
    save(OUT/'questions.json',{'pending':[],'reason':'No missing author reason is required for the known J0242 gap; current18 source review found no new author question.'})
    summary=(f'BTC,23ноября2026: {stage} — продолжение именно уровней. '
        'Сверены авторские основания18 выбранных групп; новых вопросов по ним нет. '
        'Новый source-bound читатель каталога видит16/16 действующих авторских областей,15/16 в рабочем наборе; '
        'M08 остаётся только в каталоге, без разрешения входа. Старые FAIL читателя сохранены; это исправление проверки, не улучшение торговли. '
        'J0233/87521,9: датированный мост четырёх представителей проверен audit-only, отказ на87680 не переносится. '
        'Два свежих расчёта закрытой D1-истории17/25декабря2025 без заданной линии не выбирают эту группу; '
        'прежние условные LONG не считать сделками. Техническая причинность обоих прогонов PASS. '
        'Отдельный J0242-gate на ОБОИХ исторических срезах FAIL: выбран115749/High12октября2025 с теми же '
        'датированными июльскими контактами отвергнутой группы115738,1; новое самостоятельное основание не доказано. '
        'Текущие18 и их PASS не изменились; исторический FAIL не скрывать и не превращать в пожизненный ценовой запрет. '
        'Диагностика: собственная реакция115749 одинакова, меняются маскирование подтверждений соседней границы и рабочее окно. '
        'Следующее: selected_source_review/gap_review.json и next_actions.json — согласованность силы границ канала, затем остальные группы. '
        '385 записей инвентаризированы, но не все смыслово завершены;26 старых удалений без доказанного объекта остаются открыты. '
        f'Кандидат {BASE.name}/candidate и v44 прежние;194 торговых файла, модель и доходность не менялись.\n\n')
    agents=ROOT/'AGENTS.md';first,rest=agents.read_text(encoding='utf-8').split('\n',1)
    agents.write_text(first+'\n\n'+summary+rest.lstrip('\n'),encoding='utf-8')
    handoff=ROOT/'TRAINING_HANDOFF.md';handoff.write_text(summary+handoff.read_text(encoding='utf-8'),encoding='utf-8')
    for filename in ('TRAINING_STATE.json','NEXT_MODEL_TASKS.json'):
        path=T/filename;state=read(path)
        assert state['current_level_research_candidate']==baseline['active_level_candidate']
        required=state.get('current_level_required_evaluators',[])
        old_reader='formation_catalog_20261029/evaluate_catalog_coverage.py'
        new_reader=f'{stage}/catalog_reader_review/evaluate_catalog_coverage.py'
        required=[new_reader if item==old_reader else item for item in required]
        if new_reader not in required:required.append(new_reader)
        state.update(updated_utc=now,overall_goal_complete=False,
            latest_level_source_coverage_progress=progress,current_next_action=actions[0]['task'],
            current_next_actions=actions,current_level_source_inventory=f'{stage}/source_inventory.json',
            current_level_selected_source_review=f'{stage}/selected_source_review/report.json',
            current_level_historical_coverage_legacy_evaluator=old_reader,
            current_level_historical_coverage_evaluator=new_reader,
            current_level_historical_coverage_evaluator_working_directory=rel(T),
            current_level_historical_coverage_evaluator_arguments={'--snapshot':f'{BASE.name}/public_result/snapshot.json','--output':'<new-stage>/catalog_coverage.json'},
            current_level_historical_coverage_evaluation=f'{stage}/catalog_reader_review/current.json',
            current_level_catalog_author_coverage=f'{stage}/catalog_reader_review/current.json',
            current_level_required_evaluators=required,
            current_level_J0233_source_group_review=f'{stage}/J0233_group_review/report.json',
            current_level_J0233_source_group_required_gate=False,
            current_level_J0233_historical_availability=f'{stage}/historical_availability/report.json',
            current_level_historical_replay_review=f'{stage}/selected_source_review/historical_availability_review.json',
            current_level_historical_J0242_review=f'{stage}/selected_source_review/gap_review.json',
            current_level_historical_review_constraints_pass=False,
            current_level_historical_review_gaps=historical_gaps,
            current_level_current_vs_historical_constraint_scope='Current full snapshot v44 and3sourcegroups PASS remains unchanged. Two new historical prefixes are reproducible but FAIL J0242 source coverage; not eligible as fully author-reviewed historical selection.',
            current_level_pending_author_question=None,current_level_pending_author_questions=[],
            current_level_author_bar_questions=f'{stage}/questions.json',
            current_pending_author_level_review={'status':'no_pending_questions','questions':f'{stage}/questions.json','pending_ids':[],'independent_work_can_continue':True},
            current_standing_instructions_sha256=sha(agents),current_handoff_sha256=sha(handoff))
        for task in state.get('tasks',[]):
            if task.get('id') in ('reanalyze_all_author_levels_ultra_with_primary_KB',
                'causal_channel_accumulation_reaction_attribution','audit_independent_or_combined_level_foundations'):
                task.update(status='in_progress_remaining_source_groups',latest_progress=progress,
                    latest_report=f'{stage}/README.md',current_next_action=actions[0]['task'],
                    current_remaining_work=actions,pending_author_questions=[])
        save(path,state)
    validate(runtime);validate(read(OUT/'frozen_baseline.json'))
    save(OUT/'runtime_after.json',{p:sha(ROOT/p) for p in runtime})
    save(OUT/'state_after_hashes.json',{rel(p):sha(p) for p in
        [agents,handoff,T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json',ROOT/'.gitignore']})
    save(OUT/'manifest.json',{rel(p):sha(p) for p in OUT.rglob('*')
        if p.is_file() and p.name!='manifest.json' and '__pycache__' not in p.parts})
    print(json.dumps({'stage':stage,'saved':True,'current_selected':18,
        'catalog':16,'working_areas':15,'historical_J0242_pass':False,'runtime_changed':0},ensure_ascii=False))


if __name__=='__main__':main()
