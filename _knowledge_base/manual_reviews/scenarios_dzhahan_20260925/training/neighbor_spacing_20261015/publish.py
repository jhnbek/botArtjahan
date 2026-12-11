"""Preserve a failed spacing experiment and the author's resolved rejection."""
from datetime import datetime,timezone
from collections import Counter
from copy import deepcopy
from spacing_audit import OUT,T,ROOT,BASE,read,sha,write

def dump(path,value):
    import json
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')

def main():
    result=read(OUT/'result.json');tests=read(OUT/'verification.json')
    review=read(OUT/'independent_review.json')
    assert tests['all_passed'] and not review.get('blocking_findings',[])
    assert result['focus']['117896.7']['diagnostic']['decision']=='rejected'
    assert result['focus']['117896.7']['diagnostic']['stronger_price']==119844.9
    assert 117374.5 in result['selected_added']
    assert all(sha(ROOT/p)==h for p,h in read(OUT/'runtime_before.json').items())
    question=dict(id='BTC_119844_neighbor_of_July10',status='resolved_author_rejected_neighbor',
        question='По BTC осталось уточнить соседнюю линию робота: максимум28июля2025 —119844,9. '
                 'Она ещё ближе к сильному уровню10июля(117896,7): расстояние1,65%. '
                 'Её тоже исключаем как слабую соседнюю линию по той же причине, что120321?',
        options=['Да, тоже исключаем','Нет, здесь есть другое основание'],
        answer='Да, тоже исключаем',source_kind='direct_user_reply_to_exact_bar_and_price_question',
        earlier120321_reply_not_reinterpreted_as_exact119844_label=True)
    write('author_question_resolution.json',question)
    parent=T/'level_review_resume_20261015/source_preferences_v5.json'
    old_prefs=read(parent);prefs=deepcopy(old_prefs)
    source_id='A20261015_REMOVE119844'
    prefs['sources'][source_id]=dict(path=(OUT/'author_question_resolution.json').relative_to(ROOT).as_posix(),
        sha256=sha(OUT/'author_question_resolution.json'),source_kind='direct_user_reply',
        question=question['question'],answer=question['answer'])
    preference=deepcopy(next(p for p in prefs['preferences'] if p['id']=='P117_AUG22'))
    preference.update(id='P117_JUL28',status='explicit',
        disfavored=deepcopy(next(p for p in prefs['preferences'] if p['id']=='P120_119844')['disfavored']),
        relation_scope='strong_historical_July10_level_over_weak_close_July28_neighbor',
        author_source_ids=[source_id],primary_context_ids=['origin_quality','weak_internal'],
        interpretation='Author explicitly excludes the exact July28High119844.9 in favor of the strong July10 line117896.7.',
        supersession=['Earlier July28 inflection-only rejection is now supplemented by an explicit whole-line selection rejection.'],
        strict_pairwise_training_eligible=True,exact_origin_learning_eligible=True,pairwise_label=1,
        constraints=['Applies to selection on the reviewed historical BTC chart, not permanent absence of a foundation.',
                     'No universal2percent minimum spacing is inferred.',
                     'No fixed price veto is introduced into autonomous detection.'])
    prefs['preferences'].append(preference)
    prefs['selection_overrides'].append(dict(symbol='BTCUSDT',interval='1d',price=119844.9,selection_label=0,
        source_id=source_id,foundation_existence_label=None,origin_BSU_relabelled=False,
        observed_origin_identity=preference['disfavored']['observed_OHLC_identity']))
    prefs['schema']='author_level_origin_preferences_v6'
    prefs['parent_binding']=dict(path=parent.relative_to(ROOT).as_posix(),sha256=sha(parent))
    prefs['summary'].update(total_pairs=len(prefs['preferences']),status_counts=dict(Counter(p['status'] for p in prefs['preferences'])),
        strict_pairwise_eligible=sum(p['strict_pairwise_training_eligible'] for p in prefs['preferences']),
        exact_origin_learning_eligible=sum(p['exact_origin_learning_eligible'] for p in prefs['preferences']))
    prefs['verification']=dict(previous22_pairs_unchanged=prefs['preferences'][:-1]==old_prefs['preferences'],
        exact_origin_learning_pairs=9,source_bound_review_only=True,pairwise_fit_performed=False,production_promoted=False)
    prefs['version_note']='Adds explicit rejection of July28High119844.9 beside July10; preserves120321 withdrawal and all previous comparisons.'
    assert prefs['verification']['previous22_pairs_unchanged'] and prefs['summary']['exact_origin_learning_eligible']==9
    write('source_preferences_v6.json',prefs)
    rows={r['price']:r for r in read(BASE/'snapshot.json')['selection_audit']}
    # Apply author edits to this frozen review only; never to autonomous discovery.
    # Prices are source data, not detector rules or feature inputs.
    rejected={p['price'] for p in prefs['selection_overrides'] if p['selection_label']==0}
    selected=[r for r in rows.values() if r['decision']=='kept']
    reviewed=[r for r in selected if r['price'] not in rejected]
    assert len(selected)==26 and len(reviewed)==25
    assert 117896.7 in {r['price'] for r in reviewed}
    assert not {119844.9,120321.}&{r['price'] for r in reviewed}
    write('author_reviewed_selection.json',dict(schema='source_bound_author_reviewed_level_view_v1',
        scope='Only this frozen historical BTC chart; manual supervision view before nearest-window filtering.',
        autonomous_prediction=False,symbol='BTCUSDT',interval='1d',as_of_ms=read(BASE/'snapshot.json')['as_of_ms'],
        source_snapshot=dict(path=(BASE/'snapshot.json').relative_to(ROOT).as_posix(),sha256=sha(BASE/'snapshot.json')),
        source_preferences=dict(path=(OUT/'source_preferences_v6.json').relative_to(ROOT).as_posix(),sha256=sha(OUT/'source_preferences_v6.json')),
        original_selected_count=len(selected),author_reviewed_selected_count=len(reviewed),
        removed_from_current_selection=sorted({r['price'] for r in selected}-{r['price'] for r in reviewed}),
        already_absent_rejected_prices=sorted(rejected-{r['price'] for r in selected}),
        selected_rows=reviewed,source_bound_overrides=prefs['selection_overrides'],
        other_selected_rows_unchanged=True,unknown_levels_not_automatically_author_approved=True,
        detector_changed=False,model_refitted=False))
    write('focus_attribution.json',dict(
        July10=dict(price=117896.7,score=rows[117896.7]['strength_score'],types=rows[117896.7]['type_confluence'],
            channel_context=rows[117896.7].get('channel_context'),score_before_existing_channel_multiplier=rows[117896.7]['strength_score']/.75),
        July28=dict(price=119844.9,score=rows[119844.9]['strength_score'],types=rows[119844.9]['type_confluence'],
            channel_context=rows[119844.9].get('channel_context')),
        implication='Inspect whether the later reaction inside a channel is being confused with the strength of the original historical foundation.',
        blanket_PN_channel_exemption_authorized=False,
        measured_gap_percent=(119844.9/117896.7-1)*100,
        shared_actual_D1_ranges=['2025-07-28','2025-08-11','2025-08-14'],
        shared_range_is_not_automatically_LP_chop_or_author_rejection=True))
    stamp=datetime.now(timezone.utc).isoformat()
    stage=dict(status='spacing_only_2percent_failed_not_promoted',date=stamp,
        report='neighbor_spacing_20261015/README.md',current_min_fraction=.015,tested_min_fraction=.02,
        author_numeric_minimum_confirmed=False,full_snapshot_replayed_exactly=True,
        candidate_count=546,eligible_for_final_spacing=result['eligible_for_final_spacing'],
        selected_added=result['selected_added'],selected_removed=result['selected_removed'],
        loses_author_July10=True,revives_rejected_Aug22=True,
        legacy_positive_before=5,legacy_positive_after=4,legacy_negative_before=2,legacy_negative_after=1,
        author_question_resolution=question,author119844_rejection_confirmed=True,
        preference_source='neighbor_spacing_20261015/source_preferences_v6.json',
        author_reviewed_selection='neighbor_spacing_20261015/author_reviewed_selection.json',
        exact_author_pairs=9,production_promoted=False,model_refitted=False,detector_changed=False)
    for path in [T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json']:
        data=read(path);data.update(updated_utc=stamp,overall_goal_complete=False,neighbor_spacing_20261015=stage,
            current_pending_author_level_review=None,
            current_level_preference_source=stage['preference_source'],
            current_author_reviewed_level_view=stage['author_reviewed_selection'],
            current_next_action='Автор прямо исключил119844,9/28июля в пользу117896,7/10июля. Вопрос закрыт, не повторять. '
                'Простой порог2% отвергнут: теряет10июля и возвращает22августа. '
                'Далее проверять оценку основания и происхождение реакции/канального штрафа, а не подбирать проценты. '
                'Удаление120321 сохраняется; восстановление этой линии больше не цель. Текущий проверенный кандидат не менять этим опытом.')
        actions=data.get('current_next_actions',[])
        if isinstance(actions,list) and all(isinstance(a,dict) for a in actions):
            actions.insert(1,dict(id='BTC_spacing_strength_interaction',**stage))
            for task in actions:
                if task.get('id')=='BTC_source_bound_pair_preferences':
                    task.update(source=stage['preference_source'],status='nine_exact_pairs_prepared_not_fitted',
                        task='Девять точных пар: добавлен прямой отказ119844,9/28июля в пользу117896,7/10июля. '
                             'Удаление120321 сохраняется. Источники не являются признаками детектора; попарное обучение ещё остаётся.')
        dump(path,data)
    agents=ROOT/'AGENTS.md';agents.write_text(agents.read_text('utf8')+
        '\n\n15октября2026, neighbor_spacing_20261015: проверка только порога расстояния1,5→2% провалена.\n'
        'При неизменной оценке силы119844,9 вытесняет авторский117896,7, а отвергнутый117374,5 возвращается.\n'
        'Полный546-снимок воспроизведён; входовфинальногоspacing49; принятых точных5→4.\n'
        'Опыт не включать. Число2% не утверждено автором как универсальная граница; первичнаябаза\n'
        'связывает соседниеуровни ссилой/запасомхода/направлением, не даёт такого общего процента удаления.\n'
        'На отдельный вопрос оHigh28июля119844,9 автор ответил«Да, тоже исключаем».\n'
        'Это прямое сравнение с117896,7/10июля: девятая точная параP117_JUL28 вsource_preferences_v6.json.\n'
        'Удаление120321 сохраняется; вавторскойreview-view25линий вместо26. Это разметка, не автономное улучшение.\n'
        'Изучить принадлежность реакции и канального штрафа исходнойБСУ; не отменять всеPN-штрафы автоматически.\n','utf8')
    handoff=ROOT/'TRAINING_HANDOFF.md';handoff.write_text(
        'Продолжение15октября: training/neighbor_spacing_20261015/README.md.\n'
        'Порог2% при старой оценкесилы отвергнут: теряет117896,7/10июля, возвращает117374,5/22августа.\n'
        'Рабочий код/модель и проверенный исследовательский кандидат не заменены.\n'
        'Автор подтвердил исключение119844,9/28июля; сохраняем117896,7. Вопрос закрыт.\n'
        'Проверять оценку исторического основания отдельно от поздней реакции/канальногоштрафа.\n'
        'Удаление120321 сохраняется; текущийsource_preferences_v6 содержит9точныхпар.\n'
        'author_reviewed_selection.json:25линий после авторскойправки, не результат автономногообучения.\n\n'+handoff.read_text('utf8'),'utf8')
    ignore=ROOT/'.gitignore';ignore.write_text(ignore.read_text('utf8')+
        '\n# Isolated spacing sensitivity and source audit; no production promotion.\n'
        '!/_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training/neighbor_spacing_20261015/**/*.py\n','utf8')
    (OUT/'README.md').write_text('Почему119844,9 остаётся рядом с уровнем10июля\n\n'
        'Текущий исследовательский фильтр разрешает расстояние от1,5%. Между117896,7 и119844,9 —1,65246%, '
        'поэтому обе линии остаются. Балл119844,9 —4,40308; балл117896,7 —3,93512. '
        'Последний включает прежний множитель0,75 за канальный контекст позднего подтверждения; '
        'до него балл5,24683. Это отдельное направление проверки, а не основание убрать все штрафыПН.\n\n'
        'Полный текущий снимок воспроизведён точно:546кандидатов,49кандидатов после допуска иобъединения '
        'поступают вфинальнуюпроверкурасстояния. Только длядиагностики проверены2% с темижеценами, '
        'основаниями, реакциями ибаллами.\n\n'
        'Результат непригоден:26→24 выбранных линии; потеря117896,7 в пользу119844,9 ивозврат117374,5/22августа. '
        'Также теряется принятый125849,7. Точных принятых по прежнему ориентиру5→4, сохранённых '
        'авторскихотказов2→1. Уменьшение второгочисла не компенсирует потери и неверныйвыбор вцелевомсравнении. '
        'Полные изменения сохранены вall_changed_decisions.json.\n\n'
        'Первичная база иисторияпроисхождения1,5% — primary_context_audit.json. '
        'Двапроцента вответе автора описывают близкую слабую120321, а не задают универсальныйпорог. '
        'На отдельный вопрос по119844,9 автор ответил«Да, тоже исключаем»; полныйконтекст вauthor_question_resolution.json. '
        'source_preferences_v6.json добавляет девятуюточнуюпару117896,7>119844,9; предыдущие22сравнения сохранены. '
        'Прежнееодобрение120321 отменено иневосстанавливается.\n\n'
        'author_reviewed_selection.json содержит25линий вместо26 после применения явныхавторскихпоправок '
        'кданномуисторическомуснимку. Удалена119844,9;120321 ужеотсутствовала;117896,7 иостальные24линии неизменны. '
        'Это провереннаяразметка автора, не автономныйрезультат и не ручнойценовойфильтрдетектора.\n\n'
        'Независимый повтор49входов — independent_review.json. Рабочие файлы, модель, веса и '
        'подтверждённыйисследовательскийкандидат не изменены. Далее — сравнение оснований и '
        'разделение исходнойостановки/историческихподтверждений/позднихретестов.\n','utf8')
    write('publication_verification.json',dict(runtime_and_model_unchanged=all(sha(ROOT/p)==h for p,h in read(OUT/'runtime_before.json').items()),
        failed_variant_not_promoted=True,author120321_withdrawal_preserved=True,question_pending=False,
        author119844_rejection_saved=True,nine_exact_pairs_saved=True,author_review_view_count=25,
        current_preference_source=read(T/'TRAINING_STATE.json')['current_level_preference_source'],
        current_research_candidate=read(T/'TRAINING_STATE.json')['current_level_research_candidate']))
    write('artifact_manifest.json',{p.relative_to(OUT).as_posix():sha(p) for p in sorted(OUT.rglob('*')) if p.is_file() and '__pycache__' not in p.parts})
    print('Failed spacing experiment preserved; author119844 rejection and nine exact pairs saved. Model unchanged.')

if __name__=='__main__':main()
