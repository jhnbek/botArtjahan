"""Save the diagnostic continuation and exact unresolved author clarification."""
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')


def main():
    baseline = read(OUT / 'source_checkpoint/TRAINING_STATE.json')
    for name, digest in baseline['artifacts_sha256'].items():
        path = OUT / 'source_checkpoint' / name if name == 'NEXT_MODEL_TASKS.json' else T / name
        assert sha(path) == digest, name
    for name, digest in baseline['latest_continuation_code_sha256'].items():
        assert sha(ROOT / name) == digest, name
    observation = read(OUT / 'observation_verification.json')
    assert observation['cases'] == observation['causal_prefix_checks'] == observation['invalid_future_bar_checks'] == 404
    assert observation['independent_TR14_checks'] == 4040
    assert observation['script_sha256'] == sha(OUT / 'measure_context.py')
    for name, digest in observation['source_sha256'].items():
        assert sha(ROOT / name) == digest, name
    nearby = read(OUT / 'nearby_retest_review.json')
    assert nearby['all_checks_passed']
    for name, digest in nearby['source_sha256'].items():
        assert sha(ROOT / name) == digest, name
    # These independent records must exist before publication.
    source_review = read(OUT / 'd1_source_review.json')
    for source in source_review['source_manifest']:
        assert sha(ROOT / source['path']) == source['sha256'], source['path']
    independent = read(OUT / 'independent_observation_review.json')
    assert independent['all_checks_passed'] and not independent['blocking_findings']
    for name, digest in independent['source_sha256'].items():
        assert sha(ROOT / name) == digest, name
    model_sha = sha(T / 'unified_setup_candidate/model.json')
    assert model_sha == '519fe364caf607d4803540511b3f7afced20e41d925aeeb10cc3e16dc32013bd'
    now = datetime.now(timezone.utc).isoformat()
    prefix = OUT.name
    summary = dict(status='closed_D1_measurements_complete_author_PN_interpretation_pending',
        updated_utc=now, report=f'{prefix}/README.md',
        observations=f'{prefix}/daily_observations.json',
        verification=f'{prefix}/observation_verification.json',
        source_review=f'{prefix}/d1_source_review.json',
        independent_review=f'{prefix}/independent_observation_review.json',
        nearby_retest_review=f'{prefix}/nearby_retest_review.json',
        pending_questions=f'{prefix}/pending_author_questions.json',
        scenario_count=404, independent_scale_checks=4040,
        causal_prefix_checks=404, invalid_future_checks=404,
        prior_artifacts_preserved=len(baseline['artifacts_sha256']),
        prior_code_files_preserved=len(baseline['latest_continuation_code_sha256']),
        runtime_entry_function=baseline['candidate_progress']['runtime_entry_function'],
        runtime_changed=False, direction_votes_changed=False, labels_changed=False,
        weights_retrained=False, model_sha256=model_sha, profitability_recomputed=False,
        current_author_followup='Requests source of earlier PN wording; exact source shown; not a rule withdrawal.',
        full_strategy_validated=False, overall_goal_complete=False,
        next_focus='Clarify the PN premise in264; define the observable approach origin before replacing D1 reviews. Preserve H1 reversal context for185/307.')
    write(OUT / 'summary.json', summary)
    state = read(T / 'TRAINING_STATE.json')
    tasks = read(T / 'NEXT_MODEL_TASKS.json')
    question = deepcopy(read(OUT / 'pending_author_questions.json')['questions'][0])
    question['source'] = summary['pending_questions']
    for doc in (state, tasks):
        doc['updated_utc'] = now
        doc['latest_automatic_D1_context_diagnostic'] = deepcopy(summary)
        doc['overall_goal_complete'] = False
        pending = [q for q in doc.get('pending_author_rule_questions', []) if q.get('id') != question['id']]
        doc['pending_author_rule_questions'] = pending + [deepcopy(question)]
        doc['author_rule_questions_open'] = True
        focus = doc['current_work_focus']
        focus['latest_context_diagnostic'] = deepcopy(summary)
        focus['pending_author_question'] = deepcopy(question)
        focus['next_focus'] = summary['next_focus']
    state['previous_state_archive_before_D1_context_20261008'] = f'{prefix}/source_checkpoint/TRAINING_STATE.json'
    for task in tasks['tasks']:
        if task['id'] == 'resolve_model_errors':
            task['status'] = 'automatic195_complete_D1_context_definition_pending'
            task['latest_context_diagnostic'] = deepcopy(summary)
            task['pending_author_question'] = deepcopy(question)
            task['next_focus'] = summary['next_focus']
    write(T / 'NEXT_MODEL_TASKS.json', tasks)
    old_handoff = (OUT / 'source_checkpoint/TRAINING_HANDOFF.md').read_text(encoding='utf-8')
    intro = '''# Точка продолжения: уточнение автоматического D1-контекста, 8 октября 2026

После правила №195 проверены дневные измерения всех 404 подготовленных сценариев.
Отчёт: `_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training/automatic_d1_context_20261008/README.md`.
Автоматический торговый исполнитель остаётся прежним; новые предпосылки в код
не добавлялись. Модель, метки, прежние правила и срок 30 часов сохранены.

Открыт один вопрос по №264: прежняя авторская фраза «пн бар закрылся возле уровне
(20 апреля)» расходится с прежней общей формулой body >= 1.6 ATR: сохранённое тело
20 апреля 2026 составляет 0.7032 ATR. Автор ответил «где ты увидел что я такое написал?
я проверил и не нашел свой текст про пн бар». В ответ показаны две точные фразы
из его прежнего сообщения и `training/no_reaction_264_20261006/author_instruction.json`.
Этот ответ — запрос источника, не отмена оценки и не установление другого порога.
Не приписывать автору новую поправку. История вопроса — `pending_author_questions.json`
нового этапа. Дальнейшее уточнение нужно формулировать через этот конкретный бар.

№262: длина подхода зависит от начала: high 25 мая даёт 2.10 ATR до уровня,
close 25 мая — 1.55 ATR при одной сравнительной шкале. Не выбирать якорь ради
попадания в порог, не переносить H1-условие в D1-голос молча. Этот вопрос пока
автору не задавался. №185/307: ATR и исполнение вычисляются; отсутствие реакции
и опасный хвост ещё зависят от контекста. Не допустить, чтобы новый SHORT-голос
за D1-подход заблокировал подтверждённый последующий LONG №307.
Подробности и источники в новом отчёте.

Проверки измерений: 404 закрытых префикса, 404 испорченных будущих бара,
4040 сверок ATR. Это не пересчёт доходности и не проверка 404 новых торговых решений.
Отдельную работу по прилипанию не возобновлять. Общая цель остаётся незавершённой.

---

Ниже сохранена предыдущая точка продолжения.

'''
    (ROOT / 'TRAINING_HANDOFF.md').write_text(intro + old_handoff, encoding='utf-8')
    artifacts = dict(state['artifacts_sha256'])
    code = dict(state['latest_continuation_code_sha256'])
    for path in OUT.rglob('*'):
        if path.is_file() and '__pycache__' not in path.parts:
            artifacts[path.relative_to(T).as_posix()] = sha(path)
            if path.suffix == '.py':
                code[path.relative_to(ROOT).as_posix()] = sha(path)
    artifacts['NEXT_MODEL_TASKS.json'] = sha(T / 'NEXT_MODEL_TASKS.json')
    state['artifacts_sha256'] = artifacts
    state['latest_continuation_code_sha256'] = code
    write(T / 'TRAINING_STATE.json', state)
    print(json.dumps(dict(published=True, artifacts=len(artifacts), code_files=len(code),
                          new_runtime_rules=0, author_question_open=True)))


if __name__ == '__main__':
    main()
