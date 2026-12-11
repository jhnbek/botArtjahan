"""Record a rejected bounded experiment, without promoting it or inventing an answer."""
from common import *
from datetime import datetime, timezone


def main():
    assert not (OUT / 'completion_report.json').exists(), 'Stage already finalized'
    baseline = read(OUT / 'baseline.json')
    validate(baseline['source_hashes'])
    for name in ('runtime_before.json', 'frozen_previous_stage.json', 'frozen_baseline.json'):
        validate(read(OUT / name))
    verification = read(OUT / 'experiments/candidate_own_compare/2025-12-17/verification.json')
    review = read(OUT / 'own_comparison_probe/experiment_review.json')
    reasons = read(OUT / 'own_comparison_probe/reason_change_review.json')
    source = read(OUT / 'source_review/report.json')
    pairs = read(OUT / 'channel_pair_probe/report.json')
    probe = read(OUT / 'own_comparison_probe/report.json')
    gate = read(OUT / 'own_comparison_probe/J0242_experiment.json')
    questions = read(OUT / 'questions.json')
    assert verification['all_checks_passed'] and review['all_technical_checks_passed']
    assert source['all_checks_passed'] and pairs['all_checks_passed'] and probe['all_checks_passed']
    assert gate['all_input_checks_passed'] and not gate['pass']
    assert not review['adoption_recommended'] and not review['all_checks_passed']
    assert reasons['all_checks_passed']
    assert review['working_count_before'] == review['working_count_after'] == 8
    assert review['added_selected_identities'] == review['removed_selected_identities'] == []
    assert len(questions['pending']) == 1 and questions['pending'][0]['answer'] is None
    question_id = questions['pending'][0]['id']
    now = datetime.now(timezone.utc).isoformat()
    stage = OUT.name
    next_text = (
        'Согласованное сравнение собственной силы проверено свежим расчётом на 17 декабря 2025: '
        '421 закрытый D1, 503 опоры, все 8 выбранных прежние, J0242 FAIL. Эксперимент не принят. '
        'Дождаться ответа на BTC_115749_REACTION_AFTER_OWN_CHOP_OCT2025: завершают ли пересечения '
        '27–28 октября прежнюю реакцию от касания 26 октября; падение до 4 ноября сейчас засчитывается '
        'тому касанию. До ответа правило завершения реакции не внедрять. Касания и подтверждения ЛП '
        'не удалять. После уточнения проверить отдельное общее исправление на двух декабрьских срезах '
        'и текущих принятых группах с прежними источниковыми и причинными проверками. '
        'Не повторять отказ от J0242, не вводить ценовой запрет, не менять ATR/ПН и численные пороги.'
    )
    next_actions = read(PREV / 'next_actions.json')
    next_actions[0] = dict(id='reconcile_historical_J0242_selection',
        status='awaiting_specific_reaction_clarification_independent_work_available',
        task=next_text, question_id=question_id, experiment=stage+'/own_comparison_probe/experiment_review.json')
    # Retain the remaining work, while resolving the inventory path outside this new folder.
    next_actions[1]['task'] = next_actions[1]['task'].replace('source_inventory.json', PREV.name+'/source_inventory.json')
    save(OUT / 'next_actions.json', next_actions)
    progress = dict(
        updated_utc=now, status='bounded_comparison_experiment_rejected_pending_reaction_clarification',
        report=stage+'/README.md', completion=stage+'/completion_report.json',
        source_review=stage+'/source_review/report.json', pair_probe=stage+'/channel_pair_probe/report.json',
        experiment=stage+'/experiments/candidate_own_compare/2025-12-17/verification.json',
        independent_review=stage+'/own_comparison_probe/experiment_review.json',
        reason_change_review=stage+'/own_comparison_probe/reason_change_review.json',
        historical_group_gate=stage+'/own_comparison_probe/J0242_experiment.json',
        questions=stage+'/questions.json', pending_ids=[question_id],
        active_candidate_changed=False, current_full_working_count=18,
        historical_working_count_before=8, historical_working_count_after=8,
        historical_J0242_pass=False, candidate_adopted=False,
        dependent_reaction_rule_implemented=False, runtime_changed=False,
        profitability_recomputed=False, all_source_groups_semantically_completed=False)
    pending = dict(status='asked_waiting_for_author', questions=stage+'/questions.json',
        pending_ids=[question_id], independent_work_can_continue=True)
    for filename in ('TRAINING_STATE.json', 'NEXT_MODEL_TASKS.json'):
        p = T / filename
        state = read(p)
        assert state['current_level_research_candidate'] == BASE.name+'/candidate'
        state['updated_utc'] = now
        state['latest_BTC_channel_boundary_strength_progress'] = progress
        state['current_next_action'] = next_text
        state['current_next_actions'] = next_actions
        state['current_pending_author_level_review'] = pending
        state['current_level_pending_author_question'] = question_id
        state['current_level_channel_comparison_experiment'] = progress
        state['current_level_historical_review_constraints_pass'] = False
        state['author_rule_questions_open'] = True
        state['pending_author_rule_questions'] = list(dict.fromkeys(
            state.get('pending_author_rule_questions', []) + [question_id]))
        state['overall_goal_complete'] = False
        state['previous_state_archive_before_channel_boundary_strength'] = stage+'/source_checkpoint/'+filename
        for task in state.get('tasks', []):
            if task.get('id') in (
                'reanalyze_all_author_levels_ultra_with_primary_KB',
                'causal_channel_accumulation_reaction_attribution',
                'audit_independent_or_combined_level_foundations'):
                task['latest_progress'] = progress
                task['current_next_action'] = next_text
                task['pending_author_questions'] = [question_id]
        save(p, state)
    note = (
        'BTC, 23 ноября 2026: channel_boundary_strength_20261123 — проверка силы границ канала завершена, '
        'эксперимент НЕ принят. На закрытой истории 17 декабря 2025 (421 D1 / 503 опоры) симметричная '
        'собственная оценка сохранила все 8 выбранных линий; J0242 / 115749 по-прежнему FAIL. '
        '11 проверок расчёта и 16 независимых технических проверок PASS не означают прохождение авторского отказа. '
        'Допустимой альтернативной пары границ, обеих сильнее этой линии по собственной оценке, не найдено. '
        'Источники сверены с первичной базой и сохранёнными ответами. Новый вопрос относится только к роли '
        'баров 26–28 октября 2025: прекращает ли распил прежнюю реакцию от касания 26 октября, которой '
        'сейчас засчитывается падение до 4 ноября. Отказ от J0242 не переоткрыт. Ответ ещё не получен; '
        'правило прекращения реакции не реализовано. Вопрос и реальные бары: questions.json и '
        'reaction_review/chart.png в этой папке. Следующее — next_actions.json. '
        'Дальнейшие полные прогоны этого же неудачного варианта не нужны. '
        'Активный исследовательский кандидат author_90422_rejection_20261123/candidate, v44 и текущие 18 '
        'сохранены. 194 торговых файла и модель неизменны; доходность не пересчитана. '
        '385 записей инвентаризированы, но не все группы смыслово завершены; 26 старых удалений '
        'без доказанного объекта остаются открыты.'
    )
    for filename in ('AGENTS.md', 'TRAINING_HANDOFF.md'):
        p = ROOT / filename
        old = p.read_text(encoding='utf-8-sig')
        if filename == 'AGENTS.md':
            first, rest = old.split('\n', 1)
            p.write_text(first+'\n\n'+note+'\n'+rest, encoding='utf-8')
        else:
            p.write_text(note+'\n\n'+old, encoding='utf-8')
    for filename in ('TRAINING_STATE.json', 'NEXT_MODEL_TASKS.json'):
        p = T / filename
        state = read(p)
        state['current_handoff_sha256'] = sha(ROOT/'TRAINING_HANDOFF.md')
        state['current_standing_instructions_sha256'] = sha(ROOT/'AGENTS.md')
        state['latest_publication_gitignore_sha256'] = sha(ROOT/'.gitignore')
        save(p, state)
    readme = '''# Проверка сравнения силы границ BTC

Симметричное сравнение собственной силы всех линий не устранило исторический выбор отвергнутой группы J0242 / 115 749. Эксперимент сохранён, но не принят. Рабочий исследовательский кандидат остаётся `../author_90422_rejection_20261123/candidate`; текущие 18 уровней не изменены.

Свежий расчёт на 17 декабря 2025 использовал 421 закрытый D1 и заново обнаружил 503 опоры без заданной цены уровня. Выбранные 8 идентичностей остались прежними. Геометрия, собственные баллы, исходные реакции и каталог совпали. 11 проверок расчёта и 16 независимых технических проверок прошли; отдельная проверка авторского отказа J0242 не пройдена. Это отрицательный эксперимент, не улучшение качества торговли.

Проверена и возможность другой пары границ: среди допустимых верхних границ ни одна не сильнее 115 749 по сравниваемому собственному баллу. Подмена пары не решает проблему. Отдельная проверка существующей поправки на предыдущий хвост также её не устраняет; эта диагностическая проба не является готовым универсальным ПН-адаптером.

У 18 уже отвергнутых опор изменились причины отказа. Отдельная проверка этих изменений прошла 12 проверок: исходные основания и их время сохранены. У 17 отказ происходит раньше по существующему условию слабости внутри канала; у 114 061,7 смена на отказ по расстоянию до 115 749 связана с уже известным J0242. Нового независимого технического дефекта здесь не обнаружено; сама проблема J0242 остаётся.

Остаётся вопрос по конкретным барам. Касанию 26 октября около 115 749 засчитывается падение до 4 ноября, хотя 27–28 октября линия снова пересекается барами и начинается распил. Вопрос автору: завершает ли этот распил прежнюю реакцию? Сам отказ от группы уже известен и не переоткрывается. Ответ пока не получен; нового правила завершения реакции нет. Физические касания и подтверждения ЛП не удалялись.

Материалы: [реальные бары](reaction_review/chart.png), [вопрос](questions.json), [первичная база и ответы автора](source_review/report.json), [проверка пар границ](channel_pair_probe/report.json), [независимая проверка расчёта](own_comparison_probe/experiment_review.json), [проверка J0242](own_comparison_probe/J0242_experiment.json), [дальнейшие задачи](next_actions.json).

Проверки источников: 14 выполнены. Предложенные 14 отрицательных контролей из источникового обзора не выдаются за исполненные тесты. Перенос на остальные даты, инструменты, все 385 единиц инвентаря и все удаления этим этапом не проверен. Повтор 25 декабря и полного текущего набора для заведомо не исправившего J0242 варианта не выполнялся. 26 старых удалений без доказанного объекта остаются открыты.

Торговые файлы, модели, настройки ATR/ПН, входы и доходность этим этапом не менялись. Проверки прошлых этапов и их FAIL сохранены. `candidate_own_compare` — только непринятый опыт; `candidate` — неизменная копия исходного исследовательского кода.
'''
    (OUT/'README.md').write_text(readme, encoding='utf-8')
    runtime = read(OUT/'runtime_before.json')
    validate(runtime)
    validate(read(OUT/'frozen_baseline.json'))
    validate(read(OUT/'frozen_previous_stage.json'))
    save(OUT/'runtime_after.json', {p:sha(ROOT/p) for p in runtime})
    root_paths = [ROOT/'AGENTS.md', ROOT/'TRAINING_HANDOFF.md', T/'TRAINING_STATE.json', T/'NEXT_MODEL_TASKS.json', ROOT/'.gitignore']
    save(OUT/'root_after.json', {rel(p):sha(p) for p in root_paths})
    completion = dict(progress, stage_recorded=True,
        technical_verification_passed=True, semantic_selection_contract_passed=False,
        all_checks_passed=False, runtime_files_unchanged=len(runtime),
        frozen_baseline_files_unchanged=len(read(OUT/'frozen_baseline.json')),
        frozen_previous_stage_files_unchanged=len(read(OUT/'frozen_previous_stage.json')),
        source_checks_executed=len(source['checks']),
        source_negative_controls_status='proposed_not_executed',
        runner_checks_executed=len(verification['checks']),
        independent_technical_checks_executed=len(review['technical_checks']),
        additional_dates_tested=False,
        no_response_is_not_confirmation=True,
        broader_inventory_semantically_complete=False)
    save(OUT/'completion_report.json', completion)
    save(OUT/'manifest.json', {rel(p):sha(p) for p in sorted(OUT.rglob('*'))
        if p.is_file() and p.name != 'manifest.json' and '__pycache__' not in p.parts and p.suffix != '.pyc'})
    print(json.dumps(dict(stage=stage, recorded=True, candidate_adopted=False,
        J0242_pass=False, runtime_unchanged=len(runtime), pending=[question_id]), ensure_ascii=False))


if __name__ == '__main__':
    main()
