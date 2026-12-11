"""Publish the tested automatic policy and resolve the author's scope question."""
from copy import deepcopy
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path

OUT=Path(__file__).resolve().parent
T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
PREFIX=OUT.name
FUNCTION='knowledge_bot.scenario_automatic_confirmation_zone.predict_with_automatic_confirmation_zone'


def read(path):return json.loads(path.read_text(encoding='utf-8'))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def write(path,data):path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


def main():
    verification=read(OUT/'verification.json')
    tests=read(OUT/'tests_verification.json')
    independent=read(OUT/'independent_review.json')
    assert verification['all_checks_passed']
    assert independent['all_independent_checks_passed']
    assert tests['exit_code']==0
    for name,digest in tests['code_sha256'].items():assert sha(ROOT/name)==digest,name
    assert sha(ROOT/tests['log'])==tests['log_sha256']
    assert sha(ROOT/'knowledge_bot/scenario_automatic_confirmation_zone.py')==verification['new_module_sha256']
    baseline=read(OUT/'source_checkpoint/TRAINING_STATE.json')
    for name,digest in baseline['artifacts_sha256'].items():
        assert sha(OUT/'source_checkpoint'/name if name=='NEXT_MODEL_TASKS.json' else T/name)==digest,name
    for name,digest in baseline['latest_continuation_code_sha256'].items():assert sha(ROOT/name)==digest,name
    boundary=read(OUT/'boundary_report.json');minutes=read(OUT/'minute_replay.json')
    revision=read(OUT/'label_revision.json')
    assert not boundary['regressions']
    assert sha(OUT/'training_states.jsonl')==revision['effective_state_sha256']
    now=datetime.now(timezone.utc).isoformat()
    first={str(row['scenario_id']):[dict(utc=e['utc'],price=e['price'],action=e['new']['action']) for e in row['emitted_automatic'][:1]] for row in minutes}
    summary=dict(status='automatic195_pattern_zone_policy_implemented_and_verified',updated_utc=now,
        report=f'{PREFIX}/README.md',verification=f'{PREFIX}/verification.json',
        independent_review=f'{PREFIX}/independent_review.json',tests=f'{PREFIX}/tests_verification.json',
        author_source=f'{PREFIX}/author_rule.json',author_answer=read(OUT/'author_rule.json')['author_answer_verbatim'],
        source_scope_review=f'{PREFIX}/source_scope_review.json',runtime_entry_function=FUNCTION,
        default_entry_policy='auto_prior_ATR_chop_zone',uses_scenario_identity_to_select_policy=False,
        automatic_scope='same_prior_ATR_extended_approach_and_chop_first_full_H1_close_farther_than0.3percent',
        boundary_states=verification['boundary_states'],scenario_count=verification['cases'],
        minute_observations=verification['minute_observations'],minute_cases=verification['minute_cases'],
        continuous_hourly_observations=verification['continuous_hourly_observations'],
        original30h_deadline_preserved=True,first_observed_entries=first,
        label_view=f'{PREFIX}/training_states.jsonl',label_revision=f'{PREFIX}/label_revision.json',
        new_author_WAIT_boundary_ids=[103],old_raw_labels_preserved=True,weights_retrained=False,
        accepted_model='unified_setup_candidate/model.json',accepted_model_sha256=sha(T/'unified_setup_candidate/model.json'),
        baseline_model_replaced=False,profitability_recomputed=False,automatic_order_execution_allowed=False,
        current_research_executor_updated=True,full_strategy_validated=False,overall_goal_complete=False,
        unrelated_context_reviews_still_required=[145,185,262,264,273,307],
        standing_instructions_sha256=sha(ROOT/'AGENTS.md'),
        next_focus='Automate confirmed D1 approach/PN/no-reaction and nearby-retest context; keep the new automatic confirmation-zone selector. No separate adhesion research.',
        metrics_scope='latest_author_label_view; known states and saved minute windows; not trade profitability or a blind test')
    write(OUT/'summary.json',summary)
    state=read(T/'TRAINING_STATE.json');tasks=read(T/'NEXT_MODEL_TASKS.json')
    qid='general_prior_ATR_chop_confirmation_zone_scope'
    for doc in (state,tasks):
        doc['updated_utc']=now;doc['overall_goal_complete']=False
        doc.setdefault('previous_candidate_progress_before_automatic_zone',deepcopy(doc['candidate_progress']))
        doc.setdefault('previous_training_label_view_before_automatic_zone',deepcopy(doc.get('latest_training_label_view')))
        doc['latest_automatic_confirmation_zone']=deepcopy(summary)
        doc['pending_author_rule_questions']=[q for q in doc.get('pending_author_rule_questions',[]) if q.get('id')!=qid]
        doc['author_rule_questions_open']=bool(doc['pending_author_rule_questions'])
        doc['current_work_focus']['pending_author_question']=None
        doc['current_work_focus']['runtime_entry_function']=FUNCTION
        doc['current_work_focus']['next_focus']=summary['next_focus']
        doc['current_work_focus']['latest_entry_repair']=deepcopy(summary)
        doc['current_work_focus']['latest_resolved_author_scope_question']=dict(id=qid,answer_source=summary['author_source'],status='resolved_implemented')
        doc['candidate_progress']['runtime_entry_function']=FUNCTION
        doc['candidate_progress']['default_entry_policy']='auto_prior_ATR_chop_zone'
        doc['candidate_progress']['status']='automatic_prior_ATR_chop_zone_verified_context_detection_remaining'
        doc['candidate_progress'].setdefault('previous_explicit_policies_before_automatic_zone',deepcopy(doc['candidate_progress'].get('explicit_policies',{})))
        doc['candidate_progress']['explicit_policies']={}
        doc['candidate_progress']['automatic_policy_selector_implemented']=True
        doc['candidate_progress']['automatic_policy_selector_trained']=False
        doc['candidate_progress']['automatic_confirmation_zone_scope']=summary['automatic_scope']
        doc['candidate_progress']['universal_zone_policy_enabled']=False
        doc['candidate_progress']['prior_case_policies_replaced_by_matching_geometry']=True
        doc['candidate_progress']['latest_training_label_view']=summary['label_view']
        doc['candidate_progress']['latest_entry_repair_report']=summary['report']
        doc['candidate_progress']['latest_author_context_override']=summary['author_source']
        doc['latest_training_label_view']=dict(path=summary['label_view'],verification=summary['label_revision'],
            states=2433,scenarios=404,changed_states_from_previous=1,changed_ids=[103],
            previous_view='confirmation_distance_20261002/training_states.jsonl',
            weights_fitted_on_this_view=False,features_and_splits_unchanged=True,
            intrabar195_supervision='confirmation_distance_20261002/supervision_195.json',
            intrabar_event_not_merged_into_H1_features=True)
        doc['latest_corrected_action_refit']['needs_new_fitting_after_latest_author_labels']=True
        doc['latest_corrected_action_refit']['newer_label_view']=summary['label_view']
        doc['latest_corrected_action_refit']['latest_scope_note']='Rejected historical fit remains rejected. New103WAIT overlay is available for future fitting; this completed policy fix requires no new weight fit.'
    state['previous_state_archive_before_automatic_confirmation_zone']=f'{PREFIX}/source_checkpoint/TRAINING_STATE.json'
    for task in tasks['tasks']:
        if task['id']=='resolve_model_errors':
            task['pending_author_question']=None
            task['latest_author_resolution']=dict(id=qid,status='resolved_implemented',source=summary['author_source'])
            task['status']='automatic195_zone_policy_complete_remaining_context_detection'
            task['latest_experiment_report']=f'{PREFIX}/boundary_report.json'
            task['next_focus']=summary['next_focus']
            task['requirements']=[
                '283 withdrawal remains: fullH1 before0.2–0.3percent quote. Latest general author rule now selects this mode automatically for the matching priorATR/chop pattern, including103/129/195/283; no claim of complete strategy-family selection.'
                if r.startswith('283 author withdrew immediateD1 entry:') else r
                for r in task['requirements']]
            task['requirements'].append('Latest author permits general195-pattern zone selection by closed geometry. Use automatic_confirmation_zone_20261007; first fullH1 farther than0.3percent waits0.2–0.3, including103 and same-episode retainedATR. Original30h persists. Raw103LONG03:00 is historical; latest effective label isWAIT.')
        elif task['id']=='retrain_and_evaluate':
            task.setdefault('previous_training_view_before_automatic_zone',deepcopy(task.get('current_training_view')))
            task['current_training_view']=deepcopy(tasks['latest_training_label_view'])
            task['latest_effective_label_view']=summary['label_view']
            task['latest_effective_label_revision']=summary['label_revision']
            task['requirements'].append('New label overlay changes only103train full-H1 boundary LONGtoWAIT under the author general rule. Features/folds unchanged; this rule-execution revision does not retrain weights or promote the rejected refit.')
    write(T/'NEXT_MODEL_TASKS.json',tasks)
    intro='''# Текущая точка продолжения: правило №195 выбирается автоматически

Автор подтвердил: «да, алгоритм в других ситтуациях должен действоать также как и в 195».
Вопрос об общем применении закрыт, повторно его не задавать.
Отчёт: `_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training/automatic_confirmation_zone_20261007/README.md`.

Текущий исследовательский исполнитель:
`knowledge_bot.scenario_automatic_confirmation_zone.predict_with_automatic_confirmation_zone`.
По умолчанию используется `auto_prior_ATR_chop_zone`; прежние явные режимы сохранены
для воспроизведения старых результатов. Для совпадающей геометрии №195 номер
сценария/дата/монета и ручная таблица политик больше не нужны. Длинный безоткатный
подход, распил, ATR уже доD1 и первый полный исходящийH1 дальше0,3% включают
ожидание наблюдаемой зоны0,2–0,3%. SHORT зеркален. ПозднийATR той же истории
не обходит ожидание. ПолныйincomingH1 первым завершает прежний эпизод.

Новое правило охватывает также103. Его историческийLONG03:00 по39,157 был далеко
от уровня. Новая независимая от предсказаний разметка меняет одну train-точку
наWAIT; исходные метки, признаки и разбиения сохранены. Актуальная версия:
`automatic_confirmation_zone_20261007/training_states.jsonl`, объяснение —
`label_revision.json`. Не возвращать старую позитивную метку ради метрики.

Подробные границыH1, M1 и полные30ч отражены вverification.json. Модель519fe364…
сохранена, веса не переобучались; повышение доходности не проверялось. Полная
автоматизация стратегии пока не завершена: остаются D1-предпосылки №262/264 и
контекст ближнего ретеста №185/307. Прежние авторские оценки этих контекстов
ещё используются; не называть весь алгоритм независимым от разметки.
При следующем изменении сверять базу и последнюю авторскую поправку поAGENTS.md.
Отдельную работу над прилипанием не возобновлять.

---

Ниже — прежняя точка продолжения. Её вопрос об обобщении №195 уже решён выше.

'''
    (ROOT/'TRAINING_HANDOFF.md').write_text(intro+(OUT/'source_checkpoint/TRAINING_HANDOFF.md').read_text(encoding='utf-8'),encoding='utf-8')
    for path in sorted(OUT.rglob('*')):
        if path.is_file() and '__pycache__' not in path.parts:
            state['artifacts_sha256'][path.relative_to(T).as_posix()]=sha(path)
            if path.suffix=='.py':state['latest_continuation_code_sha256'][path.relative_to(ROOT).as_posix()]=sha(path)
    for name in ('knowledge_bot/scenario_automatic_confirmation_zone.py','tests/test_automatic_confirmation_zone.py'):
        state['latest_continuation_code_sha256'][name]=sha(ROOT/name)
    state['artifacts_sha256']['NEXT_MODEL_TASKS.json']=sha(T/'NEXT_MODEL_TASKS.json')
    write(T/'TRAINING_STATE.json',state)
    print(json.dumps(dict(published=True,artifact_count=len(state['artifacts_sha256']),code_count=len(state['latest_continuation_code_sha256']),overall_goal_complete=False)))


if __name__=='__main__':main()
