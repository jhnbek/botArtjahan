"""Save a failed research learning stage without changing the active model."""
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
PREFIX = OUT.name + '/'


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf8')


def main():
    assert not (OUT / 'publication_verification.json').exists(), 'already_published'
    for name in ['TRAINING_STATE.json', 'NEXT_MODEL_TASKS.json']:
        assert sha(T / name) == sha(OUT / 'source_checkpoint' / name), 'concurrent_state_change'
    for name in ['AGENTS.md', 'TRAINING_HANDOFF.md']:
        assert sha(ROOT / name) == sha(OUT / 'source_checkpoint' / name), 'concurrent_document_change'
    manifest = read(T / 'level_revision_20261013/origin_manifest.json')
    for name, digest in manifest['protected_sha256'].items():
        assert sha(ROOT / name) == digest, name
    evaluation = read(OUT / 'full_area_holdout.json')
    shadow = read(OUT / 'spacing_shadow/comparison.json')
    labels = read(OUT / 'label_eligibility.json')
    fit = read(OUT / 'learning_evaluation.json')
    assert read(OUT / 'scorer_independent_review.json')['all_checks_passed']
    assert read(OUT / 'feature_corpus_v2.json')['exact_detector_replay_verified']
    assert 'Ran 11 tests' in (OUT / 'tests.log').read_text('utf8')
    assert (OUT / 'tests.log').read_text('utf8').strip().endswith('OK')
    assert len(evaluation['held_out_poison_checks']) == 4
    now = datetime.now(timezone.utc).isoformat()
    previous = read(T / 'NEXT_MODEL_TASKS.json')['current_next_actions']
    remaining = [
        dict(id='BTC_origin_learning_feature_and_admission_errors', status='research_model_failed_stronger_validation',
             task='Улучшить признаки самостоятельной опоры и исторических подтверждений; разделить предварительный допуск, выбор БСУ и финальное расстояние. 107432.6 остаётся потерянным. Не подбирать веса по уже просмотренной проверке и не объявлять одну область новым независимым рынком.'),
        dict(id='BTC_source_bound_pair_preferences', status='exact_pairs_prepared_not_fitted',
             task='Проверить перенос пяти точно привязанных предпочтений между БСУ. Десять сравнений с более широкой областью не равны десяти точным парам. Текущая модель обучена бинарным меткам, не этим парам.'),
        dict(id='BTC_learned_spacing_regressions', status='failed_not_promoted',
             task='Отдельный learned-spacing прогон восстанавливает 81787/120321, но теряет 74900/65782.7 и возвращает 103437.4/108988. Устранить общую причину без ручных ценовых исключений; действующий алгоритм не заменён.'),
    ] + previous
    summary = dict(
        status='research_origin_scorer_trained_validation_failed_not_promoted', updated_utc=now,
        report=PREFIX + 'README.md', additional_author_explanation_required_now=False,
        pending_author_questions=[], generated_candidate_count=853, feature_count=24,
        exact_source_facts=labels['deduplicated_fact_counts'], joined_training_origins=71,
        positive_training_origins=9, negative_training_origins=62, missing_generated_negative_origins=4,
        research_origin_model_trained=True, active_scenario_model_retrained=False,
        pairwise_preference_training_performed=False,
        source_preferences=read(OUT / 'source_preferences.json')['summary'],
        pair_preference_diagnostic=PREFIX + 'pair_preference_diagnostic.json',
        pair_preference_fit_consistency=dict(exact_pairs=5, evaluable=3, correct=3,
                                           independent_test=False, unavailable_endpoints=2),
        independent_followup_review=PREFIX + 'scorer_followup_review.json',
        initial_label_only_group_metrics=fit['grouped_label_held_out_metrics'],
        final_full_candidate_group_count=evaluation['components_with_labels'],
        final_group_metrics=evaluation['metrics'],
        within_fold_ordering=evaluation['within_fold_ordering'],
        comparison_is_explicit_author_pair_accuracy=False,
        spacing_shadow=dict(before=shadow['before'], after=shadow['after'],
            gained=[81787, 120321], lost=[74900, 65782.7],
            newly_returned_exact_rejections=[103437.4, 108988],
            same_chart_fit_replay=True, production_promoted=False),
        tests_passed=11, held_out_poison_checks=4,
        model_sha256=sha(OUT / 'origin_ranker.json'),
        production_promoted=False, independent_market_validation=False,
        profitability_evaluated=False, overall_accuracy_improvement_claimed=False,
        full_semantic_level_review_complete=False, overall_goal_complete=False,
        protected_files_verified=len(manifest['protected_sha256']),
        active_runtime_and_model_unchanged=True,
        remaining=remaining,
    )
    write(OUT / 'summary.json', summary)
    handoff = '''Текущая точка продолжения: обучение выбора опоры BTC, 14 октября 2026.

Этап: training/level_origin_learning_20261014/README.md и summary.json.
Дополнительных объяснений автора для продолжения сейчас не требуется.
Сохранён отдельный обученный прототип: 24 признака, 853 автономных кандидата,
71 точно привязанная опора (9 положительных / 62 отрицательные). Это бинарное
обучение решениям автора на одном графике, не попарное и не прогноз доходности.
Авторские цены, даты, тексты и прежние оценки не входят в вектор признаков.

Первоначальная проверка 17 групп только размеченных опор дала 7/9 и 55/62.
Итоговая более строгая проверка четырёх областей по всем 853 кандидатам:
6/9 положительных и 53/62 отрицательных. Внутри одной проверочной области
порядок положительных/отрицательных верен в 79,90% сравнений против 89,22%
по прежней оценке. Это 204 сравнения бинарных меток, не авторские парные разборы.
Четыре проверки отсутствия влияния проверочных меток/признаков на обучение
и 11 поведенческих тестов пройдены. Источники/привязки проверены отдельно.

Прогон только итогового выбора по расстоянию возвращает 81787/120321,
но теряет 74900/65782.7 и возвращает отвергнутые 103437.4/108988.
Точные отрицательные опоры в списке: 1 → 3. Поэтому прототип НЕ принят.
Ранний допуск и выбор исторической БСУ107432.6/117896.7 не решены этой заменой.
Рабочие модель, код, тесты и журнал автора неизменны; 308 SHA проверены.

Следующий шаг: улучшить представление опоры и её подтверждений, отдельно
проверить допуск/выбор БСУ/конкуренцию соседей. Подготовлены 20 сравнений,
10 с подтверждённой областью, из них 5 точных пар БСУ. Эти пары ещё не обучались.
Не превращать отказ от типа или отметки в запрет всей линии. Старую запись
S0004 с конфликтом марта/сентября исключили из новых меток, архив не меняли.
26 ранних удалений остаются неопределёнными. Дальше прежние спорные BTC-уровни
и полная смысловая сверка; задачи сценариев в deferred_scenario_next_actions.
Не запрашивать заново объяснение автора про 29 августа и 17 сентября.

Ниже сохранены предыдущие этапы передачи.

'''
    (ROOT / 'TRAINING_HANDOFF.md').write_text(handoff + (ROOT / 'TRAINING_HANDOFF.md').read_text('utf8'), 'utf8')
    note = '''

14 октября 2026, training/level_origin_learning_20261014/:
отдельный scorer обучен 71 точной опоре на одном графике BTC. Он не принят:
более строгая проверка четырёх областей и прогон финального расстояния выявили
регрессии. Не подменять её ранними 17 группами только размеченных опор.
Восстановление 81787/120321 не компенсирует потери 74900/65782.7 и возврат
103437.4/108988. Research-модель не является активным построением уровней.
Признаки относятся к закрытому снимку; на ранней дате нужен новый расчёт
по закрытому префиксу, а не перенос будущей истории. 10 source-bound сравнений
не равны 10 точным парам БСУ: точных 5, попарное обучение не выполнено.
Конфликт текста и технической привязки LEVEL-S0004 исключён из новых меток,
исторические отчёты не переписаны. Неопределённые удаления не отрицательные.
Повторного объяснения последних корректировок BTC сейчас не требуется.
'''
    (ROOT / 'AGENTS.md').write_text((ROOT / 'AGENTS.md').read_text('utf8') + note, 'utf8')
    for name in ['TRAINING_STATE.json', 'NEXT_MODEL_TASKS.json']:
        path = T / name
        data = read(path)
        data['updated_utc'] = now
        data['latest_BTC_origin_learning'] = summary
        data['current_work_focus'] = 'author_BTC_level_origin_learning'
        data['current_next_actions'] = remaining
        data['current_next_action'] = remaining[0]['task']
        data['previous_state_archive_before_BTC_origin_learning'] = PREFIX + 'source_checkpoint/' + name
        if name == 'TRAINING_STATE.json':
            data['overall_goal_complete'] = False
            data['current_standing_instructions_sha256'] = sha(ROOT / 'AGENTS.md')
            data['current_handoff_sha256'] = sha(ROOT / 'TRAINING_HANDOFF.md')
            data['latest_publication_gitignore_sha256'] = sha(ROOT / '.gitignore')
        else:
            task = next(t for t in data['tasks'] if t['id'] == 'reanalyze_all_author_levels_ultra_with_primary_KB')
            task['status'] = 'in_progress_origin_scorer_trained_but_validation_failed_not_promoted'
            task['latest_report'] = PREFIX + 'README.md'
            task['current_remaining_work'] = remaining
        assert data['deferred_scenario_next_actions'] == read(OUT / 'source_checkpoint' / name)['deferred_scenario_next_actions']
        write(path, data)
    for name, digest in manifest['protected_sha256'].items():
        assert sha(ROOT / name) == digest, name
    published = [ROOT / 'AGENTS.md', ROOT / 'TRAINING_HANDOFF.md', ROOT / '.gitignore',
                 T / 'TRAINING_STATE.json', T / 'NEXT_MODEL_TASKS.json', OUT / 'README.md', OUT / 'summary.json']
    write(OUT / 'publication_verification.json', dict(
        updated_utc=now, protected_files_verified=len(manifest['protected_sha256']),
        active_runtime_model_tests_journal_unchanged=True, deferred_scenario_tasks_unchanged=True,
        overall_goal_complete=False, production_promoted=False,
        published_sha256={p.relative_to(ROOT).as_posix(): sha(p) for p in published}))
    print('Saved failed research origin-learning stage. No active model or runtime changes.')


if __name__ == '__main__':
    main()
