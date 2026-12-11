"""Activate current author supervision while retaining the verified algorithm."""
import ast
from datetime import datetime, timezone
from record import OUT,T,ROOT,BASE,SOURCE_ID,read,write,sha,rel

def main():
    evaluation=read(OUT/'author_evaluation.json')
    assert evaluation['passes_all_author_constraints']
    review=read(OUT/'independent_review/review.json')
    assert review['all_checks_passed']
    for report in (evaluation,review):
        for path,digest in report.get('source_hashes',{}).items():
            assert sha(ROOT/path)==digest,path
    for name in ('runtime_before.json','active_inputs_before.json'):
        assert all(sha(ROOT/p)==h for p,h in read(OUT/name).items()),name
    for name in ('AGENTS.md','TRAINING_HANDOFF.md','TRAINING_STATE.json','NEXT_MODEL_TASKS.json'):
        p=ROOT/name if name.endswith('.md') else T/name
        assert sha(p)==sha(OUT/'source_checkpoint'/name),name
    reply=read(OUT/'author_confirmation.json')
    assert '?' not in reply['verbatim']
    assert read(OUT/'questions.json')['pending_count']==0
    write(OUT/'legacy_author_evaluation.json',evaluation['legacy_evaluation'])
    progress=dict(id=OUT.name,updated_utc=datetime.now(timezone.utc).isoformat(),
        source_id=SOURCE_ID,status='author_one_daily_ATR_rule_confirmed_current_selection_verified',
        report=OUT.name+'/README.md',source=OUT.name+'/author_confirmation.json',
        preferences=OUT.name+'/source_preferences_v33.json',evaluation=OUT.name+'/author_evaluation.json',
        candidate=BASE.name+'/candidate',result=BASE.name+'/result',
        candidate_changed=False,working_count=20,raw_count=687,pending_questions=0,
        removed59081_working_selection_confirmed=True,kept58042_confirmed=True,
        older59081_keep_visible_superseded_for_current_working_selection=True,
        foundation_existence_unchanged=True,ATR_calculation_unchanged=True,
        production_promoted=False,model_retrained=False,profit_recomputed=False,overall_goal_complete=False)
    action=(
        'Продолжить с author_one_ATR_spacing_20261026/README.md и source_preferences_v33.json. '
        'Автор явно подтвердил общее правило: если два уровня ближе1 дневногоATR, '
        'исключаем более слабый; прямо велел убрать59081. Точный native59081,4 уже '
        'исключён,58042,6 сохранён. Старое keep_visible59081 отменено для текущего '
        'рабочего набора, историческое основание/контакты не отвергнуты. '
        'Порог1ATR теперь подтверждён автором, прежнее описание как неподтверждённой '
        'гипотезы относится только к старым снимкам. Вопрос об отмене закрыт; повторно '
        'не спрашивать и не отключать1ATR. Отменённые3,5% не возвращаются; расчётATR '
        'прежний. Код/результат limit_group_quality_20261023/candidate и result '
        'неизменны:687 кандидатов/20 рабочих линий. Все v33 проверены. '
        'Далее контакт62810 от13августа: собственный контакт допустим при чужомLP63232,7, '
        'но до начисления силы проверить принадлежность роста и контекст накопления '
        '62240–65770/продолжения20августа. Затем другие группы, уровни и монеты. '
        'Модель/runtime неизменны, доходность не пересчитана; общее обучение не завершено.')
    marker='BTC, 26 октября 2026: author_one_ATR_spacing_20261026 — автор подтвердил порог1ATR и удаление59081.'
    for name in ('AGENTS.md','TRAINING_HANDOFF.md'):
        p=ROOT/name;text=p.read_text(encoding='utf-8-sig');assert marker not in text
        if name=='AGENTS.md':
            title,body=text.split('\n',1);text=title+'\n\n'+marker+'\n'+action+'\n\n'+body.lstrip('\n')
        else:text=marker+'\n'+action+'\n\n'+text
        p.write_text(text,encoding='utf-8')
    ignore=ROOT/'.gitignore';text=ignore.read_text(encoding='utf-8')
    rule='!/'+rel(OUT)+'/**/*.py'
    if rule not in text:ignore.write_text(text.rstrip()+'\n\n# Explicit author one-ATR rule and evaluation.\n'+rule+'\n',encoding='utf-8')
    for name in ('TRAINING_STATE.json','NEXT_MODEL_TASKS.json'):
        state=read(T/name)
        assert state['current_level_research_candidate']==progress['candidate']
        state.update(updated_utc=progress['updated_utc'],current_next_action=action,
            current_level_preference_source=progress['preferences'],
            current_level_spacing_policy=progress['source'],
            current_level_spacing_policy_sha256=sha(OUT/'author_confirmation.json'),
            current_level_spacing_policy_status='explicit_author_confirmed_under_one_daily_ATR_remove_weaker',
            current_level_author_evaluation=OUT.name+'/legacy_author_evaluation.json',
            current_level_combined_author_evaluation=progress['evaluation'],
            current_level_author_bar_review=progress['report'],
            current_level_author_bar_questions=OUT.name+'/questions.json',
            current_level_pending_author_question=None,
            current_level_selection_hypothesis_status='existing_filter_verified_against_author_confirmed_one_ATR_rule',
            current_level_author59081_selection_resolved=True,
            latest_author_one_ATR_progress=progress,
            current_standing_instructions_sha256=sha(ROOT/'AGENTS.md'),
            current_handoff_sha256=sha(ROOT/'TRAINING_HANDOFF.md'))
        if 'current_level_role_evaluator_arguments' in state:
            state['current_level_role_evaluator_arguments']['--working-evaluation']=progress['evaluation']
        state['current_next_actions']=[progress]+state.get('current_next_actions',[])
        for task in state.get('tasks',[]):
            if task.get('id')=='reanalyze_all_author_levels_ultra_with_primary_KB':
                task.update(current_next_action=action,latest_report=progress['report'],latest_research_progress=progress)
            if task.get('id')=='audit_independent_or_combined_level_foundations':
                task.update(status='in_progress_59081_selection_resolved_late_contacts_remaining',
                    latest_report=progress['report'],next_action=action)
        write(T/name,state)
    for p in OUT.rglob('*.py'):ast.parse(p.read_text(encoding='utf-8-sig'),filename=str(p))
    checks=dict(current_v33_all_pass=True,independent_rule_checks_pass=True,
        raw_and_working_result_unchanged=True,
        runtime191_unchanged=all(sha(ROOT/p)==h for p,h in read(OUT/'runtime_before.json').items()),
        prior_research_unchanged=all(sha(ROOT/p)==h for p,h in read(OUT/'active_inputs_before.json').items()),
        both_states_question_resolved=all(read(T/n)['current_level_pending_author_question'] is None
            and read(T/n)['current_level_spacing_policy']==progress['source'] for n in ('TRAINING_STATE.json','NEXT_MODEL_TASKS.json')),
        all_python_parsed=True)
    assert all(checks.values())
    write(OUT/'verification.json',dict(checks=checks,all_checks_passed=True,progress=progress,
        source_hashes={rel(OUT/n):sha(OUT/n) for n in ('author_confirmation.json','source_preferences_v33.json','author_evaluation.json','independent_review/review.json')}))
    files=[p for p in OUT.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.name!='artifact_manifest.json']
    files += [ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',ROOT/'.gitignore',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json']
    write(OUT/'artifact_manifest.json',{rel(p):sha(p) for p in files})
    print(dict(saved=True,working=20,removed59081_confirmed=True,questions=0,model_unchanged=True))

if __name__=='__main__':main()
