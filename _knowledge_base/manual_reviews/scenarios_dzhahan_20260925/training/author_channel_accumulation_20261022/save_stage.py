"""Save the answered context and make the unresolved causal attribution explicit."""
from register_reply import *
from datetime import datetime,timezone
import ast

def main():
    reports={n:read(OUT/n) for n in ('registration.json','alignment_review.json','distance_observation.json',
        'source_review/review.json','mechanism_review/diagnostic.json')}
    for name,r in reports.items():
        assert r['all_checks_passed'],name
        for p,h in r.get('source_hashes',{}).items():assert sha(ROOT/p)==h,(name,p)
    questions=read(OUT/'questions.json');assert questions['pending_count']==0
    runtime,active=(read(OUT/n) for n in ('runtime_before.json','active_inputs_before.json'))
    assert len(runtime)==191 and all(sha(ROOT/p)==h for p,h in {**active,**runtime}.items())
    names=('TRAINING_STATE.json','NEXT_MODEL_TASKS.json');states={n:read(T/n) for n in names}
    for p in (ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',*(T/n for n in names)):
        assert sha(p)==sha(OUT/'source_checkpoint'/p.name),p
    assert all(s['current_level_research_candidate']==BASE.name+'/candidate_typed' for s in states.values())
    next_action=(
        'Продолжить с author_channel_accumulation_20261022/README.md и предпочтений v31. '
        'Автор ответил по 6 августа 2026 / 64 137,1: не каждый уровень является началом сильного '
        'движения; движение может начаться между уровнями. Здесь накопление между 62 240 и '
        '65 770. Не применять универсальную трактовку «сильное движение обязано начаться от '
        'уровня». Совпадение минимума позднего растущего бара с ценой само по себе не доказывает '
        'причину роста. Ответ сохранён дословно, вопрос закрыт по контексту/атрибуции. Отдельной '
        'бинарной метки оставить/удалить для 64 137,1 автор не дал: все точные v30 сохранены, '
        'нового ценового запрета нет. Активный кандидат остаётся separated_holding_rule_20261022/'
        'candidate_typed, 19 линий, все точные v31 проходят; 64 137,1 уже не выбран. Но аудит '
        'всё ещё считает поздний рост 19 августа реакцией ~5,12 ATR от 64 137,1 / 64 136 и '
        'даёт телесный вес. Автоматическая общая атрибуция НЕ исправлена этой регистрацией. '
        'Следующая задача: причинно известный контекст накопления и собственная остановка '
        'против движения между границами; не внедрять названные цены как условия детектора, '
        'не запрещать все внутренние касания и не передавать автоматически весь рост 65 770. '
        'Обязательное непрерывное удержание остаётся отменённым. Далее остаются сравнение '
        '70 066 с областью ~71 805, роли 97 963,2 и остальные уровни/монеты. Прежний вопрос '
        'по причине роста 6/19 августа не повторять. Код кандидата и торговая модель/191 '
        'runtime-файл прежние; доходность не пересчитана, общая задача не завершена.')
    marker='BTC, 22 октября 2026: author_channel_accumulation_20261022 — движение может начинаться между уровнями.'
    for name in ('AGENTS.md','TRAINING_HANDOFF.md'):
        p=ROOT/name;text=p.read_text(encoding='utf-8-sig');assert marker not in text
        if name=='AGENTS.md':
            title,body=text.split('\n',1);text=title+'\n\n'+marker+'\n'+next_action+'\n\n'+body.lstrip('\n')
        else:text=marker+'\n'+next_action+'\n\n'+text
        p.write_text(text,encoding='utf-8')
    progress=dict(id='BTC_Aug6_channel_accumulation_context',updated_utc=datetime.now(timezone.utc).isoformat(),
        status='author_context_saved_existing_selection_verified_causal_attribution_remaining',
        report=OUT.name+'/README.md',preferences=OUT.name+'/source_preferences_v31.json',
        questions=OUT.name+'/questions.json',pending_questions=0,new_binary_labels=0,
        alignment=OUT.name+'/alignment_review.json',diagnostic=OUT.name+'/mechanism_review/diagnostic.json',
        active_working_count=19,active_candidate_changed=False,
        automatic_general_attribution_fix_complete=False,new_discovery_or_training_performed=False,
        production_promoted=False,profit_evaluated=False,overall_goal_complete=False)
    task=dict(id='causal_channel_accumulation_reaction_attribution',status='remaining',
        task='Отделить движение после накопления между уровнями от собственной остановки/реакции уровня; причинные границы из OHLC, без ручных ценовых условий и без переноса всего роста ближайшей границе.',
        author_source=OUT.name+'/author_reply.json',diagnostic=progress['diagnostic'],
        reviewed_case='BTC Aug6/Aug19 2026',binary_selection_label=None)
    for name,state in states.items():
        state.update(updated_utc=progress['updated_utc'],current_next_action=next_action,
            previous_level_preference_source=state['current_level_preference_source'],
            current_level_preference_source=progress['preferences'],
            current_level_combined_author_evaluation=OUT.name+'/author_evaluation.json',
            current_level_author_bar_review=progress['report'],current_level_author_bar_questions=progress['questions'],
            current_level_pending_author_question=None,current_level_accumulation_attribution_review=deepcopy(progress),
            latest_BTC_author_channel_accumulation_progress=deepcopy(progress),
            current_standing_instructions_sha256=sha(ROOT/'AGENTS.md'),current_handoff_sha256=sha(ROOT/'TRAINING_HANDOFF.md'))
        pending=state['current_pending_author_level_review']
        pending.update(status='current_question_answered_context_without_binary_label',
            questions=progress['questions'],pending_ids=[],
            resolved_ids=list(dict.fromkeys(pending.get('resolved_ids',[])+[questions['questions'][0]['id']])),
            independent_work_can_continue=True)
        state['current_next_actions']=[deepcopy(progress),deepcopy(task)]+state.get('current_next_actions',[])
        for item in state.get('tasks',[]):
            if item.get('id')=='reanalyze_all_author_levels_ultra_with_primary_KB':
                item.update(current_next_action=next_action,latest_report=progress['report'],latest_research_progress=deepcopy(progress))
        if not any(t.get('id')==task['id'] for t in state.get('tasks',[])):
            state.setdefault('tasks',[]).append(deepcopy(task))
        write(T/name,state)
    python_files=list(OUT.rglob('*.py'))
    for p in python_files:ast.parse(p.read_text(encoding='utf-8-sig'),filename=str(p))
    checks=dict(all_reports_and_bindings_verified=True,context_answer_closed=True,
        exact_selection_labels_not_invented=True,all_existing_v30_supervision_preserved=True,
        explicit_attribution_gap_not_marked_complete=True,
        active_candidate_runtime191_and_previous_stages_preserved=all(sha(ROOT/p)==h for p,h in {**active,**runtime}.items()),
        root_and_state_consistent=all(read(T/n)['current_level_research_candidate']==BASE.name+'/candidate_typed'
            and read(T/n)['current_level_working_selection']==BASE.name+'/result_typed/working_selection.json'
            and read(T/n)['current_handoff_sha256']==sha(ROOT/'TRAINING_HANDOFF.md')
            and read(T/n)['current_standing_instructions_sha256']==sha(ROOT/'AGENTS.md') for n in names),
        all_python_parsed=True)
    assert all(checks.values())
    write(OUT/'verification.json',dict(checks=checks,all_checks_passed=True,
        preferences='v31',pending_questions=0,working_count=19,automatic_attribution_fix_complete=False,
        active_candidate_changed=False,production_promoted=False,parsed_python_count=len(python_files)))
    paths=[p for p in OUT.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.name!='artifact_manifest.json']
    paths.extend([ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',ROOT/'.gitignore',*(T/n for n in names)])
    write(OUT/'artifact_manifest.json',{rel(p):sha(p) for p in paths})
    print(dict(saved=True,preferences='v31',pending_questions=0,attribution_fix_remaining=True))
if __name__=='__main__':main()
