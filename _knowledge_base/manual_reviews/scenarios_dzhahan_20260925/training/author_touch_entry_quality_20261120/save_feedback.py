"""Bind both direct answers and preserve local versus working roles."""
from copy import deepcopy
from datetime import datetime, timezone
from common import *


def main():
    assert not (OUT/'source_preferences_v41.json').exists()
    runtime=read(PREV/'runtime_after.json')
    protected={**read(PREV/'protected_inputs.json'),**read(PREV/'manifest.json')}
    assert_bindings(runtime)
    assert_bindings(protected)
    save(OUT/'runtime_before.json',runtime)
    save(OUT/'protected_inputs.json',protected)
    for path in (ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json'):
        target=OUT/'source_checkpoint'/path.name
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(path.read_bytes())
    instructions=[
        dict(id='A20261120_EVERY_TOUCH_STRENGTHENS_EXISTING_LEVEL',
             question_id='BTC_116123_OCTOBER_REACTION_QUALITY',
             verbatim='Каждое касание - усиливает уровень (это правило есть в базе данных)',
             resolved_scope='Поздние касания13/28Oct2025 усиливают116123; ранее данное исключение линии не отменено.',
             numerical_weight_provided=False,contact_classification_changed=False,
             previous_116123_working_rejection_retained=True),
        dict(id='A20261120_REMOVE114061_NEIGHBOR114710_ENTRY_QUALITY',
             question_id='BTC_114061_AUG4_WORKING_ROLE',
             verbatim='исключаем, т.к. рядом нмть другой локальный уровень 114 710. Также надо смотреть насколько хорошо уровень дает ТВХ, у 114 710 я вижу есть больше ЛП (например)',
             symbol='BTCUSDT',interval='1d',disfavored_price=114061.7,
             disfavored_origin_date='2025-08-04',disfavored_origin_wick='low',
             preferred_price=114710.0,preferred_role='local',working_selection_label=0,
             successful_trade_outcome_definition_provided=False,
             more_LP_is_author_observation_not_measured_win_rate=True)]
    source=OUT/'author_answers.json'
    save(source,dict(schema='touch_entry_quality_author_answers_v1',answers=instructions,
        saved_utc=datetime.now(timezone.utc).isoformat(),followup_instruction='После обработки1и2 сразу перейти к следующей задаче; спрашивать при новых несоответствиях.'))
    prefs=deepcopy(read(PREFS))
    for i,answer in enumerate(instructions):
        prefs['sources'][answer['id']]=dict(path=rel(source),sha256=sha(source),json_pointer=f'/answers/{i}/verbatim',
            quote=answer['verbatim'],source_kind='direct_user_clarification',verified_verbatim_chat=True)
    rows=read(MARKET)['bars']
    def identity(day,price):
        i,b=next((i,b) for i,b in enumerate(rows) if datetime.fromtimestamp(b['open_time_ms']/1000,timezone.utc).date().isoformat()==day)
        assert b['low']==price
        return dict(source_path=rel(MARKET),source_sha256=sha(MARKET),json_pointer=f'/bars/{i}',
            open_time_ms=b['open_time_ms'],bar_open_UTC=day+'T00:00:00Z',actual_close_time_ms=b['open_time_ms']+DAY,
            OHLC={k:b[k] for k in ('open','high','low','close')},wick='low',observed_wick_price=price,price_identity_exact=True)
    sid=instructions[1]['id']
    prefs['selection_overrides'].append(dict(symbol='BTCUSDT',interval='1d',price=114061.7,
        selection_label=0,source_id=sid,foundation_existence_label=None,origin_BSU_relabelled=False,
        observed_origin_identity=identity('2025-08-04',114061.7),
        reason='nearby_preferred_local_114710_and_entry_opportunity_quality',
        evaluation_only=True,no_runtime_price_blacklist=True))
    prefs['author_relative_strength_selection_reviews'].append(dict(id='Q114710_OVER114061_ENTRY_QUALITY',
        source_id=sid,symbol='BTCUSDT',interval='1d',preferred_price=114710.0,disfavored_price=114061.7,
        preferred_observed_identity=identity('2025-07-25',114710.0),disfavored_observed_identity=identity('2025-08-04',114061.7),
        relation='prefer_neighbor_for_own_touch_and_entry_quality_not_unrestricted_working_admission',
        disfavored_working_selection=False,preferred_working_selection=None,preferred_local_reference_allowed=True,
        preferred_BSU_is_observed_binding_not_new_author_assignment=True,numerical_threshold_provided=False))
    prefs.setdefault('author_touch_and_entry_quality_reviews',[]).append(dict(
        source_ids=[a['id'] for a in instructions],touches_strengthen_existing_level=True,
        evaluate_entry_opportunity_quality=True,ordinary_reaction_vs_LP_confirmation_are_distinct=True,
        equal_event_weights_author_confirmed=False,successful_trade_rate_provided=False,
        previous_LP_prebar_and_chop_rules_unchanged=True))
    prefs['parent_binding']=dict(path=rel(PREFS),sha256=sha(PREFS))
    prefs['version_note']='v41: every touch strengthens existing levels;114061.7 rejected in favor of local114710 and its entry/LP opportunities. Earlier116123 exclusion and conditional local114710 remain.'
    assert prefs['preferences']==read(PREFS)['preferences']
    save(OUT/'source_preferences_v41.json',prefs)
    questions=read(PREV/'questions.json')
    resolved=[]
    for q in questions['pending']:
        answer=next(a for a in instructions if a['question_id']==q['id'])
        resolved.append(dict(q,status='resolved_by_author',answer=answer['verbatim'],source=rel(source),source_id=answer['id']))
    save(OUT/'questions.json',dict(resolved=resolved,pending=[],previous_stage=rel(PREV/'questions.json')))
    original=read(PREV/'public_result/working_selection.json')
    prior=read(T/'author_116123_rejection_20261120/reviewed_selection.json')
    retained=[r for r in original['selection'] if r['price'] not in (116123.0,114061.7)]
    reviewed=deepcopy(prior)
    reviewed.update(source_native_snapshot=rel(PREV/'public_result/snapshot.json'),
        source_native_snapshot_sha256=sha(PREV/'public_result/snapshot.json'),
        reviewed_retained_working_count=len(retained),reviewed_retained_working=retained)
    removed=next(r for r in original['selection'] if r['price']==114061.7)
    reviewed['excluded_by_author'].append(dict(price=114061.7,source_id=sid,source=rel(source),
        reason='preferred_nearby_local114710_entry_quality',original_native_decision=removed['decision'],original_native_score=removed['strength_score']))
    assert len(retained)==19
    save(OUT/'reviewed_selection.json',reviewed)
    ignore=ROOT/'.gitignore'
    content=ignore.read_text(encoding='utf-8')
    line='!/'+rel(OUT)+'/**/*.py'
    if line not in content.splitlines():ignore.write_text(content.rstrip()+'\n'+line+'\n',encoding='utf-8')
    print('Both answers saved; v41;19 reviewed retained lines + conditional local114710; no automatic-model claim.')


if __name__=='__main__':main()
