"""Publish the review reader and bounded source audits, retaining native/model outputs."""
from common import *
from datetime import datetime,timezone

def main():
    assert not (OUT/'completion_report.json').exists()
    validate(read(OUT/'baseline.json')['source_hashes'])
    for name in ('runtime_before.json','frozen_previous_stage.json','frozen_baseline.json'):
        validate(read(OUT/name))
    local=read(OUT/'conditional_review/report.json')
    merger=read(OUT/'merger_review/report.json')
    groups=read(OUT/'next_group_review/report.json')
    author=read(OUT/'current_working_v45_evaluation.json')
    assert local['all_checks_passed'] and merger['all_checks_passed'] and groups['all_checks_passed']
    assert author['passes_all_author_constraints'] and author['role_strength_annotations_evaluated'] is False
    for result in (local,merger,groups,author):validate(result['source_hashes'])
    projection=read(OUT/'conditional_review/current.json');validate(projection['source_hashes'])
    assert projection['native_working_count']==18 and projection['conditional_reference_count']==2
    assert projection['native_working_selection']==read(BASE/'public_result/working_selection.json')['selection']
    refs=projection['conditional_local_references']
    assert all(not r['entry_allowed'] and r['machine_entry_quality_rule'] is None for r in refs)
    now=datetime.now(timezone.utc).isoformat();stage=OUT.name
    progress=dict(updated_utc=now,status='conditional_review_reader_verified_two_more_groups_audited',
        report=stage+'/README.md',verification=stage+'/conditional_review/report.json',
        conditional_references=stage+'/conditional_review/current.json',
        conditional_evaluator=stage+'/conditional_review/evaluate.py',
        working_evaluation=stage+'/current_working_v45_evaluation.json',
        merger_review=stage+'/merger_review/report.json',next_group_review=stage+'/next_group_review/report.json',
        native_working_count=18,conditional_local_count=2,conditional_local_prices=[r['price'] for r in refs],
        conditional_reader_positive_checks=local['positive_checks'],
        conditional_reader_negative_controls=local['negative_controls_executed'],
        other_source_groups_reviewed=['LEVEL-J0234','LEVEL-J0235'],
        source_group_scope='Current dated cores and two saved December prefixes only',
        pending_author_questions=[],active_candidate_changed=False,model_changed=False,
        historical_J0242_fixed=False,profitability_recomputed=False)
    next_text=(
        'Продолжить датированную проверку J0234/89198,9 по next_group_review/report.json. '
        '11 декабря остаётся ЛП относительно89243,1 и точным касанием относительно89198,9; '
        'это разные геометрические линии, не регрессия роли одной линии. На17/25декабря89198,9 '
        'ещё не имеет допуска/быстрой реакции; в текущем срезе проходит часть проверок, но '
        'исключён близостью к88560,1. Проверить январский переход допуска на закрытых срезах '
        'без переноса поздней реакции назад и без удаления88560,1. Авторская причина отказа '
        'J0234 уже известна, не повторять вопрос. J0235: текущие две опоры исключены за '
        'отсутствие реакции, зеркальная пара известна только после закрытия2января. '
        'Локальные114710/115583 сохраняются отдельными условными ориентирами изv45; '
        'entry_allowed=false, численное качествоТВХ не определено. ИсторическийJ0242FAIL остаётся.'
    )
    next_actions=[dict(id='J0234_January_admission_transition',status='remaining_bounded_history_review',task=next_text),
        dict(id='historical_J0242',status='remaining_known_source_conflict',task=(
            'Приоритет precise_mirror объясняет выбор115749 вместо115583, но не устраняет историческийJ0242FAIL. '
            'Симметричный опыт уже отвергнут. Не обрывать подтверждённую автором реакцию26Oct→4Nov, '
            'не переносить разрешённую локальную роль115583 на115749 и не вводить ценовой запрет.'))]
    for item in read(PREV/'next_actions.json'):
        if item['id'] in ('expand_remaining_source_groups','J0233_further_scope_review','return_to_scenarios_training_and_returns'):
            next_actions.append(item)
    save(OUT/'next_actions.json',next_actions)
    save(OUT/'questions.json',dict(pending=[],known_reasons_not_reasked=['LEVEL-J0234','LEVEL-J0235'],
        author_Oct26_reaction_and_conditional_role_resolved_in=PREV.name+'/questions.json'))
    for name in ('TRAINING_STATE.json','NEXT_MODEL_TASKS.json'):
        p=T/name;s=read(p)
        assert s['current_level_research_candidate']==BASE.name+'/candidate'
        assert s['current_level_preference_source']==PREV.name+'/source_preferences_v45.json'
        s['updated_utc']=now;s['latest_BTC_conditional_local_coverage_progress']=progress
        s['current_next_action']=next_text;s['current_next_actions']=next_actions
        s['current_level_conditional_local_prices']=[r['price'] for r in refs]
        s['current_level_conditional_local_entry_rules_defined']=False
        s['current_level_conditional_local_references']=stage+'/conditional_review/current.json'
        s['current_level_conditional_local_evaluator']=stage+'/conditional_review/evaluate.py'
        s['current_level_conditional_local_validation']=stage+'/conditional_review/report.json'
        s['current_level_next_source_group_review']=stage+'/next_group_review/report.json'
        s['current_level_author_evaluation']=stage+'/current_working_v45_evaluation.json'
        s['current_level_author_evaluation_scope']='Legacy working constraints pass; conditional local roles are checked separately, not all role-strength annotations or historical J0242.'
        evaluator=stage+'/conditional_review/evaluate.py'
        if evaluator not in s['current_level_required_evaluators']:s['current_level_required_evaluators'].append(evaluator)
        s['current_level_conditional_local_evaluator_inputs']=dict(preferences=rel(PREFS),
            snapshot=rel(BASE/'public_result/snapshot.json'),preselection=rel(BASE/'public_result/preselection.json'),
            working=rel(BASE/'public_result/working_selection.json'),verification=rel(BASE/'public_result/verification.json'),
            manifest=rel(BASE/'manifest.json'),market=rel(MARKET),symbol='BTCUSDT',interval='1d')
        s['current_pending_author_level_review']=dict(status='no_pending_questions',questions=stage+'/questions.json',
            pending_ids=[],independent_work_can_continue=True)
        s['current_level_pending_author_question']=None;s['current_level_pending_author_questions']=[]
        s['current_level_author_bar_questions']=stage+'/questions.json'
        s['overall_goal_complete']=False
        s['previous_state_archive_before_conditional_local_coverage']=stage+'/source_checkpoint/'+name
        for task in s.get('tasks',[]):
            if task.get('id') in ('reanalyze_all_author_levels_ultra_with_primary_KB',
                'causal_channel_accumulation_reaction_attribution','audit_independent_or_combined_level_foundations'):
                task.update(latest_progress=progress,current_next_action=next_text,pending_author_questions=[])
        save(p,s)
    note=(
        'BTC, 23 ноября 2026: conditional_local_coverage_20261123. Исправлен общий читатель условных '
        'локальных ориентиров: изv45 по точной дате/хвосту/OHLC и источнику читает114710/Low25Jul2025 '
        'и115583/High26Oct2025. Текущие18 рабочих строк сохранены, локальные2 идут отдельно; '
        'entry_allowed=false, критерий очень хорошейТВХ не выдуман. Три сохранённых среза '
        '(current/17Dec/25Dec):19положительных проверок и18отрицательных контролей PASS. '
        'Старый общий evaluator сv45 PASS по прежним рабочим требованиям; это не проверка всех '
        'role-аннотаций и не исправление историческогоJ0242. Merger115583→115749 объяснён '
        'precise_mirror-приоритетом до балла, перенос доказательств не обнаружен, алгоритм не изменён. '
        'Добавлена датированная сверкаJ0234/J0235:6+2текущих представителя исключены. '
        'J0234/89198,9 сейчас исключается по расстоянию до88560,1, а в двух декабрьских срезах '
        'ещё нет допуска/быстрой реакции. 11Dec — ЛП к89243,1, но точное касание89198,9; '
        'не переносить отказ или роль между линиями автоматически. J0235зеркало доступно послеclose2Jan, '
        'не переносить назад. Следующее: январский переход допускаJ0234 вnext_actions.json. '
        'Новых вопросов автору нет. Candidate author_90422_rejection_20261123/candidate иv45 прежние; '
        '194торговых файла/модели/доходность неизменны. 385записей не означают385завершённых групп; '
        '26старых удалений без доказанного объекта остаются открыты.'
    )
    for name in ('AGENTS.md','TRAINING_HANDOFF.md'):
        p=ROOT/name;text=p.read_text(encoding='utf-8-sig')
        if name=='AGENTS.md':first,rest=text.split('\n',1);text=first+'\n\n'+note+'\n'+rest
        else:text=note+'\n\n'+text
        p.write_text(text,encoding='utf-8')
    gitignore=ROOT/'.gitignore';text=gitignore.read_text(encoding='utf-8-sig');allow='!/'+rel(OUT)+'/**/*.py'
    if allow not in text:gitignore.write_text(text.rstrip()+'\n'+allow+'\n',encoding='utf-8')
    for name in ('TRAINING_STATE.json','NEXT_MODEL_TASKS.json'):
        p=T/name;s=read(p)
        s['current_handoff_sha256']=sha(ROOT/'TRAINING_HANDOFF.md')
        s['current_standing_instructions_sha256']=sha(ROOT/'AGENTS.md')
        s['latest_publication_gitignore_sha256']=sha(gitignore);save(p,s)
    (OUT/'README.md').write_text('''# Локальные ориентиры и следующие группы BTC

Общий читатель теперь берёт условные локальные уровни из авторских предпочтений v45. Для114710/Low25Jul2025 и115583/High26Oct2025 проверяются источник, цитата, точный OHLC, дата, сторона хвоста, закрытие бара, рынок и исходная опора алгоритма. Подстановка соседней цены не разрешается. Все18 текущих рабочих строк сохраняются без изменений; два локальных ориентира выводятся отдельно с условием автора. Автоматические входы выключены, численный критерий «очень хорошейТВХ» не придуман.

Проверены текущий результат и сохранённые17/25декабря2025:19положительных проверок и18отрицательных контролей пройдены. Контрпримеры проверяют неправильную дату/хвост/OHLC/рынок, изменённые цитату и хеш, незакрытую опору, отсутствующий точный объект, подмену соседним115749, будущую квалификацию и попытку разрешить вход или назначить основной уровень. Старый рабочий evaluator сv45 также проходит; он по-прежнему не проверяет все аннотации силы/ролей. Отдельный новый читатель закрывает только conditional-local scope.

Результаты: [локальные ориентиры](conditional_review/current.json), [37 проверок](conditional_review/report.json), [прежние рабочие требования v45](current_working_v45_evaluation.json).

Объединение115583/115749 проверено существующими чистыми функциями. Решает precise_mirror у115749, до сравнения баллов. Реакция26октября уже присутствовала в обоих собственных профилях; объединение её не переносит. Это объяснение отбора, не исправлениеJ0242. [Диагностика](merger_review/report.json).

Следующие две группы сверены с сохранённым журналом и реальными барами. УJ0234/89243,1 найдено6текущих представителей с общей исходной зеркальной парой18–24ноября. Все исключены. У89198,9/Low11декабря есть собственная группа подтверждений, а нынешний отказ связан с88560,1; на17/25декабря ещё нет допуска/быстрой реакции. Бар11декабря остаётся ЛП к89243,1 и является точным касанием89198,9: это разные линии, не ошибка времени или смена роли одной линии. Общая пара не означает автоматического переноса отрицательной метки на любое новое основание.

J0235/90945–90958,5 также исключена за отсутствие сильной реакции. Её зеркальная пара3декабря–2января известна только после закрытия2января. Датированная сверка двух групп прошла21проверку. Это текущий результат и два сохранённых декабрьских среза; все остальные исторические даты не проверены. [Источники и результаты](next_group_review/report.json).

Следующее: [январский переход допускаJ0234 и остальные задачи](next_actions.json). Причины авторских отказов уже известны, новых вопросов нет. Предыдущий историческийJ0242FAIL остаётся открытым. Все385единиц инвентаря и26удалений без установленного объекта этим этапом не закрыты.

Это обновление отчёта и проверок исследовательских уровней. Детектор, выбранные рабочие линии, модели, ATR/ПН, сделки и доходность не изменялись. Условные локальные ориентиры не считаются автоматически найденными торговыми входами.
''',encoding='utf-8')
    for name in ('runtime_before.json','frozen_previous_stage.json','frozen_baseline.json'):validate(read(OUT/name))
    save(OUT/'runtime_after.json',read(OUT/'runtime_before.json'))
    save(OUT/'root_after.json',{p:sha(ROOT/p) for p in read(OUT/'baseline.json')['source_hashes']})
    save(OUT/'completion_report.json',dict(progress,stage_checks_passed=True,
        merger_checks=len(merger['checks']),next_group_checks=len(groups['checks']),
        all_historical_author_constraints_passed=False,overall_goal_complete=False,
        runtime_files_unchanged=len(read(OUT/'runtime_before.json'))))
    save(OUT/'manifest.json',{rel(p):sha(p) for p in sorted(OUT.rglob('*'))
        if p.is_file() and p.name!='manifest.json' and '__pycache__' not in p.parts and p.suffix!='.pyc'})
    print(json.dumps(dict(stage_recorded=True,native_working=18,conditional_local=2,
        reader_checks=local['positive_checks']+local['negative_controls_executed'],pending_questions=[])))

if __name__=='__main__':main()
