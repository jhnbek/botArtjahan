"""Save the validated research selection and the next unresolved comparison."""
from datetime import datetime,timezone
import json
from prepare import OUT,T,ROOT,BASE,read,write,sha

def dump(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')

def main():
    result=read(OUT/'result.json');tests=read(OUT/'verification.json');review=read(OUT/'independent_review.json')
    assert tests['all_passed'] and review['all_passed'] and not review.get('blocking_findings',[])
    assert result['selected_removed']==[119844.9] and result['selected_added']==[]
    assert all(sha(ROOT/p)==h for p,h in read(OUT/'runtime_before.json').items())
    assert all(sha(ROOT/p)==h for p,h in read(OUT/'source_bindings.json').items())
    dependencies=read(BASE/'dependency_manifest.json')
    assert all(sha(ROOT/p)==h for p,h in dependencies.items())
    for p in (OUT/'candidate').rglob('*.py'):dependencies[p.relative_to(ROOT).as_posix()]=sha(p)
    rows=read(OUT/'snapshot.json')['selection_audit']
    selected=[r for r in rows if r['decision']=='kept']
    previous_review=read(BASE/'author_reviewed_selection.json')['selected_rows']
    assert {r['price']:r for r in selected}=={r['price']:r for r in previous_review}
    assert len(selected)==25 and not {119844.9,120321.}&{r['price'] for r in selected}
    write('working_selection.json',dict(schema='autonomous_research_working_set_matching_review_v1',
        scope='Current historical BTC as-of, before nearest-window filtering; not blind validation.',
        autonomous_prediction=True,manual_author_overrides_applied=False,selected_count=25,selected_rows=selected,
        matches_previous_source_bound_author_view_exactly=True,
        unknown_selected_lines_not_automatically_author_approved=True,
        latest_author_rejected_prices=[119844.9,120321.],
        source_snapshot=dict(path=(OUT/'snapshot.json').relative_to(ROOT).as_posix(),sha256=sha(OUT/'snapshot.json')),
        source_preferences=dict(path=(OUT/'source_preferences_v8.json').relative_to(ROOT).as_posix(),sha256=sha(OUT/'source_preferences_v8.json')),
        production_promoted=False,model_refitted=False))
    pairs=read(OUT/'exact_pair_evaluation.json')
    matched=[p for p in pairs if all(p[s]['exact_candidate_present'] for s in ['preferred','disfavored'])]
    before_correct=sum(p['preferred']['before']=='kept' and p['disfavored']['before']=='rejected' for p in matched)
    after_correct=sum(p['preferred']['after']=='kept' and p['disfavored']['after']=='rejected' for p in matched)
    write('paired_selection_summary.json',dict(exact_author_pairs=len(pairs),both_origins_present=len(matched),
        both_selection_outcomes_correct_before=before_correct,both_selection_outcomes_correct_after=after_correct,
        unresolved_present_pair_ids=[p['id'] for p in matched if not (p['preferred']['after']=='kept' and p['disfavored']['after']=='rejected')],
        not_global_accuracy=True,not_profitability=True))
    stamp=datetime.now(timezone.utc).isoformat()
    stage=dict(status='validated_research_local_neighbor_pruning',updated_utc=stamp,
        report='local_chop_neighbor_20261015/README.md',candidate_count=546,checks_passed=tests['passed'],
        selected_before=26,selected_after=25,selected_removed=[119844.9],selected_added=[],
        stronger_July10_preserved=True,withdrawn120321_not_resurrected=True,
        all_scores_geometries_and_foundation_validity_unchanged=True,manual_overrides_applied=False,
        research_candidate='local_chop_neighbor_20261015/candidate',
        preference_source='local_chop_neighbor_20261015/source_preferences_v8.json',
        working_selection='local_chop_neighbor_20261015/working_selection.json',
        exact_author_pairs=9,paired_matched=len(matched),paired_correct_before=before_correct,paired_correct_after=after_correct,
        production_promoted=False,model_refitted=False,generalization_scope='bounded_reviewed_BTC_subset')
    next_action=('Продолжить P107: авторский Low29августа2025/107432.6 против High19мая/107134.3. '
        'Причина автора уже известна:29августа остановил падение и дал продолжение лонга до18сентября, '
        '19мая рост не остановил. Простой own-stop-first раньше отвергнут из-за потери94000; не повторять его. '
        'Уточнить принадлежность движения собственной опоре и порядок объединения близких линий с базой знаний. '
        'После этого остальные BTC, авторские удаления и попарное обучение. '
        '119844.9 теперь автоматически исключён узким структурным фильтром;120321 остаётся исключённым. '
        'Не вводить глобальный2%, не считать величину3ATR самостоятельным доказательством силы локальной линии.')
    for path in [T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json']:
        data=read(path)
        data.update(updated_utc=stamp,overall_goal_complete=False,local_chop_neighbor_20261015=stage,
            current_level_research_candidate=stage['research_candidate'],current_level_preference_source=stage['preference_source'],
            current_author_reviewed_level_view=stage['working_selection'],current_level_working_selection=stage['working_selection'],
            current_pending_author_level_review=None,current_next_action=next_action)
        actions=data.get('current_next_actions',[])
        if isinstance(actions,list) and all(isinstance(a,dict) for a in actions):
            actions.insert(0,dict(id='BTC_local_chop_neighbor_pruning',**stage))
            for task in actions:
                if task.get('id')=='BTC_source_bound_pair_preferences':
                    task.update(source=stage['preference_source'],status='nine_exact_pairs_prepared_not_fitted',
                        task='Девять точных пар; новая причина P117_JUL28 уточнена через выход из распила после30июля. '
                        'На4полностью представленных парах согласованный отбор2→3; P107 остаётся. Попарное обучение ещё не выполнено.')
        dump(path,data)
    note=('\n\n15 октября2026, local_chop_neighbor_20261015:119844.9 теперь автоматически исключён '
        'из рабочего набора исследовательского кандидата;117896.7 сохранён,120321 не вернулся. '
        'Полный546-прогон:26→25линий, одна изменённая запись; все баллы/реакции/основания/ATR/LP прежние.\n'
        'Узкий фильтр после spacing: более слабая чисто лимитная БСУ непосредственно внутри серии распила '
        'ранее выбранного подтверждённого PN-основания; собственный канал содержит цену основания иБСУ, '
        'окно начинается после родительскойБСУ. СамостоятельныеPN/излом/зеркало/круглоеоснование/HTF защищены. '
        'Никаких ручныхцен, новыхпроцентов, повторногоspacing или отрицания существования локальной линии.\n'
        'Автор уточнил:3ATR после30июля связаны с выходом из распила10июля, величина ухода сама не доказывает '
        'силу28июля. Точнаяцитата вauthor_followup.json;118844 вней трактовано по контексту как обсуждаемая119844.9, '
        'новая отдельнаяБСУ не создана. source_preferences_v8 сохраняет23сравнения/9точныхпар.\n'
        'Relation имеет текущийas-of; геометрияknown по22сентября2025 доступна послеclose23сентября, '
        'но это не доказанное раннее обнаружение: итоговыебаллы вычислены на текущейзакрытойистории. '
        'Не переносить вывод наиюль и не запрещать все локальныеуровни. ДальшеP107; runtime/модельнеизменны.\n')
    agents=ROOT/'AGENTS.md';agents.write_text(agents.read_text('utf8')+note,'utf8')
    handoff=ROOT/'TRAINING_HANDOFF.md'
    handoff.write_text('Продолжение 15 октября: training/local_chop_neighbor_20261015/README.md.\n'
        '119844.9 автоматически исключён;117896.7 сохранён. Полные546кандидатов:26→25линий, '
        'остальные решения и все баллы неизменны.120321 не восстановлен.\n'
        'Текущий исследовательский кандидат:local_chop_neighbor_20261015/candidate. '
        'Это проверенная узкая версия на разобранном BTC; рабочая модель не заменена.\n'
        'Предпочтения:source_preferences_v8.json;23сравнения/9точныхпар. '
        'working_selection.json автоматически совпадает с прежним авторским набором25, без ручныхисключений.\n'
        +next_action+'\n\n'+handoff.read_text('utf8'),'utf8')
    ignore=ROOT/'.gitignore';ignore.write_text(ignore.read_text('utf8')+'\n# Isolated local-chop neighbor selection research.\n'
        '!/_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training/local_chop_neighbor_20261015/**/*.py\n','utf8')
    (OUT/'README.md').write_text(
        'Автоматический отсев локальной границы распила\n\n'
        'В проверяемой версии119844,9 от28июля2025 исключается автоматически.117896,7 от10июля сохранён; '
        '120321 не возвращён. Полный прогон546кандидатов изменил только одно решение: рабочий набор26→25. '
        'Полученные25записей точно совпадают с прежним авторским набором, но ручные исключения в детектор не передаются.\n\n'
        'База сверена:primary_contexts.json иsemantic_review.json. Источники отделяют подтверждённоеПН-основание '
        'от локальных границ и допускают существование/торговлю локальных уровней при подходящих условиях. '
        'Поэтому выбран узкий рабочий фильтр, не глобальное удаление любых локальных линий.\n\n'
        'Условия: более слабая выбранная чисто лимитная опора возникает непосредственно в серии распила более '
        'ранней выбранной и независимо подтверждённойПН-опоры. Собственный наблюдаемый канал локальной линии '
        'охватывает ценуПН и дату локальнойБСУ; начало окна позжеПН-основания. Обе опоры одного видаHigh/Low. '
        'СобственныеПН/излом/зеркало/усиленное круглое основание/старшийтаймфрейм защищены. '
        'Фильтр работает после существующегоspacing и только уменьшает набор; повторного допуска других линий нет.\n\n'
        'У119844,9 опора28июля находится прямо в распиле117896,7 от27–29июля. '
        'У120321 опора22июля между отдельными сериями; новый фильтр их не объединяет. '
        '120321 уже отклонён ранее, его отказ остаётся. Независимые сильные123742,2/125849,7/94000/81787 сохранены.\n\n'
        'Уточнение автора: падение после30июля надо учитывать в контексте выхода из распила уровня10июля. '
        'Сам измеренный уход почти3ATR не делает локальную линию сильнее исходнойПН-опоры. '
        'Точная цитата сохранена вauthor_followup.json; число118844 из сообщения связано с текущим обсуждением119844,9 '
        'и не создаёт отдельную новую разметку. Измеренные движения и все баллы сохранены для проверки; '
        'не создана неподтверждённая формула перераспределенияATR между уровнями.\n\n'
        'Причинность: запись относится к текущемуas-of закрытой истории. Канал подтверждается баром22сентября2025 '
        'послеего закрытия23сентября. Это только нижняя граница знания геометрии, не доказательство того, '
        'что финальнаясистема обнаружила бы отношение тогда или виюле. Поздние данные не приписываются раннему входу.\n\n'
        'Проверки:29основных, независимаяпроверка вindependent_review.json. При отключениифильтра прежние546записей '
        'воспроизводятся точно. Все геометрии,PN,ATR,LP,реакции ибаллы неизменны; ручныхцен/дат и нового2%нет. '
        'Предыдущие75фактов:5/9принятых и2оставшихсяавторскихотказа/66 — безизменений; новаяотмена119844,9 '
        'в эти66не входила. В9точныхпарах только4имеют обе опоры в текущемнаборекандидатов; согласованный '
        'выбор вырос2→3изэтих4. Это не общаяточность и не доходность.\n\n'
        'Следующий незакрытый вопрос:P107, Low29августа107432,6 противHigh19мая107134,3. '
        'Прежнийown-stop-first отвергнут; причина выбораавтора уже известна. '
        'Далее другиеуровни и попарноеобучение. Runtime и рабочаямодель не заменены.\n','utf8')
    write('publication_verification.json',dict(runtime_and_model_unchanged=all(sha(ROOT/p)==h for p,h in read(OUT/'runtime_before.json').items()),
        source_bindings_unchanged=True,automatic_working_selection_equals_previous_author_view=True,
        new_candidate=stage['research_candidate'],new_preferences=stage['preference_source'],overall_goal_complete=False,
        independent_review_sha256=sha(OUT/'independent_review.json')))
    write('dependency_manifest.json',dependencies)
    write('artifact_manifest.json',{p.relative_to(OUT).as_posix():sha(p) for p in sorted(OUT.rglob('*'))
        if p.is_file() and '__pycache__' not in p.parts})
    print('Research working selection25 saved;119844 automatically removed; runtime/model unchanged.')

if __name__=='__main__':main()
