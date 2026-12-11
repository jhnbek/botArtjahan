"""Save source-consistency review without replacing the research engine."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
BASE = T / 'J0242_quality_20261125'


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf8')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rel(path):
    return path.relative_to(ROOT).as_posix()


def validate(bindings):
    for path, digest in bindings.items():
        assert sha(ROOT / path) == digest, path


assert not (OUT / 'completion_report.json').exists(), 'Completed stage is immutable'
for name in ('baseline.json', 'runtime_before.json', 'root_before.json'):
    validate(read(OUT / name))
reports = {}
for name in ('source_review/report.json', 'J0240_review/report.json', 'J0236_review/report.json'):
    result = read(OUT / name)
    assert result['all_checks_passed'], name
    validate(result['source_hashes'])
    reports[name] = dict(all_checks_passed=True, sha256=sha(OUT / name))
neighbor = read(OUT / 'neighbor_review/report.json')
validate(read(OUT / 'neighbor_review/source_hashes.json'))
for path, digest in read(OUT / 'neighbor_review/manifest.json').items():
    assert sha(OUT / 'neighbor_review' / path) == digest, path
provenance = read(OUT / 'Dec25_parameter_provenance/report.json')
assert provenance['facts']['all_original_bound_sources_match']
validate(read(OUT / 'Dec25_parameter_provenance/source_hashes.json'))
for path, digest in read(OUT / 'Dec25_parameter_provenance/manifest.json').items():
    assert sha(OUT / 'Dec25_parameter_provenance' / path) == digest, path
questions = read(OUT / 'questions.json')
for state_name in ('TRAINING_STATE.json', 'NEXT_MODEL_TASKS.json'):
    assert read(T / state_name)['current_level_research_candidate'] == BASE.name + '/candidate'
stage = OUT.name
stamp = datetime.now(timezone.utc).isoformat()
pending = questions['pending']
decision = dict(
    updated_utc=stamp, status='bounded_dated_source_roles_review_complete',
    source_consistency_reports=reports,
    selected_sets_changed=False, engine_changed=False, runtime_changed=False,
    research_candidate=BASE.name + '/candidate',
    current_snapshot=BASE.name + '/replays/current/snapshot.json',
    J0240_current_Aug29_selected=True,
    J0240_historical_Aug29_role_preserved=True,
    J0240_historical_Aug29_selected=False,
    historical_neighbor_selection_resolved=False,
    J0236_existence_and_working_selection_separate=True,
    Dec25_parameter_provenance_status=provenance['status'],
    Dec25_complete_dynamic_parameters_recovered=False,
    pending_author_question_ids=[item['id'] for item in pending],
    new_training_labels_created=False, model_retrained=False,
    profit_recalculated=False, overall_goal_complete=False)
save(OUT / 'decision.json', decision)

actions = read(BASE / 'next_actions.json')
for item in actions:
    if item['id'] == 'LEVEL-J0240_later_accepted_origin_with_shared_old_mirror_core':
        item.update(status='bounded_source_role_contract_checked',
            task=('Раздельные авторские метки May27 и Aug29 связаны с датой/стороной/ролью. '
                  'Общая зеркальная пара не превращается в общий отказ; связь P107_MAY27 '
                  'по-прежнему inferred и не является строгой парной обучающей меткой. '
                  'Current Aug29 выбран. Jan14/Dec17 сохраняют его излом, но отбор исключает '
                  'его из-за соседа108455.1; этот отдельный вопрос ещё не решён.'),
            report=stage + '/J0240_review/report.json')
    if item['id'] == 'LEVEL-J0236_delayed_mirror_vs_author94000':
        item.update(status='bounded_source_chronology_contract_checked',
            task=('Историческая пара Nov13→Apr27 и нынешняя Apr27→Dec11 разграничены; '
                  'Dec11 не объявлен первой исторической доступностью. Jan18 касание '
                  'сохранено, самостоятельная сильная реакция в сохранённой истории не найдена. '
                  'Существование и рабочий отказ Apr27 проверены отдельно от предпочтения94000. '
                  'Новые алиасы не получают автоматической отрицательной метки.'),
            report=stage + '/J0236_review/report.json')
    if item['id'] == 'historical_J0242':
        item.update(status='Dec25_static_producer_bound_dynamic_capture_pending',
            task=('Jan14/Dec17 bounded selection уже проверен. Для Dec25 найдены frozen producer, '
                  'точный cutoff 25Dec00UTC, 429 закрытых D1, 514 raw и 42 статических поля. '
                  'Полные automatic_origin_events, automatic_origin_exclusions, '
                  'own_current_leg_evidence и research_PN_lineage_origins не сохранены. '
                  'Сначала доказать происхождение двух внешних PN helpers. Затем в новом каталоге '
                  'перехватить params/raw до select_working_levels через доказанный producer; '
                  'это discovery/PN recomputation. Требовать точное равенство полных raw '
                  'с frozen preselection, не использовать defaults текущей версии или union. '
                  'До этого Dec25 не объявлять полным историческим PASS.'),
            parameter_provenance=stage + '/Dec25_parameter_provenance/report.json')
actions.insert(0, dict(id='historical_108455_neighbor_vs_Aug29',
    status='waiting_author_explanation' if pending else 'source_review_pending',
    task=('Объяснить исторический выбор108455.1 Low3Jul2025 против107432.6 Low29Aug2025. '
          'Прямой авторский ответ по108455.1 не найден. Не подменять его отказами от May19/May27 '
          'или пояснением July7. График и подтверждения готовы; изменения отбора до уточнения не внесены.'),
    report=stage + '/neighbor_review/report.json', questions=stage + '/questions.json'))
save(OUT / 'next_actions.json', actions)

readme = '''# Раздельные роли и подтверждения уровней J0240 / J0236

Проверены основания двух групп по первичной базе и сохранённым авторским ответам. Торговые решения и исследовательский алгоритм не менялись: на этом этапе добавлены проверки, защищающие смысл авторской разметки при дальнейших изменениях.

Для 107 421,7 от 27 мая 2025 сохраняется отдельный авторский отказ. Для 107 432,6 от 29 августа — подтверждённый излом тренда. Общая старая зеркальная пара не разрешает переносить отказ на августовское основание. Отдельное объяснение бара 19 мая также не является объяснением 27 мая. Сохранённая связь двух меток остаётся inferred, без нового строгого парного обучающего примера.

На полном текущем сохранённом срезе августовский уровень выбран, майский отклонён. На срезах 17 декабря 2025 и 14 января 2026 роль августовского излома сохранена, но финальный отбор исключает его из-за близости к 108 455,1. Поэтому прохождение проверки роли не объявляется успешным историческим выбором августовской линии. Контракт и выполненные отрицательные проверки: [J0240_review/report.json](J0240_review/report.json).

У 93 538,4 исторические срезы содержат геометрию 13 ноября 2024 → 27 апреля 2025. Текущее окно содержит другую пару: 27 апреля → 11 декабря 2025. Последняя не является доказательством того, что уровень впервые появился в декабре. Дата геометрического подтверждения не объявляется первой доступностью полного алгоритма.

Касание 18 января 2026 у этой группы присутствует; сильная самостоятельная реакция по сохранённым данным не найдена. Обычное собственное подтверждение и чужой распил на ранних срезах остаются различными ролями. Авторский выбор 94 000 проверяется отдельно от существования соседней группы и её торговой пригодности. На текущем сохранённом срезе 94 000 выбран; на срезах 17 декабря и 14 января он отклонён из-за близости к более сильной линии. Проверка источников не объявляет эти исторические отборы успешными. Источники, хронология и проверки: [J0236_review/report.json](J0236_review/report.json).

Следующее уточнение касается 108 455,1 по минимуму 3 июля 2025. В ранних срезах его усиливает история до начала текущего окна; прямого авторского объяснения этой линии в проверенных источниках не найдено. Реальные бары и подробности — [neighbor_review/report.json](neighbor_review/report.json). Вопрос и его статус сохранены в [questions.json](questions.json). До ответа новая отрицательная метка или изменение выбора не вводятся.

Активная исследовательская версия остаётся J0242_quality_20261125/candidate. Рабочая модель и доходность не пересчитывались; все прежние этапы сохранены неизменными. Эти проверки не завершают весь исторический охват. Продолжение — [next_actions.json](next_actions.json).

Для исторического прогона 25 декабря восстановлено происхождение вызова и 42 статических полей параметров. Полные четыре вычисляемых набора не найдены; происхождение двух внешних ПН-модулей требует дополнительной проверки. Повторный расчёт обнаружения и ПН не запускался. План точного перехвата параметров перед отбором сохранён в [Dec25_parameter_provenance/report.json](Dec25_parameter_provenance/report.json). Это ещё не восстановленный полный прогон.
'''
(OUT / 'README.md').write_text(readme, encoding='utf8')

for name in ('TRAINING_STATE.json', 'NEXT_MODEL_TASKS.json'):
    path = T / name
    state = read(path)
    assert state['current_level_research_candidate'] == BASE.name + '/candidate'
    state.update(updated_utc=stamp,
        current_level_next_actions=stage + '/next_actions.json',
        current_level_J0240_J0236_source_review=stage + '/README.md',
        current_level_author_bar_questions=stage + '/questions.json',
        current_level_pending_author_question=pending[0]['question'] if pending else None,
        current_level_pending_author_questions=pending,
        current_next_action=('Уточнить у автора сравнение108455.1 Low3Jul2025 и107432.6 Low29Aug2025 '
            'по подготовленному графику. J0240/J0236 bounded source-role checks завершены; '
            'исторический выбор Aug29 ещё не подтверждён. Затем продолжить оставшиеся группы '
            'и восстановление точных параметров Dec25.'))
    old_actions = {item['id']: item for item in state.get('current_next_actions', [])}
    for item in actions:
        old_actions[item['id']] = item
    state['current_next_actions'] = list(old_actions.values())
    state['current_pending_author_level_review'] = dict(
        status='pending' if pending else 'resolved',
        questions=stage + '/questions.json', pending_ids=[item['id'] for item in pending])
    guards = state.get('current_level_required_source_role_guards', [])
    for name in ('J0240_review', 'J0236_review'):
        guard = dict(id=name, report=stage + '/' + name + '/report.json',
            scope='source_identity_and_chronology_not_universal_working_selection',
            runtime_filter=False, audit_only=True,
            applies_to_frozen_snapshots_only=True, required_for_selection=False)
        guards = [item for item in guards if item.get('id') != name] + [guard]
    state['current_level_required_source_role_guards'] = guards
    save(path, state)

note = (f'BTC, {stage}: выполнены source-role проверки J0240 и J0236 с первичной базой. '
        'May27/107421.7 — отдельный отказ; Aug29/107432.6 — принятый излом, общая старая '
        'зеркальная пара не даёт общего запрета. P107_MAY27 остаётся inferred, без строгой '
        'парной обучающей метки. Current Aug29 выбран; Jan14/Dec17 сохраняют роль, но '
        'отклоняют его из-за соседа108455.1. Это отдельный нерешённый исторический отбор, '
        'не PASS по выбору Aug29. У93538.4 разграничены ранняя Nov13→Apr27 и текущая '
        'Apr27→Dec11 пары, Jan18 касание не потеряно; геометрия не равна первому полному допуску. '
        f'Алгоритм остаётся {BASE.name}/candidate, наборы и модели не менялись. '
        f'Следующий вопрос и график108455.1 — {stage}/questions.json; продолжение — '
        f'{stage}/next_actions.json. Общая работа не завершена.\n\n')
for name in ('AGENTS.md', 'TRAINING_HANDOFF.md'):
    path = ROOT / name
    first, _, rest = path.read_text(encoding='utf8').partition('\n')
    path.write_text(first + '\n\n' + note + rest.lstrip('\n'), encoding='utf8')
path = ROOT / '.gitignore'
content = path.read_text(encoding='utf8')
allow = '!/' + rel(OUT) + '/**/*.py'
if allow not in content:
    path.write_text(content.rstrip() + '\n' + allow + '\n', encoding='utf8')
for name in ('TRAINING_STATE.json', 'NEXT_MODEL_TASKS.json'):
    path = T / name
    state = read(path)
    for key in list(state):
        if key.endswith('_sha256'):
            companion = state.get(key[:-7])
            if isinstance(companion, str) and companion in ('AGENTS.md', 'TRAINING_HANDOFF.md', '.gitignore'):
                state[key] = sha(ROOT / companion)
    save(path, state)

validate(read(OUT / 'baseline.json'))
validate(read(OUT / 'runtime_before.json'))
save(OUT / 'runtime_after.json', read(OUT / 'runtime_before.json'))
save(OUT / 'root_after.json', {rel(p): sha(p) for p in [
    ROOT / 'AGENTS.md', ROOT / 'TRAINING_HANDOFF.md', ROOT / '.gitignore',
    T / 'TRAINING_STATE.json', T / 'NEXT_MODEL_TASKS.json']})
save(OUT / 'completion_report.json', decision)
save(OUT / 'manifest.json', {rel(p): sha(p) for p in sorted(OUT.rglob('*'))
    if p.is_file() and p != OUT / 'manifest.json' and '__pycache__' not in p.parts and p.suffix != '.pyc'})
print(json.dumps(decision, ensure_ascii=False))
