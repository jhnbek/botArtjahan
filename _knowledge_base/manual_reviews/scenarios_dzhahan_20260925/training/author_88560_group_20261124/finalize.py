"""Publish verified research status, retaining frozen evidence and trading files."""
from common import *
from datetime import datetime, timezone

assert not (OUT/'completion_report.json').exists()
validate(read(OUT/'baseline.json')['source_hashes'])
for filename in ('runtime_before.json','frozen_previous_stage.json','frozen_baseline.json'):
    validate(read(OUT/filename))
decision=read(OUT/'decision.json');promote=decision['promote_research_candidate']
for path in (OUT/'source_review/report.json',OUT/'J0232_review/report.json',
             OUT/'implementation_review/report.json',OUT/'independent_code_review/report.json',
             OUT/'cache_review/report.json',OUT/'historical_change_review/report.json',
             OUT/'current_change_review/report.json'):
    report=read(path);validate(report.get('source_hashes',report.get('sources')))
    checks=report['checks']
    assert (all(checks.values()) if isinstance(checks,dict) else all(c.get('passed',c.get('pass')) is True for c in checks)),path
for folder in (OUT/'prefixes').iterdir():
    report=read(folder/'verification.json');validate(report['source_hashes'])
    validate(read(folder/'manifest.json'))
    assert report['all_checks_passed']
if promote:
    assert read(OUT/'prefixes/current/gate_summary.json')['all_required_checks_passed']
    assert decision['independent_code_review_passed']
    assert decision['bounded_regression_passed']
    comparison=read(OUT/'prefixes/current/baseline_comparison.json')
    assert not comparison['added_working'] and not comparison['removed_working']
    assert not comparison['changed_rows']
now=datetime.now(timezone.utc).isoformat();stage=OUT.name
next_text=decision['next_action']
actions=[dict(id='88560_group_after_foreign_LP2',status=decision['status'],
    task=decision['summary'],report=stage+'/README.md',verification=stage+'/decision.json'),
    dict(id='author_group_contact_reinforcement_during_own_chop',status='remaining_general_consumer_work',
        task='Авторские подтверждения 22–23 января сохранены отдельно. Согласовать общий учёт усиления существующего уровня '
             'при собственной роли распил, сохраняя геометрию, закрытые даты и оценку пригодности; не назначать произвольный вес.',
        report=stage+'/source_review/report.json'),
    dict(id='J0232_changed_dated_mirror_pair',status='bounded_source_review_complete',
        task='Исходная и нынешняя пары различаются; прежнее подтверждение 19 апреля и отдельный отказ от 5 апреля сверены. '
             'Нет нового ценового запрета, исторический момент допуска не заявлен.',report=stage+'/J0232_review/report.json')]
exclude={'88560_foreign_LP2_origin_and_window_scope','J0232_changed_dated_mirror_pair'}
actions.extend(x for x in read(PREV/'next_actions.json') if x['id'] not in exclude)
save(OUT/'next_actions.json',actions)
progress=dict(updated_utc=now,status=decision['status'],report=stage+'/README.md',
    author_reply=stage+'/author_reply.json',preferences=stage+'/source_preferences_v46.json',
    source_review=stage+'/source_review/report.json',candidate=stage+'/candidate',
    decision=stage+'/decision.json',prefix_comparison=stage+'/prefix_comparison.json',
    J0232_review=stage+'/J0232_review/report.json',pending_author_questions=[],
    active_candidate_changed=promote,model_changed=False,profitability_recomputed=False,
    historical_J0242_fixed=False,all_author_semantics_implemented=False)
