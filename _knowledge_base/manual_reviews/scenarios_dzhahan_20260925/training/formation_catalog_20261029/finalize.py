"""Activate the additive research catalog after regression and source checks."""
from copy import deepcopy
from datetime import datetime, timezone
from common import OUT,T,ROOT,BASE,ACTIVE,PREFERENCES,read,save,sha,rel,assert_bindings

def main():
    assert not (OUT/'completion_report.json').exists()
    reports=[OUT/'verification.json',OUT/'mechanism_review/report.json',
             OUT/'source_review/report.json',OUT/'source_review/catalog_coverage.json']
    for path in reports:
        report=read(path)
        assert report['all_checks_passed'],path
        assert_bindings(report['source_hashes'])
    public=read(OUT/'public_report.json')
    assert public['all_regression_checks_passed']
    assert_bindings(public['source_hashes'])
    for name in ['protected_inputs.json','runtime_before.json']:
        assert_bindings(read(OUT/name))
    coverage=read(OUT/'source_review/catalog_coverage.json')
    working=read(OUT/'working_coverage.json')
    assert_bindings(working['source_hashes'])
    assert coverage['all_author_areas_represented_in_catalog']
    assert coverage['missing_catalog_area_ids']==[] and coverage['missing_working_area_ids']==['M08']
    assert working['missing_area_ids']==['M08']
    evaluation=read(OUT/'result/author_evaluation.json')
    assert evaluation['passes_all_author_constraints']
    assert all(read(OUT/'role_evaluation/report.json')['checks'].values())
    save(OUT/'legacy_author_evaluation.json',evaluation['legacy_evaluation'])
    combined=deepcopy(evaluation)
    combined.update(schema='v38_and_reviewed_historical_catalog_coverage_v1',
        v38_passes_all_author_constraints=True,
        historical_catalog_coverage=coverage,
        current_working_area_coverage=working,
        passes_all_author_constraints=True,
        pass_scope='current_v38_and19_reviewed_manual_areas_with_supersessions_in_catalog; not all385 records or trade readiness',
        objective_complete=False, M08_current_trade_admission_authorized=False,
        historical_catalog_representation_does_not_require_immediate_trade_eligibility=True,
        source_hashes={rel(p):sha(p) for p in [OUT/'result/author_evaluation.json',
            OUT/'source_review/catalog_coverage.json',OUT/'working_coverage.json',OUT/'finalize.py']} )
    save(OUT/'combined_author_evaluation.json',combined)
    view=read(BASE/'author_reviewed_working_targets.json')
    pending=view.pop('pending_author_areas')
    assert len(pending)==1 and pending[0]['id']=='M08'
    area=pending[0]
    area.update(state='represented_in_separate_formation_catalog',native_selected=False,
        catalog_represented=True,entry_authorized=False,
        evidence=OUT.name+'/source_review/catalog_coverage.json',
        exact_observed_quote_is_not_mandatory_author_BSU=True)
    view.update(schema='author_context_with_separate_catalog_only_areas_v3',
        pending_author_areas=[],catalog_only_author_areas=[area],
        complete_historical_manual_coverage=True,
        historical_manual_represented_count=16,current_historical_area_required_count=16,
        native_working_count=19,catalog_only_proved_count=1,
        native_selection_crosscheck=OUT.name+'/verification.json',
        coverage=OUT.name+'/source_review/catalog_coverage.json',
        working_coverage=OUT.name+'/working_coverage.json',
        source_hashes={rel(p):sha(p) for p in [BASE/'author_reviewed_working_targets.json',
            OUT/'source_review/catalog_coverage.json',OUT/'verification.json',PREFERENCES]})
    save(OUT/'author_reviewed_working_targets.json',view)
    save(OUT/'questions.json',dict(pending=[],new_questions_asked=0,
        reason='Причина и источник M08 сохранены; техническая группа доказана. Новое одобрение цены или опоры автора не требуется.'))
    now=datetime.now(timezone.utc).isoformat()
    message=('Продолжение formation_catalog_20261029. В исследовательский snapshot подключён '
        'отдельный data-only/reference-only formation_catalog:19 ссылок на прежние рабочие '
        'линии,1 доказанная группа79423.5 и3 кандидата без доказательства. Общий producer '
        'перебирает delayed prior-origin chop события; авторские цены/даты не получает. '
        '320 событий→4 кандидата→1 группа. Свежий701D1 прогон сохраняет точь-в-точь все '
        'старые поля snapshot,687rawпрофилей,PNконтекст,19workingлиний и3nearbyвыхода. '
        'Всеv38 и проверки ролей проходят. Source-bound проверка всех19 исторических '
        'положительных областей:16 актуальных представлены вкаталоге,3 требования '
        'сняты автором. Врабочем подмножестве M08 по-прежнему отсутствует; это отдельная '
        'диагностика, не требование немедленно разрешить вход. Группа1–2февраля,22апреля '
        'и3мая известна после close3мая; Apr22 не назначен единственной авторскойБСУ. '
        'Собственный распил отмечен, entry_status=not_authorized_catalog_only. Доказательство '
        'не участвует вскоринге, каналах, выборе соседей/ближайшихграниц, таргетах или '
        'ТВХ. Каталог частичный: не все687raw объявлены действительными уровнями. '
        'Активный исследовательский candidate/result теперь formation_catalog_20261029; '
        'торговые runtime191файлов/модель прежние.88560.1 сохранён,89828 не возвращён. '
        'Отрисовка нового каталога в основном приложении и подключение к entryrouter '
        'ещё не выполнены; потребители snapshot.levels получают прежний список. '
        'Следующее: отдельный безопасный потребитель отображения, явная проверка '
        'готовности входа, затем дальнейшая смысловая сверка отказов/силы и перенос '
        'на другие истории/монеты. Все385записей, сравнение силы, обучение и доходность '
        'не объявлены завершёнными. Вопросов автору сейчас нет.')
    marker='BTC, 29 октября 2026: 79 423 восстановлен в отдельном каталоге без разрешения входа.'
    for name in ['AGENTS.md','TRAINING_HANDOFF.md']:
        path=ROOT/name
        text=path.read_text(encoding='utf-8-sig')
        assert marker not in text
        notice=marker+'\n'+message+'\n\n'
        if name=='AGENTS.md':
            title,rest=text.split('\n',1)
            text=title+'\n\n'+notice+rest.lstrip('\n')
        else:text=notice+text
        path.write_text(text,encoding='utf-8')
    progress=dict(id=OUT.name,updated_utc=now,status='verified_reference_catalog_connected_research_active',
        report=OUT.name+'/README.md',candidate=OUT.name+'/candidate',result=OUT.name+'/result',
        preferences=PREFERENCES.relative_to(T).as_posix(),verification=OUT.name+'/verification.json',
        catalog_coverage=OUT.name+'/source_review/catalog_coverage.json',
        working_coverage=OUT.name+'/working_coverage.json',working_count=19,nearby_count=3,
        proved_catalog_only_count=1,catalog_only_prices=[79423.5],pending_candidate_count=3,
        represented_historical_area_count=16,superseded_historical_area_count=3,
        v38_constraints_pass=True,known_typed_roles_pass=True,
        all_reviewed_historical_areas_represented_in_catalog=True,
        all_author_source_records_reviewed=False,catalog_complete_all_types=False,
        M08_working_selected=False,M08_entry_authorized=False,
        active_native_selection_behavior_changed=False,research_catalog_activated=True,
        renderer_connected=False,entry_router_connected=False,pending_questions=[],
        production_promoted=False,model_retrained=False,profitability_recalculated=False,overall_goal_complete=False)
    for name in ['TRAINING_STATE.json','NEXT_MODEL_TASKS.json']:
        path=T/name
        state=read(path)
        assert state['current_level_research_candidate']==ACTIVE.name+'/candidate'
        state.update(updated_utc=now,current_next_action=message,
            current_level_research_candidate=progress['candidate'],
            current_level_experimental_candidate=progress['candidate'],
            current_level_research_snapshot=OUT.name+'/result/snapshot.json',
            current_level_working_selection=OUT.name+'/result/working_selection.json',
            current_level_combined_author_evaluation=OUT.name+'/combined_author_evaluation.json',
            current_level_author_evaluation=OUT.name+'/legacy_author_evaluation.json',
            current_level_native_satisfies_all_current_constraints=True,
            current_level_native_constraints_scope=combined['pass_scope'],
            current_level_v38_constraints_pass=True,
            current_level_all_historical_manual_areas_covered=True,
            current_level_historical_area_coverage=progress['catalog_coverage'],
            current_level_catalog_author_coverage=progress['catalog_coverage'],
            current_level_selected_author_coverage=progress['working_coverage'],
            current_level_historical_coverage_evaluator=OUT.name+'/evaluate_catalog_coverage.py',
            current_level_historical_coverage_evaluator_arguments={
                '--snapshot':OUT.name+'/result/snapshot.json','--output':progress['catalog_coverage']},
            current_level_historical_coverage_expected_failure=[],
            current_level_historical_working_proxy_expected_missing=['M08'],
            current_level_unresolved_author_area_ids=[],
            current_level_pending_formation_prototype=None,
            current_level_pending_formation_prototype_wired=True,
            current_level_formation_connection_scope='reference_catalog_only_not_working_or_entry',
            current_level_formation_catalog_producer_connected=True,
            current_level_formation_catalog_renderer_connected=False,
            current_level_formation_catalog_entry_router_connected=False,
            current_level_catalog_trade_authority=False,
            current_level_all_working_author_approved=False,
            current_author_reviewed_level_view=OUT.name+'/author_reviewed_working_targets.json',
            current_author_reviewed_level_view_source='native_working_context_plus_source_verified_catalog_only_area',
            current_level_source_typed_role_evaluation=OUT.name+'/role_evaluation/report.json',
            current_level_historical_mirror_research=OUT.name+'/role_evaluation/97963_source_typed_roles.json',
            current_level_group_evaluation=OUT.name+'/role_evaluation/71805_source_group.json',
            current_level_role_evaluator_arguments={'--snapshot':OUT.name+'/result/snapshot.json',
                '--preselection':OUT.name+'/result/preselection.json',
                '--working-evaluation':OUT.name+'/result/author_evaluation.json','--output-dir':OUT.name+'/role_evaluation'},
            current_level_author_bar_review=progress['report'],
            current_level_author_bar_questions=OUT.name+'/questions.json',
            current_level_pending_author_question=None,current_level_pending_author_questions=[],
            current_pending_author_level_review=dict(status='no_pending_questions',
                questions=OUT.name+'/questions.json',pending_ids=[],independent_work_can_continue=True),
            current_level_selection_hypothesis_status=progress['status'],latest_formation_catalog_progress=progress,
            current_standing_instructions_sha256=sha(ROOT/'AGENTS.md'),
            current_handoff_sha256=sha(ROOT/'TRAINING_HANDOFF.md'),overall_goal_complete=False)
        state['current_level_required_evaluators']=[
            'remaining_strength_review_20261020/evaluate_working_targets.py',
            'foundation_roles_resume_20261023/evaluate_known_roles.py',OUT.name+'/evaluate_catalog_coverage.py']
        state['current_next_actions']=[progress]+state.get('current_next_actions',[])
        for task in state.get('tasks',[]):
            if task.get('id')=='reanalyze_all_author_levels_ultra_with_primary_KB':
                task['status']='in_progress_catalog_connected_quality_and_consumer_work_remaining'
                for item in task.get('current_remaining_work',[]):
                    if item['id']=='BTC_M08_delayed_foreign_chop_own_group':
                        item.update(status='completed_reference_catalog_only',completed_by=OUT.name,
                            task='Общий путь подключён только ккаталогу. Не добавлять доказательство вскоринг/рабочийотбор/ТВХ без отдельной проверки.')
                    elif item['id']=='BTC_M08_level_existence_vs_chop_entry':
                        item.update(status='catalog_split_implemented_display_and_entry_consumer_pending',
                            task='Каталог сохранён отдельно. Далее явное отображение с blocked/not-evaluated статусом и типизированная передача готовности входа; неиспользовать permissive defaults. Старыеworkingгейтысохранены.')
                    elif item['id']=='BTC_full_historical_manual_coverage':
                        item.update(status='reviewed19_catalog_coverage_pass_rejection_audit_remaining',
                            task='Новая проверкакаталога:16/16 актуальныхисторическихобластей;3отмены. Старыйworkingproxy15/16неравеношибкеметодики. Это не закрывает385записей/качество/ТВХ.')
            if task.get('id') in ['reanalyze_all_author_levels_ultra_with_primary_KB',
                'audit_independent_or_combined_level_foundations','causal_channel_accumulation_reaction_attribution']:
                task.update(current_next_action=message,latest_report=progress['report'],
                            latest_research_progress=progress,pending_author_questions=[])
        save(path,state)
    path=ROOT/'.gitignore'
    text=path.read_text(encoding='utf-8')
    rule='!/'+rel(OUT)+'/**/*.py'
    if rule not in text:path.write_text(text.rstrip()+'\n'+rule+'\n',encoding='utf-8')
    for name in ['protected_inputs.json','runtime_before.json']:
        assert_bindings(read(OUT/name))
    save(OUT/'completion_report.json',dict(all_required_checks_passed=True,progress=progress,
        runtime_unchanged_file_count=len(read(OUT/'runtime_before.json')),
        verified_report_hashes={rel(p):sha(p) for p in reports},
        state_hashes={rel(p):sha(p) for p in [ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',
            T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json']}))
    save(OUT/'manifest.json',{rel(p):sha(p) for p in sorted(OUT.rglob('*'))
        if p.is_file() and p.name!='manifest.json' and '__pycache__' not in p.parts})
    print('Research catalog activated; M08 represented separately; native trading selection unchanged.')

if __name__=='__main__':
    main()
