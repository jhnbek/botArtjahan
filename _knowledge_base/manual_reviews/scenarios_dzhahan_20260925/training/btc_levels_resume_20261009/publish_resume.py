"""Save the BTC continuation without changing the active scenario model."""
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re

H = Path(__file__).resolve().parent
T = H.parent
ROOT = next(p for p in H.parents if (p/'knowledge_bot').is_dir())
read = lambda p: json.loads(p.read_text(encoding='utf8'))
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()


def save(path, value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf8')


def main():
    assert not (H/'publication_verification.json').exists()
    state=read(T/'TRAINING_STATE.json'); tasks=read(T/'NEXT_MODEL_TASKS.json')
    assert state==read(H/'source_checkpoint/TRAINING_STATE.json')
    assert tasks==read(H/'source_checkpoint/NEXT_MODEL_TASKS.json')
    candidate=read(H/'candidate/verification.json')
    assert candidate['all_checks_passed'] and candidate['tests']['passed']==10
    assert candidate['tests']['exit_code']==0
    checked=0
    for key in ('source_sha256','code_sha256'):
        for rel,digest in candidate[key].items():
            assert sha(ROOT/rel)==digest,rel
            checked+=1
    for rel,digest in candidate['artifacts_sha256'].items():
        assert sha(H/'candidate'/rel)==digest,rel
        checked+=1
    for rel,digest in read(T/'h1_direction38_resume_20261009/full_tests_verification.json')['code_sha256'].items():
        assert sha(ROOT/rel)==digest,('production_or_test_changed',rel)
    manifest=read(T/'ACTIVE_SCENARIO_MODEL.json')
    assert manifest==read(H/'source_checkpoint/ACTIVE_SCENARIO_MODEL.json')
    assert sha(ROOT/manifest['model_path'])==manifest['model_sha256']
    assert sha(ROOT/'_knowledge_base/user_level_feedback.jsonl')==sha(H/'source_checkpoint/user_level_feedback.jsonl')
    required=('source_recovery.json','BTC_worklist.json','source_review_58042_94000.json',
              'origin107_trace.json','origin_scale_recheck.json','independent_candidate_review.json')
    for name in required:
        text=(H/name).read_text(encoding='utf8')
        assert not re.search(r'\?{3,}',text),('corrupted_text',name)
        read(H/name)
    assert read(H/'independent_candidate_review.json')['all_checks_passed']
    worklist=read(H/'BTC_worklist.json')
    assert len(worklist['items'])==worklist['counts']['all_rows']
    now=datetime.now(timezone.utc).isoformat()
    remaining=[
        dict(id='BTC_origin_107433',status='in_progress_source_and_generation_review',
             task='Preserve the author-selected 2025-08-29 origin; address its loss before selection without forcing the PN class or restoring superseded J0097.'),
        dict(id='BTC_58042_confirmed_near_contact',status='diagnosed_not_fixed',
             task='Reconcile the accepted June30 underreach with the old tail/ATR gate and subsequent reaction filter, checking rejected June26 and the July1 LP separately.'),
        dict(id='BTC_94000_competing_origin',status='diagnosed_not_fixed',
             task='Explain 94000 versus 94511.7 using origin/reaction context; do not substitute the author-rejected 93538.4 example for this competitor.'),
        dict(id='BTC_original_remaining_levels',status='remaining',
             task='Continue 110485.7/111968/112577.7 competition, the 85211.1 group and the remaining BTC worklist, including saved robot-deletion reasons.')]
    latest=dict(status='BTC_review_resumed_source_chain_and_isolated_PN_candidate_verified',updated_utc=now,
        author_instruction=f'{H.name}/author_instruction.json',report=f'{H.name}/README.md',
        source_recovery=f'{H.name}/source_recovery.json',worklist=f'{H.name}/BTC_worklist.json',
        source_review=f'{H.name}/source_review_58042_94000.json',origin_trace=f'{H.name}/origin107_trace.json',
        candidate_verification=f'{H.name}/candidate/verification.json',candidate_tests_passed=10,
        origin_scale_recheck=f'{H.name}/origin_scale_recheck.json',chart=f'{H.name}/BTC_1074326_D1_bars.png',
        active_runtime_unchanged=True,model_sha256=manifest['model_sha256'],candidate_promoted=False,
        complete_ultra_rereview_claimed=False,level_accuracy_improvement_claimed=False,
        remaining=remaining,scenario_tasks_preserved=True)
    for doc in (state,tasks):
        doc['updated_utc']=now
        doc['latest_BTC_level_resume']=deepcopy(latest)
        doc['deferred_scenario_next_actions']=deepcopy(doc['current_next_actions'])
        doc['current_next_actions']=deepcopy(remaining)
        doc['current_work_focus']='author_BTC_levels_review'
        doc['overall_goal_complete']=False
    tasks['current_next_action']='Continue BTC author level review from 107433 (BSU 2025-08-29), then the other preserved level discrepancies.'
    for task in tasks['tasks']:
        if task['id']=='reanalyze_all_author_levels_ultra_with_primary_KB':
            task.update(status='in_progress_BTC_source_review_and_candidate_check',
                        scheduled_after_current_scenario_work=False,
                        activated_by=latest['author_instruction'],latest_report=latest['report'],
                        current_instrument='BTCUSDT',current_remaining_work=deepcopy(remaining))
            for subtask in task.get('subtasks',[]):
                if subtask['id']=='review_author_reasons_for_removing_robot_levels':
                    subtask['status']='in_progress_BTC_saved_removal_reasons_recovered'
                    subtask['latest_source_recovery']=latest['source_recovery']
        elif task['id']=='connect_autonomous_levels':
            task['latest_isolated_author_ATR_candidate']=dict(path=latest['candidate_verification'],
                promoted=False,current_PN_range18=True,source_review_still_required=True)
            task['next_ATR_step']='Author ATR and global PN range1.8 are verified in the separate BTC candidate. Continue source-led origin/reaction/ranking corrections before any active connection.'
    save(H/'completion_summary.json',latest)
    save(T/'NEXT_MODEL_TASKS.json',tasks)
    intro=f'''Текущая работа: уровни BTC, 9 октября 2026.

Пользователь попросил вернуться к уровням и указал, что остановились на BTC.
Это заменяет прежнюю очередность «уровни после сценариев». Незавершённые
сценарии сохранены в deferred_scenario_next_actions; этап №38 завершён как ранее.

Точка: training/{H.name}/README.md. Последнее авторское изменение уровней:
удалена ручная 106 655,45 и выбрана 107 433,76 с БСУ 29 августа 2025
(наблюдаемый Low 107 432,6). Поздний выбор заменяет старое удаление J0097.
Реестр 385 записей/31 этап — инвентаризация прежних источников; новый полный
пересмотр всех уровней ещё не завершён. Причины последних 20 удалений робота
восстановлены отдельно, с комментариями и областями действия.

В изолированной копии уровневого прототипа проверены авторский ATR,
полный High–Low >= 1,8 prior author ATR и граница прокола 0,03%.
10 целевых тестов прошли; отчёт candidate/verification.json.
Прототип не подключён к рабочему выбору уровней. Снимок и проверки относятся
к сохранённому графику BTC по 23 сентября 2026, а не к текущему рынку.

Далее: общая причина потери БСУ 107 432,6 до итогового отбора; признанное
касание 30 июня у 58 042,6; конкуренция 94 000 / 94 511,7;
исходные незавершённые 110 485,7 / 111 968 / 112 577,7 и группа 85 211,1.
БСУ 29 августа не ПН по текущей формуле (1,442 ATR); это не отменяет
авторский выбор опоры. Не применять 0,03% к недоходу. Старые пороги хвоста,
реакции, эффективности и окна — инженерные настройки, не слова автора.
Источники и точные причины: source_recovery.json, BTC_worklist.json,
source_review_58042_94000.json и origin107_trace.json.

Активная модель сценариев, её review-карты, метки и журнал автора сохранены.
Улучшение общей точности уровней или доходности этим этапом не заявлено.

---

Ниже исторические точки продолжения; новая просьба о BTC имеет приоритет.

'''
    (ROOT/'TRAINING_HANDOFF.md').write_text(intro+(H/'source_checkpoint/TRAINING_HANDOFF.md').read_text(encoding='utf8'),encoding='utf8')
    save(H/'publication_verification.json',dict(all_checks_passed=True,completed_utc=now,
        candidate_source_code_artifacts_checked=checked,production_and_tests_unchanged=True,
        author_feedback_unchanged=True,active_model_unchanged=True,
        scenario_reviews_unchanged=state['current_context_review_inputs']==read(H/'source_checkpoint/TRAINING_STATE.json')['current_context_review_inputs'],
        current_work_focus='author_BTC_levels_review',candidate_promoted=False))
    for path in H.rglob('*'):
        if path.is_file() and '__pycache__' not in path.parts:
            state['artifacts_sha256'][path.relative_to(T).as_posix()]=sha(path)
    state['artifacts_sha256']['NEXT_MODEL_TASKS.json']=sha(T/'NEXT_MODEL_TASKS.json')
    state['current_handoff_sha256']=sha(ROOT/'TRAINING_HANDOFF.md')
    state['current_standing_instructions_sha256']=sha(ROOT/'AGENTS.md')
    state['latest_publication_gitignore_sha256']=sha(ROOT/'.gitignore')
    save(T/'TRAINING_STATE.json',state)
    print(json.dumps(dict(published=True,focus=state['current_work_focus'],tests=10,
                         candidate_promoted=False,scenario_tasks_preserved=True)))


if __name__=='__main__': main()