newbase=stage+'/prefixes/current/'
for filename in ('TRAINING_STATE.json','NEXT_MODEL_TASKS.json'):
    path=T/filename;s=read(path)
    assert s['current_level_research_candidate']==BASE.name+'/candidate'
    s['updated_utc']=now;s['latest_BTC_88560_group_confirmation_progress']=progress
    s['current_next_action']=next_text;s['current_next_actions']=actions
    s['current_level_preference_source']=stage+'/source_preferences_v46.json'
    s['current_level_author_group_confirmation_review']=stage+'/source_review/report.json'
    s['current_level_LP2_group_trial']=stage+'/candidate'
    s['current_level_LP2_group_trial_decision']=stage+'/decision.json'
    s['current_level_native_window_scope_review']=stage+'/prefix_comparison.json'
    s['current_level_next_source_group_review']=stage+'/J0232_review/report.json'
    s['current_pending_author_level_review']=dict(status='answered',questions=stage+'/questions.json',pending_ids=[])
    s['current_level_pending_author_question']=None;s['current_level_pending_author_questions']=[]
    s['current_level_author_bar_questions']=stage+'/questions.json'
    s['previous_state_archive_before_88560_group']=stage+'/source_checkpoint/'+filename
    s['overall_goal_complete']=False
    if promote:
        mapping={BASE.name+'/candidate':stage+'/candidate'}
        suffixes={'snapshot.json':'snapshot.json','working_selection.json':'working_selection.json',
            'preselection.json':'preselection.json','author_evaluation_v44.json':'author_evaluation_v46.json',
            'role_evaluation/report.json':'role_evaluation/report.json',
            'gate_summary.json':'gate_summary.json','causal_credit_acceptance.json':'causal_credit_acceptance.json',
            'group_evaluation.json':'group_evaluation.json','author81787_evaluation.json':'author81787_evaluation.json',
            'author91227_group_evaluation.json':'author91227_group_evaluation.json',
            'author90422_group_evaluation.json':'author90422_group_evaluation.json'}
        mapping.update({BASE.name+'/public_result/'+a:newbase+b for a,b in suffixes.items()})
        def replace_current(value):
            if isinstance(value,str):return mapping.get(value,value)
            if isinstance(value,dict):return {k:replace_current(v) for k,v in value.items()}
            if isinstance(value,list):return [replace_current(v) for v in value]
            return value
        for key in list(s):
            if key.startswith('current_level_'):s[key]=replace_current(s[key])
        s['current_level_author_evaluation']=newbase+'author_evaluation_v46.json'
        s['current_level_author_evaluator_arguments']['preferences']=stage+'/source_preferences_v46.json'
        s['current_level_conditional_local_references']=newbase+'conditional_locals.json'
        s['current_level_conditional_local_validation']=newbase+'conditional_locals.json'
        s['current_level_conditional_local_evaluator_inputs']={
            'preferences':rel(OUT/'source_preferences_v46.json'),
            'snapshot':rel(OUT/'prefixes/current/snapshot.json'),
            'preselection':rel(OUT/'prefixes/current/preselection.json'),
            'working':rel(OUT/'prefixes/current/working_selection.json'),
            'verification':rel(OUT/'prefixes/current/verification.json'),
            'manifest':rel(OUT/'prefixes/current/manifest.json'),
            'market':rel(MARKET),'symbol':'BTCUSDT','interval':'1d'}
        s['current_level_historical_coverage_evaluation']=newbase+'catalog_coverage.json'
        s['current_level_full_validation_summary']=newbase+'gate_summary.json'
        s['current_level_LP2_group_admission_status']='research_only_closed_group_admission'
        s['current_level_v46_constraints_pass']=True
    for task in s.get('tasks',[]):
        if task.get('id') in ('reanalyze_all_author_levels_ultra_with_primary_KB',
            'causal_channel_accumulation_reaction_attribution','audit_independent_or_combined_level_foundations'):
            task.update(latest_progress=progress,current_next_action=next_text,pending_author_questions=[])
    save(path,s)
note='BTC, 24 ноября 2026: author_88560_group_20261124. '+decision['summary']+' '+(
    'Вопрос об основании 88 560,1 закрыт ответом автора о группе 2 апреля / 19 и 25 ноября / 22–23 января '
    'и ЛП 5 и 7 декабря. v46 сохраняет прежние поля v45; январское авторское усиление отдельно от собственного распила. '
    'Первичная база (строка 681) подтверждает позднее образование уровня по хвосту прежнего ЛП. '
    'Не делать обязательным один сильный БСУ, не стирать чужой ЛП двумя барами и не переносить январские факты назад. '
    'J0232 сверен без расширения ценовых запретов. 194 торговых файла и модели неизменны; '
    'доходность не пересчитана, исторический J0242 FAIL и общая работа остаются. См. next_actions.json.')
for filename in ('AGENTS.md','TRAINING_HANDOFF.md'):
    path=ROOT/filename;text=path.read_text(encoding='utf-8-sig')
    if filename=='AGENTS.md':first,rest=text.split('\n',1);text=first+'\n\n'+note+'\n'+rest
    else:text=note+'\n\n'+text
    path.write_text(text,encoding='utf-8')
path=ROOT/'.gitignore';text=path.read_text(encoding='utf-8-sig');allow='!/'+rel(OUT)+'/**/*.py'
if allow not in text:path.write_text(text.rstrip()+'\n'+allow+'\n',encoding='utf-8')
for filename in ('TRAINING_STATE.json','NEXT_MODEL_TASKS.json'):
    path=T/filename;s=read(path)
    s['current_handoff_sha256']=sha(ROOT/'TRAINING_HANDOFF.md')
    s['current_standing_instructions_sha256']=sha(ROOT/'AGENTS.md')
    s['latest_publication_gitignore_sha256']=sha(ROOT/'.gitignore');save(path,s)
for filename in ('runtime_before.json','frozen_previous_stage.json','frozen_baseline.json'):
    validate(read(OUT/filename))
save(OUT/'runtime_after.json',read(OUT/'runtime_before.json'))
save(OUT/'root_after.json',{p:sha(ROOT/p) for p in read(OUT/'baseline.json')['source_hashes']})
save(OUT/'completion_report.json',dict(progress,decision=decision,
    runtime_files_unchanged=len(read(OUT/'runtime_before.json')),overall_goal_complete=False))
save(OUT/'manifest.json',{rel(p):sha(p) for p in sorted(OUT.rglob('*'))
    if p.is_file() and p.name!='manifest.json' and '__pycache__' not in p.parts and p.suffix!='.pyc'})
print(json.dumps(dict(recorded=True,pending_questions=0,research_candidate_promoted=promote)))
