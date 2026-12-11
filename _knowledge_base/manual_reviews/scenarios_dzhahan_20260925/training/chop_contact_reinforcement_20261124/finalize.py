"""Persist a validated research-only continuation and its exact source bindings."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json

OUT=Path(__file__).resolve().parent; T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE=T/'same_area_evidence_20261124'
def read(p): return json.loads(p.read_text(encoding='utf-8-sig'))
def save(p,v):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(p): return p.relative_to(ROOT).as_posix()
def validate(bindings):
    for path,digest in bindings.items(): assert sha(ROOT/path)==digest,path

assert not (OUT/'completion_report.json').exists()
validate(read(OUT/'baseline.json')); validate(read(OUT/'runtime_before.json'))
validate(read(OUT/'root_before.json'))
controls=[read(OUT/name) for name in ['reinforcement_checks.json','clock_checks.json','chop_end_checks.json','preference_checks.json']]
for control in controls:
    assert control['all_checks_passed']; validate(control['source_hashes'])
reports={date:read(OUT/'replays'/date/'report.json') for date in ('current','2026-01-14')}
for report in reports.values():
    assert report['all_checks_passed'] and report['working_identities_unchanged']
    assert all(row['old_decision']==row['new_decision'] and row['old_reasons']==row['new_reasons'] for row in report['changes'])
    validate(report['source_hashes'])
assert read(OUT/'replays/current/gate_summary.json')['all_required_checks_passed']
assert read(OUT/'replay_proof_summary.json')['all_checks_passed']
assert read(OUT/'collateral_review/J0218_current_role_bridge.json')['status']=='PASS'
review=read(OUT/'code_review/report.json')
assert not review['code_findings'] and review['all_checks_passed'] and review['outputs_complete']
def validate_nested_sources(value):
    if isinstance(value,dict):
        if 'path' in value and 'sha256' in value:
            assert sha(ROOT/value['path'])==value['sha256'],value['path']
        for child in value.values(): validate_nested_sources(child)
    elif isinstance(value,list):
        for child in value: validate_nested_sources(child)
validate_nested_sources(review)
validate_nested_sources(read(OUT/'source_review/report.json'))
for record in review['candidate_bindings']:
    assert sha(ROOT/record['path'])==record['sha256']
changed=[p.relative_to(OUT/'candidate').as_posix() for p in (OUT/'candidate').rglob('*.py')
    if not (BASE/'candidate'/p.relative_to(OUT/'candidate')).exists()
    or sha(p)!=sha(BASE/'candidate'/p.relative_to(OUT/'candidate'))]
assert sorted(changed)==['engine/chop_reinforcement.py','engine/independent_strength.py','engine/own_evidence_preference.py']
stamp=datetime.now(timezone.utc).isoformat(); stage=OUT.name
decision=dict(updated_utc=stamp,status='verified_bounded_own_chop_close_wick_reinforcement',
    research_candidate_promoted=True,production_or_model_promotion=False,
    closed_prefix_controls_passed=sum(len(x['checks']) for x in controls),
    current_required_gates_passed=9,J0218_source_role_bridge_passed=True,
    working_current=19,working_January14=15,working_identities_and_decisions_unchanged=True,
    all_previous_own_fields_unchanged=True,numeric_scores_or_weights_changed=False,
    January22_23_facts_completed=True,broader_protorgovka_routes_completed=False,
    discovery_recomputed=False,historical_J0242_fixed=False,
    runtime_python_files_unchanged=len(read(OUT/'runtime_before.json')),
    model_retrained=False,profit_recalculated=False,overall_goal_complete=False)
save(OUT/'decision.json',decision)
actions=read(BASE/'next_actions.json')
for item in actions:
    if item['id']=='author_group_contact_reinforcement_during_own_chop':
        item.update(status='completed_bounded_close_wick_route',report=stage+'/README.md',
            task='22–23 января автоматически учтены как усиление существующего уровня после закрытия каждого бара. Роль распила, ordinary/LP, реакции, веса и допуск сохранены. Другие виды проторговки не объявлены полностью реализованными.')
    if item['id']=='historical_J0242':
        item['next_source_review']=stage+'/next_source_review/'
        item['task']+=' Повторно проверены исходная группа и отдельное позднее разрешение локального уровня 26 октября; новый вопрос пока не нужен. Продолжить причинное различение этих групп.'
actions.append(dict(id='broader_existing_level_protorgovka_reinforcement',status='remaining_broader_scope',
    task='Текущий потребитель ограничен близким возвратом хвоста при собственной роли распил и ранее доказанной ordinary-группе. Тела через уровень, более дальние хвосты и отдельные ПН-основания не классифицированы. Отсутствие нового признака не является авторским отказом; не вводить обязательную новую реакцию или числовой вес.'))
save(OUT/'next_actions.json',actions)
save(OUT/'questions.json',dict(pending=[],new_question_required=False,
    reason='Правило подтверждено первичной базой и сохранённым авторским ответом. Следующее историческое расхождение также имеет сохранённые ответы.'))
text='''# Усиление существующего уровня при распиле

В исследовательский алгоритм добавлен отдельный учёт близких возвратов хвостом при распиле. Для BTC 88 560,1 бары 22 и 23 января 2026 теперь дают дополнительные подтверждения: первое доступно 23 января в 00:00 UTC, второе — 24 января. Геометрическая роль обоих баров остаётся «распил».

Основание сверено с первичной базой: проторговка у уже существующего уровня может усиливать его, даже когда торговля от него пока запрещена. Нового касания с отскоком после окончания распила не требуется. Источники и точные выдержки сохранены в [source_review/report.json](source_review/report.json).

Обычные касания, ЛП, реакции, числовые баллы и условия допуска сохранены. Новый факт участвует отдельно в прямом сравнении собственных подтверждений соседних уровней, без баллов за количество баров. Он не разрешает сделку и не завершает распил.

Это ограниченный механизм: используются прежние границы близкого контакта 0,08 ATR и 0,15% цены, строгая сторона тела и ранее доказанная собственная группа. Группа пересчитывается на истории до рассматриваемого бара. Эти ограничения — область реализации, а не универсальный авторский закон. Отсутствие факта не означает слабость или отсутствие уровня. Проторговка телами через линию, дальние хвосты и отдельные ПН-основания остаются дальнейшей работой. Время собственной геометрии нельзя использовать как время допуска уровня в торговлю.

Проверки: 106 контролей, девять прежних оценщиков полного среза и отдельная проверка группы J0218 прошли. Пересчитан отбор 690 и 563 сохранённых кандидатов: наборы 19 и 15 рабочих уровней, решения и причины отбора прежние. У 88 560,1 январские подтверждения отсутствуют на срезе 14 января; будущие данные не перенесены назад. Все прежние поля собственной силы совпадают с принятой версией.

Полный сохранённый рынок заканчивается закрытием 22 сентября 2026. Проверка не является новым обнаружением уровней или оценкой доходности. Торговые модели и рабочий код не заменены.

Следующее расхождение J0242 повторно сверено с источниками; оно пока не исправлено. Разрешение локального уровня 115 583 по хаю 26 октября не разрешает автоматически другую группу 115 749. Подробности в next_source_review. Общая работа с уровнями и обучение ещё не завершены. Продолжение — [next_actions.json](next_actions.json).
'''
(OUT/'README.md').write_text(text,encoding='utf8')
def rewrite(value):
    if isinstance(value,str):
        if value==BASE.name+'/candidate': return stage+'/candidate'
        return value.replace(BASE.name+'/replays/',stage+'/replays/')
    if isinstance(value,list): return [rewrite(x) for x in value]
    if isinstance(value,dict): return {k:rewrite(x) for k,x in value.items()}
    return value
for name in ('TRAINING_STATE.json','NEXT_MODEL_TASKS.json'):
    path=T/name; state=read(path)
    for key in list(state):
        if key.startswith('current_level'): state[key]=rewrite(state[key])
    state.update(updated_utc=stamp,current_level_pending_author_question=None,
        current_level_pending_author_questions=[],current_level_author_bar_questions=stage+'/questions.json',
        current_level_next_actions=stage+'/next_actions.json',
        current_level_chop_reinforcement_review=stage+'/README.md',
        current_level_selection_hypothesis_status=decision['status'],
        current_level_latest_evaluated_candidate_promoted=True,
        current_level_latest_evaluated_candidate_promotion_scope='research_pointer_only')
    state['current_pending_author_level_review']=dict(status='resolved',questions=stage+'/questions.json',pending_ids=[])
    state['current_level_selection_replay']=dict(report=stage+'/decision.json',discovery_recomputed=False,
        source_candidate=BASE.name+'/candidate',source_discovery='author_88560_group_20261124/prefixes/current/preselection.json')
    save(path,state)
note=(f'BTC, 24 ноября 2026: {stage}. Близкие возвраты хвостом при собственном распиле теперь '
      'дают отдельное усиление ранее доказанной группы. 88 560,1: 22–23 января учтены после закрытия '
      'соответствующих баров, без переноса на 14 января. Ordinary/LP, реакции, баллы, допуск и окончание '
      'распила сохранены. 106 контролей, 9 оценщиков и J0218 PASS; отбор 690/563 кандидатов сохраняет '
      '19/15 рабочих уровней и все решения. Это ограниченный исследовательский маршрут, не полный '
      'потребитель любой проторговки и не новая торговая модель. Другие основания и исторический J0242 '
      f'остаются открытыми. Следующее — {stage}/next_actions.json; источники — source_review/report.json. '
      'Новых вопросов пока нет. Общий проект не завершён.\n\n')
for name in ('AGENTS.md','TRAINING_HANDOFF.md'):
    path=ROOT/name; first,_,rest=path.read_text(encoding='utf8').partition('\n')
    path.write_text(first+'\n\n'+note+rest.lstrip('\n'),encoding='utf8')
path=ROOT/'.gitignore'; content=path.read_text(encoding='utf8')
allow='!/'+rel(OUT)+'/**/*.py'
if allow not in content: path.write_text(content.rstrip()+'\n'+allow+'\n',encoding='utf8')
for name in ('TRAINING_STATE.json','NEXT_MODEL_TASKS.json'):
    path=T/name; state=read(path)
    for key in list(state):
        if key.endswith('_sha256'):
            companion=state.get(key[:-7])
            if isinstance(companion,str) and companion in ('AGENTS.md','TRAINING_HANDOFF.md','.gitignore'):
                state[key]=sha(ROOT/companion)
    save(path,state)
validate(read(OUT/'baseline.json')); validate(read(OUT/'runtime_before.json'))
save(OUT/'runtime_after.json',read(OUT/'runtime_before.json'))
save(OUT/'root_after.json',{rel(p):sha(p) for p in [ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',ROOT/'.gitignore',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json']})
save(OUT/'completion_report.json',decision)
save(OUT/'manifest.json',{rel(p):sha(p) for p in sorted(OUT.rglob('*')) if p.is_file() and p.name!='manifest.json' and '__pycache__' not in p.parts and p.suffix!='.pyc'})
print(json.dumps(decision,ensure_ascii=False))
