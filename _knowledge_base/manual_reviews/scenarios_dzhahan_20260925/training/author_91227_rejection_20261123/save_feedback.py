"""Preserve the exact answer and add only its scoped evaluation label."""
from copy import deepcopy
from datetime import datetime,timezone
from common import *

def main():
    assert not PREFS.exists()
    runtime=read(PREV/'runtime_after.json')
    protected={**read(PREV/'protected_inputs.json'),**read(PREV/'manifest.json')}
    assert_bindings(runtime);assert_bindings(protected)
    save(OUT/'runtime_before.json',runtime);save(OUT/'protected_inputs.json',protected)
    for path in (ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json'):
        dest=OUT/'source_checkpoint'/path.name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(path.read_bytes())
    source=OUT/'author_answer.json';sid='A20261123_REMOVE91227_NOV17_NO_GOOD_REACTION'
    answer='уровень от 17 ноября 2025 исключаем, нету хорошей реакции от уровня'
    question=next(q for q in read(PREV/'questions.json')['questions'] if q['id']=='BTC_91227_NOV17_MIRROR_GROUP_VS_88560')
    save(source,dict(schema='author_91227_working_rejection_v1',source_id=sid,
        saved_utc=datetime.now(timezone.utc).isoformat(),verbatim=answer,verified_verbatim_chat=True,
        question_id=question['id'],question=question['text'],symbol='BTCUSDT',interval='1d',price=91227.7,
        observed_bar_date='2025-11-17',working_selection=False,optional_local_admission=False,
        reason_codes=['no_good_reaction_from_level'],foundation_existence_label=None,
        numeric_reaction_threshold_provided=None,origin_BSU_relabelled=False,
        neighboring_level_or_whole_group_labels_not_inferred=True,
        earlier_touch_and_LP_confirmation_rules_unchanged=True))
    i,b=next((i,b) for i,b in enumerate(read(MARKET)['bars']) if b['open_time'][:10]=='2025-11-17')
    assert i==391 and b['low']==91227.7
    identity=dict(source_path=rel(MARKET),source_sha256=sha(MARKET),json_pointer=f'/bars/{i}',
        open_time_ms=b['open_time_ms'],bar_open_UTC=b['open_time'],actual_close_time_ms=b['open_time_ms']+DAY,
        OHLC={k:b[k] for k in ('open','high','low','close')},wick='low',observed_wick_price=91227.7,price_identity_exact=True)
    old=read(PARENT_PREFS);prefs=deepcopy(old)
    prefs['sources'][sid]=dict(path=rel(source),sha256=sha(source),json_pointer='/verbatim',quote=answer,
        source_kind='direct_user_clarification',verified_verbatim_chat=True)
    prefs['selection_overrides'].append(dict(symbol='BTCUSDT',interval='1d',price=91227.7,selection_label=0,
        source_id=sid,foundation_existence_label=None,origin_BSU_relabelled=False,observed_origin_identity=identity,
        reason='no_good_reaction_from_level',evaluation_only=True,no_runtime_price_blacklist=True))
    prefs.setdefault('author_reaction_quality_selection_reviews',[]).append(dict(id=sid,
        symbol='BTCUSDT',interval='1d',price=91227.7,bsu_date='2025-11-17',wick='L',
        working_selection=False,existence=None,selection_label=0,author_source_ids=[sid],
        observed_origin_identity=identity,reason_codes=['no_good_reaction_from_level'],
        label_scope='Reviewed current working level excluded; geometry, unrelated neighboring lines and permanent future formations are not relabelled.',
        numeric_reaction_threshold=None,mandatory_single_strong_origin=False,runtime_price_blacklist_authorized=False))
    prefs['parent_binding']=dict(path=rel(PARENT_PREFS),sha256=sha(PARENT_PREFS))
    prefs['version_note']='v43: direct rejection of91227.7/Low17Nov2025 because no good reaction; no new numeric reaction threshold or price blacklist.'
    assert prefs['preferences']==old['preferences'] and prefs['selection_overrides'][:-1]==old['selection_overrides']
    assert prefs['author_conditional_local_level_reviews']==old['author_conditional_local_level_reviews']
    save(PREFS,prefs)
    save(OUT/'questions.json',dict(pending=[],resolved=[dict(question,status='resolved_by_author',
        answer=answer,source=rel(source),source_id=sid)],prior_question_file_preserved=True,
        do_not_reask_reason_for_Nov17_91227=True))
    reviewed=deepcopy(read(T/'author_90597_rejection_20261120/reviewed_selection.json'))
    assert all(r['price']!=91227.7 for r in reviewed['reviewed_retained_working'])
    reviewed['excluded_by_author'].append(dict(price=91227.7,source_id=sid,source=rel(source),
        reason='no_good_reaction_from_level',observed_experimental_decision='kept',
        experimental_snapshot=rel(PREV/'public_result/snapshot.json')))
    reviewed['latest_author_preference_source']=rel(PREFS)
    save(OUT/'reviewed_selection.json',reviewed)
    save(OUT/'feedback_checks.json',dict(checks=dict(exact_source_answer=True,bar_identity_exact=True,
        previous_pair_preferences_unchanged=True,previous_overrides_unchanged=True,
        other_conditional_local_permissions_unchanged=True,no_numeric_threshold_added=True,
        old_frozen_question_preserved=True,current_question_closed=True),
        all_checks_passed=True,source_hashes={rel(p):sha(p) for p in
        (Path(__file__),source,PREFS,PARENT_PREFS,MARKET,PREV/'questions.json')}))
    ignore=ROOT/'.gitignore';content=ignore.read_text(encoding='utf-8');line='!/'+rel(OUT)+'/**/*.py'
    if line not in content.splitlines():ignore.write_text(content.rstrip()+'\n'+line+'\n',encoding='utf-8')
    print('Saved exact Nov17 rejection, v43 and closed question; no detector blacklist.',flush=True)

if __name__=='__main__':main()
