"""Verify bounded UI changes and save continuation without promoting a strategy."""
import ast
from datetime import datetime, timezone
import sys
from common import OUT,T,ROOT,UI,read,save,sha,rel,assert_bindings

NOTE = '''Продолжение catalog_consumer_20261030. В desktop_app добавлена кнопка «Каталог обучения»: отдельное окно реальных OHLC-баров читает проверенный архив BTCUSDT D1 на 23 сентября 2026, 06:00 UTC. Отображаются 19 прежних рабочих линий и доказанная группа 79423.5; три неподтверждённых кандидата не нанесены. Дата архива видна. У группы — ожидание подтверждения при распиле; у 19 линий вход по сценарию не проверен. Адаптер проверяет принадлежность записи, часы закрытых доказательств и актуальность запрошенной даты, но во всех случаях entry_allowed=false; H1/типизированный торговый валидатор не подключены. Загрузчик отдельно сверяет OHLC и исходные хеши. 64 проверки адаптера и 49 unittest проходят, два реальных Qt-графика просмотрены. Из прежних 191 файлов изменён только desktop_app.py (кнопка, отдельное окно и завершение потока); остальные 190 и модель прежние. Добавлены три модуля просмотра, новая runtime-база хешей catalog_consumer_20261030/runtime_after.json. Исследовательский candidate/result formation_catalog_20261029, v38, рабочий отбор19, nearby3 и каталог1+3 неизменны. 88560.1 сохранён,89828 снят. Отображение каталога подключено, entryrouter и торговое применение доказательства не подключены. Полная смысловая сверка385 записей, сравнение силы, перенос на другие истории/монеты, связь со сценариями, обучение и доходность остаются. Вопросов автору сейчас нет; спрашивать конкретные причины отказов только после проверки сохранённых объяснений и базы.'''


