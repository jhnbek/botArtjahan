"""Keep source coverage, formation proof and present entry/selection separate."""
from copy import deepcopy
from common import OUT, T, ROOT, BASE, PREFERENCES, read, save, sha, rel, assert_bindings

KB = ROOT/'knowledge/catalog/lectures/d2af887d151ae7ce0efdca090f3c9c1cdc71200e6afa760f64582f1b57e3fcdf/source_unit-0001.md'


def main():
    source = read(OUT/'source_review/report.json')
    coverage = read(OUT/'historical_coverage.json')
    proof = read(OUT/'mechanism_review/report.json')
    trace = read(OUT/'chop_trace.json')
    for report in [source, coverage, proof, trace]:
        assert_bindings(report['source_hashes'])
    assert source['all_checks_passed'] and proof['all_checks_passed'] and trace['all_checks_passed']
    assert coverage['missing_area_ids'] == ['M08']
    assert not proof['wired'] and not proof['active_candidate_changed']
    text = KB.read_text(encoding='utf-8')
    assert 'не значит, что уровня там нет' in text
    save(OUT/'knowledge_alignment.json', dict(
        source=rel(KB), source_sha256=sha(KB), line_start=197, line_end=221,
        source_statement='Распил не означает отсутствия уровня. Во время борьбы направление неясно; вход ожидает подтверждения/окончания распила.',
        implementation_consequence='Разделять существование подтверждённой группы уровня, её рабочую силу и допуск нового входа. Само наличие группы не снимает ограничения входа.',
        limit='Источник не задаёт новый допуск касания, 40-дневный порог, обязательную сильную единственную БСУ или безусловный допуск всех пилившихся уровней.',
        current_finding='Текущий unresolved_chopping требует обычный подтверждённый контакт после последней серии. У области 79423 такого D1-контакта нет; это отдельный вопрос consumer политики, не отмена авторской области.',
        change_applied_to_active_engine=False,
        source_hashes={rel(p):sha(p) for p in [KB, OUT/'chop_trace.json',
            BASE/'candidate/engine/level_selection.py', OUT/'summarize_findings.py']}))
    legacy = read(BASE/'result/author_evaluation.json')
    combined = deepcopy(legacy)
    combined.update(schema='v38_plus_all_historical_manual_coverage_evaluation_v1',
        v38_passes_all_author_constraints=legacy['passes_all_author_constraints'],
        historical_manual_area_coverage=coverage,
        passes_all_author_constraints=legacy['passes_all_author_constraints'] and coverage['all_author_areas_covered'],
        objective_complete=False,
        failure_scope='M08 accepted historical area lacks a selected verified source group; legacy v38 passes.',
        source_coverage_failure_does_not_authorize_trade_during_chop=True,
        source_hashes={rel(p):sha(p) for p in [BASE/'result/author_evaluation.json',
            OUT/'historical_coverage.json', OUT/'source_review/report.json', OUT/'summarize_findings.py']} )
    save(OUT/'combined_author_evaluation.json', combined)
    view = read(BASE/'author_reviewed_working_targets.json')
    view.update(schema='author_review_context_with_separate_unresolved_historical_areas_v2',
        pending_author_areas=[dict(id='M08', source_event_id='LEVEL-J0132',
            author_area_approx=79423, later_preference_id='P79423_77847',
            native_selected=False, exact_author_assigned_origin=None,
            observed_technical_quote=79423.5, observed_technical_date='2026-04-22',
            evidence=OUT.name+'/source_review/report.json',
            state='accepted_area_missing_from_native_working_selection',
            exact_observed_quote_is_not_mandatory_author_BSU=True)],
        original_selected_context_count=len(view['targets']),
        complete_historical_manual_coverage=False,
        historical_manual_source_area_count=coverage['historical_area_count'],
        current_historical_area_required_count=coverage['current_required_area_count'],
        historical_manual_represented_count=coverage['represented_area_count'],
        coverage=OUT.name+'/historical_coverage.json',
        source_hashes={rel(p):sha(p) for p in [BASE/'author_reviewed_working_targets.json',
            OUT/'source_review/report.json', OUT/'historical_coverage.json', PREFERENCES]})
    save(OUT/'author_reviewed_working_targets.json', view)
    snapshot = read(BASE/'result/snapshot.json')
    selected = {r['price'] for r in snapshot['selection_audit'] if r['decision']=='kept'}
    assert {88560.1, 107432.6, 117896.7, 81787.0, 58042.6, 94000.0} <= selected
    assert not selected & {89828.0, 120321.0, 59081.4, 119844.9}
    save(OUT/'task_reconciliation.json', dict(
        frozen_prior_list=OUT.name+'/source_checkpoint/NEXT_MODEL_TASKS.json',
        superseded_current_items=[
            dict(id='activate_LP_non_crossing_prebar_rule', status='completed_by_prior_stage',
                 evidence='LP_runtime_guard_20261014/README.md',
                 detail='Правило уже перенесено, признаки и модель ранее мигрированы. Это не новая работа этого этапа.'),
            dict(id='BTC_historical_foundation_causal_transfer', status='named_pair_resolved_general_work_open',
                 detail='107432.6 и117896.7 присутствуют; старые утверждения о потере этих опор не являются текущим результатом.'),
            dict(id='BTC_candidate_integration_regressions', status='old_restore120321_requirement_withdrawn',
                 detail='81787 сохранён;120321 автор удалил. Не восстанавливать ради старого списка задач.'),
            dict(id='BTC_58042_confirmed_near_contact', status='named_choice_resolved',
                 detail='58042.6 по25июня сохранён,59081.4 исключён.30июня не назначен новым подтверждением.'),
            dict(id='BTC_94000_competing_origin', status='current_presence_verified_general_roles_open',
                 detail='94000 сохранён; прежние опытыA/B/C не являются активным отбором.')],
        current_remaining_work=[
            dict(id='BTC_M08_delayed_foreign_chop_own_group', status='bounded_proof_verified_integration_remaining',
                 task='Подключить общий путь доказанной собственной группы под отложенным чужим распилом после проверки consumer clocks; не подавать авторские цены в discovery. Прототип не подключён.'),
            dict(id='BTC_M08_level_existence_vs_chop_entry', status='source_rule_found_consumer_fix_remaining',
                 task='Разделить каталог подтверждённых уровней и допуск входа при распиле. Авторская положительная область не требует немедленной торговой пригодности. Не отменять слабость/шум у63770 и остальных отвергнутых линий; не снимать unresolved_chop всем опорам.'),
            dict(id='BTC_full_historical_manual_coverage', status='required_gate_active_M08_uncovered',
                 task='Обязательна проверка всех19 исторических областей с актуальными отменами:15 представлены,3 сняты,1 не покрыта. Успехv38 не равен полноте; новый представитель требует сверки группы с источниками.'),
            dict(id='BTC_full_historical_rejection_lineage', status='remaining_typed_semantic_review',
                 task='Продолжать смысловой пересмотр385 записей и26 ранних удалений без восстановленной точной области. Новый аудит19 положительных областей не закрывает все отказы/все сценарии.'),
            dict(id='BTC_causal_origin_and_comparative_quality', status='remaining',
                 task='Проверять силу исходной опоры, отделять её реакцию от чужого пробоя и накопления; уточнять непонятные причины у автора. Сохранить отмену89828, выбор88560.1 и правило<1D1ATR. Не выдавать90025 за новое одобрение.'),
            dict(id='BTC_source_bound_learning_and_generalization', status='remaining_after_candidate_checks',
                 task='После интеграции прогнать все исходные профили, роли, текущие предпочтения и полный historical coverage; проверить перенос на другие истории/монеты и затем связь со сценариями и переобучение. Не оптимизировать по уже просмотренной проверке.')],
        source_hashes={rel(p):sha(p) for p in [BASE/'result/snapshot.json',
            T/'LP_runtime_guard_20261014/README.md', T/'LP_runtime_guard_20261014/activation_final.json',
            T/'LP_runtime_guard_20261014/final_verification.json', OUT/'source_review/report.json',
            OUT/'source_checkpoint/NEXT_MODEL_TASKS.json', OUT/'summarize_findings.py']}))
    save(OUT/'questions.json', dict(pending=[], new_questions_asked=0,
        reason='Положительная область79423 и предпочтение над77847 уже сохранены. Текущие препятствия технические; повторное одобрение области или88560 не требуется.'))
    print('Full historical coverage added; M08 remains open; no active engine or model change.')


if __name__ == '__main__':
    main()
