"""Promote only the checked research clock; preserve runtime and unresolved work."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json

OUT=Path(__file__).resolve().parent;T=OUT.parent;BASE=T/'author_88560_group_20261124'
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
rel=lambda p:p.relative_to(ROOT).as_posix()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def save(p,value):p.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def validate(bindings):
    for path,h in bindings.items():assert sha(ROOT/path)==h,path

assert not (OUT/'completion_report.json').exists(),'completed stage is immutable'
validate(read(OUT/'baseline.json'));validate(read(BASE/'manifest.json'))
validate(read(OUT/'runtime_before.json'))
changed=[p.relative_to(OUT/'candidate').as_posix() for p in sorted((OUT/'candidate').rglob('*.py'))
         if not (BASE/'candidate'/p.relative_to(OUT/'candidate')).exists()
         or sha(p)!=sha(BASE/'candidate'/p.relative_to(OUT/'candidate'))]
assert changed==['engine/delayed_mirror_clock.py','engine/level_selection.py'],changed
save(OUT/'code_changes.json',dict(changed_files=changed,
    PN_discovery_and_guard_dependencies_unchanged=True,
    selection_clock_only=True,
    code_hashes={rel(OUT/'candidate'/name):sha(OUT/'candidate'/name) for name in changed}))
tests=read(OUT/'clock_checks.json');assert tests['all_checks_passed'];validate(tests['source_hashes'])
gates=read(OUT/'replays/current/gate_summary.json');assert gates['all_required_checks_passed'];validate(gates['source_hashes'])
reports={date:read(OUT/'replays'/date/'report.json') for date in ['2026-01-14','current']}
for date,r in reports.items():
    assert r['all_checks_passed'];validate(r['source_hashes'])
    old=read(BASE/'prefixes'/date/'working_selection.json')
    new=read(OUT/'replays'/date/'working_selection.json')
    assert old==new,(date,'selected evidence changed')
    validate(read(BASE/'prefixes'/date/'verification.json')['source_hashes'])
questions=read(OUT/'questions.json')
assert len(questions['pending'])==1 and questions['pending'][0]['answer'] is None
question=questions['pending'][0]
stamp=datetime.now(timezone.utc).isoformat();stage=OUT.name
summary=('Исправлена дата доступности старой реакции у доказанной зеркальной группы после чужого ЛП двумя барами: '
         'физическое движение и позднее подтверждение учитываются раздельно. '
         'Для 88 560,1 реакция 2–8 апреля доступна только после закрытия 19 ноября. '
         'На 14 января исчезла ошибочная причина no_fast_strong_reaction, но unresolved_chop сохранён. '
         'Отдельное изменение правила окончания распила не внедрено; автору задан вопрос о целом D1 3 января. '
         'Январские подтверждения 22–23 января не перенесены назад, общий потребитель их усиления остаётся задачей.')
decision=dict(updated_utc=stamp,status='verified_research_delayed_mirror_reaction_clock',
    promote_research_candidate=True,production_or_model_promotion=False,summary=summary,
    local_controls=tests['passed'],current_required_gates_passed=True,
    current_working_before=reports['current']['working_before'],current_working_after=reports['current']['working_after'],
    January_working_before=reports['2026-01-14']['working_before'],January_working_after=reports['2026-01-14']['working_after'],
    selected_evidence_unchanged_in_both_frames=True,discovery_recomputed=False,
    historical_J0242_fixed=False,January_22_23_strength_consumer_completed=False,
    pending_question_id=question['id'],overall_goal_complete=False)
save(OUT/'decision.json',decision)
actions=[dict(id='delayed_mirror_reaction_clock',status='completed_research_only',task=summary),
    dict(id='D1_level_return_after_chop',status='awaiting_author_clarification',question_id=question['id'],
         task='Получить ответ о D1 3 января и только затем менять соответствующий фильтр. Остальная работа не заблокирована.'),
    *[x for x in read(BASE/'next_actions.json') if x['id'] not in ('88560_group_after_foreign_LP2','J0232_changed_dated_mirror_pair','J0234_January_admission_transition')]]
save(OUT/'next_actions.json',actions)
readme=f'''# Зеркальная группа: движение раньше, подтверждение позже

{summary}

Первичная база отдельно описывает позднее подтверждение хвоста прежнего ЛП и сильное движение от той же цены (строки 681–695). Контекст и хеши: [method_sources.json](method_sources.json). Это общее исправление времени доступности, без цен и дат примера в коде.

Проверяются закрытость доказательства, собственные обычные роли обоих концов зеркала, все текущие чужие владельцы, исходные OHLC и ATR. Ручные исключения, собственные ЛП/распил и ограничения принадлежности движения сохранены. Реакция не разрешает историческую сделку до формирования уровня.

## Проверки

{tests['passed']} положительных и отрицательных контролей прошли. Повторно рассчитан **отбор всех сохранённых кандидатов**, а не поиск уровней: 563 кандидата на 14 января и 690 в полном сохранённом наборе. Исходные геометрия, ПН и каталог взяты из замороженного этапа; это явно отмечено в происхождении снимков.

| Срез | Рабочие уровни до → после | Изменённые строки аудита |
|---|---:|---:|
| 14 января 2026 | {reports['2026-01-14']['working_before']} → {reports['2026-01-14']['working_after']} | {len(reports['2026-01-14']['changes'])} |
| Полный сохранённый набор до 23 сентября 2026 | {reports['current']['working_before']} → {reports['current']['working_after']} | {len(reports['current']['changes'])} |

Выбранные уровни и все их сохранённые доказательства совпали. Собственная сравнительная сила всех кандидатов также совпала. В январском срезе восстановлены реакции четырёх ранее отклонённых кандидатов; они остаются отклонены по другим причинам. Изменения причин и представителей других отклонённых строк перечислены в [январском отчёте](replays/2026-01-14/report.json).

Все девять действующих проверок текущего набора прошли: [результат](replays/current/gate_summary.json). Исторический конфликт J0242 не исправлен. Торговая модель, входы, прибыльность и рабочий торговый код не менялись.

## Вопрос автору и продолжение

{question['question']}

![Реальные дневные бары](BTC_88560_January_departure.png)

В базе отлипание целым баром и возврат описаны в контексте H1. На отбор D1 правило пока автоматически не перенесено. См. [questions.json](questions.json) и [next_actions.json](next_actions.json). Усиление от подтверждений 22–23 января, остальные группы уровней и J0242 остаются открытыми.
'''
(OUT/'README.md').write_text(readme,encoding='utf-8')
oldprefix=BASE.name+'/prefixes/current/'
newprefix=stage+'/replays/current/'
available={p.relative_to(OUT/'replays/current').as_posix() for p in (OUT/'replays/current').rglob('*') if p.is_file()}
def rewrite(value):
    if isinstance(value,str):
        if value==BASE.name+'/candidate':return stage+'/candidate'
        if oldprefix in value:
            suffix=value.split(oldprefix,1)[1]
            # Discovery inputs and their old verification remain explicitly frozen.
            if suffix in available:return value.replace(oldprefix,newprefix)
        return value
    if isinstance(value,list):return [rewrite(x) for x in value]
    if isinstance(value,dict):return {k:rewrite(v) for k,v in value.items()}
    return value
for filename in ('TRAINING_STATE.json','NEXT_MODEL_TASKS.json'):
    path=T/filename;state=read(path)
    for key in list(state):
        if key.startswith('current_level') and key!='current_level_LP2_group_trial':
            state[key]=rewrite(state[key])
    state['updated_utc']=stamp
    state['current_level_research_candidate']=stage+'/candidate'
    state['current_level_experimental_candidate']=stage+'/candidate'
    state['current_level_research_snapshot']=newprefix+'snapshot.json'
    state['current_level_working_selection']=newprefix+'working_selection.json'
    state['current_level_latest_evaluated_candidate']=stage+'/candidate'
    state['current_level_latest_evaluated_candidate_promoted']=True
    state['current_level_latest_evaluated_candidate_promotion_scope']='research_pointer_only'
    state['current_level_selection_replay']=dict(report=stage+'/decision.json',
        discovery_recomputed=False,source_candidate=BASE.name+'/candidate',
        source_discovery=BASE.name+'/prefixes/current/preselection.json')
    state['current_level_delayed_mirror_clock_review']=stage+'/README.md'
    state['current_level_delayed_mirror_clock_checks']=stage+'/clock_checks.json'
    state['current_level_pending_author_question']=question
    state['current_level_author_bar_questions']=stage+'/questions.json'
    state['current_pending_author_level_review']=dict(status='awaiting_author_clarification',
        questions=stage+'/questions.json',pending_ids=[question['id']])
    state['current_level_next_actions']=stage+'/next_actions.json'
    state['current_level_v46_constraints_pass']=True
    state['current_level_legacy_constraint_fields_scope']='Historical version flags are archived. Current v46 gates pass; broader historical and January reinforcement work remains.'
    inputs=state.get('current_level_conditional_local_evaluator_inputs')
    if isinstance(inputs,dict):
        inputs['verification']=rel(OUT/'replays/current/report.json')
        inputs['manifest']=rel(OUT/'replays/current/manifest.json')
        inputs['preselection']=rel(BASE/'prefixes/current/preselection.json')
    save(path,state)
note=f'BTC, 24 ноября 2026: {stage}. {summary} Контроли {tests["passed"]}/{tests["passed"]} PASS; отбор сохранённых 563/690 кандидатов: 15/18 рабочих уровней и их доказательства прежние, девять текущих оценщиков PASS. Новый поиск/ПН не запускались. Активный исследовательский candidate здесь, источник предпочтений v46 прежний; runtime/модели неизменны. Вопрос и следующие задачи — questions.json/next_actions.json. Исторический J0242 и общая работа не завершены.\n\n'
for name in ('AGENTS.md','TRAINING_HANDOFF.md'):
    path=ROOT/name;content=path.read_text(encoding='utf-8');first,sep,rest=content.partition('\n')
    path.write_text(first+'\n\n'+note+rest.lstrip('\n'),encoding='utf-8')
path=ROOT/'.gitignore';content=path.read_text(encoding='utf-8')
allow='!/'+rel(OUT)+'/**/*.py'
if allow not in content:path.write_text(content.rstrip()+'\n'+allow+'\n',encoding='utf-8')
# Refresh documented mutable-file bindings without altering historical sources.
for filename in ('TRAINING_STATE.json','NEXT_MODEL_TASKS.json'):
    path=T/filename;state=read(path)
    for key,value in list(state.items()):
        if key.endswith('_sha256'):
            companion=state.get(key[:-7])
            if isinstance(companion,str) and companion in ('AGENTS.md','TRAINING_HANDOFF.md','.gitignore'):
                state[key]=sha(ROOT/companion)
    save(path,state)
validate(read(BASE/'manifest.json'));validate(read(OUT/'runtime_before.json'))
save(OUT/'runtime_after.json',read(OUT/'runtime_before.json'))
save(OUT/'root_after.json',{rel(p):sha(p) for p in [ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',ROOT/'.gitignore',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json']})
save(OUT/'completion_report.json',dict(updated_utc=stamp,recorded=True,research_candidate_promoted=True,
    runtime_changed=False,model_changed=False,overall_goal_complete=False,pending_question=question['id'],decision=decision))
save(OUT/'manifest.json',{rel(p):sha(p) for p in sorted(OUT.rglob('*'))
    if p.is_file() and p.name!='manifest.json' and '__pycache__' not in p.parts and p.suffix!='.pyc'})
print(json.dumps(dict(recorded=True,research_candidate_promoted=True,pending_questions=1)))
