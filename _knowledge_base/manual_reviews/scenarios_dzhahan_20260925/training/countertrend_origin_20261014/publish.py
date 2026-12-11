"""Publish a verified research result without promoting the runtime model."""
from datetime import datetime,timezone
from pathlib import Path
import json
from prepare import OUT,T,ROOT,BASE,read,sha,write

def dump(path,value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')

def main():
    result=read(OUT/'result.json');tests=read(OUT/'verification.json');review=read(OUT/'review.json')
    assert tests['all_passed'] and not review.get('blocking_findings',[])
    assert result['selected_added']==[117896.7] and result['selected_removed']==[117374.5]
    before=read(OUT/'runtime_before.json')
    assert all(sha(ROOT/p)==v for p,v in before.items())
    prefs=read(OUT/'source_preferences_v4.json')
    assert prefs['preferences'][:-1]==read(T/'prior_wick_stop_20261014/source_preferences_v3.json')['preferences']
    assert prefs['summary']['exact_origin_learning_eligible']==8
    stamp=datetime.now(timezone.utc).isoformat()
    stage=dict(status='author_countertrend_explanation_saved_own_PN_representation_verified',date=stamp,
        report='countertrend_origin_20261014/README.md',source='countertrend_origin_20261014/author_instruction.json',
        research_candidate='countertrend_origin_20261014/candidate',
        author_comparison_resolved=True,preferred=dict(price=117896.7,date='2025-07-10',role='PN_origin_then_chop'),
        rejected_neighbor=dict(price=117374.5,date='2025-08-22',role='brief_countertrend_impulse_not_main_stop'),
        own_PN_tags_restored=result['new_own_PN_tags'],unsupported_stop_tags_removed=result['span_only_stop_tags_removed'],
        selected_added=result['selected_added'],selected_removed=result['selected_removed'],
        all_other_selected_lines_unchanged=True,all_candidate_rows=result['candidate_count'],exact_author_pairs=8,
        fully_present_author_pairs=result['fully_present_author_pairs'],checks=tests['passed'],
        legacy_positive=result['metrics']['candidate']['retained_exact'],legacy_negative=result['metrics']['candidate']['rejected_exact'],
        numeric_weights_changed=False,production_promoted=False,active_model_changed=False,model_refitted=False,
        broad_trend_detector_implemented=False,
        remaining='Learn movement-role and neighbor preference from source-bound comparisons; classify broad movement causally without banning all pullback levels. Continue remaining BTC levels.')
    next_action=('Продолжить обучение выбора опоры и соседних уровней BTC с учётом общего движения. '
        'Сравнение 117896,7/10 июля и 117374,5/22 августа объяснено автором и исправлено в исследовательском отборе; '
        'не повторять вопрос. Короткий встречный импульс не равен остановке основного движения. '
        'PN-класс, собственная остановка, позднее подтверждение и выбор соседа — разные признаки. '
        'Причинный детектор роли движения и попарное обучение ещё не завершены. '
        'Сохранять все восемь точных пар, действующее правило ЛП и авторский ATR; не подбирать веса под эти примеры.')
    for path in [T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json']:
        data=read(path)
        data.update(updated_utc=stamp,overall_goal_complete=False,countertrend_origin_20261014=stage,
            current_work_focus='BTC_origin_role_and_neighbor_preference_learning',
            current_level_research_candidate=stage['research_candidate'],
            current_level_preference_source='countertrend_origin_20261014/source_preferences_v4.json',
            current_next_action=next_action)
        actions=data.get('current_next_actions',[])
        if isinstance(actions,list) and all(isinstance(a,dict) for a in actions):
            actions.insert(1,dict(id='BTC_countertrend_origin_role_and_PN_classification',**stage))
            for task in actions:
                if task.get('id')=='BTC_source_bound_pair_preferences':
                    task.update(status='eight_exact_pairs_prepared_three_fully_present_not_fitted',
                        source='countertrend_origin_20261014/source_preferences_v4.json',
                        endpoint_report='countertrend_origin_20261014/exact_pair_evaluation.json',
                        task='8 точных авторских пар, предыдущие 21 сравнение сохранены. 3 пары полностью присутствуют в 546 кандидатах. '
                             'Отсутствующие точки не считаются победами/поражениями. Ручные цены не вводить в детектор. Попарное обучение остаётся.')
                if task.get('id')=='BTC_prior_wick_origin_stop_attribution':
                    task.update(followup='countertrend_origin_20261014/README.md',
                        remaining='Сравнение July10/Aug22 разрешено следующим этапом; остаются другие BTC и обучение роли движения.')
        dump(path,data)
    text=('Уточнение автора и результат проверки BTC\n\n'
        '22 августа 2025 / High 117374,5 — краткий импульс вверх внутри уже начавшегося падения. '
        'Автор не считает его остановкой основного движения. 10 июля / High 117896,7 — ПН-бар; '
        'затем была небольшая попытка роста и преимущественно распил до 30 июля. '
        'Немедленный устойчивый разворот этому бару не приписывается.\n\n'
        'Общее правило: краткий импульс против основного движения сам по себе не доказывает разворот '
        'и новое основание уровня. Это не запрет всех уровней отката, всех lower high / higher low '
        'или самостоятельных ПН-оснований. Численный горизонт общего движения автор не задавал. '
        'Точный ответ — author_instruction.json; прочитанные первичные контексты, строки и SHA — primary_contexts.json.\n\n'
        'Исправление исследовательского кандидата\n\n'
        'Структурный путь создания кандидата терял собственный ПН-признак 10 июля, который путь через '
        'локальный экстремум уже учитывал. Теперь собственный точный High/Low, обычный подтверждающий контакт '
        'и отсутствие raw veto проверяются одинаково. Используется прежний обязательный классификатор '
        'High–Low ≥ 1,8 авторского prior closed ATR. Размер 10 июля — 3,579746 ATR; 22 августа — 2,154708 ATR. '
        'Класс размера не добавляет самостоятельный допуск и не отменяет ЛП/распил.\n\n'
        'Отметка strong_movement_stop, построенная лишь по расстоянию до экстремума окна, снята. '
        'У 22 августа минимум этого окна совпадает с минимумом самого бара: его диапазон ошибочно '
        'выдавался за остановленный подход. Отдельные проверки излома, реакций и оснований сохранены. '
        'Удаление этой отметки само по себе не меняет рабочий отбор. Это исправление неверного утверждения, '
        'а не готовый детектор основного тренда.\n\n'
        f'Проверка всех {result["candidate_count"]} кандидатов воспроизвела исходный отбор точно. '
        f'Восстановлены {result["new_own_PN_tags"]} собственных ПН-отметок; сняты {result["span_only_stop_tags_removed"]} '
        'неподтверждённых отметок остановки. Все цены/БСУ, исходная геометрия, исключения ЛП, '
        'основания, реакции и даты их известности сохранены. Изменились баллы типов и следующие из них '
        'сравнения соседей; веса не подбирались.\n\n'
        'Единственная замена среди 26 выбранных линий: 117374,5 → 117896,7. '
        'Баллы: 117896,7 — 3,560123 → 3,935123; 117374,5 — 3,857973 без изменения. '
        'Старый 75-фактный ориентир не изменился: 5/9 точных принятых и 2/66 точных отвергнутых линий '
        'остаются в выборе. Последнее число — нежелательные сохранённые линии, а не число успешных отказов. '
        'Неизвестные кандидаты не размечались отрицательно. Новое авторское сравнение проверяется отдельно.\n\n'
        f'{tests["passed"]} основная проверка и независимое ревью пройдены. '
        'Проверены оба направления, собственный/чужой ПН, запреты контакта, отсутствие prior ATR, '
        'равенство классификации на закрытом префиксе и сохранение 81787/подтверждения 18 сентября. '
        'Первый запуск остановила слишком широкая проверка неизменности channel_context: это поле '
        'зависит от сравнения баллов границ, а не только от геометрии. Проверка уточнена; '
        'сама геометрия каналов остаётся неизменной.\n\n'
        'source_preferences_v4.json: 22 сравнения, 8 точных пар; предыдущие 21 сравнение неизменны. '
        'Полностью присутствуют 3 пары. Метки автора не поступают в детектор. '
        'Активная модель, runtime и прошлые отчёты сохранены. Рабочая модель этим исследованием не заменена.\n\n'
        'Далее: причинные признаки общего движения и роли остановки, обучение предпочтений между '
        'соседними опорами, остальные уровни BTC. На новом этапе спрашивать причины отказа '
        'неразобранных баров робота, а не повторять уже разрешённые сравнения 19 мая, 22 и 23 августа.\n')
    (OUT/'README.md').write_text(text,'utf8')
    agent_note=('\n\n14 октября 2026, countertrend_origin_20261014: автор объяснил отказ от High22августа2025/117374,5.\n'
        'Это короткий импульс вверх внутри ранее начавшегося падения, а не остановка основного движения.\n'
        'High10июля/117896,7 — собственное ПН-основание; после него небольшая попытка роста и\n'
        'преимущественно распил до30июля. Не приписывать этому бару немедленный устойчивый разворот.\n'
        'Общее правило: не каждый краткий встречный импульс образует новую остановку/разворот уровня.\n'
        'Оценивать общее движение; не вводить из этого запрет всех уровней отката или любых lowerHigh/higherLow.\n'
        'Автор не задавал численный горизонт этого различия. PN-класс не равен остановке движения.\n'
        'В исследовательском кандидате восстановлен собственный PN-тег структурных опор и снят\n'
        'strong_movement_stop, если он означал лишь большой диапазон. Foundation/LP/реакции неизменны.\n'
        'Полный546-прогон заменяет только117374,5 на117896,7, веса не менялись; рабочий runtime не заменён.\n'
        '8точных пар в source_preferences_v4.json; обобщённый детектор роли движения и попарное обучение ещё остаются.\n'
        'Причины отказа22/23августа уже получены, повторно их не спрашивать.\n')
    agents=ROOT/'AGENTS.md';agents.write_text(agents.read_text('utf8')+agent_note,'utf8')
    handoff=ROOT/'TRAINING_HANDOFF.md'
    handoff.write_text('Последнее уточнение BTC: 22 августа — встречный импульс в прежнем падении, не остановка движения.\n'
        '10 июля — ПН с последующим распилом. Полный результат: training/countertrend_origin_20261014/README.md.\n'
        'Новый исследовательский кандидат восстанавливает собственную PN-классификацию и выбирает117896,7\n'
        'вместо117374,5; другие25 выбранных линий неизменны. Веса не менялись, рабочая модель не заменена.\n'
        '8точных авторских пар сохранены; сравнение22августа закрыто. Далее роль основного движения,\n'
        'выбор соседей и остальныеBTC. Численный трендовый фильтр автору не приписывать.\n\n'+handoff.read_text('utf8'),'utf8')
    ignore=ROOT/'.gitignore';ignore.write_text(ignore.read_text('utf8')+
        '\n# Countertrend origin explanation and isolated own PN classification.\n'
        '!/_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training/countertrend_origin_20261014/**/*.py\n','utf8')
    write('publication_verification.json',dict(runtime_and_model_unchanged=all(sha(ROOT/p)==v for p,v in before.items()),
        previous_checkpoints_preserved=True,previous_21_pairs_unchanged=True,author_question_resolved=True,
        production_promoted=False,overall_goal_complete=False,
        docs={p.relative_to(ROOT).as_posix():sha(p) for p in [ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',ROOT/'.gitignore',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json']}))
    write('artifact_manifest.json',{p.relative_to(OUT).as_posix():sha(p) for p in sorted(OUT.rglob('*'))
        if p.is_file() and '__pycache__' not in p.parts})
    print('Published verified PN/stop separation and unresolved movement-role learning tasks.')

if __name__=='__main__':main()
