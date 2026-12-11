"""Publish the validated research continuation without changing trading runtime."""
from datetime import datetime, timezone
from prepare import OUT, T, ROOT, BASE, read, sha, write
import json

def dump(path, value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')

def main():
    result = read(OUT/'result.json')
    assert read(OUT/'verification.json')['all_passed']
    review = read(OUT/'independent_review.json')
    assert review['all_passed']
    assert not review.get('blocking_findings',[])
    assert result['selected_added']==result['selected_removed']==[]
    assert result['affected_count']==1
    assert all(sha(ROOT/p)==h for p,h in read(OUT/'runtime_before.json').items())
    dependencies = {p for p in (T/'level_chop_context_20261014').rglob('*.py')}
    for row in read(BASE/'dependency_manifest.json')['entries']:
        path = ROOT/row['path']
        assert sha(path)==row['sha256'],path
        dependencies.add(path)
    for p in (OUT/'candidate').rglob('*.py'): dependencies.add(p)
    prefs = read(OUT/'source_preferences_v7.json')
    rows = read(OUT/'snapshot.json')['selection_audit']
    excluded = {r['price'] for r in prefs['selection_overrides'] if r['selection_label']==0}
    reviewed = [r for r in rows if r['decision']=='kept' and r['price'] not in excluded]
    assert len(reviewed)==25
    assert 117896.7 in {r['price'] for r in reviewed}
    assert not {119844.9,120321.}&{r['price'] for r in reviewed}
    write('author_reviewed_selection.json',dict(schema='source_bound_author_reviewed_level_view_v2',
        scope='Frozen historical BTC chart; manual author supervision, not autonomous removal.',
        autonomous_prediction=False,symbol='BTCUSDT',interval='1d',
        as_of_ms=read(OUT/'snapshot.json')['as_of_ms'],
        source_snapshot=dict(path=(OUT/'snapshot.json').relative_to(ROOT).as_posix(),sha256=sha(OUT/'snapshot.json')),
        source_preferences=dict(path=(OUT/'source_preferences_v7.json').relative_to(ROOT).as_posix(),sha256=sha(OUT/'source_preferences_v7.json')),
        original_selected_count=26,author_reviewed_selected_count=25,
        removed_from_current_selection=[119844.9],already_absent_rejected_prices=[120321.],
        selected_rows=reviewed,source_bound_overrides=prefs['selection_overrides'],
        unknown_levels_not_automatically_author_approved=True,model_refitted=False))
    stamp = datetime.now(timezone.utc).isoformat()
    stage = dict(status='validated_research_attribution_fix_not_runtime_promotion',updated_utc=stamp,
        report='origin_channel_role_20261015/README.md',candidate_count=546,affected_origins=1,
        checks_passed=read(OUT/'verification.json')['passed'],selected_count=26,
        July10_score_before=3.93512293380823,July10_score_after=5.2468305784109734,
        July28_score_unchanged=4.403077969389182,selected_added=[],selected_removed=[],
        preference_source='origin_channel_role_20261015/source_preferences_v7.json',exact_author_pairs=9,
        research_candidate='origin_channel_role_20261015/candidate',
        author_reviewed_selection='origin_channel_role_20261015/author_reviewed_selection.json',
        author_reviewed_count=25,production_promoted=False,model_refitted=False,
        generalized_local_chop_origin_detection_complete=False)
    next_action = ('Продолжить определение происхождения слабой соседней линии внутри распила после сильного основания. '
        'Уровень 10 июля117896.7 теперь оценивается выше119844.9; канальный штраф позднего подтверждения исправлен. '
        'Это ещё не автоматический отсев119844.9: на исследовательском выходе26линий, в авторском наборе25. '
        'Удаление119844.9 и120321 сохраняется. Не вводить общий2% и не снимать всеPN-штрафы. '
        'Далее проверить причинную связь PN-основания и локальной границы распила; затем продолжить '
        'P107(29августа против19мая), остальные авторские уровни и попарное обучение с базой знаний.')
    for path in [T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json']:
        data = read(path)
        data.update(updated_utc=stamp,overall_goal_complete=False,origin_channel_role_20261015=stage,
            current_level_research_candidate=stage['research_candidate'],
            current_level_preference_source=stage['preference_source'],
            current_author_reviewed_level_view=stage['author_reviewed_selection'],
            current_pending_author_level_review=None,current_next_action=next_action)
        actions = data.get('current_next_actions',[])
        if isinstance(actions,list) and all(isinstance(a,dict) for a in actions):
            actions.insert(0,dict(id='BTC_PN_origin_later_channel_attribution',**stage))
            for task in actions:
                if task.get('id')=='BTC_source_bound_pair_preferences':
                    task.update(source=stage['preference_source'],status='nine_exact_pairs_prepared_not_fitted',
                        task='У P117_JUL28 уточнена причина: собственное ПН-основание против локальной границы распила. '
                             'Метки не менялись. Попарное обучение ещё остаётся.')
        dump(path,data)
    note = ('\n\n15 октября2026, origin_channel_role_20261015: автор уточнил, что117896.7/High10июля2025 '
        'сильнее119844.9/High28июля. Первое — ПН-основание с последующим распилом и отсутствием устойчивого '
        'продолжения лонга до10августа; второе — локальная граница, возникшая внутри распила. '
        'Не толковать это как отсутствие любых цен выше117896.7.\n'
        'Кандидат исправляет лишь принадлежность позднего канального подтверждения: подтверждённая собственная '
        'PN-опора раньше наблюдаемого окна и известна до каждого затронутого бара. Одного PN-тега недостаточно; '
        'начало окна канала не объявляется датой рождения распила. Геометрия сохраняется отдельно.\n'
        'Полный546-прогон: только117896.7 меняет балл3.93512→5.24683, выше119844.9=4.40308. '
        'Итоговые26линий неизменны; ручной авторский набор25. Общий отсев локального соседа ещё не реализован. '
        'Удаление119844.9/120321 сохраняется. Runtime/модель/ATR/LP не заменены. '
        'Текущий исследовательскийcandidate иsource_preferences_v7 лежат вэтойпапке.\n')
    agents = ROOT/'AGENTS.md';agents.write_text(agents.read_text('utf8')+note,'utf8')
    handoff = ROOT/'TRAINING_HANDOFF.md'
    handoff.write_text('Продолжение 15 октября: training/origin_channel_role_20261015/README.md.\n'
        'Исправлено смешение исторической ПН-опоры и позднего подтверждения в канале. '
        '117896.7 теперь5.24683 >119844.9=4.40308. Все546 кандидатов проверены; набор26линий не изменён.\n'
        'Текущий исследовательский кандидат: origin_channel_role_20261015/candidate. '
        'Рабочая модель и торговый runtime не заменены.\n'
        'Авторские исключения119844.9 и120321 сохранены;25линий в ручной review-view. '
        'Предпочтенияsource_preferences_v7: те же9точных пар, уточнена причина P117_JUL28.\n'
        +next_action+'\n\n'+handoff.read_text('utf8'),'utf8')
    ignore = ROOT/'.gitignore'
    ignore.write_text(ignore.read_text('utf8')+'\n# Isolated PN foundation / later-channel attribution research.\n'
        '!/_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training/origin_channel_role_20261015/**/*.py\n','utf8')
    (OUT/'README.md').write_text(
        'ПН-основание и локальная граница распила\n\n'
        'Автор пояснил:117896,7 от10июля2025 — ПН-основание, после которого шёл распил без устойчивого '
        'продолжения лонга до10августа.119844,9 от28июля — локальная граница внутри этого распила. '
        'Его оценка не должна превышать оценку основного уровня. Точная цитата:author_instruction.json.\n\n'
        'База сверена с первоисточниками:primary_contexts.json. В лекции0b41, строки473–503, '
        'разделяются подтверждённая ПН-опора и близкий локальный уровень. В21d38, строки337–405, '
        'разбираются локальные границы между сильными опорами. Это не запрет всех локальных уровней.\n\n'
        'Ошибка оценки: позднее подтверждение уровня10июля от18сентября попало внутрь наблюдаемого '
        'канала, и за это всё основание получало множитель0,75. Собственная ПН-опора существовала раньше окна '
        'и была независимо подтверждена до данного контакта. Поправка отделяет этот поздний контекст '
        'от локального происхождения. Она не меняет веса, расстояния,ATR,LP,реакции или классификациюPN.\n\n'
        'Изолированный кандидат: candidate/engine/level_selection.py, prior_confirmed_PN_foundation. '
        'Требуется собственная подтверждённая PN-route, БСУ строго раньше начала наблюдаемого окна, '
        'время подтверждения строго раньше каждого затронутого контактного бара. Канал сохранён '
        'вlater_channel_confirmation_context. Все прочие причины штрафов и отказов сохраняются.\n\n'
        'Полный прогон546 кандидатов:19 проверок пройдены; выключение guard точно воспроизводит прежний '
        'audit. Изменена только оценка117896,7:3,93512→5,24683. У119844,9 осталось4,40308. '
        'У уже отклонённой118931 изменился только победивший сосед:119844,9→117896,7; отказ сохранился. '
        'Итоговый выбор26линий прежний; по прежним75точным фактам5принятых/9 и2сохранённых отказа/66. '
        'Это проверка согласованности на разобранном BTC, не показатель доходности или независимой точности.\n\n'
        'Авторский набор25линий сохранён отдельно: из26 удалена119844,9;120321 уже отсутствовала. '
        'Это ручная разметка, не результат автоматического удаления. source_preferences_v7 сохраняет '
        'все прежние метки и9точных сравнений, дополняя только причину P117_JUL28.\n\n'
        'Ограничения: окна канала30/60/90баров не устанавливают начало авторского распила. '
        'ПодтверждённаяPN-route10июля становится известной после закрытия9августа; её нельзя переносить '
        'на28июля. Общий детектор локального происхождения и исключение слабого соседа ещё остаются. '
        'Следующие задачи: эта связь, затем P107, другие уровни и попарное обучение.\n\n'
        'Рабочий код и модель не изменены. Независимая проверка:independent_review.json. '
        'Все зависимости и артефакты фиксируются SHA256.\n','utf8')
    write('publication_verification.json',dict(
        runtime_and_model_unchanged=all(sha(ROOT/p)==h for p,h in read(OUT/'runtime_before.json').items()),
        current_research_candidate=read(T/'TRAINING_STATE.json')['current_level_research_candidate'],
        current_preference_source=read(T/'TRAINING_STATE.json')['current_level_preference_source'],
        author_reviewed_count=len(reviewed),production_promoted=False,model_refitted=False,
        independent_review_sha256=sha(OUT/'independent_review.json')))
    # Include imported and statically frozen research dependencies, not just the
    # modified file. Prior experiments and the production code remain immutable.
    write('dependency_manifest.json',{p.relative_to(ROOT).as_posix():sha(p) for p in sorted(dependencies)})
    write('artifact_manifest.json',{p.relative_to(OUT).as_posix():sha(p)
        for p in sorted(OUT.rglob('*')) if p.is_file() and '__pycache__' not in p.parts})
    print('Validated research candidate, nine preferences and author-reviewed25 saved; runtime/model unchanged.')

if __name__ == '__main__': main()
