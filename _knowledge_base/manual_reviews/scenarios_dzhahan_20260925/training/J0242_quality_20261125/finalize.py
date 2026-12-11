"""Promote only the verified research pointer; preserve frozen evidence stages."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
BASE = T / 'chop_contact_reinforcement_20261124'


def read(p):
    return json.loads(p.read_text(encoding='utf-8-sig'))


def save(p, value):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf8')


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def rel(p):
    return p.relative_to(ROOT).as_posix()


def validate(bindings):
    for path, digest in bindings.items():
        assert sha(ROOT / path) == digest, path


assert not (OUT / 'completion_report.json').exists(), 'Completed stage is immutable'
for file in ('baseline.json', 'runtime_before.json', 'root_before.json'):
    validate(read(OUT / file))

controls = [read(OUT / name) for name in (
    'reinforcement_checks.json', 'clock_checks.json',
    'chop_end_checks.json', 'preference_checks.json')]
for control in controls:
    assert control['all_checks_passed']
    validate(control['source_hashes'])

reports = {date: read(OUT / 'replays' / date / 'report.json')
           for date in ('current', '2026-01-14')}
for report in reports.values():
    assert report['all_checks_passed']
    validate(report['source_hashes'])
assert reports['current']['working_identities_unchanged']
assert not reports['current']['changes']
assert reports['2026-01-14']['removed_working'] == [[115749.0, '2025-10-12T00:00:00+00:00']]
assert not reports['2026-01-14']['added_working']
output = read(OUT / 'output_audit.json')
assert output['all_checks_passed']
validate(output['source_hashes'])
gates = read(OUT / 'replays/current/gate_summary.json')
assert gates['all_required_checks_passed']
validate(gates['source_hashes'])
assert read(OUT / 'collateral_review/J0218_current_role_bridge.json')['status'] == 'PASS'

independent = read(OUT / 'diagnosis/report.json')
assert independent['all_checks_passed']
validate(independent['source_bindings'])
assert all(independent['checks'].values()) and all(independent['negatives'].values())
source = read(OUT / 'source_review/validation.json')
assert source['all_checks_passed']
validate(read(OUT / 'source_review/source_hashes.json'))
probe = read(OUT / 'historical_probe/report.json')
assert probe['all_checks_passed']
validate(probe['source_hashes'])
validate(probe['candidate_code_hashes'])

# A direct helper probe alone does not establish a complete historical selection.
# The fresh Dec17 baseline/trial report must be present before this promotion.
# Dec25 lacks exact preserved params; its direct probe is not a selector PASS.
december = read(OUT / 'december_selection/report.json')
assert december['all_checks_passed']
validate(december['source_hashes'])
dec17 = december['dates']['2025-12-17']
assert dec17['status'] == 'completed' and dec17['raw_count'] == 503
assert dec17['baseline_working_count'] == 9 and dec17['trial_working_count'] == 8
assert [row['price'] for row in dec17['removed']] == [115749.0] and not dec17['added']
assert dec17['gate_status']['trial']['passed'] and dec17['gate_status']['trial']['input_checks_passed']
assert december['dates']['2025-12-25']['status'] == 'blocked_missing_exact_params'
assert december['all_requested_dates_completed'] is False
next_groups = read(OUT / 'next_group_review/summary.json')
validate(next_groups['sources'])


def validate_nested_sources(value):
    if isinstance(value, dict):
        if 'path' in value and 'sha256' in value:
            assert sha(ROOT / value['path']) == value['sha256'], value['path']
        for child in value.values():
            validate_nested_sources(child)
    elif isinstance(value, list):
        for child in value:
            validate_nested_sources(child)


validate_nested_sources(next_groups)
assert not any(item['author_question_needed_now'] for item in next_groups['priorities'])

changed = [p.relative_to(OUT / 'candidate').as_posix()
           for p in (OUT / 'candidate').rglob('*.py')
           if not (BASE / 'candidate' / p.relative_to(OUT / 'candidate')).exists()
           or sha(p) != sha(BASE / 'candidate' / p.relative_to(OUT / 'candidate'))]
assert changed == ['engine/side_channel_quality.py'], changed

stamp = datetime.now(timezone.utc).isoformat()
stage = OUT.name
decision = dict(
    updated_utc=stamp, status='verified_bounded_multibar_same_side_quality_selection',
    research_candidate_promoted=True, production_or_model_promotion=False,
    changed_candidate_files=changed,
    previous_regression_controls_passed=sum(len(x['checks']) for x in controls),
    independent_summary_checks=len(independent['checks']),
    independent_negative_controls=len(independent['negatives']),
    current_required_gates_passed=9, J0218_source_role_bridge_passed=True,
    working_current_before=19, working_current_after=19,
    current_full_selection_audit_unchanged=True,
    working_January14_before=15, working_January14_after=14,
    January_only_removed_price=115749.0, January_J0242_gate_passed=True,
    December_full_selection_report=stage + '/december_selection/report.json',
    December17_full_selection_checked=True,
    December17_raw_candidates=503,
    December17_working_before=9, December17_working_after=8,
    December17_only_removed_price=115749.0, December17_J0242_gate_passed=True,
    December25_full_selection_checked=False,
    all_previous_own_fields_unchanged=True, physical_reactions_unchanged=True,
    numeric_scores_or_weights_changed=False, new_numeric_threshold=False,
    author_local_115583_permission_preserved=True,
    discovery_recomputed=False, broader_historical_coverage_complete=False,
    runtime_python_files_unchanged=len(read(OUT / 'runtime_before.json')),
    model_retrained=False, profit_recalculated=False, overall_goal_complete=False)
save(OUT / 'decision.json', decision)

actions = read(BASE / 'next_actions.json')
for item in actions:
    if item['id'] == 'historical_J0242':
        item.update(
            status='bounded_January_Dec17_verified_Dec25_exact_params_pending',
            task=('Свежий отбор исправляет январский J0242: 115749 исключён без замены. '
                  'Свежие baseline/trial отборы 17 декабря проверены отдельно; результаты и границы '
                  'в december_selection/report.json. Для 25 декабря есть только прямой consumer-check: '
                  'точные параметры прежнего полного отбора не сохранились. Восстановить их с доказанным '
                  'происхождением перед полным replay; defaults/union не подставлять. Реакция 26 октября–4 ноября сохранена. '
                  'Локальное разрешение 115583 не переносится на группу 115749. '
                  'Это не доказательство всех возможных исторических дат или новых обнаружений.'),
            report=stage + '/README.md', next_source_review=stage + '/source_review/report.json')
    if item['id'] == 'expand_remaining_source_groups':
        item['task'] = item['task'].replace('Проверенные18 выбранных линий', 'Проверенный текущий набор')
actions = [dict(id=item['id'], status='next_source_bound_review', priority=item['rank'],
                target=item['target'], task=item['next_bounded_step'],
                guard=item['guard'], report=stage + '/next_group_review/summary.json',
                author_question_needed_now=False)
           for item in next_groups['priorities']] + actions
save(OUT / 'next_actions.json', actions)
save(OUT / 'questions.json', dict(
    pending=[], new_question_required=False,
    reason='Причины исходного отказа и отдельного локального разрешения найдены в сохранённых ответах и сверены с базой.'))

readme = '''# J0242: собственная реакция и пригодность локальной линии

В исследовательском отборе исправлено январское расхождение: 115 749 по хаю 12 октября 2025 больше не входит в основной набор. На срезе 14 января 2026 осталось 14 из прежних 15 рабочих уровней; новых замен нет. Полный сохранённый срез сохраняет все 19 рабочих уровней и весь аудит 690 кандидатов.

Причина найдена в существующем сравнении локальной реакции с границей канала. Дополнительная проверка работала только для реакции в один бар. Теперь она может проверить одну многобарную реакцию при тех же остальных условиях: заранее допустимые границы записанного канала, более сильная граница с той же стороны и её самостоятельное движение. Интервалы двух движений не должны пересекаться. Отсутствие результата этой проверки не означает автоматического допуска.

Для январского случая сохраняется всё движение 26 октября–4 ноября, а сравниваемая верхняя граница 123 742,2 имеет отдельную реакцию 13–19 августа. Проверка качества становится доступна только после закрытия последнего необходимого бара. Это сравнение на закрытом срезе, а не утверждение, что августовская граница вызвала октябрьское движение.

Физические реакции, собственные касания, ЛП, подтверждения, баллы, веса и условия образования уровня сохранены. Защита самостоятельных ПН-, зеркальных и лимитных оснований осталась. Новых ценовых запретов или числовых порогов нет. Разрешённый автором 115 583 по хаю 26 октября остаётся отдельным локальным уровнем для очень хорошей ТВХ; это разрешение не делает группу 115 749 основной.

Первичные источники и авторские исправления сверены в [source_review/report.json](source_review/report.json). База различает сильные границы и локальные движения внутри канала, но не задаёт буквально эту комбинацию программных условий. Поэтому изменение остаётся ограниченной инженерной гипотезой исследовательского отбора, проверенной на сохранённых примерах.

Проверки: прежние 106 контролей, независимые положительные и отрицательные случаи, отражение верх/низ, непересечение полных интервалов движений, отсутствие будущих данных; девять текущих оценщиков и отдельная проверка группы J0218 прошли. Январский оценщик J0242 также прошёл. Полное сравнение выходов — [output_audit.json](output_audit.json). Дополнительные поля index/kind, которые адаптер добавляет в контекст реакции, сверяются с исходным контактом отдельно; остальные поля движения сравниваются полностью.

Два декабрьских среза сначала проверены непосредственно на входах фильтра — [historical_probe/report.json](historical_probe/report.json). Затем для 17 декабря выполнен свежий полный отбор сохранённых кандидатов старой и новой версией — [december_selection/report.json](december_selection/report.json). Полный отбор 25 декабря ещё не проверен: точные параметры прежнего запуска не сохранились, подставлять догадку нельзя. Новый поиск исходных кандидатов не выполнялся. Штатные проверки ПН на закрытых префиксах внутри полного отбора разрешены и учитываются отдельно в отчёте. Эти срезы не закрывают все исторические даты.

Сохранённая рыночная история полного среза заканчивается закрытием 22 сентября 2026. Торговая модель, входы и доходность на этом этапе не пересчитывались. Общая работа с уровнями и обучение продолжаются по [next_actions.json](next_actions.json); новых вопросов автору сейчас нет.

Следующая конкретная проверка — различение отвергнутой майской 107 421,7 и принятой августовской 107 432,6 при общей старой зеркальной паре. Затем — поздние подтверждения группы 93 538,4 / 93 544,9 относительно 94 000. Известные авторские ответы повторно спрашивать не требуется; источники и оставшиеся пробелы в [next_group_review/summary.json](next_group_review/summary.json).
'''
(OUT / 'README.md').write_text(readme, encoding='utf8')


def rewrite(value):
    if isinstance(value, str):
        if value == BASE.name + '/candidate':
            return stage + '/candidate'
        return value.replace(BASE.name + '/replays/', stage + '/replays/')
    if isinstance(value, list):
        return [rewrite(x) for x in value]
    if isinstance(value, dict):
        return {k: rewrite(x) for k, x in value.items()}
    return value


for name in ('TRAINING_STATE.json', 'NEXT_MODEL_TASKS.json'):
    path = T / name
    state = read(path)
    for key in list(state):
        if key.startswith('current_level'):
            state[key] = rewrite(state[key])
    state.update(
        updated_utc=stamp, current_level_pending_author_question=None,
        current_level_pending_author_questions=[],
        current_level_author_bar_questions=stage + '/questions.json',
        current_level_next_actions=stage + '/next_actions.json',
        current_level_J0242_quality_review=stage + '/README.md',
        current_level_J0242_historical_selection=stage + '/december_selection/report.json',
        current_level_selection_hypothesis_status=decision['status'],
        current_level_latest_evaluated_candidate_promoted=True,
        current_level_latest_evaluated_candidate_promotion_scope='research_pointer_only')
    merged_actions = {item['id']: item for item in state.get('current_next_actions', [])}
    for item in actions:
        merged_actions[item['id']] = item
    old_group = merged_actions.get('88560_group_after_foreign_LP2')
    if old_group:
        old_group.update(status='completed_bounded_research_group_admission',
            task=('Исторический допуск группы выполнен в author_88560_group_20261124. '
                  'Последующие исправления даты реакции, окончания распила и приоритета представителя '
                  'сохраняют 88560.1 выбранным на 14 января и полном срезе. '
                  'Усиление 22–23 января доступно только после соответствующих закрытий.'),
            latest_selection_review=stage + '/README.md')
    state['current_next_actions'] = list(merged_actions.values())
    state['current_next_action'] = (
        'Начать с датированного различения J0240: отвергнутая майская 107421.7 и '
        'принятая августовская 107432.6 имеют общую старую зеркальную пару. '
        'Затем J0236: поздняя группа 93538.4/93544.9 относительно 94000. '
        'Источники и границы — ' + stage + '/next_group_review/summary.json. '
        'J0242 проверен полным отбором на 14 января и 17 декабря; для 25 декабря '
        'восстановить точные параметры исходного запуска перед полным replay. '
        'Дальнейший охват проторговки и других уровней остаётся открытым. '
        'Не возвращать требование нового касания с отскоком после окончания распила.')
    state['current_level_current_vs_historical_constraint_scope'] = (
        'Full saved current audit unchanged (690 raw/19 working); January J0242 passes '
        '(563 raw/14 working). Dec17 full baseline/trial checked separately; '
        'Dec25 direct consumer only, exact full-selector params pending. '
        'This does not establish all historical source groups or all dates.')
    state['current_level_author_evaluation_scope'] = (
        'Nine current gates, J0218 source-role guard and bounded January/Dec17 J0242 '
        'checks pass. Conditional local roles stay separate. Other historical dates '
        'and all role-strength annotations are not declared complete.')
    for gap in state.get('current_level_historical_review_gaps', []):
        if gap.get('source_id') == 'LEVEL-J0242':
            is_dec17 = gap.get('as_of_UTC', '').startswith('2025-12-17')
            gap['current_source_review_gate_pass'] = is_dec17
            gap['current_resolution_report'] = stage + '/december_selection/report.json'
            gap['scope'] = ('Dec17 full baseline/trial selection verified; original failed report preserved.'
                if is_dec17 else 'Direct helper check passes; full replay awaits exact preserved params. Original failed report preserved.')
    state['current_pending_author_level_review'] = dict(
        status='resolved', questions=stage + '/questions.json', pending_ids=[])
    state['current_level_selection_replay'] = dict(
        report=stage + '/decision.json', discovery_recomputed=False,
        source_candidate=BASE.name + '/candidate',
        source_discovery='author_88560_group_20261124/prefixes/current/preselection.json')
    save(path, state)

note = (f'BTC, {stage}: завершена ограниченная проверка J0242. На 14 января 2026 '
        '115749 исключён из основного набора: 15→14, без новых замен. Полный срез '
        '690 кандидатов / 19 рабочих уровней полностью прежний. Реакция 26 октября–4 ноября '
        'и локальное разрешение 115583 сохранены. Существующее сравнение локальной реакции '
        'с самостоятельной более сильной границей теперь допускает многобарный эпизод; '
        'полные интервалы движений не пересекаются, момент доступности включает конец реакции. '
        '106 прежних контролей, независимые проверки, 9 оценщиков, J0218 и январский J0242 PASS. '
        'Свежие baseline/trial отборы 17 декабря отдельно в december_selection/report.json; '
        '25 декабря пока только direct-probe, для полного отбора нужны точные параметры. '
        'Все собственные поля, физические реакции, веса, допуск и окончание распила сохранены. '
        'Это ограниченная инженерная гипотеза, не универсальная цитата автора. '
        'Исторические этапы неизменны; runtime и модели не заменены. '
        f'Продолжение: {stage}/next_actions.json; источники: {stage}/source_review/report.json. '
        'Остальные группы и более широкая историческая проверка остаются. Новых вопросов пока нет.\n\n')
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
    if p.is_file() and p.name != 'manifest.json' and '__pycache__' not in p.parts and p.suffix != '.pyc'})
print(json.dumps(decision, ensure_ascii=False))
