"""Publish the required ATR and exact author price threshold after verification."""
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

OUT=Path(__file__).resolve().parent; T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
PREFIX=OUT.name
RUNTIME='knowledge_bot.scenario_author_daily_atr.predict_with_author_daily_atr'

def read(path):return json.loads(path.read_text(encoding='utf8'))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def write(path,value):path.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf8')

def main():
    baseline=read(OUT/'source_checkpoint/TRAINING_STATE.json')
    resolutions={}
    for name,digest in baseline['artifacts_sha256'].items():
        path=OUT/'source_checkpoint'/name if name=='NEXT_MODEL_TASKS.json' else T/name
        assert sha(path)==digest,name
    code=dict(baseline['latest_continuation_code_sha256'])
    for name,digest in code.items():
        path=ROOT/name
        if sha(path)!=digest:
            archive=OUT/'source_checkpoint'/path.name
            assert sha(archive)==digest,name
            resolutions[name]=archive.relative_to(ROOT).as_posix()
    tests=read(OUT/'integration_tests_verification.json')
    verify=read(OUT/'verification.json'); minute=read(OUT/'minute_replay.json')
    assert tests['exit_code']==0 and not tests['source_changed_during_tests']
    assert sha(ROOT/tests['log_path'])==tests['log_sha256']
    for name,digest in tests['code_sha256'].items():assert sha(ROOT/name)==digest,name
    assert verify['all_comparisons_completed'] and verify['states']==2433 and verify['cases']==404
    assert verify['legacy_boundary_decisions_equal'] and not verify['author_scale_candidate_errors']
    assert minute['all_checks_passed'] and minute['observations']==1080
    for report_name in ('verification.json','minute_replay.json','expanded_entry_scope_review.json','final_geometry_review.json'):
        for name,digest in read(OUT/report_name).get('source_sha256',{}).items():
            assert sha(ROOT/name)==digest,(report_name,name)
    assert sha(T/'unified_setup_candidate/model.json')=='519fe364caf607d4803540511b3f7afced20e41d925aeeb10cc3e16dc32013bd'
    ledgers=read(OUT/'daily_ledger_comparison.json'); continuous=read(OUT/'continuous_30h.json')
    assert all(not r['author']['uncertain_false_breakouts'] for r in ledgers)
    byid={r['scenario_id']:r for r in ledgers}
    assert any(f['prerequisite_id']=='D1.false_breakout' and f['direction']=='long'
        for f in byid[271]['author']['facts'])
    for sid in (19,69,362):
        assert any(p['status']=='luft' and .026 < p['penetration_percent'] < .03
            for p in byid[sid]['author']['piercing_observations'])
    changed_continuous=[dict(scenario_id=r['scenario_id'],
        signals={k:[dict(utc=s['utc'],price=s['price']) for s in v] for k,v in r['signals'].items()})
        for r in continuous if r['signals']['legacy']!=r['signals']['author']]
    now=datetime.now(timezone.utc).isoformat()
    summary=dict(status='required_author_ATR_and_exact_003percent_rule_integrated_in_research_executor',
        updated_utc=now,report=f'{PREFIX}/README.md',author_source=f'{PREFIX}/author_instruction.json',
        runtime_entry_function=RUNTIME,price_breakout_threshold_percent=.03,threshold_inclusive=True,
        threshold_unit='percent_of_level_price_not_ATR',pending_author_question=None,
        D1_and_active_H1_LP_rules_use_author_ATR=True,H1_approach_ATR_already_matched_source=True,
        daily_freeze='last_closed_D1_before_subject_open_existing_project_timing',
        frozen_model_feature_schema_and_weights_unchanged=True,weights_retrained=False,
        historical_model_feature_migration_requires_separate_versioned_refit=True,
        tests=tests['tests'],tests_report=f'{PREFIX}/integration_tests_verification.json',
        cases=verify['cases'],states=verify['states'],boundary_action_changes=verify['changed_boundary_actions'],
        boundary_execution_changes=verify['changed_boundary_execution_signals'],
        D1_future_poison_checks=verify['D1_future_poison_checks'],
        minute_observations=minute['observations'],four_accepted_LONG_entries_preserved=True,
        continuous_hourly_observations=verify['continuous_hourly_observations'],
        continuous_changes=changed_continuous,case271_false_breakout_retained=True,
        cases19_69_362_classified_as_luft=True,unresolved_depth_cases=[],
        lifetime_hours=30,PN264_withdrawal_preserved=True,profitability_recomputed=False,
        general_quality_improvement_established=False,overall_goal_complete=False,
        source_review=f'{PREFIX}/source_scope_review.json',
        final_geometry_review=f'{PREFIX}/final_geometry_review.json',
        active_call_chain_review=f'{PREFIX}/expanded_entry_scope_review.json',
        scenario215_followup=f'{PREFIX}/scenario215_followup.json',
        next_focus='Resolve215 source-caption versus generic compression/near-close recognition using author ATR; continue automatic262 approach and185/307 reaction/retest context. Separately version/refit frozen model descriptors and autonomous level discovery before claiming whole-project ATR migration. Do not reopen adhesion.')
    write(OUT/'summary.json',summary)
    report=f'''# ATR автора и точная граница прокола 0,03%

Автор подтвердил обязательную формулу из `ATR_Tradingview.txt` и ответил: «Да, граница 0,03%».
Положительный прокол меньше 0,03% цены уровня — люфт; от 0,03% включительно — пробой.
Правило зеркальное. ATR не участвует в определении глубины прокола.
Возврат закрытия, двухбарный ЛП и распил проверяются отдельно; прокол сам по себе не разрешает вход.
№271 сохраняет ЛП; №19, №69 и №362 относятся к люфту. Вопрос о границе закрыт.

Формула автора подключена к дневным предпосылкам, дневной проверке входа,
валидации контекста №264 и всем активным путям часового ЛП.
Время фиксации сохранено: ATR последнего закрытого бара до открытия оцениваемого бара.
Это прежняя конвенция проекта; формула взята из предоставленного кода.
Часовые расчёты безоткатного подхода уже совпадали с ним.
Исходник: `../context_and_signal_resume_20261008/author_ATR_Tradingview.txt`.

Проверки: {tests['tests']} тестов прошли; {verify['cases']} сценария и {verify['states']} контрольные точки;
404 проверки игнорирования будущей дневки. Изменений действий на контрольных точках:
{verify['changed_boundary_actions']}; изменений сигналов: {verify['changed_boundary_execution_signals']}.
Отдельно проверены {verify['continuous_hourly_observations']} часовых наблюдения в полных 30-часовых окнах затронутых сценариев.
Все 1080 наблюдений M1 для №185/260/264/307 сохранили прежние четыре LONG-входа.
Это проверка размеченных примеров, не слепой тест доходности и не доказательство исполнения ордеров.

Есть отдельное расхождение №215: в часовом прогоне исчез прежний LONG в 12:00.
Подпись автора требует LONG после полного H1, но текущий частичный реестр не распознаёт
поджатие, а прежний голос «закрытие возле уровня» исчезает с корректным ATR.
Сам вход именно в 12:00 не был отдельно подтверждён автором. Источники и расчёт —
`scenario215_followup.json`. Удаление этого сигнала не объявляется улучшением качества.

Текущий исследовательский исполнитель: `{RUNTIME}`.
Замороженная модель `519fe364…` и историческая схема её признаков сохранены.
Их миграция требует отдельной версии и переобучения; это ещё не замена каждого
исторического расчёта во всём проекте. Доходность повторно не считалась.
Оставшиеся задачи записаны в `../NEXT_MODEL_TASKS.json`; общая цель не завершена.

`source_checkpoint/` хранит предыдущий опубликованный этап.
`before_price_luft_clarification/` и `before_exact_003percent_confirmation/` — архивы промежуточных проверок.
Ранний `independent_code_review.json` относится к первой фазе дневного реестра;
`scale_sensitive_LP_review.json` объясняет найденную тогда проблему с 1% ATR.
Последний ответ о численном пороге хранится в `author_instruction.json` и имеет приоритет.
текущие проверки — `final_geometry_review.json`, `expanded_entry_scope_review.json`,
`integration_tests_verification.json`, `verification.json` и `minute_replay.json`.
Старые отчёты не являются проверкой нынешних байтов кода.
'''
    (OUT/'README.md').write_text(report,encoding='utf8')
    for name in ('TRAINING_STATE.json','NEXT_MODEL_TASKS.json'):
        assert sha(T/name)==sha(OUT/'source_checkpoint'/name),'Concurrent checkpoint change: '+name
    state=deepcopy(baseline);tasks=read(T/'NEXT_MODEL_TASKS.json')
    for doc in (state,tasks):
        doc.update(updated_utc=now,overall_goal_complete=False,latest_author_ATR_and_piercing=deepcopy(summary))
        doc['candidate_progress'].update(runtime_entry_function=RUNTIME,latest_author_ATR_and_piercing=deepcopy(summary))
        doc['current_work_focus'].update(runtime_entry_function=RUNTIME,pending_author_question=None,
            latest_author_ATR_and_piercing=deepcopy(summary),next_focus=summary['next_focus'])
        doc['latest_revision_focused_tests']=dict(report=summary['tests_report'],test_count=tests['tests'],exit_code=0,full_suite_rerun=False)
        doc['pending_author_rule_questions']=[q for q in doc.get('pending_author_rule_questions',[])
            if q.get('id') not in ('D1_piercing_luft_threshold','price_piercing_intermediate_boundary')]
        doc['author_rule_questions_open']=bool(doc['pending_author_rule_questions'])
    for task in tasks['tasks']:
        if task['id']=='resolve_model_errors':
            task.update(status='author_ATR_and_003percent_piercing_integrated_215_and_general_context_pending',
                latest_author_ATR_and_piercing=deepcopy(summary),next_focus=summary['next_focus'],pending_author_question=None)
        elif task['id']=='retrain_and_evaluate':
            task['next_ATR_step']='Version frozen numerical descriptors against author ATR before retraining; do not feed changed scales into old weights silently.'
        elif task['id']=='connect_autonomous_levels':
            task['next_ATR_step']='Port the author ATR and exact0.03percent piercing rule to the separately versioned autonomous level-discovery path and verify historical level corrections.'
    state['previous_state_archive_before_required_author_ATR']=f'{PREFIX}/source_checkpoint/TRAINING_STATE.json'
    write(T/'NEXT_MODEL_TASKS.json',tasks)
    intro=f'''# Точка продолжения: ATR автора и порог 0,03%, 8 октября 2026

Автор подтвердил: меньше 0,03% — люфт, от 0,03% включительно — пробой, зеркально.
№271 остаётся ЛП; №19/69/362 — люфт. Вопрос закрыт, повторять его не нужно.
Формула присланного ATR обязательна и подключена к активным правилам D1/H1.
Отчёт: `_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training/{PREFIX}/README.md`.
Исполнитель: `{RUNTIME}`.
{tests['tests']} тестов, 404 сценария / 2433 точки, 1080 M1-наблюдений проверены.
Четыре подтверждённых LONG в №185/260/264/307 сохранены.
Отдельно остаётся расхождение №215; его удаление не считать улучшением.
Следующее: источник поджатия/близкого закрытия №215, общий подход №262 и контекст №185/307.
Исторические признаки модели и автономные уровни требуют отдельной миграции/переобучения;
старые веса не переобучены, доходность не пересчитана, общая цель не завершена.
ПН264 снят, срок30ч и все текущие author review inputs сохранены. Прилипание не возобновлять.

---

Ниже исторические этапы, в том числе уже закрытые вопросы.

'''
    (ROOT/'TRAINING_HANDOFF.md').write_text(intro+(OUT/'source_checkpoint/TRAINING_HANDOFF.md').read_text(encoding='utf8'),encoding='utf8')
    write(OUT/'publication_checks.json',dict(baseline_artifacts_verified=len(baseline['artifacts_sha256']),
        baseline_code_paths_verified=len(code),historical_code_resolution=resolutions,
        final_test_sources_verified=len(tests['code_sha256']),runtime_entry_function=RUNTIME,
        model_unchanged=True,exact_boundary_question_closed=True))
    artifacts=dict(baseline['artifacts_sha256'])
    for path in OUT.rglob('*'):
        if path.is_file() and '__pycache__' not in path.parts:
            artifacts[path.relative_to(T).as_posix()]=sha(path)
            if path.suffix=='.py':code[path.relative_to(ROOT).as_posix()]=sha(path)
    for name in list(code):code[name]=sha(ROOT/name)
    for name,digest in tests['code_sha256'].items():
        if name.startswith('tests/test_author_') or name=='tests/test_scenario_author_atr.py' or name.startswith('knowledge_bot/scenario_author_'):
            code[name]=digest
    artifacts['NEXT_MODEL_TASKS.json']=sha(T/'NEXT_MODEL_TASKS.json')
    state.update(artifacts_sha256=artifacts,latest_continuation_code_sha256=code,
        current_standing_instructions_sha256=sha(ROOT/'AGENTS.md'))
    write(T/'TRAINING_STATE.json',state)
    assert all(sha(T/n)==d for n,d in artifacts.items())
    assert all(sha(ROOT/n)==d for n,d in code.items())
    print(json.dumps(dict(published=True,artifacts=len(artifacts),code_files=len(code),tests=tests['tests'],summary=summary),ensure_ascii=False))

if __name__=='__main__':main()
