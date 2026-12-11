"""Persist verified diagnostics while preserving unresolved author interpretation."""
from copy import deepcopy
from datetime import datetime,timezone
import json
from prepare import OUT,T,ROOT,BASE,read,sha,write

def dump(path,data):path.write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')

def main():
    vector=read(OUT/'next_bar_verification.json');adapter=read(OUT/'current_own_stop_smoke.json')
    assert vector['all_passed'] and adapter['all_passed']
    assert all(sha(ROOT/p)==h for p,h in read(OUT/'runtime_before.json').items())
    assert all(sha(ROOT/p)==h for p,h in read(OUT/'source_bindings.json').items())
    dependencies=read(BASE/'dependency_manifest.json')
    assert all(sha(ROOT/p)==h for p,h in dependencies.items())
    for c in read(OUT/'primary_contexts.json'):
        path=ROOT/c['path'];assert sha(path)==c['sha256']
    pending=dict(status='awaiting_author_interpretation_not_permission',questions=[
        dict(id='AUG30_wick_vs_followthrough',status='pending',
            question='30 августа минимум107300 ниже107432.6, но закрытие108780.7 выше. Под отсутствием обновления лоя автор имеет в виду отсутствие продолжения падения с закрытием ниже, несмотря на прокол хвостом?',
            options=['Да, отсутствие продолжения падения','На авторском графике другой минимум']),
        dict(id='OCT10_return_after_formation',status='pending',
            question='Касания30августа и1сентября относятся к формированию основания, а10октября — первый возврат после последующего роста?',
            options=['Да, эти бары относятся к формированию','Автор имеет в виду другое'])],
        dependent_work_not_done='No author-specific Aug30 wick/formation boundary rule is encoded before clarification.',
        independent_work_completed=['May19 next-bar evidence','All546 next-bar vectors','Current causal own-held adapter'])
    write('pending_author_questions.json',pending)
    parent=BASE/'source_preferences_v8.json';old=read(parent);prefs=deepcopy(old)
    source_id='A20261015_P107_NEXT_BAR_AND_LATER_RETURN'
    prefs['sources'][source_id]=dict(path=(OUT/'author_instruction.json').relative_to(ROOT).as_posix(),
        sha256=sha(OUT/'author_instruction.json'),json_pointer='/exact_text',source_kind='direct_user_message',
        quote=read(OUT/'author_instruction.json')['exact_text'])
    pair=next(p for p in prefs['preferences'] if p['id']=='P107_MAY19')
    pair['author_source_ids'].append(source_id)
    pair['interpretation']+=' Author adds next-bar continuation afterMay19 and a held reversal afterAug29. May20 has a higher high and higher close versusMay19 close, not a close aboveMay19 high. August30 literal-low and October10-return interpretation remain pending against saved OHLC.'
    pair['constraints'] += ['Separate next-close progression from next-close beyond the level.',
        'Do not impose a global PN/mirror veto from the next bar.',
        'Do not encode unanswered August30 wick/formation interpretation or overwrite source OHLC.']
    prefs.update(schema='author_level_origin_preferences_v9',
        parent_binding=dict(path=parent.relative_to(ROOT).as_posix(),sha256=sha(parent)),
        version_note='P107 rationale supplemented; exact identities and all labels unchanged. August30/October10 interpretation pending.',
        verification=dict(exact_origin_learning_pairs=9,labels_changed=False,pairwise_fit_performed=False,production_promoted=False))
    assert all(a['pairwise_label']==b['pairwise_label'] and a['preferred']==b['preferred'] and a['disfavored']==b['disfavored'] for a,b in zip(prefs['preferences'],old['preferences']))
    write('source_preferences_v9.json',prefs)
    stamp=datetime.now(timezone.utc).isoformat()
    stage=dict(status='diagnostics_verified_author_interpretation_pending',updated_utc=stamp,
        report='origin_followthrough_20261015/README.md',candidate_count=546,
        next_bar_checks=vector['passed'],current_adapter_checks=adapter['passed'],
        current_context_events=386,current_PN_origins=38,
        May19_own_held_status=adapter['May19']['status'],Aug29_own_held_status=adapter['Aug29']['status'],
        Aug29_own_held_known_at=adapter['Aug29']['witness']['known_at_UTC'],
        Aug29_ordinary_ATR=adapter['Aug29']['witness']['ordinary_reaction_atr'],
        preference_source='origin_followthrough_20261015/source_preferences_v9.json',
        pending_author_questions='origin_followthrough_20261015/pending_author_questions.json',
        current_geometry_adapter_complete=True,selection_changed=False,score_changed=False,
        production_promoted=False,model_refitted=False,P107_selection_resolved=False)
    next_action=('P107: текущий адаптер собственной реакции готов и проверен. Отдельно собраны признаки следующего '
        'закрытого бара для546опор и роли исторических/собственных/поздних реакций. '
        '19мая:20мая выше High и Close, но Close ещё ниже самого уровня;21мая Close уже выше уровня. '
        '29августа: собственная удержанная реакция известна12сентября по прежней диагностике, не является сама '
        'по себе доказательством основного разворота. Уточнения про30августа ипервыйвозврат10октября ожидаютответа '
        'в pending_author_questions.json; цены истории не подменять. '
        'После уточнения проверить роль основания в выборе представителя области, где точное зеркало19мая '
        'пока вытесняет29августа. Не повторять отвергнутый абсолютныйown-stop-first. '
        'Текущий кандидат local_chop_neighbor_20261015 с25линиями сохраняется; далее остальные уровни и обучение.')
    for path in [T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json']:
        data=read(path)
        assert data['current_level_research_candidate']=='local_chop_neighbor_20261015/candidate'
        data.update(updated_utc=stamp,overall_goal_complete=False,origin_followthrough_20261015=stage,
            current_level_preference_source=stage['preference_source'],
            current_level_origin_diagnostics='origin_followthrough_20261015/next_bar_corpus.json',
            current_pending_author_level_review=pending,current_next_action=next_action)
        actions=data.get('current_next_actions',[])
        if isinstance(actions,list) and all(isinstance(a,dict) for a in actions):
            actions.insert(0,dict(id='BTC_P107_next_bar_and_current_origin_context',**stage))
            for task in actions:
                if task.get('id')=='BTC_source_bound_pair_preferences':
                    task.update(source=stage['preference_source'],status='nine_exact_pairs_prepared_not_fitted',
                        task='23сравнения/9точныхпар прежние; причины P107 уточнены. Отдельные вопросы по30августа '
                        'и возврату10октября ожидают ответа. Попарное обучение не выполнено.')
        dump(path,data)
    note=('\n\n15 октября2026, origin_followthrough_20261015: новое объяснениеP107 сохранено дословно. '
        '19мая не остановил движение:20мая High107292.4>107134.3 иClose106808.2>105538.0, '
        'ноClose20мая ниже High19мая;Close21мая109608.7 уже выше уровня. Не смешивать эти сравнения.\n'
        '29августа автор считает разворотом и указывает возврат10октября. В сохранённой истории30августа '
        'Low107300 ниже107432.6, Close108780.7 выше;1сентября Low107202 также касается уровня. '
        'Запрошено уточнение: отсутствие продолжения падения несмотря на хвост и формирование основания '
        'против позднего возврата. До ответа не записывать буквальноеhigherLow30августа и не менятьOHLC.\n'
        'Создан диагностическийnext-barвектор для546опор (12проверок), отдельно own/historical/later роли. '
        'Обновлён own-held адаптер на текущуюgeometry,386events/38PNorigins сclosed-timeгейтами (70проверок). '
        'Результат прежний:May19 own-heldнеобнаружен,Aug29 known12Sep00UTC,1.832930ATR; это не доказательство '
        'главногоразворота и не новое авторское правило15баров/1.5ATR. Рейтинг/отбор/model неизменны. '
        'source_preferences_v9:23сравнения/9пар без новыхметок. P107 ещё не решён автоматически.\n')
    path=ROOT/'AGENTS.md';path.write_text(path.read_text('utf8')+note,'utf8')
    path=ROOT/'TRAINING_HANDOFF.md';path.write_text(
        'Продолжение 15 октября: training/origin_followthrough_20261015/README.md.\n'
        'Новое объяснение P107 сохранено. Векторы следующего бара для546опор и текущий causal own-held адаптер '
        'проверены; отбор и оценки не менялись. Текущий кандидат остаётсяlocal_chop_neighbor_20261015/candidate.\n'
        'Предпочтенияsource_preferences_v9;23сравнения/9пар. По30августа и возвращению10октября есть '
        'два ожидающих уточнения:pending_author_questions.json. Не подменять OHLC и не считать ихответами поумолчанию.\n'
        +next_action+'\n\n'+path.read_text('utf8'),'utf8')
    path=ROOT/'.gitignore';path.write_text(path.read_text('utf8')+'\n# Current own-origin and next-bar diagnostic evidence.\n'
        '!/_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training/origin_followthrough_20261015/**/*.py\n','utf8')
    (OUT/'README.md').write_text('Уточнение причины выбора 29 августа вместо 19 мая 2025\n\n'
        'Сохранено объяснение автора: 19 мая не остановил движение, следующий бар обновил максимум и закрылся выше. '
        '29 августа развернул движение; следующие бары и возврат 10 октября нужно оценивать в контексте формирования основания.\n\n'
        'Биржевая история подтверждает майскую часть: High 20 мая107292,4 выше107134,3; Close106808,2 выше '
        'Close19мая105538. При этом20мая закрылся ниже самой линии107134,3.21мая Close109608,7 уже выше неё. '
        'Сравнение закрытий соседних баров отделено от закрытия за уровнем.\n\n'
        'Есть расхождение с буквальным описанием30августа: Low107300 ниже Low29августа107432,6 на0,1234%, '
        'но Close108780,7 выше уровня и выше предыдущего закрытия108355,3.1сентября Low107202 также ниже линии. '
        'Далее первое пересечение диапазоном бара до10октября —10октября. Автору заданы вопросы, относятся ли '
        'ранние касания к формированию основания и означает ли «не обновил лои» отсутствие продолжения падения '
        'с закрытием ниже. Пока ответов нет; OHLC и уровень не изменены.\n\n'
        'Новый next_bar_feature.py сохраняет отдельно продолжение хвоста, изменение закрытия, положение закрытия '
        'относительно экстремума опоры и удержание телом.12проверок,546опор, симметрияHigh/Low, одинаковость '
        'на закрытом префиксе и при повреждённых будущих данных. Это диагностические признаки, не запрет '
        'всехPN/зеркал и не определение главного разворота. Реакции разделены на собственные, исторические '
        'подтверждения и поздние ретесты. Поздний ретест не объявляется исходной остановкой.\n\n'
        'current_own_stop_adapter.py принимает текущуюgeometry явно.386контекстов и38PN-оснований проходят '
        'проверку времени закрытия и координат индексов.70проверок. Для19мая собственная удержанная реакция '
        'не обнаружена; для29августа известна12сентября00:00UTC,1,832930ATR после исключения1417,2 движения '
        'LP-баров. Результат совпал с прежней диагностикой.15баров/1,5ATR — прежние инженерные настройки, '
        'а не новая методика автора. Полное потоковое обнаружение всех опор не заявляется.\n\n'
        'Проверка с базой:primary_contexts.json,semantic_review.json. Новые признаки пока не меняют рейтинг '
        'или допуск. P107 всё ещё теряется при выборе представителя области в пользу точного зеркала19мая. '
        'Текущий исследовательский кандидат local_chop_neighbor_20261015, рабочая модель и25линий сохранены. '
        'Далее нужны ответы по30августа/10октября и проверка сравнения ролей опор; абсолютныйown-stop-first '
        'не повторять из-за ранее обнаруженной потери94000.\n','utf8')
    write('publication_verification.json',dict(runtime_and_model_unchanged=True,current_candidate_unchanged=True,
        source_preferences='origin_followthrough_20261015/source_preferences_v9.json',
        source_labels_unchanged=True,questions_pending=2,selection_improvement_claimed=False,
        next_bar_checks=vector['passed'],adapter_checks=adapter['passed']))
    write('dependency_manifest.json',dependencies)
    write('artifact_manifest.json',{p.relative_to(OUT).as_posix():sha(p) for p in sorted(OUT.rglob('*'))
        if p.is_file() and '__pycache__' not in p.parts})
    print('P107 clarification and verified diagnostics saved. Two interpretation questions pending; ranking/model unchanged.')
if __name__=='__main__':main()
