"""Save the completed bounded historical review after independent validation."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
PREVIOUS = T / 'author_Aug29_neighbor_20261127'


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rel(path):
    return path.relative_to(ROOT).as_posix()


def save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def validate(bindings, base=ROOT):
    for name, digest in bindings.items():
        assert sha(base / name) == digest, name


def prices(values):
    return ', '.join(f'{x:,.1f}'.replace(',', ' ').replace('.', ',') for x in values) or 'нет'


def main():
    assert not (OUT / 'completion_report.json').exists()
    for name in ('baseline', 'runtime_before', 'root_before'):
        validate(read(OUT / (name + '.json')))
    reports = {}
    for name in ('capture/verification_final.json', 'selection/baseline_verification.json',
                 'selection/summary.json', 'source_triage/report.json',
                 'local_entry_geometry/report.json', 'independent_result_review.json'):
        path = OUT / name
        report = read(path)
        assert report['all_checks_passed'], name
        validate(report.get('source_hashes', {}))
        validate(report.get('artifact_hashes', {}), path.parent)
        reports[name] = sha(path)
    review = read(OUT / 'independent_result_review.json')
    selection = read(OUT / 'selection/summary.json')
    followup = read(OUT / 'author_review_followup.json')
    validate(followup['source_hashes'])
    pending = followup['pending_author_questions']
    assert selection['J0242']['status'] == 'PASS'
    before, after = review['frames']['baseline'], review['frames']['trial']
    removed = [r[0] for r in review['removed_working']]
    added = [r[0] for r in review['added_working']]
    stamp = datetime.now(timezone.utc).isoformat()
    decision = dict(schema='Dec25_full_research_replay_completion_v1', updated_utc=stamp,
        bounded_stage_complete=True, overall_goal_complete=False,
        active_candidate='author_Aug29_neighbor_20261127/candidate',
        source_preferences='author_Aug29_neighbor_20261127/source_preferences_v47.json',
        as_of_ms=1766620800000, closed_D1_count=429, frames=review['frames'],
        removed_working=removed, added_working=added,
        baseline_full_snapshot_literal_exact=False,
        baseline_only_nonexact_field='breakout_attribution.late_ordinary_contacts.stats.PN_seconds',
        baseline_all_market_and_engine_evidence_exact=True,
        complete_fresh_discovery_PN_selection_and_public_tail=True,
        historical_helper_import_resolution_proven=False,
        historical_J0242_at_this_cutoff_pass=True,
        J0218_at_this_cutoff='not_applicable_dated_source_core_after_cutoff',
        historical_all_dates_or_groups_complete=False,
        current_working_count=19, current_selection_recomputed=False,
        conditional_local_114710_and_115583_preserved=True,
        local_LP_geometry_data_only=True, new_author_labels=False,
        all_author_constraints_passed=False,
        newly_selected_source_conflicts=followup['source_conflicts'],
        newly_selected_unresolved_reviews=followup['unresolved_reviews'],
        candidate_code_changed=False, runtime_changed=False, production_promoted=False,
        model_retrained=False, profitability_recalculated=False,
        pending_author_questions=pending, checked_reports=reports,
        collateral_review=OUT.name + '/author_review_followup.json')
    save(OUT / 'decision.json', decision)
    save(OUT / 'questions.json', dict(pending=pending, reason=followup['question_scope']))
    actions = read(PREVIOUS / 'next_actions.json')
    for action in actions:
        if action['id'] == 'historical_J0242':
            action.update(status='Dec25_full_public_replay_pass_broader_history_remaining',
                task='Dec25: восстановлены46параметров, baseline514raw и весь результат совпадают кроме одного времени исполнения PN_seconds. Fresh latest полный API проверен, J0242 PASS; результаты в Dec25_replay_20261127. Январь/Dec17 ранее проверены bounded suffix, это не полный прогон всех исторических дат. Происхождение исторического sys.modules не доказано; фактические новые зависимости захешированы.',
                report=OUT.name + '/README.md', parameter_provenance=OUT.name + '/capture/verification_final.json')
        if action['id'] == 'expand_remaining_source_groups':
            action['latest_bounded_review'] = OUT.name + '/source_triage/report.json'
        if action['id'] == 'Aug29_neighbor_broader_history_validation':
            action['additional_closed_prefix'] = OUT.name + '/selection/summary.json'
    actions.append(dict(id='local_LP_full_pattern_quality_consumer', status='geometry_complete_quality_policy_pending',
        task='Полная геометрия114710/116123 и LP2-контекст114061.7 сохранена с датами/ATR/предбаром/возвратом. Следующее — сверить этот диагностический признак с существующим сравнением силы и контекстом сценариев. Не заменять качество числомЛП; не переносить ownLP на raw-nativechop; не вводить числовое «очень хорошаяТВХ» без основания. Требуются дальнейшие контрасты и более широкая историческая проверка.',
        report=OUT.name + '/local_entry_geometry/report.json'))
    actions = followup['next_actions'] + actions
    save(OUT / 'next_actions.json', actions)
    text = f'''# BTC: полный расчёт на 25 декабря 2025

Проверены 429 закрытых D1, до 25 декабря 2025, 00:00 UTC. Старый расчёт воспроизведён полностью: 514 исходных кандидатов, 46 параметров, все записи отбора, итоговые объекты и каталог. Единственное несовпадение — длительность вычисления `breakout_attribution.late_ordinary_contacts.stats.PN_seconds`. Оно проверено отдельно; исходный строгий FAIL сохранён, никакие рыночные поля не исключались из сравнения.

| Этап | Старая версия | Исправленная версия |
| --- | ---: | ---: |
| Исходные кандидаты | {before['raw_count']} | {after['raw_count']} |
| Рабочий отбор | {before['working_count']} | {after['working_count']} |
| Публичный вывод возле текущей цены | {before['public_count']} | {after['public_count']} |

Из рабочего набора исключены: {prices(removed)}. Добавлены: {prices(added)}. Исходные кандидаты и публичный вывод — разные этапы; новые обнаруженные линии не объявлены автоматически подходящими для торговли.

Исправленная версия прошла настоящий полный вызов API: поиск, расчёт ПН, собственные и нативные доказательства, отбор и итоговый каталог. Старые входные кандидаты не подставлялись. Авторский отказ J0242 проверен существующим оценщиком. J0218 не применяли к этой дате: его конкретные опорные бары ещё не наступили. Январские подтверждения 88 560,1 назад не переносились.

Параметры восстановлены повторным вычислением. Действительные зависимости и их байты зафиксированы; точное воспроизведение не доказывает, какие импорты находились в памяти при историческом запуске.

Параллельно сохранена условная локальная роль 114 710 и 115 583 на трёх ранее проверенных срезах. Причина раннего отсева может ссылаться на соседа, позднее исключённого другим фильтром: это последовательность отбора, не достаточное основание автоматически возвращать локальный уровень в основной набор.

Подготовлена полная геометрия ЛП 114 710/116 123 и контрольных двухбарных паттернов. Прокол, возврат, предшествующий бар, авторский ATR и момент доступности разделены. Следующее дневное закрытие не названо результатом сделки. Качество не сведено к количеству ЛП; собственный ЛП 116 123 от 27 октября сохранён отдельно от нативного распила. Таблица — [patterns.csv](local_entry_geometry/patterns.csv).

Текущие 19 рабочих уровней, код исследовательского кандидата, торговый runtime и модели не менялись. Доходность не пересчитывалась. Общая работа с уровнями продолжается; новых вопросов к автору нет.

Итог: [decision.json](decision.json). Полный расчёт: [selection/summary.json](selection/summary.json). Независимая проверка: [independent_result_review.json](independent_result_review.json). Продолжение: [next_actions.json](next_actions.json).
'''
    text = text.replace('Общая работа с уровнями продолжается; новых вопросов к автору нет.',
                        'Общая работа с уровнями продолжается. Вопросы и оставшиеся конфликты перечислены ниже.')
    text += '\n' + followup['readme_note'] + '\n'
    (OUT / 'README.md').write_text(text, encoding='utf-8')
    note = (f'BTC, {OUT.name}: полный Dec25 replay429D1. Baseline514raw/46params и все рыночные/engine поля exact; '
        f'единственное исключение PN_seconds — время исполнения, исходный strict FAIL сохранён. Latest fresh API '
        f'{before["raw_count"]}→{after["raw_count"]}raw,{before["working_count"]}→{after["working_count"]}working, '
        f'J0242 PASS. Новые кандидаты не равны допущенным рабочим уровням. J0218 dated core ещё в будущем. '
        f'Параметры regenerated; historical imports не доказаны, actual sources bound. Current19/candidate/runtime/model прежние. '
        f'Локальные114710/115583 не потеряны; отдельная геометрияLP не является качественной меткой или сделкой. '
        f'Новый исторический набор НЕ прошёл все авторские ограничения: см. author_review_followup.json. '
        f'Продолжение {OUT.name}/next_actions.json; общий проект не завершён, ожидают ответа вопросов: {len(pending)}.\n\n')
    for name in ('AGENTS.md', 'TRAINING_HANDOFF.md'):
        p = ROOT / name
        first, sep, rest = p.read_text(encoding='utf-8').partition('\n')
        p.write_text(first + sep + '\n' + note + rest.lstrip('\n'), encoding='utf-8')
    for name in ('TRAINING_STATE.json', 'NEXT_MODEL_TASKS.json'):
        p = T / name
        state = read(p)
        state.update(updated_utc=stamp, overall_goal_complete=False,
            current_level_next_actions=OUT.name + '/next_actions.json',
            current_level_Dec25_full_replay=OUT.name + '/selection/summary.json',
            current_level_Dec25_parameter_capture=OUT.name + '/capture/verification_final.json',
            current_level_Dec25_replay_decision=OUT.name + '/decision.json',
            current_level_historical_J0242_review=OUT.name + '/selection/dated_review/J0242.json',
            current_level_Dec25_J0242_pass=True,
            current_level_historical_review_constraints_pass=False,
            current_level_current_vs_historical_constraint_scope='Current19 unchanged; Jan14/Dec17 saved full selection suffix passed. Dec25 fresh full API verified with exact market/engine baseline except PN_seconds execution time. All other dates and all source groups remain unverified.',
            current_level_local_LP_geometry=OUT.name + '/local_entry_geometry/report.json',
            current_level_next_source_group_review=OUT.name + '/source_triage/report.json',
            current_level_Dec25_all_author_constraints_passed=False,
            current_level_Dec25_source_conflicts=OUT.name + '/author_review_followup.json',
            current_level_author_bar_questions=OUT.name + '/questions.json',
            current_level_pending_author_questions=pending,
            current_level_pending_author_question=pending[0]['id'] if pending else None,
            current_next_action=followup['current_next_action'])
        save(p, state)
    p = ROOT / '.gitignore'
    ignore = p.read_text(encoding='utf-8')
    allow = '!/' + rel(OUT) + '/**/*.py'
    if allow not in ignore:
        p.write_text(ignore.rstrip() + '\n' + allow + '\n', encoding='utf-8')
    save(OUT / 'runtime_after.json', {name: sha(ROOT / name) for name in read(OUT / 'runtime_before.json')})
    assert read(OUT / 'runtime_after.json') == read(OUT / 'runtime_before.json')
    save(OUT / 'root_after.json', {name: sha(ROOT / name) for name in read(OUT / 'root_before.json')})
    save(OUT / 'completion_report.json', decision)
    save(OUT / 'manifest.json', {rel(p): sha(p) for p in sorted(OUT.rglob('*')) if p.is_file() and p != OUT / 'manifest.json'})
    print(json.dumps(decision, ensure_ascii=False))


if __name__ == '__main__':
    main()
