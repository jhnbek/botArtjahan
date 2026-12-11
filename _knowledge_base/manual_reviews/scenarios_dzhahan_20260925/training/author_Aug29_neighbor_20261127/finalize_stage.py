"""Publish a bounded research checkpoint after all saved checks pass."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
BASE = T / 'J0242_quality_20261125'
PREVIOUS = T / 'J0240_J0236_source_roles_20261127'


def read(p):
    return json.loads(p.read_text(encoding='utf-8-sig'))


def save(p, value):
    p.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf8')


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def rel(p):
    return p.relative_to(ROOT).as_posix()


def validate(bindings):
    for name, digest in bindings.items():
        assert sha(ROOT / name) == digest, name


assert not (OUT / 'completion_report.json').exists()
for name in ('baseline', 'runtime_before', 'root_before'):
    validate(read(OUT / (name + '.json')))
checked_reports = {}
for name in ('source_review/report.json', 'annotation_validation/report.json',
             'tests_review/report.json', 'reinforcement_checks.json', 'clock_checks.json',
             'chop_end_checks.json', 'preference_checks.json'):
    report = read(OUT / name)
    assert report['all_checks_passed'], name
    validate(report.get('source_hashes', {}))
    checked_reports[name] = sha(OUT / name)
final_report = read(OUT / 'validation_plan/final_report.json')
assert final_report['all_checks_passed']
validate(final_report['source_hashes'])
gates = read(OUT / 'validation_plan/gates_final/summary.json')
assert gates['all_required_checks_passed']
validate(gates['source_hashes'])
frames = {}
pair = read(OUT / 'source_preferences_v47.json')['preferences'][-1]
preferred = pair['preferred']['reference_price']
other = pair['disfavored']['reference_price']
for case in ('current', '2026-01-14', '2025-12-17'):
    folder = OUT / 'validation_plan' / ('final_' + case)
    report = read(folder / 'report.json')
    assert report['all_checks_passed']
    validate(report['source_hashes'])
    audit = read(folder / 'selection_audit.json')
    accepted = next(r for r in audit if r['price'] == preferred)
    rejected = next(r for r in audit if r['price'] == other)
    assert accepted['decision'] == 'kept' and rejected['decision'] == 'rejected'
    assert accepted['bsu_time'].startswith('2025-08-29T')
    assert rejected['bsu_time'].startswith('2025-07-03T')
    frames[case] = {k:report[k] for k in ('raw_count', 'working_before', 'working_after', 'added', 'removed')}
    frames[case].update(author_pair_passed=True, all_upstream_fields_exact=report['checks']['all_upstream_fields_exact'])
assert frames['current']['working_before'] == frames['current']['working_after'] == 19
assert frames['current']['added'] == frames['current']['removed'] == []
old_files = {p.relative_to(BASE / 'candidate').as_posix():sha(p)
             for p in (BASE / 'candidate').rglob('*.py')}
new_files = {p.relative_to(OUT / 'candidate').as_posix():sha(p)
             for p in (OUT / 'candidate').rglob('*.py')}
changed = sorted(k for k in set(old_files) | set(new_files) if old_files.get(k) != new_files.get(k))
assert changed == ['engine/confirmed_turn_neighbor.py', 'engine/held_boundary_priority.py']
for name in ('TRAINING_STATE.json', 'NEXT_MODEL_TASKS.json'):
    assert read(T / name)['current_level_research_candidate'] == BASE.name + '/candidate'

stamp = datetime.now(timezone.utc).isoformat()
decision = dict(updated_utc=stamp, status='accepted_bounded_research_selection',
    validation_scope='complete_selection_suffix_with_exact_frozen_baseline_not_full_discovery_PN_replay',
    source_reports=checked_reports, frames=frames, changed_candidate_files=changed,
    new_explicit_preference_pairs=1, prior_pairs_preserved=25,
    existing_controls_passed=106, new_helper_checks_passed=164,
    current_gates_passed=True, own_native_evidence_and_scores_unchanged=True,
    latest_author_question_resolved=True, pending_author_questions=[],
    research_candidate_promoted=True, production_promoted=False,
    runtime_changed=False, model_retrained=False, profit_recalculated=False,
    PN_recomputed=False, discovery_recomputed=False, overall_goal_complete=False)
save(OUT / 'decision.json', decision)
save(OUT / 'author_pair_validation.json', dict(all_checks_passed=True, frames=frames,
    pair_id=pair['id'], source_preferences_sha256=sha(OUT / 'source_preferences_v47.json'),
    no_price_specific_engine_rule=True, historical_neighbor_existence_retained=True))
actions = read(PREVIOUS / 'next_actions.json')
for item in actions:
    if item['id'] == 'historical_108455_neighbor_vs_Aug29':
        item.update(status='completed_bounded_research_selection',
            task='Автор выбрал Aug29/107432.6. В полном suffix current набор19 прежний, Jan14 14→13, Dec17 8→8; исторический сосед108455.1 вытеснен. Jan14 также исключает105998 по прежнему spacing. Все физические подтверждения и баллы сохранены; это не новый ценовой запрет.',
            report=OUT.name+'/decision.json', questions=OUT.name+'/questions.json')
    if item['id'] == 'LEVEL-J0240_later_accepted_origin_with_shared_old_mirror_core':
        item.update(status='source_roles_and_Aug29_historical_neighbor_bounded_checked',
            task='May27 остаётся отдельным отказом, Aug29 изломом. P107_MAY27 inferred и остальные25 пар не изменены. Новый прямой ответ относится только к сравнению Aug29 с Jul3. Исторический выбор исправлен в двух проверенных suffix; широкий охват ещё открыт.',
            report=OUT.name+'/decision.json')
actions.append(dict(id='Aug29_neighbor_broader_history_validation', status='remaining_broader_scope',
    task='Общий direct comparator проверить на дополнительных закрытых срезах и других инструментах. Текущие три полного suffix не являются новым discovery/PN прогоном. Накопление5–8July сохранено как авторский контекст, не как четыре касания или доказанный общий detector. Не вводить обязательный сильный одиночный БСУ и не повышать автоматически вес любого излома.'))
save(OUT / 'next_actions.json', actions)
readme = '''# BTC: предпочтение основания 29 августа

Автор выбрал 107 432,6 от 29 августа 2025 вместо 108 455,1 от 3 июля. Причины: остановка шорта 29 августа, ЛП 4 июля, отскок 7 июля и накопление 5–8 июля, лимитный бар 23 октября. Ответ сохранён дословно; 25 прежних сравнений не изменены.

Биржевая история и первичная база согласуются с датированными ролями. July4 — ЛП с предшествующим баром целиком выше линии, July7/Oct23 — близкие непроникающие касания. Накопление не превращено в четыре обычных касания. July7 не переименован в самостоятельную остановку тренда; LP как рабочая ТВХ не доказывает реализованную прибыль.

Исследовательский отбор теперь разрешает прямое сравнение внутри уже существующего конфликта расстояния: подтверждённая собственная остановка с разнесёнными подтверждениями до и после неё и более многочисленными обычными/ЛП-подтверждениями может получить приоритет над технической зеркальной опорой. Это ограниченная инженерная гипотеза. Сильная одиночная опора не стала обязательной для существования любого уровня. Числовые баллы, пороги, исходные реакции, роль распила и правила допуска сохранены.

| Сохранённый срез | До | После | Изменение |
| --- | ---: | ---: | --- |
| Текущий, история по 22 сентября 2026 | 19 | 19 | Состав сохранён |
| 14 января 2026 | 14 | 13 | 107 432,6 вместо 108 455,1; 105 998 также исключён прежним spacing |
| 17 декабря 2025 | 8 | 8 | 107 432,6 вместо 108 455,1 |

105 998 сохраняет существование, свою реакцию и балл: расстояние до выбранного 107 432,6 составляет около 1,353%, меньше действующей границы1,5%. Новая авторская отрицательная метка ему не присваивалась.

Проверены 164 условия нового сравнения и 106 прежних контролей. Полный этап отбора и все его последующие фильтры выполнены на трёх сохранённых наборах; перед каждым опытом прежний алгоритм точно воспроизвёл весь исходный аудит и выбранные объекты. Девять текущих оценщиков, J0218 и исторический J0242 проверены на новых результатах. Для отсутствующей структуры части raw использован прежний локальный OHLC-профиль. Все исходные собственные/нативные доказательства и реакции неизменны.

Это проверка полного suffix отбора с сохранёнными доказательствами, а не новый поиск оснований или расчёт ПН. Производственная модель, сделки и доходность не пересчитывались. Неудачные промежуточные запуски сохранены; приняты только final_* и gates_final.

Итог — [decision.json](decision.json), проверки — [validation_plan/final_report.json](validation_plan/final_report.json), продолжение — [next_actions.json](next_actions.json). Новых вопросов к автору на этом этапе нет. Весь проект ещё не завершён.
'''
(OUT / 'README.md').write_text(readme, encoding='utf8')
note = (f'BTC, {OUT.name}: автор предпочёл107432.6 Low29Aug2025 соседу108455.1 Low3Jul2025; '
    'July4LP,July7bounce,July5–8accumulation,Oct23limit сохранены по отдельным датам. '
    'v47 добавляет одну explicit пару,25 прежних неизменны. Direct spacing comparison использует '
    'закрытый собственный излом и разнесённые подтверждения; веса/пороги/own/native evidence прежние. '
    'Три exact-baseline suffix: current19→19,Jan14 14→13 (+107432.6,−108455.1,−105998),Dec17 8→8 '
    '(108455.1→107432.6).105998 теряет только рабочий выбор по прежнему расстоянию, не существование. '
    '164 новых+106 прежних контролей,9 current gates,J0218,J0242 PASS. Это bounded suffix с сохранёнными '
    'доказательствами, не новый discovery/PN/full-public replay. Candidate обновлён только в исследовательской '
    'ветке; runtime,модель,доходность прежние. Вопрос закрыт, новых нет. Продолжение: '
    f'{OUT.name}/next_actions.json; точный scope и источники — README.md/decision.json.\n\n')
for name in ('AGENTS.md', 'TRAINING_HANDOFF.md'):
    p = ROOT / name
    content = p.read_text(encoding='utf8')
    if content.startswith('# '):
        first, _, rest = content.partition('\n')
        content = first + '\n\n' + note + rest.lstrip('\n')
    else:
        content = note + content
    p.write_text(content, encoding='utf8')
p = ROOT / '.gitignore'
ignore = p.read_text(encoding='utf8')
allow = '!/' + rel(OUT) + '/**/*.py'
if allow not in ignore:
    p.write_text(ignore.rstrip() + '\n' + allow + '\n', encoding='utf8')
for name in ('TRAINING_STATE.json', 'NEXT_MODEL_TASKS.json'):
    p = T / name
    state = read(p)
    state.update(updated_utc=stamp,
        previous_level_preference_source=state['current_level_preference_source'],
        current_level_preference_source=OUT.name+'/source_preferences_v47.json',
        current_level_research_candidate=OUT.name+'/candidate',
        current_level_experimental_candidate=OUT.name+'/candidate',
        current_level_latest_evaluated_candidate=OUT.name+'/candidate',
        current_level_working_selection=OUT.name+'/validation_plan/final_current/working_selection.json',
        current_level_research_snapshot=OUT.name+'/validation_plan/gates_final/current/snapshot.json',
        current_level_latest_evaluated_snapshot=OUT.name+'/validation_plan/gates_final/current/snapshot.json',
        current_level_source_typed_role_evaluation=OUT.name+'/validation_plan/gates_final/current/role_evaluation/report.json',
        current_level_latest_evaluated_gates=OUT.name+'/validation_plan/final_report.json',
        current_level_latest_evaluated_candidate_promoted=True,
        current_level_latest_evaluated_candidate_promotion_scope='bounded_research_selection_suffix_only',
        current_level_selection_hypothesis_status='verified_bounded_confirmed_turn_neighbor_direct_comparison',
        current_level_next_actions=OUT.name+'/next_actions.json',
        current_level_author_bar_questions=OUT.name+'/questions.json',
        current_level_pending_author_question=None, current_level_pending_author_questions=[],
        current_pending_author_level_review=dict(status='resolved',questions=OUT.name+'/questions.json',pending_ids=[]),
        current_level_selection_replay=dict(report=OUT.name+'/decision.json',
            scope=decision['validation_scope'], source_candidate=BASE.name+'/candidate',
            discovery_recomputed=False, PN_recomputed=False, source_roles_preserved=True),
        current_level_J0240_Aug29_neighbor_review=OUT.name+'/README.md',
        current_next_action='Продолжить оставшиеся группы уровней и восстановление Dec25 producer/helper provenance; расширить историческую проверку нового прямого сравнения. Вопрос Aug29/Jul3 закрыт.')
    by_id = {a['id']:a for a in state.get('current_next_actions', [])}
    for action in actions:
        by_id[action['id']] = action
    state['current_next_actions'] = list(by_id.values())
    for key in list(state):
        if key.endswith('_sha256') and state.get(key[:-7]) in ('AGENTS.md','TRAINING_HANDOFF.md','.gitignore'):
            state[key] = sha(ROOT / state[key[:-7]])
    save(p, state)
validate(read(OUT / 'baseline.json'))
validate(read(OUT / 'runtime_before.json'))
save(OUT / 'runtime_after.json', read(OUT / 'runtime_before.json'))
save(OUT / 'root_after.json', {rel(p):sha(p) for p in (
    ROOT/'AGENTS.md', ROOT/'TRAINING_HANDOFF.md', ROOT/'.gitignore',
    T/'TRAINING_STATE.json', T/'NEXT_MODEL_TASKS.json')})
save(OUT / 'completion_report.json', decision)
save(OUT / 'manifest.json', {rel(p):sha(p) for p in sorted(OUT.rglob('*'))
    if p.is_file() and p != OUT/'manifest.json' and '__pycache__' not in p.parts and p.suffix != '.pyc'})
print(json.dumps(dict(status=decision['status'],frames=frames,changed_files=changed),ensure_ascii=False))
