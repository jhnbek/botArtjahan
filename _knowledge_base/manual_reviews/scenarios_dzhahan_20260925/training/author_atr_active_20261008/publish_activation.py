"""Publish verified author-ATR research selection without altering old weights."""
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path

OUT=Path(__file__).resolve().parent;T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
Q=T/'d1_tie260_quarantine_20261008';S=T/'direction_readiness_resume_20261008'
RUNTIME='knowledge_bot.active_scenario_model.predict_active_scenario'

def read(p):return json.loads(p.read_text(encoding='utf8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def encode(v):return (json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode('utf8')
def digest(b):return hashlib.sha256(b).hexdigest()
def write(name,v):(OUT/name).write_bytes(encode(v))


def main():
    baseline=read(OUT/'source_checkpoint/TRAINING_STATE.json')
    tests=read(OUT/'integration_tests_verification.json');v=read(OUT/'verification.json')
    assert tests['exit_code']==0 and not tests['source_changed_during_tests'] and tests['tests']>=420
    assert v['all_checks_passed'] and v['cases']==404 and v['states']==2433
    assert v['boundary_action_changes']==v['continuous_action_changes']==v['minute_action_changes']==0
    for name,expected in baseline['artifacts_sha256'].items():
        path=OUT/'source_checkpoint'/name if name=='NEXT_MODEL_TASKS.json' else T/name
        assert sha(path)==expected,name
    historical={}
    for name,expected in baseline['latest_continuation_code_sha256'].items():
        if sha(ROOT/name)!=expected:
            archive=OUT/'source_code'/name;assert sha(archive)==expected,name
            historical[name]=archive.relative_to(ROOT).as_posix()
    for report in (v,tests):
        for group in ('source_sha256','code_sha256'):
            for name,expected in report.get(group,{}).items():assert sha(ROOT/name)==expected,name
    assert sha(ROOT/tests['log_path'])==tests['log_sha256']
    for name,expected in v['outputs_sha256'].items():assert sha(OUT/name)==expected,name
    chain=read(OUT/'active_ATR_call_chain_review.json')
    assert chain['forbidden_legacy_calls']==0 and chain['no_other_active_TR14_fallback_found']
    assert not chain['source_changes_since_start']
    for name,expected in chain['source_sha256'].items():assert sha(ROOT/name)==expected,name
    for name in ('independent_supervision_review.json','independent_evaluation_review.json'):
        review=read(Q/name)
        assert review.get('all_checks_passed') is True,name
    manifest=read(OUT/'staged_active_model.json');model=read(Q/'model.json')
    assert manifest['model_sha256']==sha(Q/'model.json')==v['model_sha256']
    assert model['feature_schema']==manifest['feature_schema']=='joint_closed_context_author_ATR_003percent_v2'
    assert 260 not in model['fitted_scenario_ids'] and model['fitting_states']==427
    assert set(read(T/baseline['current_context_review_inputs']['daily_direction_review']))=={'307'}
    now=datetime.now(timezone.utc).isoformat()
    next_focus='Продолжить автоматизацию подтверждённого контекста реакции и ближнего ретеста №185/307; затем автономных уровней. №260 исключён из обучения входам. Не возвращать старый ATR и не возобновлять прилипание.'
    selection=dict(status='selected_for_current_research_inference',selected_at_utc=now,
        model=manifest['model_path'],model_sha256=manifest['model_sha256'],feature_schema=model['feature_schema'],
        reason='Explicit author requires supplied ATR in trained model and active signal rules; independent fitting and full-executor checks passed.',
        legacy_fallback_allowed=False,prior_models_preserved=True,
        historical_candidate_promoted_flag_in_frozen_model_not_rewritten=True,
        authority='ACTIVE_SCENARIO_MODEL.json is the current selection; embedded old candidate flags describe fitting-time status.',
        equal_scope_quality_improvement_claimed=False,profitability_recomputed=False,automatic_order_execution_allowed=False)
    write('model_selection_decision.json',selection)
    summary=dict(status='required_author_ATR_model_refitted_and_active',updated_utc=now,
        report=f'{OUT.name}/README.md',model=f'{Q.name}/model.json',model_sha256=sha(Q/'model.json'),
        active_model_manifest='ACTIVE_SCENARIO_MODEL.json',runtime_entry_function=RUNTIME,
        model_feature_schema=model['feature_schema'],feature_count=185,fitted_states=427,fitted_scenarios=328,
        supervision_excluded_ids=[260],diagnostic_cases=404,evaluation_nonexcluded_cases=403,
        positive_target_states=393,training_label_view=f'{Q.name}/training_states.jsonl',
        author_D1_tie_rule='Equal D1 premises: use H1. An early allowed entry does not lock the day direction.',
        author260_context='Wait after D1; first3 H1 show no LP reaction; later ambiguous chop. Excluded from action supervision, retained diagnostic.',
        active_D1_review_ids=[307],withdrawn260_day_lock_never_activated=True,
        author_ATR_only_in_active_features_and_rules=True,legacy_fallback_allowed=False,
        remaining_legacy_ATR_dispatch_fixed='reviewed reverse-LP D1 reassessment now inherits exact causal author ledger scale',
        tests=tests['tests'],tests_report=f'{OUT.name}/integration_tests_verification.json',
        replay_report=f'{OUT.name}/verification.json',states=2433,
        continuous_H1_observations=v['continuous_H1_observations'],minute_observations=v['minute_observations'],
        public_parity_checks=v['public_parity_checks'],existing_signals_preserved=True,
        selected_vs_previous_author_refit_action_changes=0,
        source_timing_audit=f'{S.name}/entry_target_semantics_audit.json',
        old_260_1400_LONG_is_pre_hour_proxy_not_exact_fill=True,
        corpus_metrics_not_trade_winrate=True,profitability_recomputed=False,
        source_based_reviews_still_required=True,autonomous_levels_not_yet_migrated_or_retrained=True,
        historical_legacy_CLIs_not_current_entrypoints=True,overall_goal_complete=False,
        pending_author_questions=[],next_focus=next_focus)
    write('summary.json',summary)
    report=f'''# Действующая модель использует ATR из скрипта автора

Модель заново обучена с присланным ATR: 185 признаков, 427 размеченных состояний
из 328 обучающих сценариев. Тестовая выборка не участвовала в подборе или обучении.
Выбрана модель `{Q.name}/model.json`, SHA `{sha(Q/'model.json')}`.
Текущий выбор задаёт `../ACTIVE_SCENARIO_MODEL.json`; вызов — `{RUNTIME}`.
Загрузчик проверяет SHA и схему ATR автора; при ошибке не загружает прежнюю модель.
Дополнительно устранён возврат к старому ATR при повторной проверке дневного ЛП.
Старые веса, модели контроля и их отчёты сохранены только как история.
Старые диагностические CLI/месячные скрипты не являются текущим исполнителем;
новые расчёты должны использовать указанный выше вход и текущие review inputs.

При равенстве предпосылок D1 направление уточняется на H1. В №260 первые три H1
показывают отсутствие реакции на ЛП; это становится известно в 03:00 UTC и само
по себе не означает немедленный вход. Последующий распил автор признал сложным
и разрешил исключить пример. Все 15 его состояний теперь без обучающей метки:
реально изменена одна LONG-метка 14:00, остальные 14 уже были неразмеченными.
История и пояснения сохранены. Это не метка WAIT/SHORT и не запрет торговли LINK.
Интерпретация «лонг на весь день» отменена и никогда не подключалась.
У №307 остаётся отдельное подтверждённое дневное направление LONG.

Прошло {tests['tests']} тестов. Проверены 404 диагностических сценария / 2433 состояния,
{v['continuous_H1_observations']} наблюдений H1 и {v['minute_observations']} наблюдений M1.
Подтверждённые входы №185/215/264/307 сохранены; №260 показан только диагностически.
На одинаковых остальных 403 примерах качество по прежним контрольным точкам
не изменилось. Исключение сложного примера не считается улучшением качества.
234 из 404 исходных временных привязок обозначают состояние перед отмеченным часом;
они не являются точными сделками. 120 WAIT имеют разное происхождение и не все
получены прямыми ответами автора. Метрики корпуса не являются winrate.

Срок 30 часов, снятие ПН №264, ATR перед началом подхода №262 и зона №215 сохранены.
Правила ещё используют проверенные автором оценки контекста. Доходность не
пересчитывалась; автоматические ордера не включены. Автономное определение уровней
остаётся отдельной незавершённой задачей и не подключается как готовый новый ATR-модуль.
Следующее: {next_focus}
'''
    (OUT/'README.md').write_text(report,encoding='utf8')
    for name in ('TRAINING_STATE.json','NEXT_MODEL_TASKS.json','AGENTS.md','TRAINING_HANDOFF.md'):
        path=T/name if name.endswith('.json') else ROOT/name
        assert sha(path)==sha(OUT/'source_checkpoint'/name),('concurrent_checkpoint_change',name)
    state=deepcopy(baseline);tasks=read(T/'NEXT_MODEL_TASKS.json')
    for doc in (state,tasks):
        doc.update(updated_utc=now,overall_goal_complete=False,latest_author_ATR_activation=deepcopy(summary),
            active_model_manifest='ACTIVE_SCENARIO_MODEL.json',current_model=f'{Q.name}/model.json',
            current_supervision_excluded_scenario_ids=[260],author_rule_questions_open=False,pending_author_rule_questions=[])
        cp=doc['candidate_progress']
        cp.update(directory=OUT.name,status=summary['status'],report=summary['report'],
            verification=f'{OUT.name}/verification.json',model=f'{Q.name}/model.json',runtime_entry_function=RUNTIME,
            weights_retrained=True,candidate_promoted=True,promotion_scope='current research selection, not production orders',
            active_model_manifest='ACTIVE_SCENARIO_MODEL.json',legacy_ATR_active=False,
            latest_training_label_view=f'{Q.name}/training_states.jsonl',
            minute_count=v['minute_observations'],minute_scenario_count=5,
            current_revision_full_minute_replay_run=False,current_revision_minute_window_replay_run=True,
            summary_scope='2433 boundary states; 40 complete 30h H1 sequences; 1560 historical M1 open/close observations in five saved windows. Not complete tick histories or trade recall.',
            fresh_minute_case_ids=[185,215,260,264,307],historical_minute_evidence_reused_for_other_cases=False,
            minute_evidence_scope='Fresh active-author-model replay of all five saved M1 windows; 260 retained unscored as a diagnostic.',
            latest_scoped_minute_replay=f'{OUT.name}/minute_replay.json',latest_scoped_minute_count=v['minute_observations'],
            latest_scoped_minute_scenario_ids=[185,215,260,264,307],
            profitability_recomputed_for_this_revision=False,
            latest_author_ATR_activation=deepcopy(summary))
        doc['current_work_focus'].update(runtime_entry_function=RUNTIME,next_focus=next_focus,pending_author_question=None,
            supervision_excluded_ids=[260],rejected_refit_direction_error_ids=[],latest_author_ATR_activation=deepcopy(summary))
        doc['current_work_focus']['already_fixed_ids']=[sid for sid in doc['current_work_focus'].get('already_fixed_ids',[]) if sid!=260]
        doc['latest_training_label_view']=dict(path=f'{Q.name}/training_states.jsonl',verification=f'{Q.name}/label_verification.json',
            states=2433,scenarios=404,supervision_excluded_ids=[260],nonexcluded_cases=403,
            changed_states_from_previous=1,changed_ids=[260],previous_view=baseline['latest_training_label_view']['path'],
            features_and_splits_unchanged=True,accepted_weights_fitted_on_this_view=True,
            candidate_feature_schema_versioned=True,intrabar_event_not_merged_into_H1_features=True)
        doc['latest_revision_focused_tests']=dict(report=summary['tests_report'],test_count=tests['tests'],exit_code=0,full_suite_rerun=False)
    state['previous_state_archive_before_author_ATR_activation']=f'{OUT.name}/source_checkpoint/TRAINING_STATE.json'
    state['previous_primary_pipeline_before_author_ATR_activation']=deepcopy(state['primary_pipeline'])
    state['primary_pipeline']=dict(runtime_entry_function=RUNTIME,active_model_manifest='ACTIVE_SCENARIO_MODEL.json',
        model=f'{Q.name}/model.json',feature_schema=model['feature_schema'],evaluation=f'{OUT.name}/boundary_report.json',
        historical_baseline_metrics_moved_to='previous_primary_pipeline_before_author_ATR_activation',research_only=True)
    state['runtime_default_models_directory']=None
    state['runtime_model_selection']='ACTIVE_SCENARIO_MODEL.json; no legacy directory fallback'
    state['previous_model_components_before_author_ATR_activation']={name:state[name] for name in ('direction_model','entry_model')}
    state['direction_model']=None
    state['entry_model']=None
    state['current_model_components']='Joint author-ATR model selected by active manifest; legacy separate direction/entry aliases disabled.'
    for task in tasks['tasks']:
        if task['id']=='retrain_and_evaluate':
            task.update(status='author_ATR_refit_selected_current_research_inference',latest_ATR_refit=f'{OUT.name}/model_selection_decision.json',
                next_focus='Use only the active author-ATR manifest; improve remaining context/entry recognition with source-backed labels.')
        if task['id']=='resolve_model_errors':
            task.update(status='260_ambiguous_supervision_excluded_author_ATR_model_active',next_focus=next_focus,pending_author_question=None,
                latest_author_ATR_activation=deepcopy(summary))
            task['requirements'].extend([
                'Latest author: equal D1 LONG/SHORT prerequisites require H1 direction assessment; earlier approved entry is not a whole-day direction lock.',
                'Case260 is excluded as ambiguous action supervision, retained as diagnostic; no SHORT/WAIT label or runtime instrument filter is inferred.',
                'Use only ACTIVE_SCENARIO_MODEL.json with the supplied author-ATR feature schema and active signal calculation; old model aliases are historical.'])
    intro=f'''# Точка продолжения: модель с ATR автора подключена, №260 исключён из обучения

Действующий вход: `{RUNTIME}`. Модель выбирается через
`_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training/ACTIVE_SCENARIO_MODEL.json`.
Это переобученная модель с ATR из присланного скрипта; старый ATR в активных
признаках и расчёте сигналов не используется. При ошибке загрузки возврата
к старым весам нет. Старые модели и CLI служат только историческим материалом.

№260 исключён из обучающей разметки входа из-за неоднозначного последующего распила;
сам разбор сохранён. Не возвращать вопрос про SHORT 14:00 для навязывания точной метки.
Равенство D1 разрешается по H1; ранний LONG не закрепляет LONG на весь день.
Отменённый эксперимент `direction_readiness_resume_20261008/reviewed_daily_direction_inputs.json`
не использовать. Текущие дневные review inputs содержат только №307.

Проверено {tests['tests']} тестов, 2433 состояния, {v['continuous_H1_observations']} H1 и
{v['minute_observations']} M1-наблюдений. Входы №185/215/264/307 сохранены.
Отчёт: `_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training/{OUT.name}/README.md`.
Исключение №260 не является улучшением качества; доходность не пересчитана.
Общая задача ещё не завершена. Следующее: {next_focus}

---

Ниже история; старый выбор модели заменён активным манифестом выше.

'''
    standing=f'''\n\nПозднее уточнение 8 октября 2026: при равенстве LONG/SHORT на D1 направление
определяем по H1; разрешённый ранний вход не фиксирует направление на весь день.
В №260 первые три H1 показывают отсутствие реакции на ЛП, далее автор описал
неоднозначный распил и разрешил исключение. №260 исключён из обучения/оценки ТВХ,
но история и подтверждённые предпосылки сохранены. Не вводить по нему runtime-фильтр
монеты, метку WAIT/SHORT или новое общее правило трёх баров. Не возобновлять вопрос
о единственной правильной поздней ТВХ; текущая цель — остальные сценарии.
Последнее обязательное указание: модель переобучить с ATR из скрипта, старый ATR
больше не использовать. Активный выбор — training/ACTIVE_SCENARIO_MODEL.json,
вход `{RUNTIME}`; старые модели/CLI оставлены только для истории.
Источник и проверка: training/{OUT.name}/. №307 сохраняет отдельный D1 LONG.
'''
    pending={T/'NEXT_MODEL_TASKS.json':encode(tasks),T/'ACTIVE_SCENARIO_MODEL.json':(OUT/'staged_active_model.json').read_bytes(),
        ROOT/'TRAINING_HANDOFF.md':(intro+(OUT/'source_checkpoint/TRAINING_HANDOFF.md').read_text(encoding='utf8')).encode('utf8'),
        ROOT/'AGENTS.md':((OUT/'source_checkpoint/AGENTS.md').read_text(encoding='utf8')+standing).encode('utf8')}
    write('publication_checks.json',dict(baseline_artifacts_verified=len(baseline['artifacts_sha256']),
        baseline_code_paths_verified=len(baseline['latest_continuation_code_sha256']),historical_code_resolutions=historical,
        current_model_sha256=sha(Q/'model.json'),supplied_ATR_model_selected=True,legacy_models_preserved=True,
        unanswered_user_questions=0,tests=tests['tests']))
    artifacts=dict(baseline['artifacts_sha256']);code=dict(baseline['latest_continuation_code_sha256'])
    for directory in (S,Q,OUT):
        for path in directory.rglob('*'):
            if path.is_file() and '__pycache__' not in path.parts:
                artifacts[path.relative_to(T).as_posix()]=sha(path)
                if path.suffix=='.py' and 'source_code' not in path.parts:code[path.relative_to(ROOT).as_posix()]=sha(path)
    code.update(tests['code_sha256'])
    code={name:sha(ROOT/name) for name in code}
    for path in (T/'NEXT_MODEL_TASKS.json',T/'ACTIVE_SCENARIO_MODEL.json'):artifacts[path.relative_to(T).as_posix()]=digest(pending[path])
    state.update(artifacts_sha256=artifacts,latest_continuation_code_sha256=code,
        current_standing_instructions_sha256=digest(pending[ROOT/'AGENTS.md']))
    pending[T/'TRAINING_STATE.json']=encode(state)
    effective=lambda path:digest(pending[path]) if path in pending else sha(path)
    assert all(effective(T/n)==s for n,s in artifacts.items())
    assert all(effective(ROOT/n)==s for n,s in code.items())
    originals={p:p.read_bytes() if p.exists() else None for p in pending};temporaries={}
    try:
        for path,data in pending.items():
            tmp=path.with_name(path.name+'.author_atr_pending');tmp.write_bytes(data);temporaries[path]=tmp
        for path,tmp in temporaries.items():os.replace(tmp,path)
        from sys import path as syspath
        syspath.insert(0,str(ROOT))
        from knowledge_bot.active_scenario_model import load_active_model
        assert load_active_model()['feature_schema']==model['feature_schema']
        assert all(sha(T/n)==s for n,s in artifacts.items())
    except BaseException:
        for path,data in originals.items():
            if data is None:
                if path.exists():path.unlink()
            else:path.write_bytes(data)
        raise
    finally:
        for path in temporaries.values():
            if path.exists():path.unlink()
    print(json.dumps(dict(published=True,active_model_sha256=sha(Q/'model.json'),tests=tests['tests'],
        artifacts=len(artifacts),code_files=len(code),runtime_entry_function=RUNTIME),ensure_ascii=False))


if __name__=='__main__':main()
