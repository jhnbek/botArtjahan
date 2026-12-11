"""Promote only verified bounded research selection; freeze rejected trials."""
from pathlib import Path
from datetime import datetime, timezone
import json, hashlib
OUT=Path(__file__).resolve().parent;T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE=T/'author_chop_end_20261124'
def read(p):return json.loads(p.read_text(encoding='utf8'))
def save(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(p):return p.relative_to(ROOT).as_posix()
def validate(bindings):
    for p,h in bindings.items():assert sha(ROOT/p)==h,p
assert not (OUT/'completion_report.json').exists()
validate(read(OUT/'baseline.json'));validate(read(OUT/'runtime_before.json'))
validate(read(BASE/'manifest.json'))
experiments=['representative_priority_20261124','nested_boundary_quality_20261124','own_evidence_dominance_20261124']
for name in experiments:validate(read(T/name/'manifest.json'))
reports={d:read(OUT/'replays'/d/'report.json') for d in ['current','2026-01-14']}
for r in reports.values():
    assert r['all_checks_passed'];validate(r['source_hashes'])
assert reports['current']['working_identities_unchanged'] and not reports['current']['changes']
assert [x[0] for x in reports['2026-01-14']['added_working']]==[88560.1]
assert [x[0] for x in reports['2026-01-14']['removed_working']]==[88740.0]
assert reports['2026-01-14']['working_after']==15
controls=[read(OUT/n) for n in ['preference_checks.json','clock_checks.json','chop_end_checks.json']]
assert all(r['all_checks_passed'] for r in controls)
assert read(OUT/'replays/current/gate_summary.json')['all_required_checks_passed']
guard=read(OUT/'collateral_review/J0218_current_role_bridge.json')
assert guard['status']=='PASS'
review=read(OUT/'code_review/report.json')
assert not review['code_findings']
for r in review['replays'].values():
    assert r['status']=='reviewed' and r['all_replacement_checks_passed']
    assert not r['bad_own_clock_fields']
    validate(r['source_hashes'])
validate(review['source_hashes'])
collateral=read(OUT/'collateral_review/january_trial_review.json')
assert all(collateral['checks'].values())
validate(collateral['source_hashes'])
for source in read(OUT/'method_sources.json')['sources']:
    assert sha(ROOT/source['path'])==source['sha256']
changed=[p.relative_to(OUT/'candidate').as_posix() for p in (OUT/'candidate').rglob('*.py')
         if not (BASE/'candidate'/p.relative_to(OUT/'candidate')).exists()
         or sha(p)!=sha(BASE/'candidate'/p.relative_to(OUT/'candidate'))]
assert sorted(changed)==['engine/level_selection.py','engine/own_evidence_preference.py'],changed
stamp=datetime.now(timezone.utc).isoformat();stage=OUT.name
control_count=sum(len(r['checks']) for r in controls)
summary=('Исправлен прямой выбор представителя соседней группы: более ранняя дата зеркала '
         'не блокирует уровень с более сильными собственными подтверждениями, когда проверяемые '
         'семейства признаков не противоречат этому сравнению. Это ограниченная инженерная '
         'гипотеза, а не новый универсальный порог автора. Порядок перебора, допуск, веса, '
         'касания, реакции и правило окончания распила сохранены.')
decision=dict(updated_utc=stamp,status='verified_bounded_direct_own_evidence_representative',
    summary=summary,research_candidate_promoted=True,production_or_model_promotion=False,
    current_working_before=19,current_working_after=19,current_audit_identical=True,
    January_working_before=15,January_working_after=15,
    January_replacement=dict(removed=88740.0,added=88560.1),
    local_controls_passed=control_count,current_required_gates_passed=9,
    J0218_source_role_bridge_passed=True,discovery_recomputed=False,
    historical_J0242_fixed=False,January_22_23_strength_consumer_completed=False,
    model_retrained=False,profit_recalculated=False,overall_goal_complete=False,
    rejected_trials=experiments)
save(OUT/'decision.json',decision)
actions=read(BASE/'next_actions.json')
for item in actions:
    if item['id']=='January_same_area_representative_after_chop_end':
        item.update(status='completed_bounded_research_selection',task=(
            'На14января88560.1 автоматически заменяет88740; остальные14выбранных идентичностей сохранены. '
            'Полный текущий аудит690кандидатов/19рабочих идентичен. Это не полная историческая проверка всех январских уровней.'))
actions.insert(0,dict(id='source_group_regression_guard_J0218',status='required_for_future_selection_changes',
    task='При последующих изменениях проверять сохранённые группы по датированным хвостам и ролям, а не только точной цене представителя. Подключить evaluate_j0218_role_bridge.py из nested_boundary_quality_20261124/catalogue_review; исходный strict ordinary-core guard пропускал ту же группу при смене роли одного бара. Это review-gate, не blacklist алгоритма.'))
save(OUT/'next_actions.json',actions)
lines=['# Прямое сравнение собственных подтверждений уровней','',summary,'',
    'На срезе14января2026 выбран88 560,1/High2апреля2025 вместо88 740/High24марта2025. Число рабочих уровней15; остальные14идентичностей сохранены. 88 740 не получает новую отрицательную авторскую метку. Внутренняя цепочка: новый прямой выбор88565.5 против88740, затем прежний фильтр значимости опоры исключает88565.5 и сохраняет88560.1; это не утверждение прямой первой замены именно на88560.1.',
    '', 'На полном сохранённом срезе все19рабочих уровней и весь аудит690кандидатов совпадают с предыдущей принятой версией. Последний закрытый бар22сентября2026; это не рынок ноября.',
    '', f'Проверки: {control_count}контроля, девять прежних оценщиков полного среза и датированный контроль группыJ0218 прошли. Пересчитан отбор563/690замороженных кандидатов; нового обнаружения уровней, обучения модели или расчёта доходности не было.',
    '', 'Сравнение использует отдельные уже рассчитанные признаки: обычные касания, подтвержденияЛП, тело/приход движения, реакции, излом, удержание и распил. Больший балл сам по себе не разрешает замену. Отсутствие какого-либо признака не запрещает уровень: при противоречии новый механизм просто не заменяет прежнего представителя. ЛП не получает обычную реакцию или прибыль сделки.',
    '', 'Источники и границы интерпретации — [method_sources.json](method_sources.json); независимые проверки — code_review/report.json и collateral_review/january_trial_review.json. Числа8/3касаний и9/8ЛП относятся к собственным профилям данной пары, не к успешным сделкам.',
    '', 'Три более широких опыта не приняты. Первые два возвращали отвергнутую группу около65 580–65 596 вместо65 770. Третий сохранял правильный результат на двух срезах, но имел общий риск косвенной перестановки третьего кандидата. Финальная версия сравнивает только текущую пару в прежнем порядке.',
    '', 'Производный каталог обновляет выбранные записи/флаги из свежего отбора; сертификаты формирования остаются замороженными. Это исправление отчётности, не новое доказательство уровня.',
    '', 'Остаются общий учёт подтверждений22–23января, историческийJ0242, остальные группы и монеты. Дополнительных вопросов автору для этого этапа нет. Продолжение — [next_actions.json](next_actions.json).']
(OUT/'README.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
def rewrite(v):
    if isinstance(v,str):
        if v==BASE.name+'/candidate':return stage+'/candidate'
        return v.replace(BASE.name+'/replays/',stage+'/replays/')
    if isinstance(v,list):return [rewrite(x) for x in v]
    if isinstance(v,dict):return {k:rewrite(x) for k,x in v.items()}
    return v
for name in ['TRAINING_STATE.json','NEXT_MODEL_TASKS.json']:
    path=T/name;state=read(path)
    for key in list(state):
        if key.startswith('current_level'):state[key]=rewrite(state[key])
    state.update(updated_utc=stamp,current_level_pending_author_question=None,
        current_level_pending_author_questions=[],current_level_author_bar_questions=stage+'/questions.json',
        current_level_next_actions=stage+'/next_actions.json',
        current_level_representative_evidence_review=stage+'/README.md',
        current_level_selection_hypothesis_status=decision['status'],
        current_level_latest_evaluated_candidate_promoted=True,
        current_level_latest_evaluated_candidate_promotion_scope='research_pointer_only',
        current_level_source_group_regression_guard='nested_boundary_quality_20261124/catalogue_review/evaluate_j0218_role_bridge.py',
        current_level_rejected_representative_trials=experiments)
    state['current_pending_author_level_review']=dict(status='resolved',questions=stage+'/questions.json',pending_ids=[])
    state['current_level_selection_replay']=dict(report=stage+'/decision.json',discovery_recomputed=False,
        source_candidate=BASE.name+'/candidate',source_discovery='author_88560_group_20261124/prefixes/current/preselection.json')
    save(path,state)
note=(f'BTC,24ноября2026: {stage}. Прямое сравнение собственных подтверждений в прежнем порядке заменяет '
      f'на14января88740→88560.1;15рабочих, остальные14прежние. Полный аудит690кандидатов/19рабочих идентичен. '
      f'{control_count}контроля,9текущих оценщиков иJ0218source-role guard PASS. Веса/допуск/реакции/окончаниераспила '
      'неизменны. Три широких варианта отвергнуты; не возвращать их. Этот direct-override — ограниченная инженерная '
      'гипотеза, не универсальное правило автора и не переобученная модель. Следующее:22–23января, историческийJ0242 '
      f'и оставшиеся группы. Новых вопросов нет; общий проект не завершён. См.{stage}/README.md,next_actions.json.\n\n')
for name in ['AGENTS.md','TRAINING_HANDOFF.md']:
    path=ROOT/name;first,_,rest=path.read_text(encoding='utf8').partition('\n')
    path.write_text(first+'\n\n'+note+rest.lstrip('\n'),encoding='utf8')
path=ROOT/'.gitignore';content=path.read_text(encoding='utf8')
for name in [*experiments,stage]:
    allow='!/'+rel(T/name)+'/**/*.py'
    if allow not in content:content=content.rstrip()+'\n'+allow+'\n'
path.write_text(content,encoding='utf8')
for name in ['TRAINING_STATE.json','NEXT_MODEL_TASKS.json']:
    path=T/name;state=read(path)
    for key in list(state):
        if key.endswith('_sha256'):
            companion=state.get(key[:-7])
            if isinstance(companion,str) and companion in ['AGENTS.md','TRAINING_HANDOFF.md','.gitignore']:
                state[key]=sha(ROOT/companion)
    save(path,state)
validate(read(BASE/'manifest.json'));validate(read(OUT/'runtime_before.json'))
save(OUT/'runtime_after.json',read(OUT/'runtime_before.json'))
save(OUT/'root_after.json',{rel(p):sha(p) for p in [ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',ROOT/'.gitignore',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json']})
save(OUT/'completion_report.json',decision)
save(OUT/'manifest.json',{rel(p):sha(p) for p in sorted(OUT.rglob('*')) if p.is_file() and p.name!='manifest.json' and '__pycache__' not in p.parts and p.suffix!='.pyc'})
print(json.dumps(decision,ensure_ascii=False))
