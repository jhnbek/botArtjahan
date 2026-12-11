"""Checkpoint a bounded rejected hypothesis without changing the active model."""
from datetime import datetime, timezone
from common import *


def main():
    assert not (OUT / 'completion_report.json').exists(), 'Already finalized'
    reports = {
        'mechanism': OUT / 'mechanism_review/report.json',
        'eligibility': OUT / 'eligibility_review/report.json',
        'substitute116288': OUT / 'eligibility_review/substitute116288.json',
        'contrast74900': OUT / 'mechanism_review/contrast74900.json',
        'independent': OUT / 'independent_review/report.json',
    }
    checks = {}
    for name, path in reports.items():
        report = read(path)
        assert report['all_checks_passed'], name
        assert_bindings(report['source_hashes'])
        checks[name] = len(report['checks'])
    mechanism = read(reports['mechanism'])
    assert not mechanism['candidate_acceptable_for_promotion']
    assert mechanism['full701_run'] is False
    assert not (OUT / 'trial_report.json').exists()
    assert not (OUT / 'result/snapshot.json').exists()
    runtime = read(OUT / 'runtime_before.json')
    protected = read(OUT / 'protected_inputs.json')
    assert len(runtime) == 194
    assert_bindings(runtime)
    assert_bindings(protected)
    snapshot = read(BASE / 'result/snapshot.json')
    assert len(snapshot['formation_catalog']['native_working_records']) == 19
    question = dict(
        id='BTC_High_Mar17_2026_76053_vs_74900', status='asked_awaiting_author',
        question='BTC, дневные бары 2026 года. В вашем разборе выбран уровень 74 900 по максимуму 16 марта, '
                 'с подтверждением 29 апреля. Робот также видит линию 76 053,9 по верхнему хвосту 17 марта: '
                 'рядом с ней находятся максимум 14 апреля (76 010,3) и минимум 22 апреля (76 100). '
                 'Почему эту верхнюю линию стоит предпочесть или отвергнуть при сравнении с 74 900? '
                 'Отказ от отдельного уровня по минимуму 22 апреля уже сохранён; '
                 'сейчас уточняю именно опору 17 марта с её окружением.',
        asked_via='request_user_input_async',
        chart=f'{OUT.name}/bar_review/BTC_74900_76053_real_bars.png',
        evidence=f'{OUT.name}/mechanism_review/contrast74900.json',
        new_author_label_added=False,
        blocks_independent_technical_work=False)
    stage = OUT.name
    now = datetime.now(timezone.utc).isoformat()
    actions = [
        dict(id='verify_reaction_provenance_inside_boundary_qualification', status='remaining',
             task='Проверить происхождение самой реакции, используемой как независимое доказательство границы. '
                  'Конкретный контраст: 116288.2 получает силу роста 10–13 августа через уже известный117896.7, '
                  'затем используется для снятия сентябрьской реакции последнего. Fresh prefix292 и истинная '
                  'геометрия двух Low сохранены. Не превращать пересечение границы или арифметическое '
                  'разбиение пути в доказательство исключительной причинности; не запрещать группу и не '
                  'вводить цены/даты в алгоритм. Исправление должно обрабатывать зависимость доказательств '
                  'на закрытых срезах и сохранять чужие ограничения.',
             evidence=f'{stage}/eligibility_review/substitute116288.json'),
        dict(id='resolve_author_comparison_76053_vs_74900', status='awaiting_author_on_this_comparison_only',
             task='Получить объяснение сравнения High17марта2026/76053.9 с74900. Сохранённый отказ J172 '
                  'от Low22апреля76100 и J229 от Low17марта73323.9 не переносить на другую БСУ. '
                  'Ответ добавить в типизированную разметку с точным источником и затем проверять обобщение, '
                  'не делать runtime veto по цене. Независимые технические задачи продолжать.',
             evidence=f'{stage}/mechanism_review/contrast74900.json'),
        dict(id='review_independent_foundations_under_changed_reaction_credit', status='remaining',
             task='Сопоставить независимые основания и вклад общих движений у67307.3/74900/117896.7; '
                  '90025 не возвращать в обязательные авторские цели. У83755.3 собственное основание '
                  'проверять отдельно от отказа по сильному представителю. Не запрещать все хвосты ЛП: '
                  'в базе есть исключение длинного хвоста. Не расширять1ATR и не менять датуATR: '
                  'текущий разрыв83755.3–85211.1 равен1.062178ATR.'),
        dict(id='full_regression_after_bounded_contrasts', status='remaining_after_bounded_resolution',
             task='После устранения ограниченных конфликтов выполнить полный свежий701D1 прогон, '
                  'сравнить все687raw, ПН-граф, v38, роли, каталог и области, возвращающихся слабых соседей. '
                  'Не считать53 технических контроля авторским успехом. До этого активныйBASE сохраняется '
                  'с известной апрельской ошибкой.'),
        dict(id='continue_full_source_level_quality_review', status='in_progress',
             task='Продолжить смысловую сверку385 записей, включая26 ранних неустановленныхБСУ/областей. '
                  'M05 оценивать по именованным участникам области, а не обязательному совпадению однойцены. '
                  'Далее другие истории/монеты, связь со сценариями, обучение и доходность. '
                  'При новых несоответствиях спрашивать конкретные бары после чтения базы и прежнегоответа.'),
    ]
    note = (
        'BTC, 20 ноября 2026: ограниченная проверка силы конкурирующей границы завершена без принятия.\n'
        'Продолжение qualified_boundary_20261120/README.md. В исследовательской копии добавлена проверка '
        'независимой обычной реакции/группы на закрытом срезе до касания, с native PN/LP ограничениями; '
        '53 технических контроляPASS, восемь свежихPNсрезов, шесть потребителей. Апрельский вклад83774.3 '
        'снят, Dec1 и71805 сохранены, но затронуты67307.3/74900/90025/117896.7. Это collateralдиагностика, '
        'не требование сохранять любой старыйбалл. Прежние слабые конкуренты исключаются, однако поиск '
        'находит другие. У116288.2 доказательство силы само включает рост выше117896.7; fresh prefix292 '
        'подтверждает верхнийPN до10Aug, геометрия нижней пары действительна. Арифметика не доказывает '
        'исключительную причинность. Full701 не запускался, новыйsnapshot/workingselection не вычислен; '
        'candidate НЕ принят. Active held_PN_catalog_20261030,19working,2cataloggroups,88560.1 и все194 '
        'runtimeфайла прежние. Активная апрельская ошибка остаётся. Для83755 нет источника для blanketLPtailveto; '
        'текущий gap до85211=1.062178ATR, правило1ATR не расширять. Задан новый вопрос: High17Mar2026/76053.9 '
        'с контактами14/22Apr против74900; график и sourceконтраст сохранены. ОтказыJ172/J229 относятся к другим '
        'опорам, не переносить. Вопрос поAug9 не отправлен и не блокирует работу; старые ответы не повторять. '
        'Далее — происхождение квалифицирующей реакции, сравнение независимых оснований, затем полныйпрогон '
        'и остальной корпус. Все385 записей, переобучение и доходность не завершены.\n'
    )
    decision = dict(schema='bounded_boundary_quality_decision_v1',
        promote_research_candidate=False, full701_run=False,
        bounded_review_completed=True, full_collateral_review_completed=False,
        reason='Independent native ordinary evidence is not by itself comparative causal priority; '
               'a qualification witness can include the same unallocated breakout continuation.',
        active_candidate=f'{BASE.name}/candidate',
        active_snapshot=f'{BASE.name}/result/snapshot.json',
        pending_questions=[question], next_actions=actions, handoff_note=note)
    save(OUT / 'final_decision.json', decision)
    save(OUT / 'questions.json', dict(pending=[question], newly_asked=[question],
        not_asked=['Optional August low-pair question from substitute116288 report'],
        no_author_answer_assumed=True))
    save(OUT / 'next_actions.json', actions)
    progress = dict(id=stage, updated_utc=now, status='bounded_hypothesis_insufficient_not_promoted',
        report=f'{stage}/README.md', decision=f'{stage}/final_decision.json',
        trial=f'{stage}/mechanism_review/report.json',
        independent_review=f'{stage}/independent_review/report.json',
        evidence_reports={name:rel(path) for name,path in reports.items()}, checks=checks,
        active_candidate=f'{BASE.name}/candidate', research_candidate_promoted=False,
        bounded_subject_count=6, fresh_precontact_PN_prefixes=8,
        additional_fresh_provenance_PN_prefixes=1, full701_run=False,
        newly_computed_working_selection=False, current_working_count=19,
        current_proved_group_count=2, raw_count=687,
        affected_collateral_subjects=mechanism['affected_collateral_subjects'],
        causal_credit_active_fixed=False, runtime_changed=[],
        runtime_guard=f'{stage}/runtime_after.json', pending_questions=[question],
        all385_semantically_reviewed=False, model_retrained=False,
        profitability_recalculated=False, production_strategy_promoted=False,
        overall_goal_complete=False)
    save(OUT / 'completion_report.json', progress)
    save(OUT / 'runtime_after.json', runtime)
    agents = ROOT / 'AGENTS.md'
    first, rest = agents.read_text(encoding='utf-8').split('\n', 1)
    agents.write_text(first+'\n\n'+note+'\n'+rest.lstrip('\n'), encoding='utf-8')
    handoff = ROOT / 'TRAINING_HANDOFF.md'
    handoff.write_text(note+'\n'+handoff.read_text(encoding='utf-8'), encoding='utf-8')
    for name in ('TRAINING_STATE.json', 'NEXT_MODEL_TASKS.json'):
        path = T / name
        state = read(path)
        assert state['current_level_research_candidate'] == f'{BASE.name}/candidate'
        assert state['current_level_research_snapshot'] == f'{BASE.name}/result/snapshot.json'
        state.update(updated_utc=now, overall_goal_complete=False,
            latest_qualified_boundary_progress=progress,
            current_level_latest_causal_trial=f'{stage}/mechanism_review/report.json',
            current_level_latest_causal_trial_decision=f'{stage}/final_decision.json',
            current_level_latest_causal_trial_scope='bounded_six_consumers_no_full_snapshot',
            current_level_runtime_guard_baseline=f'{stage}/runtime_after.json',
            current_level_author_bar_review=f'{stage}/README.md',
            current_level_author_bar_questions=f'{stage}/questions.json',
            current_level_pending_author_questions=[question],
            current_level_pending_author_question=question,
            current_level_unaccepted_candidate=f'{stage}/candidate',
            current_level_unaccepted_working_selection=None,
            current_level_unaccepted_evaluation=None,
            current_level_unaccepted_candidate_review=f'{stage}/independent_review/report.json',
            current_next_action=actions[0]['task'], current_next_actions=actions,
            current_standing_instructions_sha256=sha(agents), current_handoff_sha256=sha(handoff))
        state.setdefault('current_level_rejected_experiments', []).append(dict(
            candidate=f'{stage}/candidate', report=f'{stage}/final_decision.json',
            scope='bounded_no_full701', reason=decision['reason']))
        for task in state.get('tasks', []):
            if task.get('id') in ('reanalyze_all_author_levels_ultra_with_primary_KB',
                                  'audit_independent_or_combined_level_foundations'):
                task.update(status='in_progress_source_quality_review', latest_progress=progress,
                    latest_report=f'{stage}/README.md', current_next_action=actions[0]['task'],
                    current_remaining_work=actions, pending_author_questions=[question])
        save(path, state)
    assert_bindings(runtime)
    assert_bindings(protected)
    save(OUT / 'state_after_hashes.json', {rel(path):sha(path) for path in
        [agents, handoff, T/'TRAINING_STATE.json', T/'NEXT_MODEL_TASKS.json', ROOT/'.gitignore']})
    save(OUT / 'manifest.json', {rel(path):sha(path) for path in sorted(OUT.rglob('*'))
        if path.is_file() and '__pycache__' not in path.parts and path.name != 'manifest.json'})
    print('Bounded research saved; active candidate and all 194 runtime files unchanged; one author question pending.')


if __name__ == '__main__':
    main()
