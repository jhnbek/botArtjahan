"""Record verified research outcome; preserve frozen prior work and runtime."""
from pathlib import Path
from datetime import datetime, timezone
import json, hashlib

OUT=Path(__file__).resolve().parent;T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE=T/'mirror_reaction_clock_20261124'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def save(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(p):return p.relative_to(ROOT).as_posix()
def validate(bindings):
    for path,h in bindings.items():assert sha(ROOT/path)==h,path

assert not (OUT/'completion_report.json').exists()
validate(read(BASE/'manifest.json'));validate(read(OUT/'runtime_before.json'))
reports={d:read(OUT/'replays'/d/'report.json') for d in ('2026-01-14','current')}
for report in reports.values():assert report['all_checks_passed']
assert read(OUT/'clock_checks.json')['all_checks_passed']
assert read(OUT/'chop_end_checks.json')['all_checks_passed']
assert read(OUT/'replays/current/gate_summary.json')['all_required_checks_passed']
changed=[p.relative_to(OUT/'candidate').as_posix() for p in (OUT/'candidate').rglob('*.py')
         if sha(p)!=sha(BASE/'candidate'/p.relative_to(OUT/'candidate'))]
assert changed==['engine/level_selection.py'],changed
stamp=datetime.now(timezone.utc).isoformat();stage=OUT.name
summary=('Автор отменил обязательное новое касание с отскоком после окончания распила. '
         'В исследовательском отборе закрытый бар целиком за уровнем снимает unresolved_chop; '
         'новая подтверждённая серия распила снова включает ожидание. '
         'Исторические роли и сравнительная сила сохранены; окончание распила не является ТВХ. '
         'Для 88 560,1 окончание обнаружено после закрытия 3 января 2026. '
         'Предыдущее исправление поздней доступности реакции повторно сверено с первичной базой и проверками.')
decision=dict(updated_utc=stamp,summary=summary,status='verified_research_chop_end_without_recontact',
    research_candidate_promoted=True,production_or_model_promotion=False,
    current_working_before=reports['current']['working_before'],current_working_after=reports['current']['working_after'],
    January_working_before=reports['2026-01-14']['working_before'],January_working_after=reports['2026-01-14']['working_after'],
    local_controls_passed=42,current_required_gates_passed=True,discovery_recomputed=False,
    historical_J0242_fixed=False,January_22_23_strength_consumer_completed=False,
    reasoning_effort_verified=False,overall_goal_complete=False)
save(OUT/'decision.json',decision)
actions=[dict(id='D1_level_return_after_chop',status='completed_research_only',task=summary),
         dict(id='January_same_area_representative_after_chop_end',status='remaining_general_selector_work',
              task='В январском срезе 88560,1 больше не блокируется распилом, но уступает88740 по same_area_qualified_origin несмотря на собственную силу10,8769 против4,7313. Проверить общий приоритет представителя без ручной подмены цены. Также сверить новые январские86113,6/91151 и вытесненные84250/91981,4; изменения причин сохранены в selection_effect_review.json. Текущее прохождениеv46 не является полной проверкой январского исторического выбора.'),
         *[x for x in read(BASE/'next_actions.json') if x['id'] not in ('D1_level_return_after_chop','delayed_mirror_reaction_clock')]]
save(OUT/'next_actions.json',actions)
lines=['# Окончание распила без обязательного нового касания','',summary,'',
       'Уточнение автора сохранено дословно в [author_reply.json](author_reply.json). Первичные фрагменты и их хеши — [method_sources.json](method_sources.json).',
       '', 'Повторная проверка прежней задачи: модуль delayed_mirror_clock не менялся; 26 проверок прошли. Сохраняется физическая реакция 2–8 апреля, доступная только после закрытия 19 ноября. Наличие и сохранность исходных доказательств проверяются; перенос в прошлое не разрешён.',
       '', 'Дополнительно прошли 16 проверок окончания распила: выход вверх/вниз, закрытые префиксы, новые пересечения, повторный распил и отличие ЛП двумя барами.',
       '', '| Срез | Кандидатов | Рабочих до → после | Строк аудита изменилось |', '|---|---:|---:|---:|']
for date,r in reports.items():
    lines.append(f"| {date} | {r['raw_count']} | {r['working_before']} → {r['working_after']} | {len(r['changes'])} |")
lines.extend(['', 'Пересчитан отбор замороженных кандидатов, а не обнаружение уровней или ПН. Полный срез заканчивается 23 сентября 2026; это не актуальная история ноября. Изменения отбора перечислены в replays/*/report.json. Полные выбранные объекты — selected_levels.json; snapshot сохраняет прежний демонстрационный поднабор.',
    '', 'Полный набор: добавлен79 388,5, прежние18 сохранены. Новая линия относится к ранее описанной автором группе, но это не новое присвоение автором точного БСУ и не закрытие всех проверокM08. Январь: число15 сохранено, заменены три представителя. 88 560,1 всё ещё вытесняется88 740 общим приоритетом группы; это отдельная незавершённая задача. См. selection_effect_review.json.',
    '', 'Все девять действующих проверок полного среза прошли. Это не означает завершения всей методики, устранения J0242 или улучшения доходности. Численные веса и торговые входы не изменены; runtime и модель прежние.',
    '', 'Ultra не подтверждён: фактическая настройка текущего запуска не была передана агенту. Повторная проверка выполнена, но отчёт не выдаёт её за запуск с проверенным Ultra.',
    '', 'Продолжение — [next_actions.json](next_actions.json). Вопрос о новом касании закрыт.'])
(OUT/'README.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')

def rewrite(v):
    if isinstance(v,str):
        if v==BASE.name+'/candidate':return stage+'/candidate'
        return v.replace(BASE.name+'/replays/',stage+'/replays/')
    if isinstance(v,list):return [rewrite(x) for x in v]
    if isinstance(v,dict):return {k:rewrite(x) for k,x in v.items()}
    return v
for filename in ('TRAINING_STATE.json','NEXT_MODEL_TASKS.json'):
    path=T/filename;state=read(path)
    for key in list(state):
        if key.startswith('current_level'):state[key]=rewrite(state[key])
    state['updated_utc']=stamp
    state['current_level_pending_author_question']=None
    state['current_level_pending_author_questions']=[]
    state['current_level_author_bar_questions']=stage+'/questions.json'
    state['current_pending_author_level_review']=dict(status='resolved',questions=stage+'/questions.json',pending_ids=[])
    state['current_level_next_actions']=stage+'/next_actions.json'
    state['current_level_chop_end_review']=stage+'/README.md'
    state['current_level_selection_hypothesis_status']=decision['status']
    state['current_level_selection_replay']=dict(report=stage+'/decision.json',discovery_recomputed=False,
        source_candidate=BASE.name+'/candidate',source_discovery='author_88560_group_20261124/prefixes/current/preselection.json')
    state['current_level_latest_evaluated_candidate_promoted']=True
    state['current_level_latest_evaluated_candidate_promotion_scope']='research_pointer_only'
    save(path,state)
note=f'BTC, 24 ноября 2026: {stage}. {summary} Проверки 42/42 и девять текущих оценщиков PASS. Полный набор18→19: добавлен79388,5, прежние18 сохранены. Январь15→15 с тремя заменами;88560,1 больше не блокируется распилом, но по-прежнему вытесняется88740 правилом представителя группы. Следующее — общий приоритет представителя; не выдавать текущийPASS за полную историческую проверку. Нового вопроса нет. Исторический J0242, усиление22–23января и остальные группы открыты. Полный отчёт и следующий список — {stage}/README.md и next_actions.json. Ultra не подтверждён; не утверждать переключение модели.\n\n'
for filename in ('AGENTS.md','TRAINING_HANDOFF.md'):
    path=ROOT/filename;first,_,rest=path.read_text(encoding='utf-8').partition('\n')
    path.write_text(first+'\n\n'+note+rest.lstrip('\n'),encoding='utf-8')
path=ROOT/'.gitignore';content=path.read_text(encoding='utf-8');allow='!/'+rel(OUT)+'/**/*.py'
if allow not in content:path.write_text(content.rstrip()+'\n'+allow+'\n',encoding='utf-8')
for filename in ('TRAINING_STATE.json','NEXT_MODEL_TASKS.json'):
    path=T/filename;state=read(path)
    for key in list(state):
        if key.endswith('_sha256'):
            companion=state.get(key[:-7])
            if isinstance(companion,str) and companion in ('AGENTS.md','TRAINING_HANDOFF.md','.gitignore'):state[key]=sha(ROOT/companion)
    save(path,state)
validate(read(BASE/'manifest.json'));validate(read(OUT/'runtime_before.json'))
save(OUT/'runtime_after.json',read(OUT/'runtime_before.json'))
save(OUT/'root_after.json',{rel(p):sha(p) for p in [ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',ROOT/'.gitignore',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json']})
save(OUT/'completion_report.json',decision)
save(OUT/'manifest.json',{rel(p):sha(p) for p in sorted(OUT.rglob('*')) if p.is_file() and p.name!='manifest.json' and '__pycache__' not in p.parts and p.suffix!='.pyc'})
print(json.dumps(decision,ensure_ascii=False))
