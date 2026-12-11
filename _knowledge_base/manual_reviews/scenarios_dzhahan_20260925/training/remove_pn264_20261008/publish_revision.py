"""Publish the author's PN withdrawal, retaining earlier checkpoints."""
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
PREFIX = OUT.name


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main():
    verification = read(OUT / 'verification.json')
    tests = read(OUT / 'tests_verification.json')
    independent = read(OUT / 'independent_review.json')
    assert verification['all_checks_passed']
    assert tests['exit_code'] == 0
    assert independent['all_checks_passed']
    for name, digest in tests['code_sha256'].items():
        assert sha(ROOT / name) == digest, name
    module = 'knowledge_bot/scenario_no_reaction_review.py'
    assert sha(ROOT / module) == verification['revised_module_sha256']
    for name, digest in verification['source_sha256'].items():
        assert sha(ROOT / name) == digest, name
    baseline = read(OUT / 'source_checkpoint/TRAINING_STATE.json')
    for name, digest in baseline['artifacts_sha256'].items():
        path = OUT / 'source_checkpoint' / name if name == 'NEXT_MODEL_TASKS.json' else T / name
        assert sha(path) == digest, name
    for name, digest in baseline['latest_continuation_code_sha256'].items():
        path = OUT / 'source_checkpoint/scenario_no_reaction_review.py' if name.replace('\\', '/') == module else ROOT / name
        assert sha(path) == digest, name
    model_sha = sha(T / 'unified_setup_candidate/model.json')
    assert model_sha == '519fe364caf607d4803540511b3f7afced20e41d925aeeb10cc3e16dc32013bd'
    now = datetime.now(timezone.utc).isoformat()
    context_inputs = {
        'intraday_accumulation_review': 'direction_accumulation_reviews_20261002/review_inputs.json',
        'direction_prerequisite_review': 'direction_false_breakout_262_20261005/direction_review_inputs.json',
        'no_reaction_review': f'{PREFIX}/review_inputs.json',
        'reverse_lp_atr_review': 'direction_entry_260_307_20261007/review_inputs.json',
        'h1_false_breakout_review': 'false_breakout_retest307_20261007/review_inputs.json'}
    for name in context_inputs.values():
        assert (T / name).is_file(), name
    summary = dict(status='author_PN264_withdrawal_implemented_and_verified', updated_utc=now,
        report=f'{PREFIX}/README.md', author_source=f'{PREFIX}/author_instruction.json',
        review_inputs=f'{PREFIX}/review_inputs.json', verification=f'{PREFIX}/verification.json',
        tests=f'{PREFIX}/tests_verification.json', independent_review=f'{PREFIX}/independent_review.json',
        author_text_verbatim='нету пн бара, убери.', scenario_id=264,
        previous_daily_counts=dict(long=2, short=2), current_daily_counts=dict(long=1, short=1),
        removed_prerequisites=['D1.paranormal_approach', 'D1.no_pullback_after_paranormal_approach'],
        remaining_daily_prerequisites=['D1.false_breakout', 'D1.prior_approach_close_near_level'],
        first_observed_entry=read(OUT / 'minute_replay.json')['signals'][0],
        boundary_states=verification['states'], scenario_count=verification['cases'],
        changed_boundary_actions=0, minute_observations=120, continuous_hourly_observations=31,
        original30h_deadline_preserved=True, runtime_entry_function=baseline['candidate_progress']['runtime_entry_function'],
        current_context_review_inputs=context_inputs, source_bound_H1_review_still_used=True,
        universal_PN_rule_changed=False, labels_changed=False, weights_retrained=False,
        model_sha256=model_sha, historical_sources_preserved=True, profitability_recomputed=False,
        author_PN_question_resolved=True, overall_goal_complete=False,
        next_focus='Continue source-backed automatic recognition of D1 approach262 and LP reaction/nearby-retest context185/307. Do not restore PN264 or reopen separate adhesion research.')
    write(OUT / 'summary.json', summary)
    write(OUT / 'evaluation_configuration.json', dict(runtime_entry_function=summary['runtime_entry_function'],
        entry_policy='auto_prior_ATR_chop_zone', model='unified_setup_candidate/model.json',
        current_context_review_inputs=context_inputs,
        label_view='automatic_confirmation_zone_20261007/training_states.jsonl',
        paths_relative_to_training=True, scenario264_schema='author_no_reaction_breakout_review_v2_without_PN'))
    state, tasks = read(T / 'TRAINING_STATE.json'), read(T / 'NEXT_MODEL_TASKS.json')
    for doc in (state, tasks):
        doc['updated_utc'] = now
        doc['overall_goal_complete'] = False
        doc['latest_author_PN264_withdrawal'] = deepcopy(summary)
        doc['current_context_review_inputs'] = deepcopy(context_inputs)
        doc.setdefault('previous_author_264_no_reaction_before_PN_withdrawal', deepcopy(doc['latest_author_264_no_reaction']))
        author = doc['latest_author_264_no_reaction']
        author['retained_H1_author_source'] = 'no_reaction_264_20261006/author_instruction.json'
        author.update(source=summary['author_source'], review_inputs=summary['review_inputs'],
                      daily_counts=dict(long=1, short=1), prior_PN_confirmed=False,
                      no_pullback_after_PN_confirmed=False, prior_close_near_level_confirmed=True,
                      latest_verification=summary['verification'])
        pending = [q for q in doc.get('pending_author_rule_questions', [])
                   if q.get('id') != 'daily_PN_interpretation_case264']
        doc['pending_author_rule_questions'] = pending
        doc['author_rule_questions_open'] = bool(pending)
        diagnostic = doc.get('latest_automatic_D1_context_diagnostic')
        if diagnostic:
            doc.setdefault('previous_D1_context_diagnostic_before_PN_withdrawal', deepcopy(diagnostic))
            diagnostic['status'] = 'diagnostic_complete_PN_question_resolved_by_author'
            diagnostic['pending_question_resolution'] = summary['author_source']
        focus = doc['current_work_focus']
        focus['pending_author_question'] = None
        focus['latest_author_resolution'] = deepcopy(summary)
        focus['latest_entry_repair'] = deepcopy(summary)
        focus['current_context_review_inputs'] = deepcopy(context_inputs)
        focus['next_focus'] = summary['next_focus']
        candidate = doc['candidate_progress']
        candidate['status'] = 'automatic195_and_PN264_correction_verified_context_detection_remaining'
        candidate['current_context_review_inputs'] = deepcopy(context_inputs)
        candidate['latest_author_context_override'] = summary['author_source']
        candidate['latest_entry_repair_report'] = summary['report']
        candidate['latest_PN264_withdrawal'] = deepcopy(summary)
        doc['latest_revision_focused_tests'] = dict(report=summary['tests'], test_count=97,
            exit_code=0, full_suite_rerun=False, source_log_available=False)
    state['previous_state_archive_before_PN264_withdrawal'] = f'{PREFIX}/source_checkpoint/TRAINING_STATE.json'
    for task in tasks['tasks']:
        if task['id'] == 'resolve_model_errors':
            task['status'] = 'automatic195_and_PN264_complete_remaining_context_detection'
            task['pending_author_question'] = None
            task['latest_author_resolution'] = deepcopy(summary)
            task['current_context_review_inputs'] = deepcopy(context_inputs)
            task['next_focus'] = summary['next_focus']
        if task['id'] in ('retrain_and_evaluate', 'verify_exact_execution'):
            task['current_context_review_inputs'] = deepcopy(context_inputs)
        if task['id'] == 'verify_exact_execution':
            task['latest_reviewed_264_replay'] = f'{PREFIX}/minute_replay.json'
    write(T / 'NEXT_MODEL_TASKS.json', tasks)
    old_handoff = (OUT / 'source_checkpoint/TRAINING_HANDOFF.md').read_text(encoding='utf-8')
    intro = '''# Точка продолжения: ПН в №264 снят автором, 8 октября 2026

Последний ответ: «нету пн бара, убери.» Вопрос о ПН 20 апреля в №264 закрыт.
Отчёт: `_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training/remove_pn264_20261008/README.md`.

Из текущей оценки удалены D1.paranormal_approach за SHORT и зависимый
D1.no_pullback_after_paranormal_approach за LONG. Остаются независимые ложный
пробой за SHORT и близкое закрытие предыдущего дня за LONG: счёт 1:1.
Новую предпосылку «нет отката после любого движения» вместо снятой не добавлять.
Общий критерий ПН и другие сценарии этой поправкой не отменены.

Текущий no_reaction_review брать из `training/remove_pn264_20261008/review_inputs.json`
относительно каталога сценариев. Полная таблица текущих входных оценок —
`current_context_review_inputs` в TRAINING_STATE.json и NEXT_MODEL_TASKS.json.
Старая v1 и её файлы оставлены только для воспроизведения истории №264.
Прежний реестр KB также хранит исходную оценку; эта новая авторская поправка
имеет над ней приоритет. Последующее H1-подтверждение не отменялось.

Проверены 2433 состояния 404 сценариев: торговые решения и сроки не изменились.
У №264 LONG сохранился 22 апреля 2026 в 02:11 UTC по 634,1; проверены 120 наблюдений
M1 и 31 граница H1 до исходных 30 часов. 97 тестов прошли, независимое ревью сохранено.
Модель 519fe364… и метки неизменны; доходность не пересчитывалась.

Исполнитель остаётся `knowledge_bot.scenario_automatic_confirmation_zone.predict_with_automatic_confirmation_zone`.
Далее — автоматизация подтверждённого контекста безоткатного D1-подхода №262
и реакции/ближнего ретеста №185/307. Не возобновлять отдельную тему прилипания.
Общая цель обучения остаётся незавершённой.

---

Ниже сохранена история. Вопрос о ПН из предыдущей точки уже решён выше.

'''
    (ROOT / 'TRAINING_HANDOFF.md').write_text(intro + old_handoff, encoding='utf-8')
    artifacts, code = dict(state['artifacts_sha256']), dict(state['latest_continuation_code_sha256'])
    for path in OUT.rglob('*'):
        if path.is_file() and '__pycache__' not in path.parts:
            artifacts[path.relative_to(T).as_posix()] = sha(path)
            if path.suffix == '.py':
                code[path.relative_to(ROOT).as_posix()] = sha(path)
    for name in list(code):
        if name.replace('\\', '/') == module:
            code[name] = sha(ROOT / module)
    code['tests/test_no_reaction_without_pn.py'] = sha(ROOT / 'tests/test_no_reaction_without_pn.py')
    artifacts['NEXT_MODEL_TASKS.json'] = sha(T / 'NEXT_MODEL_TASKS.json')
    state['artifacts_sha256'], state['latest_continuation_code_sha256'] = artifacts, code
    write(T / 'TRAINING_STATE.json', state)
    print(json.dumps(dict(published=True, artifacts=len(artifacts), code_files=len(code),
                          PN264_removed=True, author_question_resolved=True)))


if __name__ == '__main__':
    main()