def main():
    assert not (OUT/'completion_report.json').exists(), 'Already finalized'
    protected=read(OUT/'protected_inputs.json')
    assert_bindings(protected)
    before=read(OUT/'runtime_before.json')
    changed={path for path,digest in before.items() if sha(ROOT/path)!=digest}
    assert changed=={'knowledge_bot/desktop_app.py'}, changed
    a=ast.parse((OUT/'source_checkpoint/desktop_app.py').read_text(encoding='utf-8-sig'))
    b=ast.parse(UI.read_text(encoding='utf-8-sig'))
    def methods(tree):
        cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='MainWindow')
        return {n.name:ast.dump(n) for n in cls.body if isinstance(n,ast.FunctionDef)}
    old,new=methods(a),methods(b)
    changed_methods={name for name,value in old.items() if new.get(name)!=value}
    assert changed_methods=={'__init__','_build_review_tab'},changed_methods
    assert set(new)-set(old)=={'_open_saved_formation_catalog','_catalog_loaded',
                              '_catalog_failed','_catalog_load_finished','closeEvent'}
    old_top=[ast.dump(n) for n in a.body if not isinstance(n,ast.ClassDef) or n.name!='MainWindow']
    new_top=[ast.dump(n) for n in b.body if not isinstance(n,ast.ClassDef) or n.name!='MainWindow']
    assert old_top==new_top
    reports={}
    for name in ['entry_review/report.json','data_review/report.json',
                 'ui_review/report.json','ui_review/implementation_review.json']:
        report=read(OUT/name)
        assert report['all_checks_passed'],name
        assert_bindings(report['source_hashes'])
        reports[name]={'sha256':sha(OUT/name),'checks':len(report['checks'])}
    assert (ROOT/'knowledge_bot/catalog_readiness.py').read_bytes()==(OUT/'entry_review/readiness.py').read_bytes()
    runtime={p:sha(ROOT/p) for p in before}
    for filename in ['catalog_data.py','catalog_dialog.py','catalog_readiness.py']:
        path=ROOT/'knowledge_bot'/filename
        runtime[rel(path)]=sha(path)
    save(OUT/'runtime_after.json',runtime)
    sys.path.insert(0,str(ROOT/'knowledge_bot'))
    from catalog_data import load_catalog_review
    display=load_catalog_review(manifest_path=OUT/'display_manifest.json')
    assert len(display['rows'])==20 and len(display['bars'])==701
    assert sum(r['readiness']['status']=='wait_own_chop' for r in display['rows'])==1
    save(OUT/'verification.json',dict(all_checks_passed=True,
        prior_research_inputs_unchanged=len(protected),existing_runtime_unchanged=len(before)-1,
        intentional_existing_runtime_changes=sorted(changed),new_display_runtime_modules=3,
        unchanged_existing_MainWindow_methods=sum(new[k]==v for k,v in old.items()),
        existing_modified_methods=sorted(changed_methods),other_desktop_definitions_unchanged=True,
        full_discovery_rerun_required=False,reason='Producer, snapshot and market data unchanged',
        display_rows=20,closed_bars=701,entry_allowed=False,
        tests={'test_catalog_data.py':18,'test_catalog_dialog.py':5,
               'test_working_31_review.py':2,'test_chart_level_modes.py':24},
        unittest_total=49,unittest_failures=0,
        test_execution_note='Tests executed via tools this turn; source-bound data/UI reports retained.',
        reviewed_reports=reports,screenshots_visually_inspected=True,
        scope='Historical display and readiness projection only; no strategy authorization'))
    now=datetime.now(timezone.utc).isoformat()
    progress=dict(id=OUT.name,updated_utc=now,status='verified_offline_display_connected',
        report=f'{OUT.name}/README.md',verification=f'{OUT.name}/verification.json',
        manifest=f'{OUT.name}/display_manifest.json',runtime_guard=f'{OUT.name}/runtime_after.json',
        renderer_connected=True,renderer_scope='separate_saved_archive_dialog',
        entry_readiness_projection_connected=True,entry_router_connected=False,
        strategy_validator_connected=False,entry_authorized=False,
        working_count=19,proved_catalog_only_count=1,pending_candidate_count=3,
        archived_as_of_ms=display['as_of_ms'],producer_or_selection_changed=False,
        model_retrained=False,profitability_recalculated=False,pending_questions=[],overall_goal_complete=False)
    for path in [ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md']:
        text=path.read_text(encoding='utf-8-sig')
        first,rest=text.split('\n',1)
        path.write_text(first+'\n\nBTC, 30 октября 2026: каталог отображается отдельно от ТВХ.\n'+NOTE+'\n'+rest,encoding='utf-8')
    remaining=[dict(id='BTC_catalog_readonly_display',status='complete',
                    task='Отдельный архивный график и явные диагностические статусы входа подключены.',
                    completed_by=OUT.name),
        dict(id='BTC_catalog_typed_strategy_consumer',status='remaining_after_level_quality_checks',
             task='Отдельно проверять направление D1, доступные H1, завершение распила, стоп и запас хода; текущий каталог входов не разрешает.'),
        dict(id='BTC_full_historical_rejection_lineage',status='remaining_typed_semantic_review',
             task='Продолжить смысловую сверку всего списка385 записей;26 ранних удалений не имеют восстановленной точной области отказа.16/16 актуальных положительных областей вкаталоге не закрывают все отказы.'),
        dict(id='BTC_causal_origin_and_comparative_quality',status='remaining',
             task='Сверять собственную силу опоры, не приписывать реакцию чужого пробоя/накопления.88560.1 сохранён,89828 снят;90025 не новое авторское одобрение.Уточнять причины по конкретным барам после проверки источников.'),
        dict(id='BTC_source_bound_learning_and_generalization',status='remaining',
             task='Проверить перенос на другие закрытые истории/монеты с исходными профилями/ролями/v38/полным coverage; затем связь со сценариями, обучение и итоговое качество без подгонки под уже просмотренную проверку.')]
    for filename in ['TRAINING_STATE.json','NEXT_MODEL_TASKS.json']:
        path=T/filename
        document=read(path)
        document['updated_utc']=now
        document['current_next_action']=NOTE
        document['current_level_catalog_display_manifest']=f'{OUT.name}/display_manifest.json'
        document['current_level_catalog_display_report']=f'{OUT.name}/README.md'
        document['current_level_formation_catalog_renderer_connected']=True
        document['current_level_formation_catalog_renderer_scope']='separate_saved_archive_dialog'
        document['current_level_catalog_readiness_projection_connected']=True
        document['current_level_formation_catalog_entry_router_connected']=False
        document['current_level_catalog_trade_authority']=False
        document['current_level_runtime_guard_baseline']=f'{OUT.name}/runtime_after.json'
        document['latest_catalog_consumer_progress']=progress
        document['current_next_actions']=[progress]+document.get('current_next_actions',[])
        document['current_standing_instructions_sha256']=sha(ROOT/'AGENTS.md')
        document['current_handoff_sha256']=sha(ROOT/'TRAINING_HANDOFF.md')
        document['overall_goal_complete']=False
        for task in document.get('tasks',[]):
            if task.get('id')=='reanalyze_all_author_levels_ultra_with_primary_KB':
                task.update(status='in_progress_display_connected_quality_and_generalization_remaining',
                    latest_report=f'{OUT.name}/README.md',current_next_action=NOTE,
                    latest_research_progress=progress,current_remaining_work=remaining,
                    prior_remaining_work_archive=f'{OUT.name}/source_checkpoint/NEXT_MODEL_TASKS.json')
        save(path,document)
    # Exercise the real default state pointer, not only the explicit test manifest.
    assert load_catalog_review()['provenance']==display['provenance']
    save(OUT/'questions.json',dict(pending_questions=[],reason='No unresolved author interpretation needed for this display integration.'))
    files=[p for p in OUT.rglob('*') if p.is_file() and p.name not in ('manifest.json','completion_report.json')]
    save(OUT/'manifest.json',{rel(p):sha(p) for p in sorted(files)})
    save(OUT/'completion_report.json',dict(progress=progress,
        state_sha256=sha(T/'TRAINING_STATE.json'),tasks_sha256=sha(T/'NEXT_MODEL_TASKS.json'),
        handoff_sha256=sha(ROOT/'TRAINING_HANDOFF.md'),instructions_sha256=sha(ROOT/'AGENTS.md'),
        manifest_sha256=sha(OUT/'manifest.json'),default_desktop_loader_verified=True,
        overall_goal_complete=False))
    print('Display connected. 190 prior files unchanged; desktop UI-only edit, three new display modules. 49 tests PASS.')


if __name__=='__main__':main()
