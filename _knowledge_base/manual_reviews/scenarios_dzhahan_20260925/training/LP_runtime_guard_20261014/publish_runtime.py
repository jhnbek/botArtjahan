"""Publish verified current status without rewriting previous checkpoints."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib
import json
import subprocess

D=Path(__file__).resolve().parent;T=D.parent
R=next(p for p in D.parents if (p/'knowledge_bot').is_dir())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text('utf8'))
def write(p,value):p.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n','utf8')

assert not (D/'final_verification.json').exists()
tests=sorted(D.glob('full_tests_attempt*.json'),key=lambda p:int(p.stem.removeprefix('full_tests_attempt')))[-1]
suite=read(tests);assert suite['exit_code']==0 and not suite['source_changed_during_tests']
for path,digest in suite['code_sha256'].items():assert sha(R/path)==digest,path
parity=read(D/'final_feature_parity.json');assert parity['all_checks_passed']
for path,digest in parity['source_sha256'].items():assert sha(R/path)==digest,path
public=read(D/'public_report.json');verification=read(D/'public_verification.json')
assert verification['all_checks_passed']
for path,digest in {**verification['code_sha256'],**verification['source_sha256']}.items():
    assert sha(R/path)==digest,path
assert public['states']==2433 and public['cases']==404
manifest=read(T/'ACTIVE_SCENARIO_MODEL.json')
assert sha(R/manifest['model_path'])==manifest['model_sha256']==sha(D/'model.json')
old_manifest=read(D/'source_checkpoint/ACTIVE_SCENARIO_MODEL.json')
assert sha(R/old_manifest['model_path'])==old_manifest['model_sha256']
preserved=read(D/'preservation_verification.json');assert preserved['all_checks_passed']
now=datetime.now(timezone.utc).isoformat()
summary=dict(status='mandatory_LP_prebar_rule_active_model_refitted_and_verified',updated_utc=now,
    author_rule_source='author_followup.json',rule='LP1 and LP2 require preceding non-crossing closed bar',
    price_piercing_threshold_percent=.03,model=manifest['model_path'],model_sha256=manifest['model_sha256'],
    feature_schema=manifest['feature_schema'],feature_states=2433,cases=404,
    changed_feature_states=58,changed_feature_cases=43,fitted_states=427,fitted_cases=328,
    excluded_scenario_ids=[260],future_poison_checks=parity['future_poison_checks'],
    test_count=suite['tests'],full_tests_report=tests.name,public_report='public_report.json',
    action_changed_states=public['action_changed_states'],emission_changed_states=public['emission_changed_states'],
    daily_vote_changed_scenario_ids=public['daily_vote_changed_scenario_ids'],
    old_models_preserved=True,automatic_order_execution_allowed=False,overall_goal_complete=False,
    remaining='BTC foundation/confirmation/neighbor selection and full author deletion history; deferred scenarios retained')
write(D/'summary.json',summary)
report=f'''Обязательное правило ЛП подключено к основному алгоритму и активной исследовательской модели.

Перед ЛП одним или двумя барами требуется закрытый предшествующий бар, не проходящий
через уровень. Порог прокола — 0,03% цены; касание и допустимый люфт не пересечение.
Условие действует зеркально, отсутствие предшествующего бара не доказывает ЛП.
Возвратный бар корректного ЛП2 не создаёт дополнительный противоположный распил.

Проверены все 2433 состояния 404 сценариев. Изменились пять LP-признаков в 58
состояниях 43 сценариев; модель переобучена на 427 размеченных состояниях 328
сценариев. №260 исключён из обучения. Test и неизвестные метки не использованы
для fit/нормализации/выбора; poison-проверки пройдены. Итоговые признаки и снимки
точно совпали с обучающим архивом на всех состояниях; {parity['future_poison_checks']}
проверки будущих баров пройдены. Общий набор: {suite['tests']} тестов, ошибок нет.

№143: исходная подпись допускает вход после закрытия D1. Прежний технический
селектор ошибочно требовал назвать двухбарный возврат ЛП2. Обычный возврат теперь
наблюдается отдельно, без LP-голоса и без отмены проверки предшествующего бара.
Остальные ограничения этого исследовательского семейства сохранены.
Подробное сравнение рабочих входов — public_report.json, моделей — fitting.json.
Это совпадение с учебной разметкой, не процент прибыльных сделок.

BTC 59081,4: пересечения 28–29 июня означают, что 30 июня — 1 июля не ЛП2.
58042,6: авторская БСУ 25 июня; недоход 30 июня не становится новой БСУ.
Удаление ошибочного LP2-перехода также убирает заимствованную июльскую реакцию
из оценки июньского контакта. Выбор соседних уровней остаётся отдельной задачей.

Источники, исходные формулировки и первичная база: author_instruction.json,
author_followup.json, source_chop_context.json. Все прошлые модели и отчёты
сохранены. Активный выбор — ../ACTIVE_SCENARIO_MODEL.json.

frozen_runtime хранит исходную версию, candidate_runtime — производитель признаков
при обучении, final_runtime — два последующих исправления интеграции. Их полное
совпадение с обученными признаками проверено в final_feature_parity.json.
preservation_verification.json учитывает все изменения 308 защищённых файлов:
291 остался неизменным, 17 изменены в рамках миграции кода, тестов и manifest.

Дальше: выбор 107432,6 / 107134,3 и 117896,7, остальные уровни BTC и причины
удаления линий робота. Не подключать целиком отвергнутые PN/mirror-эксперименты.
Для уже объяснённого правила новых пояснений автора не требуется.
'''
(D/'README.md').write_text(report,'utf8')

agents=R/'AGENTS.md'
agents.write_text((D/'source_checkpoint/AGENTS.md').read_text('utf8')+'''\n\n14 октября 2026, LP_runtime_guard_20261014: обязательное условие предшествующего
непересекающего бара теперь действует в основной версии LP1/LP2 и признаках модели.
Новая feature schema joint_closed_context_author_ATR_LP_prebar_v3 и модель выбраны
через ACTIVE_SCENARIO_MODEL.json. Прежние модели сохраняются историческими.
Обычный двухбарный возврат цены в pre_D1_reclaim — отдельное наблюдение, не ЛП2
и не голос направления. №143 не разрешает распознавать ЛП внутри распила;
сохранять ограниченное семейство, full H1, prior half-ATR body, зону и исходные30ч.
Возвратный бар корректного ЛП2 не классифицировать повторно в другой ориентации
на той же линии. Межуровневые запреты этим правилом не расширяются.
BTC-выбор соседей и все остальные задачи остаются; общая цель не завершена.
''','utf8')
head=f'''Текущая точка продолжения: правило ЛП активно, дальше выбор уровней BTC.

Этап training/LP_runtime_guard_20261014/README.md. Предшествующий непересекающий
бар обязателен для LP1/LP2 во всех проверенных рабочих путях. Модель переобучена,
активная версия указана в ACTIVE_SCENARIO_MODEL.json. Проверены 404 сценария,
2433 состояния и {suite['tests']} тестов. Старые модели и разметка сохранены.
№143 сохраняет самостоятельный вход по D1 через обычный возврат, без ошибочного
названия ЛП2. BTC30июня–1июля59081.4 — распил; БСУ58042.6 —25июня.

Далее: выбор соседних уровней BTC при раздельном учёте основания, подтверждения
и авторского предпочтения; 107432.6/107134.3,117896.7 и оставшаяся хронология
удалений. Прежние PN/mirror-эксперименты не подключены целиком. Объяснений автора
по правилу ЛП сейчас достаточно. Общая цель остаётся незавершённой.
Более ранние записи ниже — история; прежние фразы о незавершённой LP-миграции устарели.

'''
handoff=R/'TRAINING_HANDOFF.md';handoff.write_text(head+(D/'source_checkpoint/TRAINING_HANDOFF.md').read_text('utf8'),'utf8')
state=read(D/'source_checkpoint/TRAINING_STATE.json');tasks=read(D/'source_checkpoint/NEXT_MODEL_TASKS.json')
latest={**summary,'report':D.name+'/README.md','summary':D.name+'/summary.json'}
for value in (state,tasks):
    value['updated_utc']=now;value['latest_LP_runtime_guard']=latest
    prior_context=value.get('latest_BTC_LP_prebar_context')
    if isinstance(prior_context,dict):
        prior_context['subsequent_runtime_stage']=D.name+'/summary.json'
        prior_context['historical_stage_status_not_current_runtime_status']=True
    value['overall_goal_complete']=False
    value['current_work_focus']='BTC_foundation_confirmation_and_neighbor_selection'
    value['current_next_action']='Продолжить выбор соседних уровней BTC и причины авторских удалений; LP-prebar guard и новая модель уже активны.'
    for action in value.get('current_next_actions',[]):
        if action['id']=='activate_LP_non_crossing_prebar_rule':
            action.update(status='completed_active_runtime_refitted_model_full_corpus_verified',report=D.name+'/README.md')
    value['latest_full_tests']=dict(report=D.name+'/'+tests.name,test_count=suite['tests'],exit_code=0,full_suite_rerun=True)
state['previous_state_archive_before_LP_runtime_guard']=D.name+'/source_checkpoint/TRAINING_STATE.json'
state['previous_model_before_LP_runtime_guard']=state['current_model']
state['current_model']=D.name+'/model.json'
state['current_model_components']='Joint185 author-ATR model refitted with LP prebar context; global PN range18 policy retained.'
state['primary_pipeline'].update(model=state['current_model'],feature_schema=manifest['feature_schema'],evaluation=D.name+'/public_report.json')
state['current_standing_instructions_sha256']=sha(agents)
state['current_handoff_sha256']=sha(handoff)
state['current_revision_full_suite_rerun']=True
state['current_revision_validation']=dict(report=D.name+'/summary.json',all_checks_passed=True)
for name in ('model.json','fitting.json','fitting_verification.json','feature_migration.json',
             'feature_states.jsonl.gz','final_feature_parity.json','public_report.json','public_verification.json','summary.json','README.md'):
    state['artifacts_sha256'][D.name+'/'+name]=sha(D/name)
for task in tasks['tasks']:
    if task['id']=='reanalyze_all_author_levels_ultra_with_primary_KB':
        task.update(status='in_progress_runtime_LP_corrected_BTC_selection_remaining',latest_LP_runtime_report=D.name+'/README.md')
    if task['id']=='retrain_and_evaluate':
        task.update(status='author_ATR_LP_prebar_refit_and_full_corpus_verified',latest_model=D.name+'/model.json')
write(T/'TRAINING_STATE.json',state);write(T/'NEXT_MODEL_TASKS.json',tasks)

prior={}
for folder in ('level_origin_learning_20261014','level_origin_structure_20261014',
               'level_foundation_roles_20261014','level_causal_lineage_20261014','level_chop_context_20261014'):
    proof=read(T/folder/'final_verification.json')
    hashes=proof['artifact_sha256']
    for name,digest in hashes.items():assert sha(T/folder/name)==digest,(folder,name)
    prior[folder]=dict(artifact_count=len(hashes),manifest_sha256=sha(T/folder/'final_verification.json'))
files=[p for p in D.rglob('*') if p.is_file() and '__pycache__' not in p.parts]
paths=b'\0'.join(p.relative_to(R).as_posix().encode('utf8') for p in files)+b'\0'
ignored=subprocess.run(['git','check-ignore','--no-index','--stdin','-z'],input=paths,
    capture_output=True,cwd=R)
assert ignored.returncode==1 and not ignored.stdout,ignored.stdout[:2000]
write(D/'final_verification.json',dict(completed_utc=now,all_checks_passed=True,
    active_model_sha256=sha(D/'model.json'),runtime_rule_active=True,full_tests=suite['tests'],
    future_poison_checks=parity['future_poison_checks'],prior_frozen_stages_unchanged=prior,
    protected_file_accounting=preserved,
    publication_sha256={p.relative_to(R).as_posix():sha(p) for p in
        [agents,handoff,T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json',T/'ACTIVE_SCENARIO_MODEL.json',R/'.gitignore']},
    runtime_sha256={p.relative_to(R).as_posix():sha(p) for p in (R/'knowledge_bot').glob('*.py')},
    artifact_sha256={p.relative_to(D).as_posix():sha(p) for p in files},
    automatic_order_execution_allowed=False,overall_goal_complete=False))
print(json.dumps(summary,ensure_ascii=False))
