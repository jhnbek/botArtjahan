"""Save diagnostic continuation while preserving the accepted candidate and model."""
from datetime import datetime,timezone
import json
from prepare import OUT,T,ROOT,BASE,read,write,sha


def main():
    checks={}
    def check(name,value):
        checks[name]=bool(value)
        if not value:raise AssertionError(name)
    summary=read(OUT/'summary.json')
    check('root_consolidation_pass',summary['all_checks_passed'])
    check('root_checked_bindings_current',all(sha(ROOT/p)==h for p,h in summary['checked_bindings'].items()))
    for name in ['cross_review.json','april_mirror_independent_review.json']:
        r=read(OUT/name)
        check(name+'_pass',r['all_checks_passed'])
        check(name+'_bindings',all(sha(ROOT/p)==h for p,h in r['checked_hashes'].items()))
    for name in ['source_bindings.json','runtime_before.json']:
        check(name+'_unchanged',all(sha(ROOT/p)==h for p,h in read(OUT/name).items()))
    states={}
    for name in ['TRAINING_STATE.json','NEXT_MODEL_TASKS.json']:
        state=read(T/name);before=read(OUT/'source_checkpoint'/name)
        check(name+'_research_candidate_preserved',state['current_level_research_candidate']==before['current_level_research_candidate']==f'{BASE.name}/candidate')
        check(name+'_model_preserved',state['current_model']==before['current_model']=='LP_runtime_guard_20261014/model.json')
        check(name+'_task_queue_preserved',[x.get('id') for x in state.get('tasks',[])]==[x.get('id') for x in before.get('tasks',[])])
        states[name]=state
    now=datetime.now(timezone.utc).isoformat()
    next_action=(
        'Продолжить BTC с unlabelled_origin_review_20261016/README.md. Все пять неопределённых '
        'изменений разобраны в трёх группах; действующий исследовательский кандидат остаётся '
        'mirror_availability_20261016/candidate, предпочтения v13 и рабочая модель прежние. '
        '83 774,3 получил прибавку 6,803799 от декабрьского подтверждения, а не своего тела '
        '6 апреля. Полные роли Apr20 chop и Dec1 foreign LP1 отсутствуют в локальном '
        'потребителе из-за заданного окна; это различие областей, не доказанный авторский '
        'запрет. 86 099 от13апреля образует зеркало с2декабря, но его апрельский бар — '
        'возвращающий и прокалывающий бар LP2 относительно85 007,7. Автору уже отправлен '
        'конкретный вопрос о сохранении этой линии; pending_author_question.json, не '
        'дублировать вопрос и не считать молчание подтверждением. У90 599,9/90 589,8 '
        'выбор изменился из-за канального признака: Close8Dec90598 между ценами даёт '
        '18/30 вместо17/30, +1 структурный балл. Рабочие оценки обоих прежние. '
        'Все пять author labels пока unknown. После ответа связать смысл с источниками '
        'и проверить допустимое обобщение; отдельно исследовать устойчивость канального '
        'представителя. Не вводить глобальный ban чужих LP/LP2/chop и не расширять '
        'исключение Sep18 автоматически. Сохранить контроли117896.7,97963.2,59081.4. '
        'Новые цены, баллы, допуски и обучение модели на этом диагностическом этапе '
        'не менялись. Общая задача не завершена.'
    )
    marker='Актуальное продолжение BTC, 16 октября 2026: unlabelled_origin_review_20261016.'
    handoff=ROOT/'TRAINING_HANDOFF.md';prior=handoff.read_text(encoding='utf-8-sig')
    if not prior.startswith(marker):handoff.write_text(marker+'\n'+next_action+'\n\n'+prior,encoding='utf-8')
    instructions=ROOT/'AGENTS.md';prior=instructions.read_text(encoding='utf-8-sig')
    if marker not in prior:
        title,rest=prior.split('\n',1)
        instructions.write_text(title+'\n\n'+marker+'\n'+next_action+'\n\n'+rest.lstrip('\n'),encoding='utf-8')
    progress=dict(id='BTC_five_unlabelled_origin_reviews',status='bounded_diagnoses_complete_author_assessment_pending',
        updated_utc=now,report=f'{OUT.name}/README.md',summary=f'{OUT.name}/summary.json',
        pending_author_question=f'{OUT.name}/pending_author_question.json',reviewed_groups=3,
        exact_origins=5,author_status='unknown',candidate_changed=False,working_selection_changed=False,
        model_retrained=False,production_promoted=False,overall_goal_complete=False)
    for name,state in states.items():
        state.update(updated_utc=now,current_next_action=next_action,
            current_level_origin_review=f'{OUT.name}/summary.json',
            current_level_pending_author_question=f'{OUT.name}/pending_author_question.json',
            latest_BTC_unlabelled_origins_progress=progress,
            previous_state_archive_before_unlabelled_origins=f'{OUT.name}/source_checkpoint/{name}',
            current_standing_instructions_sha256=sha(instructions),current_handoff_sha256=sha(handoff))
        state['current_next_actions']=[progress]+[x for x in state.get('current_next_actions',[]) if x.get('id')!=progress['id']]
        for task in state.get('tasks',[]):
            if task.get('id')=='reanalyze_all_author_levels_ultra_with_primary_KB':
                task.update(latest_research_progress=progress,current_next_action=next_action)
        (T/name).write_text(json.dumps(state,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    scope=read(OUT/'scope.json');scope.update(bounded_reviews_complete=True,
        pending_author_questions=['BTC_86099_April13_origin_quality'],candidate_changed=False,model_changed=False)
    write('scope.json',scope)
    write('publication_verification.json',dict(published_utc=now,checks=checks,all_checks_passed=all(checks.values()),
        diagnostic_checkpoint_saved=True,accepted_candidate=f'{BASE.name}/candidate',
        candidate_promoted=False,active_model_changed=False,author_labels_changed=False,overall_goal_complete=False))
    paths=[p for p in OUT.rglob('*') if p.is_file() and p.name!='artifact_manifest.json' and '__pycache__' not in p.parts]
    paths.extend([instructions,handoff,ROOT/'.gitignore',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json'])
    write('artifact_manifest.json',{p.relative_to(ROOT).as_posix():sha(p) for p in paths})
    print(dict(checks_passed=len(checks),artifact_bindings=len(paths),candidate_changed=False,active_model_changed=False))


if __name__=='__main__':main()
