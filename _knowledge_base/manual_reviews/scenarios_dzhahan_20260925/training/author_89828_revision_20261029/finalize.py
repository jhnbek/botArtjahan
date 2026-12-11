"""Persist the correction and honest native gap; leave the tested selector intact."""
from copy import deepcopy
from datetime import datetime,timezone
from common import OUT,T,ROOT,BASE,read,save,sha,rel,assert_bindings
from prepare import SOURCE_ID,EXACT_ID


def main():
    assert not (OUT/'completion_report.json').exists()
    reports=[OUT/'verification.json',OUT/'source_review/report.json',OUT/'mechanism_review/report.json']
    for path in reports:
        value=read(path)
        assert value['all_checks_passed'],path
        assert_bindings(value['source_hashes'])
    protected=read(OUT/'protected_inputs.json')
    runtime=read(OUT/'runtime_before.json')
    assert_bindings(protected)
    assert_bindings(runtime)
    evaluation=read(OUT/'native_author_evaluation_v37.json')
    save(OUT/'legacy_author_evaluation.json',evaluation['legacy_evaluation'])
    working=read(BASE/'result/working_selection.json')
    targets=[dict(price=r['price'],native_origin_time=r['bsu_time'],source='unchanged_native_review_context',
                  mandatory_exact_author_selection_not_inferred=True)
             for r in working['selection'] if r['price']!=90025.0]
    assert len(targets)==17
    anchor=read(OUT/'author_reply.json')['explicit_price_anchor']
    targets.append(dict(price=89828.0,source=SOURCE_ID,author_price_anchor=anchor,
                        native_selected=False,native_strength_score=None))
    save(OUT/'author_reviewed_working_targets.json',dict(
        schema='author_corrected_working_price_view_not_model_prediction_v1',
        targets=sorted(targets,key=lambda v:v['price']),target_count=18,
        replaced_author_price=90025.0,corrected_author_price=89828.0,
        derived_from_author_labels_not_model_output=True,runtime_input=False,
        does_not_make90025_universal_negative=True,
        source_hashes={rel(p):sha(p) for p in [BASE/'result/working_selection.json',
            OUT/'author_reply.json',OUT/'source_preferences_v37.json']}))
    save(OUT/'selection_coverage.json',dict(
        native_selected_count=18,previous_other_role_group_or_permission_count=17,
        outdated_author_price_still_native=90025.0,corrected_author_target_missing=89828.0,
        current_exact_target_failed=True,other_previous_selection_constraints_pass=True,
        price_and_origin_failures_refer_to_one_author_case=True,
        no_profitability_change_claimed=True,
        source_hashes={rel(p):sha(p) for p in [BASE/'result/working_selection.json',
            OUT/'native_author_evaluation_v37.json',OUT/'source_preferences_v37.json']}))
    now=datetime.now(timezone.utc).isoformat()
    message=(
        'Продолжение author_89828_revision_20261029. Автор прямо исправил текущую линию '
        '90 025 на 89 828 по High 11 ноября 2024. Сила объяснена лучшими отбоями от области, '
        'консолидацией 10–12 и последующим резким лонгом, а также крупным историческим ПН-баром. '
        'Январь 2026 для 10–12 определён по непосредственно предшествующему вопросу/графику; '
        'не выдавать месяц/год за дословную цитату. OHLC подтверждает High 89 828; диапазон '
        '9 560,2 / авторский ATR 3 527,8 = 2,71, критерий ПН по диапазону выполнен. '
        'Текущая разметка source_preferences_v37.json: старое обязательное 90 025 архивировано, '
        'теперь нужны точная цена 89 828 и её отдельная исходная опора High 11 ноября. '
        'J53/88 560,1 остаётся исключённым, его соперник — исправленная линия 89 828. '
        'Старые цитаты/J108/J149/J150/C05/C06 не переписаны; нового пожизненного запрета 90 025 нет. '
        'Январские/ноябрьские приближения не названы точными касаниями и не меняют native roles. '
        'Текущий алгоритм neighbor_structure_20261029/candidate/result сохранён: native 18, '
        'в нём ещё есть 90 025 и отсутствует 89 828. Новая проверка v37 честно НЕ проходит: '
        'один исправленный случай не выполнен по цене и исходному бару; прочие проверки сохранены. '
        'Роли 71 805/97 963 проходят, общий пункт working_constraints false относится только к новой цели. '
        'Два раздельных препятствия: historical PN High11Nov2024 pending из-за отсутствия позднего '
        'native ordinary confirmation, затем проекция 18-месячного окна исключает старые опоры. '
        'Нельзя решить это только увеличением окна, переносом BSU на Jan12 или незаметным ростом '
        'допусков. Следующее: отдельное историческое основание с точной full-history идентичностью '
        'и общее типизированное подтверждение области по консолидации/отбою, затем работа с соседями. '
        'Проверить конкурирующие старые ПН-опоры, часы доступности, разделение области и ordinary touch. '
        'author_reviewed_working_targets.json содержит 18 авторских ориентиров с заменой на 89 828; '
        'это НЕ результат исправленного алгоритма. Вопрос о приоритете закрыт, новых вопросов нет. '
        'Исправления 114 710/63 770 и правило <1 D1 ATR сохранены; runtime/модель прежние, '
        'переобучение и доходность на этом этапе не пересчитаны, общая задача открыта.')
    marker='BTC, 29 октября 2026: авторская цена исправлена на 89 828 от 11 ноября 2024.'
    for name in ['AGENTS.md','TRAINING_HANDOFF.md']:
        path=ROOT/name
        body=path.read_text(encoding='utf-8-sig')
        assert marker not in body
        if name=='AGENTS.md':
            title,rest=body.split('\n',1)
            body=title+'\n\n'+marker+'\n'+message+'\n\n'+rest.lstrip('\n')
        else:
            body=marker+'\n'+message+'\n\n'+body
        path.write_text(body,encoding='utf-8')
    progress=dict(id=OUT.name,updated_utc=now,
        status='author_price_and_origin_corrected_native_historical_recovery_remaining',
        report=OUT.name+'/README.md',preferences=OUT.name+'/source_preferences_v37.json',
        active_candidate=BASE.name+'/candidate',candidate_changed=False,
        author_price=89828.0,author_origin='2024-11-11 High',
        native_working_count=18,corrected_target_native_selected=False,
        all_current_author_constraints_pass=False,other_previous_constraints_pass=True,
        author_reviewed_view_is_model_output=False,pending_questions=[],
        production_promoted=False,model_retrained=False,profitability_recalculated=False,
        overall_goal_complete=False)
    next_steps=dict(
        status='remaining_general_historical_origin_and_area_confirmation',
        author_target=EXACT_ID,report=OUT.name+'/mechanism_review/report.json',
        steps=['Preserve exact old PN endpoint identity separately from local observation indices.',
            'Validate general nearby consolidation/rebound evidence independently of ordinary touches.',
            'Test competing historical quotes and all-owner/time guards before current working admission.',
            'Re-evaluate exact author price/origin, neighbouring selection and accepted role groups.'],
        new_threshold_or_fake_origin_not_authorized=True)
    for name in ['TRAINING_STATE.json','NEXT_MODEL_TASKS.json']:
        path=T/name
        state=read(path)
        assert state['current_level_research_candidate']==BASE.name+'/candidate'
        state.update(updated_utc=now,current_next_action=message,
            current_level_preference_source=progress['preferences'],
            current_level_combined_author_evaluation=OUT.name+'/native_author_evaluation_v37.json',
            current_level_author_evaluation=OUT.name+'/legacy_author_evaluation.json',
            current_level_native_satisfies_all_current_constraints=False,
            current_level_all_working_author_approved=False,
            current_author_reviewed_level_view=OUT.name+'/author_reviewed_working_targets.json',
            current_author_reviewed_level_view_source='author_corrected_targets_not_native_output',
            current_level_selected_author_coverage=OUT.name+'/selection_coverage.json',
            current_level_source_typed_role_evaluation=OUT.name+'/role_evaluation/report.json',
            current_level_historical_mirror_research=OUT.name+'/role_evaluation/97963_source_typed_roles.json',
            current_level_group_evaluation=OUT.name+'/role_evaluation/71805_source_group.json',
            current_level_role_evaluator_arguments={
                '--snapshot':BASE.name+'/result/snapshot.json',
                '--preselection':BASE.name+'/result/preselection.json',
                '--working-evaluation':OUT.name+'/native_author_evaluation_v37.json',
                '--output-dir':OUT.name+'/role_evaluation'},
            current_level_role_geometric_checks_pass=True,
            current_level_role_report_remaining_false_check='existing_author_working_constraints_pass',
            current_level_author_bar_review=progress['report'],
            current_level_author_bar_questions=OUT.name+'/questions.json',
            current_level_pending_author_question=None,current_level_pending_author_questions=[],
            current_pending_author_level_review=dict(status='all_current_questions_answered',
                questions=OUT.name+'/questions.json',pending_ids=[],independent_work_can_continue=True),
            current_level_neighbor88560_priority_reason_resolved=True,
            current_level_neighbor88560_automatic_priority_resolved=False,
            current_level_neighbor_relation_supervision=OUT.name+'/author_reply.json',
            current_level_neighbor_relation_sources=[OUT.name+'/author_reply.json',
                'author_neighbor_chop_20261029/author_reply.json',
                'author_neighbor_rejections_20261028/author_114710_both_neighbors.json'],
            current_level_historical_origin_recovery=next_steps,
            current_level_selection_hypothesis_status=progress['status'],
            latest_author89828_revision=progress,
            current_standing_instructions_sha256=sha(ROOT/'AGENTS.md'),
            current_handoff_sha256=sha(ROOT/'TRAINING_HANDOFF.md'),overall_goal_complete=False)
        state['current_next_actions']=[progress]+state.get('current_next_actions',[])
        for task in state.get('tasks',[]):
            if task.get('id') in ['reanalyze_all_author_levels_ultra_with_primary_KB',
                'audit_independent_or_combined_level_foundations','causal_channel_accumulation_reaction_attribution']:
                task.update(current_next_action=message,latest_report=progress['report'],
                    latest_research_progress=progress,pending_author_questions=[],
                    historical_origin_recovery=next_steps)
        save(path,state)
    path=ROOT/'.gitignore'
    content=path.read_text(encoding='utf-8')
    rule='!/'+rel(OUT)+'/**/*.py'
    if rule not in content:
        path.write_text(content.rstrip()+'\n'+rule+'\n',encoding='utf-8')
    assert_bindings(protected)
    assert_bindings(runtime)
    save(OUT/'completion_report.json',dict(
        source_revision_checks_passed=True,all_current_author_constraints_pass=False,progress=progress,
        protected_input_file_count=len(protected),runtime_unchanged_file_count=len(runtime),
        verified_report_hashes={rel(p):sha(p) for p in reports},
        current_state_hashes={rel(p):sha(p) for p in [ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',
            T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json']}))
    save(OUT/'manifest.json',{rel(p):sha(p) for p in sorted(OUT.rglob('*'))
        if p.is_file() and p.name!='manifest.json' and '__pycache__' not in p.parts})
    print('Author 89828 correction saved; current native gap explicit; no pending author questions.')


if __name__=='__main__':
    main()
