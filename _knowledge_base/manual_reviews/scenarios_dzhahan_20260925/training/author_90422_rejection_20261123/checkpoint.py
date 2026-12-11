"""Persist the answered question immediately while the general fix is reviewed."""
from datetime import datetime,timezone
from common import *

stage=OUT.name;now=datetime.now(timezone.utc).isoformat()
summary=(f'BTC, 23 ноября 2026: {stage} — автор исключил90 422 / High29декабря2025: '
    '«исключаем. Нету сильной реакции от уровня». Ответ вauthor_answer.json, предпочтенияv44. '
    'ВопросBTC_90422_HIGH_DEC29_GROUP_WORKING_QUALITY закрыт; повторно причину не спрашивать. '
    'Идёт проверка общего исправления рабочего качества: единственный эпизод433→433 и различие '
    'канального допуска90422/90440,7 при общей группе418H/433H. Нового численного правила нет. '
    'Активныйисследовательскийcandidate_confirmations иruntime пока прежние; последнийполныйtrial '
    'author_91227_rejection_20261123 теперьнепроходитновуюметку90422.\n\n')
agents=ROOT/'AGENTS.md';first,rest=agents.read_text(encoding='utf-8').split('\n',1)
assert f'{stage} — автор исключил' not in rest
agents.write_text(first+'\n\n'+summary+rest.lstrip('\n'),encoding='utf-8')
handoff=ROOT/'TRAINING_HANDOFF.md';handoff.write_text(summary+handoff.read_text(encoding='utf-8'),encoding='utf-8')
for filename in ('TRAINING_STATE.json','NEXT_MODEL_TASKS.json'):
    path=T/filename;state=read(path)
    state.update(updated_utc=now,overall_goal_complete=False,
        current_level_preference_source=f'{stage}/source_preferences_v44.json',
        current_level_author_evaluation=f'{stage}/active_evaluation_v44.json',
        current_level_combined_author_evaluation=f'{stage}/active_evaluation_v44.json',
        current_level_author_bar_questions=f'{stage}/questions.json',
        current_level_author_reviewed_selection=f'{stage}/reviewed_selection.json',
        current_level_pending_author_question=None,current_level_pending_author_questions=[],
        current_level_v44_constraints_pass=False,
        current_pending_author_level_review=dict(status='no_pending_questions',questions=f'{stage}/questions.json',
            pending_ids=[],independent_work_can_continue=True),
        current_next_action='Исправить общее качество отбора после авторского отказа90422; текущий этап '+stage,
        current_standing_instructions_sha256=sha(agents),current_handoff_sha256=sha(handoff))
    state['current_level_author_evaluator_arguments']['preferences']=f'{stage}/source_preferences_v44.json'
    for task in state.get('tasks',[]):
        if task.get('id') in ('reanalyze_all_author_levels_ultra_with_primary_KB',
            'causal_channel_accumulation_reaction_attribution','audit_independent_or_combined_level_foundations'):
            task.update(status='in_progress_90422_quality_fix',pending_author_questions=[],
                current_next_action=state['current_next_action'])
    save(path,state)
save(OUT/'checkpoint.json',dict(updated_utc=now,answer_saved=True,question_closed=True,preferences=f'{stage}/source_preferences_v44.json',
    automatic_fix_verified=False,active_candidate_changed=False,source_hashes={rel(p):sha(p) for p in
        (agents,handoff,T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json')}))
print('Checkpoint saved: answer current, old question closed, general quality fix in progress')
