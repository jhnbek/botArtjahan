"""Record bounded historical findings; preserve the active candidate and labels."""
from common import *
from datetime import datetime, timezone


def main():
    assert not (OUT/'completion_report.json').exists()
    validate(read(OUT/'baseline.json')['source_hashes'])
    for name in ('runtime_before.json', 'frozen_previous_stage.json', 'frozen_baseline.json'):
        validate(read(OUT/name))
    names = ['transition_report.json', 'independent_review/report.json',
             'independent_review/neighbor_availability.json', 'next_source_review/report.json',
             'J0238_review/report.json']
    reports = {name:read(OUT/name) for name in names}
    for name, report in reports.items():
        validate(report.get('source_hashes', report.get('sources')))
        checks = report['checks']
        passed = all(checks.values()) if isinstance(checks,dict) else all(c['pass'] is True for c in checks)
        assert passed, name
    transition = reports['transition_report.json']
    frames = {f['name']:f for f in transition['frames']}
    target = lambda date:next(r for r in frames[date]['rows'] if r['price']==89198.9)
    assert target('2026-01-06')['decision']=='rejected'
    assert target('2026-01-06')['qualified_index']==440
    assert target('2026-01-06')['native_profile_qualified_index'] is None
    assert target('2026-01-14')['decision']=='kept'
    assert target('2026-01-14')['native_profile_qualified_index']==448
    assert target('2026-01-14')['native_episodes'][0]['best_known']==448
    assert target('saved_current')['stronger_price']==88560.1
    assert reports['independent_review/neighbor_availability.json']['native_presence_window_dependency_unresolved']
    prefixes=[]
    for folder in sorted((OUT/'prefixes').iterdir()):
        validate(read(folder/'manifest.json'))
        result=read(folder/'verification.json');validate(result['source_hashes'])
        assert result['all_checks_passed'];prefixes.append(result)
    question = read(OUT/'questions.json')
    pending = question['pending']
    pending_ids = [q['id'] for q in pending]
    now = datetime.now(timezone.utc).isoformat();stage=OUT.name
    next_text=(
        'Уточнить самостоятельную роль High 2 апреля 2025 / 88560,1 относительно foreign-LP2 '
        'линии85007,7/Low2марта2025. Решение автора оставить88560,1 сохранено; вопрос только '
        'об основании для обобщения. January discovery исключает exact seed ещё до отбора; '
        'в saved current PN-родитель остаётся в полной истории, но выходит за рабочую проекцию. '
        'Не устранять расхождение глобальным возвратом всех foreign-масок, удалением88560 '
        'или ручной вставкой цены. Проверять обобщённое решение на январских закрытых срезах '
        'и текущих авторских ограничениях. Независимо продолжать оставшиеся исходные группы. '
        'J0234: own qualification6Jan, native qualification/selection14Jan; это разные часы. '
        'ИсторическийJ0242FAIL остаётся, conditional114710/115583 не разрешают вход автоматически.'
    )
    actions=[dict(id='88560_foreign_LP2_origin_and_window_scope',
        status='author_role_question_pending_independent_work_continues', task=next_text,
        evidence=stage+'/independent_review/neighbor_availability.json', questions=stage+'/questions.json'),
        dict(id='J0234_January_admission_transition', status='bounded_review_complete',
            task='Два свежих native-среза 6/14января и15 fixed-origin own-срезов 1–15января проверены. '
                 'Не объявлять проверенными все промежуточные native-срезы или весь исторический период.',
            report=stage+'/transition_report.json')]
    actions.append(dict(id='J0232_changed_dated_mirror_pair', status='remaining_independent_source_review',
        task='Сверить старую зеркальную пару High11Apr/Low18Apr с нынешней High5Apr/Low19Apr '
             'для J0232/84288. Причина слабой реакции уже сохранена; отдельно учесть прямое '
             'объяснение автора про5Apr. Не переносить отказ между разными основаниями по близости цен.',
        source_queue=stage+'/J0238_review/report.json'))
    for item in read(PREV/'next_actions.json'):
        if item['id']!='J0234_January_admission_transition':actions.append(item)
    save(OUT/'next_actions.json',actions)
    progress=dict(updated_utc=now,status='bounded_history_review_complete_origin_role_question_pending',
        report=stage+'/README.md',transition=stage+'/transition_report.json',
        independent_replay=stage+'/independent_review/report.json',
        neighbor_scope=stage+'/independent_review/neighbor_availability.json',
        J0239=stage+'/next_source_review/report.json',J0238=stage+'/J0238_review/report.json',
        fresh_native_dates=[v['date'] for v in prefixes],
        fresh_native_counts=[dict(closed=v['closed_D1'],raw=v['raw_count'],working=v['working_count']) for v in prefixes],
        own_replay_dates=15,current_native_working_count=18,conditional_locals=[114710,115583],
        pending_author_questions=pending_ids,active_candidate_changed=False,model_changed=False,
        historical_J0242_fixed=False,profitability_recomputed=False,all_history_checked=False)
    for name in ('TRAINING_STATE.json','NEXT_MODEL_TASKS.json'):
        p=T/name;s=read(p)
        assert s['current_level_research_candidate']==BASE.name+'/candidate'
        assert s['current_level_preference_source']=='author_oct26_reaction_20261123/source_preferences_v45.json'
        s['updated_utc']=now;s['latest_BTC_J0234_January_progress']=progress
        s['current_next_action']=next_text;s['current_next_actions']=actions
        s['current_level_J0234_January_review']=stage+'/transition_report.json'
        s['current_level_native_window_scope_review']=stage+'/independent_review/neighbor_availability.json'
        s['current_level_next_source_group_review']=stage+'/next_source_review/report.json'
        s['current_pending_author_level_review']=dict(status='pending_author_role_clarification',
            questions=stage+'/questions.json',pending_ids=pending_ids,independent_work_can_continue=True)
        s['current_level_pending_author_question']=pending_ids[0] if pending_ids else None
        s['current_level_pending_author_questions']=pending_ids
        s['current_level_author_bar_questions']=stage+'/questions.json'
        s['previous_state_archive_before_J0234_January']=stage+'/source_checkpoint/'+name
        s['overall_goal_complete']=False
        for task in s.get('tasks',[]):
            if task.get('id') in ('reanalyze_all_author_levels_ultra_with_primary_KB',
                'causal_channel_accumulation_reaction_attribution','audit_independent_or_combined_level_foundations'):
                task.update(latest_progress=progress,current_next_action=next_text,pending_author_questions=pending_ids)
        save(p,s)
    note=('BTC, 24 ноября 2026: J0234_january_admission_20261124. Проверены fresh closed native '
        '6Jan2026 (441D1/540raw/14working) и14Jan (449/553/15), плюс15 own-префиксов. '
        '89198,9: own qualification после5Jan, но native6Jan всё ещё отвергает; '
        'native qualification и выбор есть14Jan после реакции8–13Jan. Текущее отсутствие из-за88560 '
        'не переносить назад. 88560/High2Apr отсутствует в обоих январских raw из-за foreign-PN-LP2 '
        '85007,7/Low2Mar2025; эта PN-история сохранена и в current, но родитель до offset152 '
        'не проектируется в рабочую маску. Зависимость от окна остаётся нерешённой. '
        'Автору задан новый вопрос об основании самостоятельной опоры2Apr; одобрение88560 '
        'не отменено и не спрашивается повторно. Не возвращать глобально все маски и не вводить '
        'ручной ценовой обход. J0239 own/native различие проверено: июльское событие подавляется '
        'native foreign-chop до расчёта реакции; это не доказательство принадлежности роста '
        'чужим границам. J0238 проверен отдельно в J0238_review. Candidate, v45,18 текущих '
        'рабочих линий,194 runtime-файла и модели прежние. ИсторическийJ0242FAIL остаётся; '
        'общая работа и385 записей этим этапом не закрыты. См.next_actions.json/questions.json.')
    for name in ('AGENTS.md','TRAINING_HANDOFF.md'):
        p=ROOT/name;text=p.read_text(encoding='utf-8-sig')
        if name=='AGENTS.md':first,rest=text.split('\n',1);text=first+'\n\n'+note+'\n'+rest
        else:text=note+'\n\n'+text
        p.write_text(text,encoding='utf-8')
    p=ROOT/'.gitignore';text=p.read_text(encoding='utf-8-sig');allow='!/'+rel(OUT)+'/**/*.py'
    if allow not in text:p.write_text(text.rstrip()+'\n'+allow+'\n',encoding='utf-8')
    for name in ('TRAINING_STATE.json','NEXT_MODEL_TASKS.json'):
        p=T/name;s=read(p)
        s['current_handoff_sha256']=sha(ROOT/'TRAINING_HANDOFF.md')
        s['current_standing_instructions_sha256']=sha(ROOT/'AGENTS.md')
        s['latest_publication_gitignore_sha256']=sha(ROOT/'.gitignore');save(p,s)
    for name in ('runtime_before.json','frozen_previous_stage.json','frozen_baseline.json'):validate(read(OUT/name))
    save(OUT/'runtime_after.json',read(OUT/'runtime_before.json'))
    save(OUT/'root_after.json',{p:sha(ROOT/p) for p in read(OUT/'baseline.json')['source_hashes']})
    save(OUT/'completion_report.json',dict(progress,stage_technical_checks_passed=True,
        fresh_prefix_checks=sum(len(v['checks']) for v in prefixes),
        audit_checks={name:len(v['checks']) for name,v in reports.items()},
        native_window_scope_resolved=False,all_historical_author_constraints_passed=False,
        runtime_files_unchanged=len(read(OUT/'runtime_before.json')),overall_goal_complete=False))
    save(OUT/'manifest.json',{rel(p):sha(p) for p in sorted(OUT.rglob('*'))
        if p.is_file() and p.name!='manifest.json' and '__pycache__' not in p.parts and p.suffix!='.pyc'})
    print(json.dumps(dict(recorded=True,pending=pending_ids,active_candidate_changed=False)))


if __name__=='__main__':main()
