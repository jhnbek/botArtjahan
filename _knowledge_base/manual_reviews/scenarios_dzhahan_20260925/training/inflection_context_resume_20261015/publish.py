"""Publish the verified research continuation, preserving the active model."""
from datetime import datetime, timezone
from copy import deepcopy
from prepare import OUT, T, ROOT, BASE, read, write, sha


def save(path, value):
    import json
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n', encoding='utf-8')


def main():
    stage=OUT.name
    validation=read(OUT/'own_origin/verification.json')
    independent=read(OUT/'own_origin/independent_review.json')
    assert validation['all_passed'] and validation['check_count']==43
    assert read(OUT/'context_tests.json')['passed']
    assert independent['verdict']=='bounded_pass_current_546_after_review_fixes'
    for binding in independent['source_bindings']:
        assert sha(ROOT/binding['path'])==binding['sha256'],binding['path']
    for p,h in read(OUT/'runtime_before.json').items():
        assert sha(ROOT/p)==h,p
    result=read(OUT/'own_origin/result.json')
    assert all(result['protected_preserved'].values())
    assert result['target']['107432.6']['decision']=='kept'
    assert result['all_preselection_geometry_identical_to_baseline']
    oldprefs=T/'close_based_inflection_20261015/source_preferences_v10.json'
    preferences=read(oldprefs)
    old=deepcopy(preferences)
    source_id='A20261015_AUTHOR_CONFIRMS_AUG13_INFLECTION'
    source=OUT/'author_Aug13_confirmation.json'
    preferences['sources'][source_id]={'path':source.relative_to(ROOT).as_posix(),
        'sha256':sha(source),**read(source)}
    pair=next(p for p in preferences['preferences'] if p['id']=='P123_LP_REANCHOR')
    pair['author_source_ids'].append(source_id)
    pair['preferred']['author_confirmed_origin_type']='trend_inflection'
    pair['preferred']['author_origin_type_source_id']=source_id
    preferences['version_note']='v11: direct author confirmation of Aug13 inflection; exact identities and all pair labels preserved.'
    preferences['parent_binding']={'path':oldprefs.relative_to(ROOT).as_posix(),'sha256':sha(oldprefs)}
    assert preferences['summary']==old['summary']
    for a,b in zip(old['preferences'],preferences['preferences']):
        assert a['id']==b['id'] and a['pairwise_label']==b['pairwise_label']
        if a['id']!='P123_LP_REANCHOR':assert a==b
    write('source_preferences_v11.json',preferences)
    records=read(OUT/'own_origin/snapshot.json')['selection_audit']
    write('own_origin/working_selection.json',{
        'schema':'validated_current_leg_own_origin_working_selection_v1',
        'candidate':'../candidate_own','as_of_ms':read(OUT/'own_origin/snapshot.json')['as_of_ms'],
        'selection_count':sum(r['decision']=='kept' for r in records),
        'selection':[r for r in records if r['decision']=='kept'],
        'no_manual_price_veto':True,'all_selected_origins_author_approved':False,
        'research_only':True,'model_retrained':False,
    })
    next_action=(
        'P107 решён в исследовательском отборе: 107432.6 / 29 августа выбран вместо 107134.3 / 19 мая. '
        'Автор подтвердил 123742.2 / 13 августа как излом. Продолжить сверку остальных BTC-опор и удалений: '
        '97963.2 / 14 января 2026, точная привязка 74900 / 16 марта 2026 и пары с отсутствующим кандидатом. '
        'Сначала проверять действующие авторские источники и базу; отсутствие опоры не считать автоматически ошибкой. '
        'Не восстанавливать отменённые уровни ради старого benchmark. Затем продолжить попарное обучение и проверки '
        'на остальных уровнях. Текущий кандидат inflection_context_resume_20261015/candidate_own; '
        'широкий candidate этого этапа отвергнут, активная торговая модель не заменена.'
    )
    headline='Продолжение 15 октября: BTC P107 исправлен в исследовательском выборе уровней.'
    header=(headline+'\n'
        'Отчёт: training/inflection_context_resume_20261015/README.md. '
        'Авторская опора 29 августа / 107432.6 выбрана вместо 19 мая / 107134.3; '
        '13 августа / 123742.2 дополнительно подтверждён автором как излом.\n'
        'Все 546 исходных геометрий сохранены; рабочий набор 25 → 24. '
        '108850 исключён прежним spacing возле новой более сильной линии, его основание не объявлено ошибкой. '
        'Сильные авторские уровни сохранены, прежние отклонённые соседи не вернулись.\n'
        '43 проверки и 18 тестов контекста прошли; независимая проверка сохранена. '
        'Четыре из четырёх пар, где присутствуют обе точные опоры, согласованы с автором. '
        'Это не общая точность и не доходность. Модель торговли не переобучена.\n'
        'Текущие предпочтения source_preferences_v11; кандидат candidate_own. '
        'Широкий candidate в этом же этапе отвергнут. Глобальное правило Close для обновления лоёв сохраняется.\n'
        +next_action+'\n\n')
    handoff=ROOT/'TRAINING_HANDOFF.md'
    prior=handoff.read_text(encoding='utf-8-sig')
    if not prior.startswith(headline):handoff.write_text(header+prior,encoding='utf-8')
    now=datetime.now(timezone.utc).isoformat()
    progress={
        'id':'BTC_P107_current_leg_own_origin_selection','status':'validated_research_selection',
        'updated_utc':now,'report':f'{stage}/README.md','candidate_count':546,
        'checks_passed':43,'context_tests_passed':18,'selected_before':25,'selected_after':24,
        'selected_removed':[107134.3,108850.],'selected_added':[107432.6],
        'P107_selection_resolved':True,'author_Aug13_confirmation':f'{stage}/author_Aug13_confirmation.json',
        'current_candidate':f'{stage}/candidate_own','rejected_candidate':f'{stage}/candidate',
        'exact_author_pairs':9,'both_origins_present':4,'correct_matched_pairs_before':3,'correct_matched_pairs_after':4,
        'all_preselection_geometry_preserved':True,'working_model_replaced':False,'model_refitted':False,
        'scope':'reviewed_BTC_research_only_not_blind_generalization',
    }
    for name in ['TRAINING_STATE.json','NEXT_MODEL_TASKS.json']:
        path=T/name;state=read(path)
        state['updated_utc']=now
        state['current_next_action']=next_action
        state['current_level_research_candidate']=f'{stage}/candidate_own'
        state['current_level_preference_source']=f'{stage}/source_preferences_v11.json'
        state['current_level_working_selection']=f'{stage}/own_origin/working_selection.json'
        # This is a verified research selection, not blanket author approval.
        state['current_author_reviewed_level_view']=f'{stage}/own_origin/working_selection.json'
        state['current_level_origin_diagnostics']=f'{stage}/own_origin/verification.json'
        state['latest_BTC_current_leg_own_origin']=progress
        state['current_pending_author_level_review']={'status':'resolved','questions':[],
            'resolution':'close_based_inflection_20261015/question_resolution.json'}
        state['previous_state_archive_before_current_leg_origin']=f'{stage}/source_checkpoint/{name}'
        state['current_standing_instructions_sha256']=sha(ROOT/'AGENTS.md')
        state['current_handoff_sha256']=sha(handoff)
        actions=state.setdefault('current_next_actions',[])
        for a in actions:
            if a.get('id')=='BTC_P107_next_bar_and_current_origin_context':
                a['status']='resolved_in_later_research_selection';a['P107_selection_resolved']=True
                a['resolution_report']=f'{stage}/README.md'
            if a.get('id')=='global_author_close_based_low_update':
                a['P107_automatic_selection_resolved']=True
                a['later_research_selection_report']=f'{stage}/README.md'
        state['current_next_actions']=[progress]+[a for a in actions if a.get('id')!=progress['id']]
        for task in state.get('tasks',[]):
            if task.get('id')=='reanalyze_all_author_levels_ultra_with_primary_KB':
                task['latest_research_progress']=progress
                task['current_next_action']=next_action
        save(path,state)
    write('publication_verification.json',{
        'checks_passed':True,'research_candidate_updated':True,'active_model_unchanged':True,
        'no_trading_profitability_claim':True,'overall_goal_complete':False,
        'author_Aug13_confirmation_persisted':True,'published_utc':now})
    artifacts={p.relative_to(ROOT).as_posix():sha(p) for p in OUT.rglob('*')
        if p.is_file() and p.name!='artifact_manifest.json' and '__pycache__' not in p.parts}
    for p in [ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',ROOT/'.gitignore',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json']:
        artifacts[p.relative_to(ROOT).as_posix()]=sha(p)
    write('artifact_manifest.json',artifacts)
    print(f'Published own-origin research candidate, {len(artifacts)} artifact bindings. Active model unchanged.')


if __name__=='__main__':main()
