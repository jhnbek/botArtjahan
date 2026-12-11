"""Resume checkpoint for a dated author reaction, without relabelling a neighboring origin."""
from record_reply import *


def main():
    assert not (OUT/'completion_report.json').exists()
    for name in ['root_before.json','runtime_before.json','frozen_previous_stage.json']:
        for p,h in read(OUT/name).items(): assert sha(ROOT/p)==h, p
    audit = read(OUT/'object_review/report.json')
    assert audit['all_checks_passed']
    reply = read(OUT/'author_reply.json')
    qs = read(OUT/'questions.json')
    old_id = reply['in_reply_to']
    usage = read(OUT/'author_local_usage.json')
    question_id = usage['question_id']
    assert qs['pending'] == [] and usage['verbatim'] == 'Только локальный, при очень хорошей ТВХ'
    now = datetime.now(timezone.utc).isoformat()
    stage = OUT.name
    next_text = (
        'Автор подтвердил уровень по High26октября2025 (115583 по сохранённой истории) и откат '
        'до Low4ноября. Его собственная реакция уже учтена именно до4ноября; не обрывать её '
        'из-за распила27–28октября. Это отдельная датированная опора, не115749/High12октября. '
        'Оба вопроса закрыты: автор разрешил26октября только как локальный уровень при очень хорошей ТВХ. '
        'В v45 сохранены условная роль и реакция; численного критерия очень хорошей ТВХ нет. '
        'Не делать его обязательным основным рабочим уровнем, не давать автоматический вход. '
        'При проверках отбора и конкуренции соседей учитывать датированное основание; не переносить на него '
        'автоматически отказ J0242 и не объявлять J0242 исправленным. Различать собственную '
        'реакцию до4ноября и отдельную native-оценку допуска с поправкой по108988, где максимум '
        'качества остаётся30октября. Продолжать остальные группы по сохранённому инвентарю.'
    )
    progress = dict(updated_utc=now,
        status='dated_author_reaction_and_conditional_local_role_recorded',
        report=stage+'/README.md', source=stage+'/author_reply.json',
        object_review=stage+'/object_review/report.json', questions=stage+'/questions.json',
        previous_question_resolved=old_id, usage_question_resolved=question_id,pending_ids=[],
        usage_source=stage+'/author_local_usage.json',preferences=stage+'/source_preferences_v45.json',
        exact_origin=dict(price=115583.0, date='2025-10-26', kind='High'),
        own_reaction_already_matches_author=True,
        reaction_truncated_at_chop=False, candidate_changed=False, runtime_changed=False,
        working_selection_changed=False, current_working_count=18,
        J0242_fix_claimed=False,working_or_local_role='conditional_local_only_excellent_entry',
        numeric_entry_quality_rule=None,automatic_entry_authorized=False,profitability_recomputed=False)
    pending = dict(status='no_pending_questions',questions=stage+'/questions.json',
        pending_ids=[],independent_work_can_continue=True)
    next_actions = read(PREV/'next_actions.json')
    next_actions.insert(0, dict(id='preserve_author_Oct26_conditional_local_usage',
        status='author_role_resolved_machine_entry_quality_not_defined', task=next_text))
    next_actions[1]['status'] = 'historical_conflict_remains_distinct_from_Oct26_positive_origin'
    next_actions[1]['task'] = (
        'Предыдущий симметричный опыт не исправил J0242. Новый ответ относится к High26октября/115583, '
        'который существующий sourcegate не сопоставляет с J0242. Не применять распил27–28октября '
        'как автоматическое прекращение подтверждённой автором реакции. Сохранить прежние FAIL '
        'и отдельно исследовать конкуренцию датированных объектов с учётом подтверждённой локальной роли26октября.'
    )
    next_actions[1].pop('question_id',None)
    save(OUT/'next_actions.json',next_actions)
    for name in ['TRAINING_STATE.json','NEXT_MODEL_TASKS.json']:
        p=T/name; state=read(p)
        assert state['current_level_research_candidate']=='author_90422_rejection_20261123/candidate'
        state['updated_utc']=now
        state['latest_BTC_Oct26_author_reaction_progress']=progress
        state['previous_level_preference_source']=state['current_level_preference_source']
        state['current_level_preference_source']=stage+'/source_preferences_v45.json'
        state['current_level_author_reaction_attribution_review']=stage+'/author_reply.json'
        state['current_level_author_reaction_object_review']=stage+'/object_review/report.json'
        state['current_next_action']=next_text
        state['current_next_actions']=next_actions
        state['current_pending_author_level_review']=pending
        state['current_level_pending_author_question']=None
        state['current_level_pending_author_questions']=[]
        state['current_level_author_bar_questions']=stage+'/questions.json'
        state['pending_author_rule_questions']=[x for x in state.get('pending_author_rule_questions',[]) if x not in [old_id,question_id]]
        state['author_rule_questions_open']=bool(state['pending_author_rule_questions'])
        state['overall_goal_complete']=False
        state['previous_state_archive_before_Oct26_reaction']=stage+'/source_checkpoint/'+name
        for task in state.get('tasks',[]):
            if task.get('id') in ['reanalyze_all_author_levels_ultra_with_primary_KB',
                'causal_channel_accumulation_reaction_attribution','audit_independent_or_combined_level_foundations']:
                task['latest_progress']=progress
                task['current_next_action']=next_text
                task['pending_author_questions']=[]
        save(p,state)
    note = (
        'BTC, 23 ноября 2026: author_oct26_reaction_20261123. Автор подтвердил: хаи26октября — '
        'уровень, от которого пошёл откат до лоёв4ноября. Дословный ответ сохранён. Это High26Oct2025/115583, '
        'а не High12Oct/115749; различие установлено по замороженной истории, цена не дана автором. '
        'Собственная оценка115583 уже содержит реакцию26Oct→4Nov. Не внедрять обсуждавшееся прекращение '
        'этой реакции на распиле27–28Oct. Native-view отдельно корректирует её через границу108988; '
        'его максимум на30Oct не означает исчезновение физической/собственной реакции. '
        'Существующий J0242gate не относит115583 к старой группе: иная датированная зеркальная пара. '
        'Отказ J0242 не переносить автоматически и не объявлять отменённым для115749. '
        'Оба вопроса закрыты. Автор уточнил: «Только локальный, при очень хорошей ТВХ». '
        'В source_preferences_v45 сохранены условная локальная роль115583 и реакция; критерий '
        'очень хорошей ТВХ численно не определён, автоматического разрешения входа нет. '
        'Не делать115583 обязательной основной линией. См.questions.json/object_review/report.json/next_actions.json. '
        'Текущий candidate author_90422_rejection_20261123/candidate и18выбранных прежние; источник предпочтений теперьv45. '
        'Модель,194торговых файла, ATR/ПН и доходность не менялись; общая работа с уровнями не завершена.'
    )
    for name in ['AGENTS.md','TRAINING_HANDOFF.md']:
        p=ROOT/name; text=p.read_text(encoding='utf-8-sig')
        if name=='AGENTS.md':
            first,rest=text.split('\n',1); text=first+'\n\n'+note+'\n'+rest
        else: text=note+'\n\n'+text
        p.write_text(text,encoding='utf-8')
    gitignore=ROOT/'.gitignore'
    allow='!/'+rel(OUT)+'/**/*.py'
    text=gitignore.read_text(encoding='utf-8-sig')
    if allow not in text: gitignore.write_text(text.rstrip()+'\n'+allow+'\n',encoding='utf-8')
    for name in ['TRAINING_STATE.json','NEXT_MODEL_TASKS.json']:
        p=T/name; state=read(p)
        state['current_handoff_sha256']=sha(ROOT/'TRAINING_HANDOFF.md')
        state['current_standing_instructions_sha256']=sha(ROOT/'AGENTS.md')
        state['latest_publication_gitignore_sha256']=sha(gitignore)
        save(p,state)
    (OUT/'README.md').write_text('''# Уточнение автора: BTC, хай 26 октября 2025

Автор подтвердил существование уровня по хаю 26 октября и связал с ним откат до лоёв 4 ноября. [Дословный ответ](author_reply.json) сохранён отдельно от трактовки алгоритма.

По сохранённым OHLC это **115 583 / High 26 октября**, а прежняя обсуждавшаяся линия **115 749 / High 12 октября** — другой датированный объект. Близость цен и объединение соседних кандидатов при отборе не делают их одним авторским разбором. Проверка J0242 не относит 115 583 к отвергнутой группе: у него иная зеркальная пара.

Собственная оценка 115 583 уже содержит эпизод 26 октября → 4 ноября. Здесь не требуется обнулять или прекращать реакцию из-за распила 27–28 октября. В отдельной оценке допуска действует поправка по пересечению 108 988; максимум скорректированного качества остаётся 30 октября. Это другая величина, а не утверждение, что физическое падение закончилось 30 октября. [Проверка идентичности и представлений](object_review/report.json).

Автор затем уточнил роль: **«Только локальный, при очень хорошей ТВХ»**. Оба вопроса закрыты; [условная локальная роль](author_local_usage.json) и реакция включены в [предпочтения v45](source_preferences_v45.json). Этот уровень не становится обязательной основной линией или автоматическим сигналом входа. Численного критерия «очень хорошей ТВХ» данным ответом не задано; он остаётся общей задачей условных локальных уровней, включая прежний114710. Общий запрет реакции после любого распила не вводился. Старый отрицательный опыт и J0242 FAIL сохранены без ретроспективной правки.

Текущий исследовательский кандидат, 18 выбранных линий, модели и торговые файлы остаются прежними. Нового расчёта доходности или переобучения нет. Первичная база сверена в [primary_source_review.json](primary_source_review.json); продолжение — [next_actions.json](next_actions.json). Это уточнение одного датированного объекта, а не завершение всех разборов.
''',encoding='utf-8')
    for name in ['runtime_before.json','frozen_previous_stage.json']:
        for p,h in read(OUT/name).items(): assert sha(ROOT/p)==h,p
    save(OUT/'runtime_after.json',read(OUT/'runtime_before.json'))
    save(OUT/'root_after.json',{p:sha(ROOT/p) for p in read(OUT/'root_before.json')})
    save(OUT/'completion_report.json',dict(progress,author_reply_saved=True,
        object_review_checks_passed=True, previous_stage_unchanged=True,
        runtime_files_unchanged=len(read(OUT/'runtime_before.json')),
        scope='Author existence/reaction clarification and dated-object audit; no selection promotion.'))
    save(OUT/'manifest.json',{rel(p):sha(p) for p in sorted(OUT.rglob('*')) if p.is_file()
        and p.name!='manifest.json' and '__pycache__' not in p.parts and p.suffix!='.pyc'})
    print(json.dumps(dict(saved=True, exact_origin=115583.0, own_reaction_preserved=True,
        pending=[],local_only=True,candidate_changed=False),ensure_ascii=False))

if __name__=='__main__': main()
