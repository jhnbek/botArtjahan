"""Retire the unpromoted BTC3.5% experiment and its current training requirement."""
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil

OUT=Path(__file__).resolve().parent
T=OUT.parent
ROOT=OUT.parents[4]
EXPERIMENT=T/'btc_min_spacing_20261019'
PRIOR=T/'collateral_level_review_20261019'


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(name,data):
    path=OUT/name
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


def main():
    states={name:read(T/name) for name in ['TRAINING_STATE.json','NEXT_MODEL_TASKS.json']}
    for state in states.values():
        assert state['current_level_research_candidate']=='author_90025_review_20261019/candidate'
        assert state['current_level_preference_source']=='btc_min_spacing_20261019/source_preferences_v18.json'
        assert state['current_level_spacing_candidate']=='btc_min_spacing_20261019/candidate'
    for path in [ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',*[T/n for n in states]]:
        dest=OUT/'source_checkpoint'/path.name
        dest.parent.mkdir(parents=True,exist_ok=True)
        assert not dest.exists(), 'Revocation has already been checkpointed; inspect before reapplying.'
        shutil.copyfile(path,dest)
    runtime=read(EXPERIMENT/'runtime_before.json')
    assert all(sha(ROOT/p)==h for p,h in runtime.items())
    revocation=dict(id='A20261020_REVOKE_BTC_3_5_PERCENT_SPACING',
        verbatim='убери правило с минимальным атр где было движение 3.5% и т.д.',
        status='revoked_by_author',enabled=False,
        revoked_rule_id='A20261019_BTC_WORKING_MIN_GAP_3_5_PERCENT',
        revoked_candidate='btc_min_spacing_20261019/candidate',
        minimum_percent=None,fixed_ATR_multiple=None,
        percent_to_ATR_calculations='reference_only_not_selection_or_training_requirements',
        percent4_was_never_a_rule=True,
        author_ATR_formula_unchanged=True,
        earlier_qualitative_stronger_neighbor_rule_preserved=True,
        scope='Withdraw the newly introduced BTC3.5% floor and any use of its ATR conversions as a minimum; do not replace it with4% or a fixedATR threshold.',
        production_was_unchanged=True,experiment_archived_not_current=True,
        previous_rule_source=dict(path=(EXPERIMENT/'author_instruction.json').relative_to(ROOT).as_posix(),sha256=sha(EXPERIMENT/'author_instruction.json')))
    write('revocation.json',revocation)
    parent_path=PRIOR/'source_preferences_v17.json'
    parent=read(parent_path)
    preferences=deepcopy(parent)
    preferences['author_asset_spacing_rules']=[]
    preferences['revoked_author_rules']=[revocation]
    preferences['v19_extension']=dict(parent_binding=dict(path=parent_path.relative_to(ROOT).as_posix(),sha256=sha(parent_path)),
        supersedes='btc_min_spacing_20261019/source_preferences_v18.json',
        all_v17_labels_preserved=True,new_numeric_threshold=False,
        historical_v18_preserved_not_current=True)
    assert all(preferences[k]==v for k,v in parent.items())
    write('source_preferences_v19.json',preferences)
    questions=read(T/states['TRAINING_STATE.json']['current_level_author_bar_questions'])
    questions.pop('latest_spacing_rule',None)
    questions['latest_rule_revocation']='revoke_btc_spacing_20261020/revocation.json'
    write('questions.json',questions)
    next_action=(
        'Автор отменил введённый минимум3,5% между рабочими уровнями BTC и применение его пересчётов '
        'в ATR как обязательного расстояния. Не включать btc_min_spacing_20261019/candidate и не '
        'продолжать задачу внедрения этого порога. Расчёты3,5% и4% остаются справочными; новый '
        'численный порог вместо отменённого не назначать. Сам авторский расчёт ATR не меняется. '
        'Текущие предпочтения: revoke_btc_spacing_20261020/source_preferences_v19.json; все меткиv17 '
        'сохранены. Действующий исследовательский кандидат author_90025_review_20261019/candidate '
        'прежний. Продолжить общую оценку силы авторских уровней по базе: устранить выбор слабой '
        'линии6апреля, оценить собственные и поздние подтверждения. Прежнее качественное указание '
        'выбирать сильнейший из близких уровней сохраняется. Конфликты, возникшие только при '
        'проверке3,5%, больше не являются обязательными условиями продолжения. Ответы по барам '
        'сохранены; старые вопросы12мая/100688 и13апреля/86099 пока открыты. Торговая модель прежняя.')
    old_action=states['TRAINING_STATE.json']['current_next_action']
    old_marker='Актуальное продолжение BTC, 19 октября 2026: btc_min_spacing_20261019.'
    marker='Актуальное указание автора, 20 октября 2026: минимум BTC3,5% отменён.'
    for name in ['AGENTS.md','TRAINING_HANDOFF.md']:
        path=ROOT/name
        text=path.read_text(encoding='utf-8-sig')
        old_block=old_marker+'\n'+old_action
        assert old_block in text
        text=text.replace(old_block,'Исторический эксперимент btc_min_spacing_20261019 отменён автором; его численный порог не применять.',1)
        text=text.replace('правило минимального расстояния BTC3,5% не изменено.',
                          'порог BTC3,5% впоследствии отменён автором.')
        text=text.replace('Основная задача оценки силы уровней продолжается с btc_min_spacing_20261019.',
                          'Продолжение определяется последним указанием об отмене порога.')
        if name=='AGENTS.md':
            title,body=text.split('\n',1)
            text=title+'\n\n'+marker+'\n'+next_action+'\n\n'+body.lstrip('\n')
        else:
            text=marker+'\n'+next_action+'\n\n'+text
        path.write_text(text,encoding='utf-8')
    for name,state in states.items():
        old_progress=deepcopy(state.get('latest_BTC_min_spacing_progress',{}))
        old_progress.update(status='cancelled_by_author',enabled=False,
            cancellation=OUT.name+'/revocation.json',historical_experiment_only=True)
        state.update(updated_utc=datetime.now(timezone.utc).isoformat(),current_next_action=next_action,
            current_level_preference_source=OUT.name+'/source_preferences_v19.json',
            current_level_spacing_candidate=None,current_level_spacing_policy=None,
            current_level_research_candidate_complies_with_latest_BTC_spacing=None,
            current_level_selection_hypothesis_status='BTC35_requirement_revoked_general_strength_work_pending',
            current_level_author_bar_review=OUT.name+'/revocation.json',
            current_level_author_bar_questions=OUT.name+'/questions.json',
            current_level_pending_author_question=OUT.name+'/questions.json',
            current_level_unaccepted_candidate_review='collateral_level_review_20261019/mechanism_review.json',
            latest_BTC_min_spacing_progress=old_progress,
            latest_BTC_spacing_revocation=revocation,
            current_standing_instructions_sha256=sha(ROOT/'AGENTS.md'),
            current_handoff_sha256=sha(ROOT/'TRAINING_HANDOFF.md'))
        state['current_next_actions']=[x for x in state.get('current_next_actions',[])
                                      if x.get('id')!='BTC_min_spacing_3_5_author_20261019']
        pending=state.get('current_pending_author_level_review',{})
        pending.update(status='existing_bar_questions_pending_spacing_requirement_revoked',questions=OUT.name+'/questions.json')
        for task in state.get('tasks',[]):
            if task.get('id')=='reanalyze_all_author_levels_ultra_with_primary_KB':
                task.update(current_next_action=next_action,latest_research_progress=dict(
                    status='numerical_spacing_requirement_cancelled_general_level_work_continues',
                    revocation=OUT.name+'/revocation.json'))
        (T/name).write_text(json.dumps(state,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    checks=dict(v17_labels_preserved=True,active_asset_spacing_rules_empty=not preferences['author_asset_spacing_rules'],
        no_spacing_candidate_pointer=all(read(T/n)['current_level_spacing_candidate'] is None for n in states),
        no_spacing_policy_pointer=all(read(T/n)['current_level_spacing_policy'] is None for n in states),
        no_spacing_implementation_next_task=all(all(x.get('id')!='BTC_min_spacing_3_5_author_20261019'
            for x in read(T/n).get('current_next_actions',[])) for n in states),
        runtime_191_unchanged=len(runtime)==191 and all(sha(ROOT/p)==h for p,h in runtime.items()))
    assert all(checks.values())
    write('verification.json',dict(checks=checks,all_checks_passed=True))
    paths=[p for p in OUT.rglob('*') if p.is_file() and '__pycache__' not in p.parts]
    paths += [ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',*[T/n for n in states]]
    write('artifact_manifest.json',{p.relative_to(ROOT).as_posix():sha(p) for p in paths})
    print({'revoked':'BTC3.5%','checks':checks,'current_candidate_unchanged':True})


if __name__=='__main__':
    main()
