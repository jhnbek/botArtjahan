"""Publish an honest continuation checkpoint; never promote failed candidates."""
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json

OUT=Path(__file__).resolve().parent
T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
PREFIX=OUT.name+'/'

def read(p):return json.loads(p.read_text('utf8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,value):p.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')

def main():
    assert not (OUT/'publication_verification.json').exists(), 'stage_already_published'
    for filename in ['TRAINING_STATE.json','NEXT_MODEL_TASKS.json']:
        assert sha(T/filename)==sha(OUT/'source_checkpoint'/filename), 'concurrent_state_change'
    for filename in ['AGENTS.md','TRAINING_HANDOFF.md']:
        assert sha(ROOT/filename)==sha(OUT/'source_checkpoint'/filename), 'concurrent_document_change'
    manifest=read(OUT/'origin_manifest.json')
    for name,digest in manifest['protected_sha256'].items():
        assert sha(ROOT/name)==digest, name
    for variant in ['origin','combined','qualified','additive']:
        for name,digest in read(OUT/(variant+'_experiment')/'code_binding.json').items():
            assert sha(OUT/name)==digest, name
    now=datetime.now(timezone.utc).isoformat()
    comparisons={}
    for variant in ['contact','dense','origin','combined','qualified','additive']:
        result=read(OUT/'history'/(variant+'_complete_evaluation.json'))
        comparisons[variant]=dict(before=result['before']['summary'],after=result['after']['summary'],
            critical_findings=[dict(kind=r['kind'],id=r['id']) for r in result['critical_review_findings']],
            positive_neighborhood_losses=[r['id'] for r in result['diagnostic_positive_losses']],
            report=PREFIX+'history/'+variant+'_complete_evaluation.json', promoted=False)
    remaining=[
        dict(id='BTC_historical_support_and_origin_selection',status='causal_evidence_verified_automatic_selection_remaining',
             task='Сохранить авторские БСУ 29 августа / 10 июля при автоматическом выборе. Основания установлены; additive и прежний origin-v1 не прошли общий отбор. Не применять полный будущий максимум тела как раннее доказательство.'),
        dict(id='BTC_candidate_integration_regressions',status='unresolved',
             task='Устранить потери 81787 и 120321; отделить историческое подтверждение от плотной группы и от собственного основания слабого соседа. Проверить связку с исключением ЛП только после причинного выбора опоры.'),
        dict(id='BTC_58042_confirmed_near_contact',status='isolated_fix_verified_not_promoted',
             task='Сохранить принятие 30 июня после обычного подтверждения 5 июля, отказ 26 июня и роль ЛП 1 июля при безопасном общем объединении.'),
        dict(id='BTC_94000_competing_origin',status='dense_fix_verified_additive_regression_not_promoted',
             task='Сохранить 94000 и отказ 94511.7/J193. Не принимать новое общее усиление историей, возвращающее 94509 вместо 94000.'),
        dict(id='BTC_full_historical_rejection_lineage',status='inventory_and_scoped_benchmark_verified_semantic_review_remaining',
             task='Продолжить смысловой пересмотр всех 385 записей. Для 26 ранних удалений дата БСУ и область отказа не восстановлены после проверки 151 версии документов; не превращать неизвестное в точную отрицательную метку.'),
        dict(id='BTC_original_remaining_levels',status='remaining',
             task='Продолжить 110485.7/111968/112577.7, 85211.1, остаточный отказ 62505.1/J216 и остальные записи полного списка BTC.')]
    summary=dict(status='isolated_fixes_verified_joint_candidates_rejected',updated_utc=now,
        report=PREFIX+'README.md',source_request=PREFIX+'author_continuation.json',
        baseline_exactly_reproduced=True,closed_D1_count=701,
        inventory_records=385,available_commits=11,historical_document_versions_reviewed=151,
        early_deletions_with_unresolved_origin_or_scope=26,
        benchmark=PREFIX+'history/benchmark.json',archive_resolution=PREFIX+'history/archive_resolution.json',
        qualified_independent_review=PREFIX+'history/qualified_independent_review.json',
        historical_foundation_review=PREFIX+'historical_foundation_review.json',
        historical_protection_verification=PREFIX+'historical_protection_review/verification.json',
        test_scope=dict(qualified_contact_and_dense_contracts=23,history_evaluator=21,verified_origin_LP_scanner=13,
                        distinct_behavioral_checks=57,qualified_future_poison_and_closed_prefix_exact=True,
                        historical_foundation_prefix_probes=94),
        comparisons=comparisons,production_promoted=False,model_retrained=False,
        active_runtime_and_model_unchanged=True,protected_files_verified=len(manifest['protected_sha256']),
        complete_ultra_rereview_claimed=False,overall_accuracy_improvement_claimed=False,
        pending_author_questions=[],remaining=remaining)
    write(OUT/'summary.json',summary)
    handoff='''Текущая точка продолжения: уровни BTC, 13 октября 2026.

Подробный этап: training/level_revision_20261013/README.md и summary.json.
Пользователь поручил пункты 1–3: исторические опоры 107433/117896.72,
остальные спорные уровни BTC и всю историю авторских исправлений/удалений.
После временного HTTP 403 продолжены локальные расчёты и независимые проверки.

Сохранены изолированные исправления 58042.6 и 94000, проверочный реестр
385 записей с разделением областей решений, 11 коммитов и 151 версия архивных
документов. Для 26 ранних удалений неизвестны дата БСУ и область отказа.
Это не новые отрицательные метки.
57 поведенческих проверок пройдены; исходный снимок воспроизведён точно,
Кандидат qualified не использует незакрытые бары. В 94 отдельных проверках
закрытых отрезков истории установлена доступность оснований 107432.6/117896.7.

Ни один совместный кандидат НЕ принят: qualified теряет 81787/120321;
additive признаёт исторические основания 107432.6/117896.7, но выбирает другие
цены, теряет 94000 и возвращает прежние отказы. Рабочие модель, код и разметка
неизменны. historical_protection.py — проверка ЛП у независимо подтверждённой
опоры; автоматический поиск опор не реализован. Не выдавать заданные вручную
цены за найденные детектором. Запрет origin-v1 по максимуму тела и ошибочную
раннюю датировку не переносить.

Следующий шаг: корректный автоматический выбор исторической опоры и устранение
перечисленных ошибок с проверкой по всем источникам. Затем остальные уровни BTC
и оставшаяся смысловая сверка. Не задавать заново решённый вопрос про 29 августа
и 17 сентября. Задачи сценариев сохранены в deferred_scenario_next_actions.

Предыдущие записи передачи ниже остаются историческими.

'''
    (ROOT/'TRAINING_HANDOFF.md').write_text(handoff+(ROOT/'TRAINING_HANDOFF.md').read_text('utf8'),'utf8')
    note='''

13 октября 2026, продолжение пунктов 1–3: training/level_revision_20261013/.
Проверочный реестр 385 записей сопоставлен с историей 11 доступных коммитов;
для 26 ранних удалений без точной БСУ/области отказа сохранена неопределённость.
Изолированные исправления contact/dense и общие qualified/additive не приняты
в рабочий алгоритм: есть потери 81787/120321, а у additive — возврат старых отказов.
Не принимать исчезновение одной ошибки за общий рост качества.
Historical protection проверяет ЛП только после независимо подтверждённой опоры;
заданные вручную опоры в геометрическом тесте не являются распознанными автоматически.
Исторические остановки отдельны от одной непрерывной плотной группы. Предложенный
критерий через размер тела, ПН и обычную реакцию — инженерная гипотеза, не новая
цитата автора. Не переносить запрет origin-v1 по максимуму тела на независимо
подтверждённые опоры и не выдавать условие, проверенное по всей последующей
истории, за известное на ранней дате.
'''
    (ROOT/'AGENTS.md').write_text((ROOT/'AGENTS.md').read_text('utf8')+note,'utf8')
    for filename in ['TRAINING_STATE.json','NEXT_MODEL_TASKS.json']:
        path=T/filename;state=read(path)
        state['updated_utc']=now
        state['latest_BTC_level_revision']=summary
        state['current_work_focus']='author_BTC_levels_review'
        state['current_next_actions']=remaining
        state['current_next_action']=remaining[0]['task']
        state['previous_state_archive_before_BTC_level_revision']=PREFIX+'source_checkpoint/'+filename
        if filename=='TRAINING_STATE.json':
            state['overall_goal_complete']=False
            state['current_standing_instructions_sha256']=sha(ROOT/'AGENTS.md')
            state['current_handoff_sha256']=sha(ROOT/'TRAINING_HANDOFF.md')
            state['latest_publication_gitignore_sha256']=sha(ROOT/'.gitignore')
        else:
            task=next(x for x in state['tasks'] if x['id']=='reanalyze_all_author_levels_ultra_with_primary_KB')
            task['status']='in_progress_full_history_benchmark_verified_candidate_regressions_remaining'
            task['latest_report']=PREFIX+'README.md'
            task['current_remaining_work']=remaining
            sub=next(x for x in task['subtasks'] if x['id']=='review_author_reasons_for_removing_robot_levels')
            sub['status']='full_source_lineage_scoped_26_early_origin_scope_unknown_semantic_review_remaining'
            sub['latest_source_recovery']=PREFIX+'history/archive_resolution.json'
            sub['latest_benchmark']=PREFIX+'history/benchmark.json'
        write(path,state)
    for name,digest in manifest['protected_sha256'].items():assert sha(ROOT/name)==digest,name
    write(OUT/'publication_verification.json',dict(updated_utc=now,
        active_runtime_model_tests_journal_unchanged=True,
        protected_files_verified=len(manifest['protected_sha256']),
        published_sha256={p.relative_to(ROOT).as_posix():sha(p) for p in
            [ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',ROOT/'.gitignore',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json',OUT/'README.md',OUT/'summary.json']},
        overall_goal_complete=False,candidate_promoted=False))
    print('Published verified research continuation; no candidate promoted.')

if __name__=='__main__':main()
