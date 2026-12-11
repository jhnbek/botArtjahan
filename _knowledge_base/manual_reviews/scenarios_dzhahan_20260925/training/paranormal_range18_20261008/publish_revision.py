"""Publish the reviewed PN-range revision only after all frozen checks pass.

Prepared for parent review. Merely importing this module performs no writes.
Run explicitly after tests, feature parity, refit and public2433-state replay.
"""
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
MUTABLE = {'NEXT_MODEL_TASKS.json', 'ACTIVE_SCENARIO_MODEL.json'}


def read(path):
    return json.loads(path.read_text(encoding='utf8'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def encoded(data):
    return (json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False)+'\n').encode('utf8')


def create(name, data):
    with (OUT/name).open('xb') as stream:
        stream.write(data if isinstance(data, bytes) else encoded(data))


def validate_report_sources(report):
    for group in ('source_sha256', 'code_sha256'):
        for name, value in report.get(group, {}).items():
            assert sha(ROOT/name) == value, ('verification_source_changed', name)


def main():
    # All validation precedes any publication write. Re-running must not replace
    # an earlier publication record or silently accept concurrent state changes.
    for name in ('summary.json', 'publication_checks.json'):
        assert not (OUT/name).exists(), ('publication_output_exists', name)
    assert (OUT/'README.md').is_file(), 'Parent-reviewed final README is required'
    baseline = read(OUT/'source_checkpoint/TRAINING_STATE.json')
    tasks = read(OUT/'source_checkpoint/NEXT_MODEL_TASKS.json')
    for name in ('TRAINING_STATE.json', 'NEXT_MODEL_TASKS.json', 'ACTIVE_SCENARIO_MODEL.json',
                 'TRAINING_HANDOFF.md', 'AGENTS.md'):
        path = T/name if name.endswith('.json') else ROOT/name
        assert sha(path) == sha(OUT/'source_checkpoint'/name), ('concurrent_state_change', name)
    assert baseline['current_standing_instructions_sha256'] == sha(ROOT/'AGENTS.md')
    assert len(baseline['artifacts_sha256']) == 1797
    assert len(baseline['latest_continuation_code_sha256']) == 473
    archived_mutable = {}
    for name, value in baseline['artifacts_sha256'].items():
        assert sha(T/name) == value, ('previous_artifact_changed', name)
        if name in MUTABLE:
            archived = OUT/'source_checkpoint'/name
            assert sha(archived) == value
            archived_mutable[name] = dict(path=archived.relative_to(T).as_posix(), sha256=value)
    assert set(archived_mutable) == MUTABLE
    changed_code = {}
    for name, value in baseline['latest_continuation_code_sha256'].items():
        if sha(ROOT/name) == value:
            continue
        candidates = (OUT/'source_code'/name, OUT/'source_checkpoint'/name,
                      OUT/'source_checkpoint'/Path(name).name)
        archive = next((p for p in candidates if p.is_file() and sha(p) == value), None)
        assert archive is not None, ('unarchived_changed_code', name)
        changed_code[name] = dict(path=archive.relative_to(ROOT).as_posix(), sha256=value)
    checkpoint = read(OUT/'checkpoint_verification.json')
    assert checkpoint['all_checks_passed']
    assert (checkpoint['baseline_artifacts'], checkpoint['baseline_code_paths']) == (1797, 473)
    for name, value in checkpoint['frozen_source_sha256'].items():
        assert sha(OUT/'source_code'/name) == value, ('frozen_source_changed', name)

    tests = read(OUT/'full_tests_verification.json')
    parity = read(OUT/'feature_parity_verification.json')
    fit = read(OUT/'fitting_verification.json')
    boundary = read(OUT/'PN_verification.json')
    independent = read(OUT/'paranormal_scale_independent_review.json')
    audit = read(OUT/'final_PN_callsite_audit.json')
    minutes = read(OUT/'minute_38_PN_verification.json')
    minute_report = read(OUT/'minute_38_PN_report.json')
    minute_binding = read(OUT/'minute_38_Q_W_model_binding.json')
    protected_pairs = read(OUT/'protected_historical_event_pairs.json')
    assert tests['exit_code'] == 0 and tests['full_suite_rerun'] is True
    assert tests['tests'] == 1255
    assert not tests['source_changed_during_tests']
    assert sha(ROOT/tests['log_path']) == tests['log_sha256']
    match = re.search(rb'Ran (\d+) tests?', (ROOT/tests['log_path']).read_bytes())
    assert match and int(match[1]) == tests['tests']
    assert parity['all_checks_passed'] and (parity['states'], parity['cases'], parity['feature_count']) == (2433,404,185)
    assert not parity['current_vs_frozen_changes']
    assert (parity['frozen_vs_original_Q_feature_values_equal'], parity['frozen_vs_original_Q_snapshots_equal']) == (2433,2433)
    assert parity['future_poison_checks'] == 404
    assert fit['all_checks_passed'] and (fit['states'], fit['fitted_states'], fit['fitted_cases']) == (2433,427,328)
    assert fit['excluded_ids'] == [260] and fit['test_used_for_selection'] is False
    assert fit['test_or_unknown_used_for_fit_or_normalization'] is False
    assert {p['scope'] for p in fit['poison_checks']} == {'test', 'unlabelled'}
    assert all(p['parameters_equal'] and p['normalization_equal'] and p['validation_search_equal'] for p in fit['poison_checks'])
    assert boundary['all_checks_passed'] and (boundary['public_calls'],boundary['states'],boundary['cases']) == (2433,2433,404)
    assert independent['all_checks_passed']
    assert not audit['blocking_findings'] and not audit['source_changes_during_audit']
    assert not audit['retired_body_calls'] and audit['counts']['probes'] == audit['counts']['passed']
    assert minutes['all_checks_passed'] and (minutes['public_calls'],minutes['minute_opens']) == (1803,1800)
    assert minutes['original30h_expiry'] and minutes['PN_true'] and minutes['H1_accumulation_confirmed']
    assert minute_report['all_checks_passed'] and minute_report['scenario_id'] == 38
    assert (minute_report['observed_M1_opens'],minute_report['actual_full_public_calls']) == (1800,1803)
    assert minute_report['future_OHLC_poison_and_prefix_full_output_equal']
    assert minute_report['original_30h_expiry'] and minute_report['strict_wick_10percent_still_required']
    assert minute_binding['all_checks_passed'] and not minute_binding['blocking_findings']
    assert minute_binding['all_other_model_fields_exactly_equal']
    assert set(minute_binding['model_fields_differing']) == {'provenance','refit_kind'}
    assert minute_binding['actual_additional_W_public_calls'] == len(minute_binding['public_parity']) == 4
    assert all(row['all_decision_fields_equal'] for row in minute_binding['public_parity'])
    assert (minute_binding['Q_replay_actual_M1_opens'],minute_binding['Q_replay_full_public_calls']) == (1800,1803)
    assert protected_pairs['all_checks_passed'] and protected_pairs['actual_public_calls'] == 25
    assert set(protected_pairs['protected_scenario_ids']) == {195,307,215,264,185}
    assert all(check['passed'] for check in protected_pairs['checks'])
    for report in (tests, parity, fit, boundary, independent, audit, minutes, minute_binding):
        validate_report_sources(report)
    for name, value in fit['artifacts_sha256'].items():
        assert sha(OUT/name) == value, ('fitting_artifact_changed', name)
    for name, value in boundary['outputs_sha256'].items():
        assert sha(OUT/name) == value, ('evaluation_artifact_changed', name)
    for report, group in ((minutes,'artifacts_sha256'),(minute_binding,'artifact_sha256')):
        for name,value in report[group].items():
            assert sha(OUT/name) == value, ('minute_artifact_changed',name)
    assert sha(ROOT/parity['feature_states_path']) == parity['feature_states_sha256']

    manifest = read(OUT/'candidate_active_model.json')
    model_path = OUT/'model.json'
    assert manifest['model_path'] == model_path.relative_to(ROOT).as_posix()
    assert manifest['model_sha256'] == sha(model_path)
    assert manifest['feature_schema'] == parity['feature_schema'] == fit['feature_schema']
    assert manifest['automatic_order_execution_allowed'] is False
    assert manifest['historical_models_automatic_fallback_allowed'] is False
    assert manifest['supervision_excluded_ids'] == [260]
    assert sha(ROOT/manifest['formula_source']) == manifest['formula_source_sha256']
    model = read(model_path)
    assert model['feature_schema'] == manifest['feature_schema']
    assert model['automatic_order_execution_allowed'] is False
    prior_model_path = T/baseline['current_model']
    assert minutes['model_sha256'] == minute_report['model_sha256'] == minute_binding['Q_model_sha256'] == sha(prior_model_path)
    assert protected_pairs['model_sha256'] == minute_binding['W_model_sha256'] == sha(model_path)
    prior_model = read(prior_model_path)
    differing_model_keys = {key for key in set(prior_model)|set(model) if prior_model.get(key) != model.get(key)}
    assert differing_model_keys == {'provenance','refit_kind'}
    assert fit['all_fitted_arrays_identical_to_previous_model']
    policy = model['provenance']['paranormal_policy']
    assert policy['source_ref'] == (OUT/'author_instruction.json').relative_to(ROOT).as_posix()
    assert policy['source_sha256'] == sha(OUT/'author_instruction.json')
    assert policy['rule'] == 'PN_full_high_low_range_at_least_1_8_author_prior_ATR_v1'
    assert model['provenance']['effective_label_keymap_sha256'] == parity['effective_label_keymap_sha256']
    assert sha(OUT/'candidate_active_model.json') == boundary['source_sha256'][(OUT/'candidate_active_model.json').relative_to(ROOT).as_posix()]
    report = read(OUT/'PN_boundary_report.json')
    assert report['states'] == 2433 and report['diagnostic_cases'] == 404

    previous_gitignore = OUT/'source_checkpoint/.gitignore'
    assert previous_gitignore.is_file()
    gitignore = dict(previous_path=previous_gitignore.relative_to(ROOT).as_posix(),
                     previous_sha256=sha(previous_gitignore), current_sha256=sha(ROOT/'.gitignore'),
                     modified_by_this_publisher=False)
    timestamp = datetime.now(timezone.utc).isoformat()
    next_focus = ('Continue current entry-error review using the author-correction KB registry; '
        'derive a new isolated autonomous-level candidate with range1.8 PN from the immutable V prototype, '
        'then verify causal supplied-vs-autonomous level entry snapshots without fitting to teacher levels. '
        'Replay affected continuous M1 episodes and final portfolio only with settled rules; retries2/3 remain research.')
    summary = dict(status='global_PN_range18_migrated_refitted_and_public_boundary_verified',
        updated_utc=timestamp, report=f'{OUT.name}/README.md', source=f'{OUT.name}/author_instruction.json',
        model=f'{OUT.name}/model.json', model_sha256=sha(model_path), feature_schema=manifest['feature_schema'],
        PN_rule='High-Low >=1.8 author prior closed ATR; exact observed decimal-price comparison',
        old_body16_PN_rule_retired=True, legacy_PN_ATR_fallback=False,
        source_bound_accumulation_exception_preserved=True, independent_10percent_body_wick_rule_preserved=True,
        feature_count=185, numerical_features_and_snapshots_unchanged=True, weights_retrained=True,
        fitted_arrays_equal_to_previous_model=fit['all_fitted_arrays_identical_to_previous_model'],
        labels_groups_splits_unchanged=True, excluded_supervision_ids=[260], fitted_states=427, fitted_cases=328,
        tests=tests['tests'], full_suite_rerun=True, boundary_states=2433, diagnostic_cases=404,
        boundary_scores=report['scores'], boundary_changed_ids=report['changed_scenario_ids'],
        boundary_changed_states=len(report['action_or_emission_changes']),
        boundary_report=f'{OUT.name}/PN_boundary_report.json', verification=f'{OUT.name}/PN_verification.json',
        full_corpus_continuous_M1_replay_rerun_this_stage=False, profitability_recomputed=False,
        case38_full_30h_M1_replayed_with_current_PN=True, case38_M1_opens=1800,
        case38_Q_manifest_full_public_calls=1803, case38_W_manifest_parity_calls=4,
        case38_Q_W_inference_equivalence_verified=True,
        case38_minute_report=f'{OUT.name}/minute_38_PN_report.json',
        case38_minute_verification=f'{OUT.name}/minute_38_PN_verification.json',
        case38_model_binding=f'{OUT.name}/minute_38_Q_W_model_binding.json',
        case38_first_chronological_signal={key:minute_report['first_chronological_signal'][key]
            for key in ('utc','price','action')},
        protected_event_pair_report=f'{OUT.name}/protected_historical_event_pairs.json',
        protected_event_pair_W_public_calls=25, protected_event_pair_scenario_ids=[195,307,215,264,185],
        protected_pairs_are_not_full_continuous_first_entry_replay=True,
        other_historical_minute_results_not_relabelled_as_current_PN_results=True,
        unrelated_legacy_level_risk_geometry_not_migrated_by_PN_change=True,
        autonomous_level_candidate_promoted=False, automatic_order_execution_allowed=False,
        overall_goal_complete=False, pending_author_questions=[], next_focus=next_focus)
    state = deepcopy(baseline)
    for document in (state,tasks):
        document.update(updated_utc=timestamp, overall_goal_complete=False,
            latest_global_PN_range18_revision=deepcopy(summary), current_model=summary['model'],
            active_model_manifest='ACTIVE_SCENARIO_MODEL.json',
            author_rule_questions_open=False, pending_author_rule_questions=[])
        document['candidate_progress'].update(directory=OUT.name,status=summary['status'],
            report=summary['report'], verification=summary['verification'], model=summary['model'],
            weights_retrained=True, model_weights_changed_this_revision=not summary['fitted_arrays_equal_to_previous_model'],
            profitability_recomputed_for_this_revision=False, latest_global_PN_range18_revision=deepcopy(summary),
            current_revision_full_suite_rerun=True, current_revision_full_minute_replay_run=False,
            current_revision_full_minute_replay_scope='Full corpus not rerun; case38 full30h current-PN replay completed with Q/W inference equivalence; five other cases only protected event pairs.',
            current_revision_case38_full_30h_M1_replay_run=True,
            latest_scoped_minute_replay=summary['case38_minute_report'], latest_scoped_minute_count=1800,
            latest_scoped_minute_scenario_ids=[38], latest_protected_minute_event_pairs=summary['protected_event_pair_report'],
            minute_count=1800,minute_scenario_count=1,fresh_minute_case_ids=[38],
            minute_evidence_scope='Case38 full30h current-PN/Q replay with exact W-model inference equivalence and four W calls; five separate protected M1 event-pair cases, not five full windows.',
            summary_scope='2433 boundary states; case38 full1800 M1 opens;25 protected real-M1 event-pair public calls in five other cases. No fills or PnL.',
            current_revision_validation=dict(report=f'{OUT.name}/full_tests_verification.json',
                tests=tests['tests'],exit_code=0,full_suite_rerun=True))
        document['current_work_focus'].update(next_focus=next_focus,pending_author_question=None,
            remaining_entries=summary['boundary_report'],latest_global_PN_range18_revision=deepcopy(summary))
        document['latest_revision_focused_tests'] = dict(report=f'{OUT.name}/full_tests_verification.json',
            test_count=tests['tests'],exit_code=0,full_suite_rerun=True)
        document['current_revision_full_suite_rerun'] = True
    state['previous_state_archive_before_global_PN_range18'] = f'{OUT.name}/source_checkpoint/TRAINING_STATE.json'
    state['previous_model_before_global_PN_range18'] = baseline['current_model']
    state['primary_pipeline'].update(model=summary['model'],evaluation=summary['boundary_report'],
        feature_schema=manifest['feature_schema'])
    state['latest_full_tests'] = dict(report=f'{OUT.name}/full_tests_verification.json',
        test_count=tests['tests'],exit_code=0,full_suite_rerun=True)
    state['latest_training_label_view']['latest_verified_refit'] = f'{OUT.name}/fitting_verification.json'
    state['current_model_components'] = 'Joint185 author-ATR model refitted with global PN-range18 policy provenance; current rule layer uses the same global PN classification.'
    for task in tasks['tasks']:
        if task['id'] == 'resolve_model_errors':
            task.update(status=summary['status'],next_focus=next_focus,pending_author_question=None,
                        latest_global_PN_range18_revision=deepcopy(summary))
        elif task['id'] == 'retrain_and_evaluate':
            task.update(status='author_ATR_refit_with_global_PN_range18_policy_verified',
                latest_refit=f'{OUT.name}/fitting.json',latest_PN_refit=f'{OUT.name}/fitting_verification.json',
                next_focus='Preserve185 schema after full parity; any genuinely new learned descriptor requires a separately versioned fit and independent checks.')
        elif task['id'] == 'connect_autonomous_levels':
            task['next_ATR_step'] = ('Create a new candidate derived from immutable V; update PN to global range1.8, '
                'retain prior authorATR/exact0.03% piercing, review58042.6/94000/107432.6 causes, then causal snapshot-to-active-entry comparison.')
            task['latest_isolated_author_ATR_candidate']['must_update_PN_to_latest_global_range18_rule'] = True
            task['latest_isolated_author_ATR_candidate']['promoted'] = False
        elif task['id'] == 'verify_risk_and_outcomes':
            task['next_focus'] = 'Recompute portfolio only after corrected current PN/entry/level rules settle; prior returns and retry studies remain historical, not current profitability.'
        elif task['id'] == 'verify_exact_execution':
            task['latest_PN_minute_evidence'] = dict(case38_report=summary['case38_minute_report'],
                case38_model_binding=summary['case38_model_binding'],protected_pairs=summary['protected_event_pair_report'],
                case38_full30h=True,full_corpus_M1=False,order_fills_verified=False)
    intro = f'''Текущая точка: training/{OUT.name}/.
Общее правило ПН теперь во всех действующих PN-вычислениях: High–Low >=1.8
авторского ATR, известного до оцениваемого бара. Старое body>=1.6 удалено;
нехватка закрытой истории не разрешает fallback на старый TR14.
Подтверждённое накопление внутри ПН исключает предпосылку отката, но не ПН-класс
и не самостоятельное правило хвоста <=10% тела для закрытия на экстремуме.
Источник автора и первичная база: {OUT.name}/author_instruction.json.

Пересчитаны185 признаков и все2433 snapshots404примеров: значения прежние.
Модель отдельно переобучена на427состояниях328примеров;260 остаётся unlabelled.
Совпадение численных параметров с прежней моделью: {summary['fitted_arrays_equal_to_previous_model']}.
Это не означает новый изученный PN-признак или улучшение доходности.
Активная исследовательская модель: {summary['model']}; старые модели сохранены.
Полный набор: {tests['tests']} тестов; publicAPI2433наблюдения404примеров.
Изменений action/emission: {summary['boundary_changed_states']};
подробности и метрики: {summary['boundary_report']}.
H1-оценка не заменяет минутную историю, исполнение ордеров или PnL.
Для №38 вW отдельно пройдены все1800 M1-open за30ч с текущим PN-правилом:
1803полных вызова сQ-моделью, численно тождественнойW;4дополнительных вызоваW
подтвердили равенство решений. Это не1800отдельных вызовов сW-манифестом.
Отчёты: {summary['case38_minute_report']} и {summary['case38_model_binding']}.
Ещё25вызововW проверили сохранённые M1-пары195/307/215/264/185, дубли и30ч:
{summary['protected_event_pair_report']}. Полный минутный корпус не перепройден.

Далее: {next_focus}
Прилипание не возобновлять. Общая задача ещё не завершена.

---

Ниже предыдущая точка и история.

'''
    standing = f'''

Глобальное PN-правило реализовано и проверено в training/{OUT.name}/:
полный High–Low >=1.8 авторского prior closed ATR, включительно; сравнение
наблюдённых десятичных цен без люфта от абсолютного размера цены. PNbody1.6
и старый ATR для PN не применять ни в уровнях, ни в CLI, ни в D1/H1 предпосылках.
Прямой источник: {OUT.name}/author_instruction.json с SHA первичной базы.
Нет достаточной закрытой истории — PN-оценка unknown, без старого ATR fallback.
Накопление отменяет PN-предпосылку отката, а не класс; хвост<=10%тела отдельно.
В185 численных модельных признаках PN-классификатор не участвует: full parity
подтверждена, отдельное переобучение не добавляет скрытый PN-признак. Не менять
схему или метки ради восстановления старых сигналов. V-прототип автономных
уровней сохранять неизменным; следующий кандидат должен учитывать PNrange1.8.
Новые исследования всегда начинать с авторской поправки и контекста первичнойКБ.
'''
    pending = {
        T/'ACTIVE_SCENARIO_MODEL.json':(OUT/'candidate_active_model.json').read_bytes(),
        T/'NEXT_MODEL_TASKS.json':encoded(tasks),
        ROOT/'TRAINING_HANDOFF.md':(intro+(OUT/'source_checkpoint/TRAINING_HANDOFF.md').read_text(encoding='utf8')).encode('utf8'),
        ROOT/'AGENTS.md':((OUT/'source_checkpoint/AGENTS.md').read_text(encoding='utf8')+standing).encode('utf8')}
    create('summary.json',summary)
    create('publication_checks.json',dict(all_checks_passed=True,baseline_artifacts_verified=1797,
        baseline_code_verified=473,unchanged_original_artifact_bindings=1795,
        previous_mutable_bindings_archived=archived_mutable,archived_changed_code=changed_code,
        gitignore_provenance=gitignore,model_before=baseline['current_model'],model_after=summary['model'],
        original_model_file_unchanged=True,labels_changed=False,full_suite_passed=True,
        refit_and_full_feature_parity_passed=True,public_API_boundary_passed=True,
        full_corpus_continuous_M1_replay_rerun=False,case38_full30h_current_PN_replay=True,
        case38_Q_full_public_calls=1803,case38_W_parity_calls=4,protected_W_event_pair_calls=25,
        current_PN_Q_W_inference_equivalence_verified=True,profitability_recomputed=False,
        previous_root_documents={name:dict(path=(OUT/'source_checkpoint'/name).relative_to(ROOT).as_posix(),
            sha256=sha(OUT/'source_checkpoint'/name)) for name in ('AGENTS.md','TRAINING_HANDOFF.md')},
        source_report_sha256={name:sha(OUT/name) for name in ('full_tests_verification.json',
            'feature_parity_verification.json','fitting_verification.json','PN_verification.json',
            'paranormal_scale_independent_review.json','final_PN_callsite_audit.json',
            'minute_38_PN_verification.json','minute_38_Q_W_model_binding.json','protected_historical_event_pairs.json')},
        pending_root_files_sha256={p.relative_to(ROOT).as_posix():hashlib.sha256(v).hexdigest() for p,v in pending.items()}))
    artifacts = dict(baseline['artifacts_sha256'])
    code = dict(baseline['latest_continuation_code_sha256'])
    for path in OUT.rglob('*'):
        if path.is_file() and '__pycache__' not in path.parts:
            artifacts[path.relative_to(T).as_posix()] = sha(path)
            if path.suffix == '.py' and not {'source_checkpoint','source_code','initial_attempts'}.intersection(path.parts):
                code[path.relative_to(ROOT).as_posix()] = sha(path)
    code.update(tests['code_sha256'])
    for name in changed_code:
        code[name] = sha(ROOT/name)
    for name in MUTABLE:
        artifacts[name] = hashlib.sha256(pending[T/name]).hexdigest()
    assert all(artifacts[name] == value for name,value in baseline['artifacts_sha256'].items() if name not in MUTABLE)
    state.update(artifacts_sha256=artifacts,latest_continuation_code_sha256=code,
        current_standing_instructions_sha256=hashlib.sha256(pending[ROOT/'AGENTS.md']).hexdigest(),
        current_handoff_sha256=hashlib.sha256(pending[ROOT/'TRAINING_HANDOFF.md']).hexdigest(),
        latest_publication_gitignore_sha256=gitignore['current_sha256'])
    pending[T/'TRAINING_STATE.json'] = encoded(state)
    # Per-file atomic replacement; archive permits recovery if interrupted.
    # State is last, so the complete new artifact map is the completion marker.
    for path,data in pending.items():
        temporary = path.with_name(path.name+'.PN_range18_pending')
        with temporary.open('xb') as stream:
            stream.write(data)
        os.replace(temporary,path)
    for path,data in pending.items():
        assert path.read_bytes() == data, ('published_root_document_changed',str(path))
    for name,value in artifacts.items():
        assert sha(T/name) == value, ('published_artifact_changed',name)
    for name,value in code.items():
        assert sha(ROOT/name) == value, ('published_code_changed',name)
    assert sha(ROOT/'.gitignore') == gitignore['current_sha256']
    print(json.dumps(dict(published=True,artifacts=len(artifacts),code_paths=len(code),
        tests=tests['tests'],model=summary['model'],overall_goal_complete=False)))


if __name__ == '__main__':
    main()
