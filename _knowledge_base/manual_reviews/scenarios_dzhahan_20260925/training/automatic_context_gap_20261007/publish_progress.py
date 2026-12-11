"""Save resumed-model diagnostics and the unresolved general-policy question."""
from copy import deepcopy
from datetime import datetime, timezone
import importlib.util
import json

import check_context_dependency as run

p, T, OUT, ROOT = run.p, run.T, run.OUT, run.ROOT


def main():
    verification = p.read(OUT/'verification.json')
    independent = p.read(OUT/'independent_verification.json')
    assert verification['all_checks_passed'] and independent['all_checks_passed']
    spec = importlib.util.spec_from_file_location('context_registry', T/'author_correction_kb_alignment_20261007/correction_context.py')
    context = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(context)
    evidence = {}
    for sid in (129,145,185,195,260,262,264,273,283,307):
        query = context.query(scenario=sid)
        refs = {}
        for key, item in query['focused_primary_knowledge_context'].items():
            source = item['context']
            text = (ROOT/source['path']).read_text(encoding='utf-8-sig').splitlines()
            assert p.digest(ROOT/source['path']) == source['sha256']
            fragments = []
            for window in source.get('windows', []):
                fragments.append(dict(start=window['start'], end=window['end'],
                                      text='\n'.join(text[window['start']-1:window['end']])))
            for excerpt in source.get('excerpts', []):
                start, end = max(1,excerpt['line']-2),min(len(text),excerpt['line']+2)
                fragments.append(dict(start=start,end=end,text='\n'.join(text[start-1:end])))
            refs[key] = dict(path=source['path'],sha256=source['sha256'],fragments=fragments,
                             referenced_by=item['referenced_by'])
        evidence[str(sid)] = dict(corrections=query['corrections'],primary_context=refs,
            instruction='Latest author scope controls; primary context is explanatory, not permission for a new threshold.')
    run.write('knowledge_context.json',evidence)
    question = dict(
        id='general_prior_ATR_chop_confirmation_zone_scope',status='awaiting_author_clarification',
        original_question='После длинного безоткатного подхода, распила и ATR, уже пройденного к закрытию D1, всегда ли после полного H1 дальше 0,3% ждать зону 0,2–0,3%?',
        author_response_to_first_wording='не понял твой вопрос. Опиши заново',
        author_has_not_confirmed_generalization=True,
        clarified_question='В других ситуациях, похожих на №195: если после закрепления часового бара цена дальше 0,3% от уровня, всегда ждём её возврата на расстояние 0,2–0,3% для входа? Например, при уровне 100 и закрытии бара на 101 ждём цену 100,20–100,30.',
        context='Существующие индивидуальные решения №129/195/283 сохраняются. Уточняется только применение к новым похожим ситуациям.',
        general_selector_enabled=False,
    )
    run.write('pending_author_question.json',question)
    summary = dict(
        updated_utc=datetime.now(timezone.utc).isoformat(),status='dependency_replay_complete_general_scope_question_pending',
        directory=OUT.name,report=f'{OUT.name}/README.md',verification=f'{OUT.name}/verification.json',
        independent_verification=f'{OUT.name}/independent_verification.json',
        source_context=f'{OUT.name}/knowledge_context.json',pending_question=f'{OUT.name}/pending_author_question.json',
        boundary_states=2433,prepared_scenarios=404,minute_observations=2880,
        current_correct_boundary_actions=34,without_manual_context_correct_boundary_actions=33,
        without_manual_context_wrong_direction_ids=[264],without_manual_context_lost_positive_ids=[262],
        without_explicit_policy_verified_wait_violation_ids=[129,195],
        scenario260_same_early_entry_without_review=True,
        scenario307_without_review_first_action='short',scenario307_without_review_first_utc='2025-04-20T03:30:00+00:00',
        scenario185_without_review_first_utc='2026-03-16T05:00:00+00:00',
        public_parity_checks=verification['exact_public_parity_checks'],independent_public_calls=independent['public_calls'],
        policy_geometry_scenario_ids=[103,129,195,283],
        runtime_modified=False,weights_retrained=False,candidate_promoted=False,labels_rewritten=False,
        profitability_recomputed=False,overall_goal_complete=False,
        next_step='Resolve general confirmation-zone scope, then implement a causal geometry-based selector as a separate candidate; preserve other entry families and original30h clock.',
        next_context_work=['D1 uninterrupted approach vote262','PN/no-reaction D1 context264','nearby-retest context185/307'],
        metrics_are_not_trade_success_or_blind_test=True,
    )
    run.write('summary.json',summary)
    state = p.read(T/'TRAINING_STATE.json')
    tasks = p.read(T/'NEXT_MODEL_TASKS.json')
    for doc in (state,tasks):
        doc['updated_utc'] = summary['updated_utc']
        doc['overall_goal_complete'] = False
        doc['latest_automatic_context_dependency_check'] = deepcopy(summary)
        doc['author_rule_questions_open'] = True
        previous_questions = [q for q in doc.get('pending_author_rule_questions',[]) if q.get('id')!=question['id']]
        doc['pending_author_rule_questions'] = [*previous_questions,deepcopy(question)]
        doc['current_work_focus']['next_focus'] = summary['next_step']
        doc['current_work_focus']['pending_author_question'] = deepcopy(question)
        doc['current_work_focus']['latest_context_dependency_report'] = summary['report']
    for task in tasks['tasks']:
        if task['id']=='resolve_model_errors':
            task['latest_context_dependency_check'] = summary['report']
            task['next_focus'] = summary['next_step']
            task['pending_author_question'] = deepcopy(question)
    state['previous_state_archive_before_automatic_context_dependency'] = f'{OUT.name}/source_checkpoint/TRAINING_STATE.json'
    (T/'NEXT_MODEL_TASKS.json').write_text(json.dumps(tasks,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    intro = '''# Текущая точка продолжения: автоматическое распознавание контекста

После сверки с базой продолжена основная модельная работа. Свежий прогон:
2433 состояния 404 сценариев и 2880 наблюдений M1 для №260/307/185.
Отчёт: `_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training/automatic_context_gap_20261007/README.md`.

Без ручных оценок контекста теряется LONG №262 и появляется SHORT №264;
в №307 первым возвращается ошибочный SHORT 03:30, а №185 запаздывает до05:00.
Ранний LONG №26006:01 сохраняется самостоятельно. Без явно заданного ожидания
зоны возвращаются запрещённые граничные входы №129/195. Поэтому следующий шаг —
автоматизация контекста и выбора режима входа, не повторное обучение тех же весов.

Автору задан вопрос об общем применении ожидания зоны в ситуациях, похожих на
№195. На первую формулировку автор ответил «не понял твой вопрос. Опиши заново»;
это НЕ подтверждение правила. Вопрос переформулирован через пример уровня100,
полного H1 с закрытием101 и ожидания100,20–100,30. Ответ пока ожидается.
Точные формулировки: `automatic_context_gap_20261007/pending_author_question.json`.
Не отменять подтверждённые частные решения и не включать обобщение без ответа.

Новый общий режим ещё не реализован. Торговый код, модель519fe364…, разметка,
прежние исправления и срок30ч сохранены. Перепроверка не является доходностью
или слепым тестом. Независимые86 прямых вызовов подтвердили сравнение.
Следом — распознавание предпосылок №262/264 и ближнего ретеста №185/307.
Отдельную тему прилипания не возобновлять; базу использовать по AGENTS.md.
Общая цель обучения остаётся незавершённой.

---

Ниже сохранена предыдущая точка продолжения.

'''
    (ROOT/'TRAINING_HANDOFF.md').write_text(intro+(OUT/'source_checkpoint/TRAINING_HANDOFF.md').read_text(encoding='utf-8'),encoding='utf-8')
    for path in sorted(OUT.rglob('*')):
        if path.is_file() and '__pycache__' not in path.parts:
            state['artifacts_sha256'][path.relative_to(T).as_posix()] = p.digest(path)
            if path.suffix=='.py':
                state['latest_continuation_code_sha256'][path.relative_to(ROOT).as_posix()] = p.digest(path)
    state['artifacts_sha256']['NEXT_MODEL_TASKS.json'] = p.digest(T/'NEXT_MODEL_TASKS.json')
    (T/'TRAINING_STATE.json').write_text(json.dumps(state,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(published=True,artifacts=len(state['artifacts_sha256']),code=len(state['latest_continuation_code_sha256']))))


if __name__=='__main__':
    main()
