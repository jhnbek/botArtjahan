"""Publish the isolated experiment without replacing runtime or prior records."""
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json

D = Path(__file__).resolve().parent
T = D.parent
R = next(p for p in D.parents if (p/'knowledge_bot').is_dir())
stamp = datetime.now(timezone.utc).isoformat()
stage = D.name
def read(p): return json.loads(p.read_text('utf8'))
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p, x): p.write_text(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')

assert not (D/'summary.json').exists(), 'Published stages are not overwritten.'
for name,p in [('AGENTS.md',R/'AGENTS.md'),('TRAINING_HANDOFF.md',R/'TRAINING_HANDOFF.md'),
               ('gitignore.before.txt',R/'.gitignore'),('TRAINING_STATE.json',T/'TRAINING_STATE.json'),
               ('NEXT_MODEL_TASKS.json',T/'NEXT_MODEL_TASKS.json')]:
    assert sha(p)==sha(D/'source_checkpoint'/name), name

question = dict(id='BTC_cross_level_LP_and_existing_near_touch',status='awaiting_author',
    asked_utc=stamp,chart=stage+'/BTC_June30_two_levels.png',
    question='На BTC бар 30 июня 2026 принят как подтверждение 58042.6 (low58156.7), но 30 июня — 1 июля образуют ЛП59081.4. Правильно ли обобщить: ЛП не усиливает пробитый уровень, но тот же бар может подтверждать другую уже существующую линию, до которой немного не дошёл?',
    scope='General cross-level rule, not a request to reconfirm the accepted June30 example.',
    proposed_generalization_not_author_confirmed=True,
    source_review=stage+'/integration_review.json')
write(D/'pending_author_question.json',question)

old=read(D/'source_checkpoint/TRAINING_STATE.json')
remaining=deepcopy(old['current_next_actions'])
updates={
 'BTC_causal_origin_lineage_before_LP_exclusions':('PN_subset_checked_cross_level_transfer_failed',
    'Причинный ПН-граф и внешние запреты проверены; исключённые/ожидающие опоры не становятся родителями. B/C теряют принятые58042.6 и117896.7 из-за межуровневого запрета. Уточнить область переноса роли ЛП; не считать все40 сохранённых ПН рабочими родителями универсальных запретов.'),
 'BTC_type_specific_foundation_and_working_selection':('confirmed_PN_restores94000_no_overall_improvement',
    'Узкий вариантA сохраняет94000, в отличие от прежнего допуска всехПН. Покрытие точных решений остаётся7/1 какqualified; не подключён. Разделять наличие основания, положительную реакцию и выбор соседа; прежние853/71реестры сохранены.'),
 'BTC_historical_foundation_causal_transfer':('own_mirror_prefix_verified_merge_choice_unresolved',
    'Обычное собственное зеркало107432.6/29августа с20мая доказано на закрытом префиксе. ВC ранний отказ снят, но слияние выбирает107134.3/19мая из-за precise_mirror, не1.5%spacing. У19мая нет отрицательной метки.117896.7 остаётся потерянным вB/C; перенос запрета слишком широк.'),
 'BTC_origin_learning_feature_and_admission_errors':('admission_improved_representative_learning_remaining',
    'Обучать выбор представителя при фиксированных основаниях и строго source-bound предпочтениях. Новый own-mirror допуск даёт286путей, сам по себе не решает качество. Не подбирать веса по уже просмотренной проверке; существование опоры не равно y выбора.'),
 'BTC_58042_confirmed_near_contact':('cross_level_dual_role_author_clarification_pending',
    'Сохранить принятый30июня low58156.7 как недоход58042.6; одновременно он участвует вЛП2 уровня59081.4. Источники не дают явного общего правила такого переноса. Задан точный вопрос сOHLC-графиком; запрет1июля относительно58042.6 не отменён.'),
 'BTC_94000_competing_origin':('confirmed_PN_lane_restores94000_research_only',
    'A/B/C сохраняют94000;94509 не получает дополнительный путь без собственной обычной реакции. Самlow94509 неЛП94000; не запрещать ПН-край по этому ложному основанию. ИсторическиеH10декабря/6января — ЛП94000, а политика возобновления роли после пробоя ещё не решена.')}
for q in remaining:
    if q['id'] in updates:
        q['status'],q['task']=updates[q['id']]
remaining.insert(0,dict(id=question['id'],status='awaiting_author_general_rule',
    task='Уточнить межуровневую область запрета ЛП по вопросу о30июня/58042.6/59081.4. Независимо продолжать проверку выбора представителя107432.6/107134.3; до ответа не внедрять новую общую политику.'))

exact=read(D/'exact_origin_evaluation.json')
counts={k:{kk:vv for kk,vv in v.items() if not isinstance(vv,(list,dict))} for k,v in exact['results'].items()}
experiments={}
for name in ['confirmed_PN','lineage','mirror_lineage']:
    x=read(D/(name+'_experiment/comparison.json'))
    v=read(D/(name+'_candidate_verification.json'))
    assert v['passed'] and v['future_poison_and_closed_prefix_exact']
    experiments[name]=dict(generated_candidate_count=x['generated_candidate_count'],
       new_confirmed_PN_admission=x['new_confirmed_PN_admission'],new_own_mirror_admission=x['new_own_mirror_admission'],
       broader_history=x['comparisons']['qualified']['after'],
       final_nearest_window_count=len(read(D/(name+'_experiment/snapshot.json'))['levels']),
       verification=stage+'/'+name+'_candidate_verification.json')

summary=dict(status='isolated_causal_and_mirror_paths_verified_global_transfer_not_promoted',updated_utc=stamp,
 report=stage+'/README.md',closed_D1_count=701,selector_window_count=549,
 exact_source_selection_coverage=counts,positive_source_facts=9,negative_source_facts=66,
 selection_coverage_scope='all kept selection_audit rows before nearest_window_atr',
 experiments=experiments,
 causal_lineage=dict(report=stage+'/pn_lineage_review.json',
    full701_without_external=dict(retained=58,suppressed=55,pending=39),
    working549_with_external=dict(retained=40,suppressed=40,pending=38),
    global_foundation_scope_complete=False,late_external_reclassification_triggered_in_runs=False),
 selection_failure_trace=stage+'/mirror_selection_failure_trace.json',
 verification=dict(PN_tests=16,own_mirror_tests=12,integration_tests=3,inherited_distinct_contracts=23,
    inherited_executions_across_three_variants=69,distinct_test_count=54,
    full_future_poison_replays=3,all_passed=True,
    independent_mirror_integration_probes=3,
    PN_review=stage+'/pn_lineage_review.json',integration_review=stage+'/integration_review.json',
    mirror_review=stage+'/mirror_integration_review.json'),
 active_runtime_model_tests_journal_unchanged=True,research_model_retrained=False,active_model_retrained=False,
 production_promoted=False,overall_accuracy_improvement_claimed=False,independent_market_validation=False,
 complete_history_semantic_review=False,overall_goal_complete=False,
 pending_author_questions=[question],remaining=remaining)
write(D/'summary.json',summary)

handoff='''Текущая точка продолжения: причинные опоры и выбор уровней BTC, 14 октября 2026.

Этап training/level_causal_lineage_20261014/README.md и summary.json.
Проверены три изолированных варианта. A: подтверждённые ПН сохраняют94000,
но не улучшают qualified. B/C: общий перенос роли ЛП теряет принятые опоры;
не подключать к рабочему алгоритму. Точные положительные/отрицательные выбранные
опоры: qualified7/1, A7/1, B5/2, C5/1 на9положительных/66отрицательных фактах.
Это полный отбор до nearest_window_atr; финальный snapshot.levels уA/B/C по3линии.
Не называть эти числа точностью рынка или процентом успешных сделок.

Исправлены два недопустимых ПН-родителя; граф не разрешает неподтверждённым
узлам создавать запреты. Но сохранение старых ПН после пересечений не является
доказанной полной историей уровней. Межуровневый запрет слишком широк:
принятый30июня2026 near-touch58042.6 одновременно участвует вЛП59081.4.
Автору задан конкретный вопрос о правиле для разных существующих уровней;
см.pending_author_question.json и BTC_June30_two_levels.png. Ответа пока нет.
Не повторять вопрос о самом принятии30июня — оно уже сохранено вL01/J101.

107432.6/29августа вC получает причинно проверенное собственное зеркало20мая,
но проигрывает107134.3/19мая на этапе выбора представителя области: precise_mirror
проверяется раньше силы. Это не1.5%spacing.19мая не имеет явной отрицательнойметки.
Следующий независимый шаг — выбор представителя при фиксированных основаниях
и source-bound предпочтениях, без ручных ценовых исключений.

54различных теста пройдены;23общих контракта выполнены на каждом варианте.
Все3полных replay с испорченным будущим баром точно совпали с закрытымснимком.
Модель не переобучалась, runtime/журнал/разметка не менялись.
Сохранность защищённых файлов и прежних этапов — final_verification.json.
Общая задача не завершена; остальные уровниBTC,385записей/26раннихудалений
и deferred_scenario_next_actions сохранены. Более ранние записи ниже — история.

'''
(R/'TRAINING_HANDOFF.md').write_text(handoff+(D/'source_checkpoint/TRAINING_HANDOFF.md').read_text('utf8'),'utf8')
agents='''

Уточнение исследовательского этапа BTC от14октября2026:
`training/level_causal_lineage_20261014/README.md` содержит три изолированных опыта.
Наличие причинного ПН-основания или собственного зеркала не разрешает общий
перенос его запретов на все соседние уровни. Такой перенос потерял принятые
58042.6/117896.7; область межуровневого правила уточняется у автора. Не превращать
опыт в действующее правило.107432.6 теперь допускается собственным зеркалом,
но его выбор против107134.3 не решён;19мая не объявлять отрицательнойметкой.
Числа31/25/26 относятся к полному отбору до nearest-window, не числу линий
конечного снимка. Неизвестные метки не отрицательные. Все три опыта не приняты.
'''
(R/'AGENTS.md').write_text((D/'source_checkpoint/AGENTS.md').read_text('utf8')+agents,'utf8')
ign=(D/'source_checkpoint/gitignore.before.txt').read_text('utf8')
ign+='\n# Isolated causal PN and own-mirror experiments with source-bound review.\n'
for ext in ['py','log','txt','png']:
    ign+=f'!/{D.relative_to(R).as_posix()}/**/*.{ext}\n'
(R/'.gitignore').write_text(ign,'utf8')

allowed={}
for name in ['TRAINING_STATE.json','NEXT_MODEL_TASKS.json']:
    before=read(D/'source_checkpoint'/name); x=deepcopy(before)
    x.update(updated_utc=stamp,latest_BTC_causal_lineage=summary,
        previous_state_archive_before_BTC_causal_lineage=stage+'/source_checkpoint/'+name,
        current_work_focus='author_BTC_cross_level_contact_scope_and_representative_selection',
        current_next_actions=remaining,current_next_action=remaining[0]['task'],
        author_rule_questions_open=True,pending_author_rule_questions=[question],overall_goal_complete=False)
    if name=='TRAINING_STATE.json':
        x.update(current_handoff_sha256=sha(R/'TRAINING_HANDOFF.md'),
          current_standing_instructions_sha256=sha(R/'AGENTS.md'),latest_publication_gitignore_sha256=sha(R/'.gitignore'))
    else:
        q=next(q for q in x['tasks'] if q['id']=='reanalyze_all_author_levels_ultra_with_primary_KB')
        q.update(status='in_progress_causal_paths_verified_cross_level_scope_and_selection_pending',
          latest_report=stage+'/README.md',current_remaining_work=remaining)
    allowed[name]=[k for k in x if x.get(k)!=before.get(k)]
    write(T/name,x)
write(D/'publication_verification.json',dict(updated_utc=stamp,
    changed_state_keys=allowed,changed_task_id='reanalyze_all_author_levels_ultra_with_primary_KB',
    source_archive='source_checkpoint',
    published_sha256={p.relative_to(R).as_posix():sha(p) for p in
        [R/'AGENTS.md',R/'TRAINING_HANDOFF.md',R/'.gitignore',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json',D/'README.md',D/'summary.json']},
    production_promoted=False,overall_goal_complete=False))
print('Saved summary, pending question, handoff, state and tasks; isolated research only.')
