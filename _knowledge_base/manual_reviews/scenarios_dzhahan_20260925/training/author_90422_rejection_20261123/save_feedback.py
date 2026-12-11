"""Preserve the new direct answer; no price/date rules in the detector."""
from copy import deepcopy
from datetime import datetime,timezone
from common import *

assert not PREFS.exists()
runtime=read(PREV/'runtime_after.json');protected={**read(PREV/'protected_inputs.json'),**read(PREV/'manifest.json')}
assert_bindings(runtime);assert_bindings(protected)
save(OUT/'runtime_before.json',runtime);save(OUT/'protected_inputs.json',protected)
for path in (ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json'):
    dest=OUT/'source_checkpoint'/path.name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(path.read_bytes())
source=OUT/'author_answer.json';sid='A20261123_REMOVE90422_DEC29_NO_STRONG_REACTION'
answer='исключаем. Нету сильной реакции от уровня'
qid='BTC_90422_HIGH_DEC29_GROUP_WORKING_QUALITY'
question=next(q for q in read(PREV/'questions.json')['questions'] if q['id']==qid)
save(source,dict(schema='author_90422_working_rejection_v1',source_id=sid,
    saved_utc=datetime.now(timezone.utc).isoformat(),verbatim=answer,verified_verbatim_chat=True,
    question_id=qid,question=question['text'],symbol='BTCUSDT',interval='1d',price=90422.,
    observed_bar_date='2025-12-29',observed_wick='H',working_selection=False,optional_local_admission=False,
    reason_codes=['no_strong_reaction_from_level'],foundation_existence_label=None,
    numeric_reaction_threshold_provided=None,origin_BSU_relabelled=False,
    neighboring_level_or_whole_group_labels_not_inferred=True,
    earlier_touch_and_LP_confirmation_rules_unchanged=True))
i,b=next((i,b) for i,b in enumerate(read(MARKET)['bars']) if b['open_time'][:10]=='2025-12-29')
assert i==433 and b['high']==90422.
identity=dict(source_path=rel(MARKET),source_sha256=sha(MARKET),json_pointer=f'/bars/{i}',
    open_time_ms=b['open_time_ms'],bar_open_UTC=b['open_time'],actual_close_time_ms=b['open_time_ms']+DAY,
    OHLC={k:b[k] for k in ('open','high','low','close')},wick='high',observed_wick_price=90422.,price_identity_exact=True)
old=read(PARENT_PREFS);prefs=deepcopy(old)
prefs['sources'][sid]=dict(path=rel(source),sha256=sha(source),json_pointer='/verbatim',quote=answer,
    source_kind='direct_user_clarification',verified_verbatim_chat=True)
prefs['selection_overrides'].append(dict(symbol='BTCUSDT',interval='1d',price=90422.,selection_label=0,
    source_id=sid,foundation_existence_label=None,origin_BSU_relabelled=False,observed_origin_identity=identity,
    reason='no_strong_reaction_from_level',evaluation_only=True,no_runtime_price_blacklist=True))
prefs.setdefault('author_reaction_quality_selection_reviews',[]).append(dict(id=sid,
    symbol='BTCUSDT',interval='1d',price=90422.,bsu_date='2025-12-29',wick='H',
    working_selection=False,existence=None,selection_label=0,author_source_ids=[sid],
    observed_origin_identity=identity,reason_codes=['no_strong_reaction_from_level'],
    label_scope='Reviewed current working level excluded; existence, unrelated neighbors and future independent formations are not relabelled.',
    numeric_reaction_threshold=None,mandatory_single_strong_origin=False,runtime_price_blacklist_authorized=False))
prefs['parent_binding']=dict(path=rel(PARENT_PREFS),sha256=sha(PARENT_PREFS))
prefs['version_note']='v44: direct rejection of90422/High29Dec2025 because no strong reaction; no numeric reaction threshold or price blacklist.'
assert prefs['preferences']==old['preferences'] and prefs['selection_overrides'][:-1]==old['selection_overrides']
assert prefs['author_conditional_local_level_reviews']==old['author_conditional_local_level_reviews']
save(PREFS,prefs)
save(OUT/'questions.json',dict(pending=[],questions=[],resolved=[dict(question,status='resolved_by_author',
    answer=answer,source=rel(source),source_id=sid)],prior_question_file_preserved=True,
    do_not_reask_reason_for_Dec29_high90422=True))
reviewed=deepcopy(read(PREV/'reviewed_selection.json'))
assert all(r['price']!=90422. for r in reviewed['reviewed_retained_working'])
reviewed['excluded_by_author'].append(dict(price=90422.,source_id=sid,source=rel(source),
    reason='no_strong_reaction_from_level',observed_experimental_decision='kept',
    experimental_snapshot=rel(PREV/'public_result/snapshot.json')))
reviewed['latest_author_preference_source']=rel(PREFS);save(OUT/'reviewed_selection.json',reviewed)
save(OUT/'feedback_checks.json',dict(checks=dict(exact_source_answer=True,bar_identity_exact=True,
    previous_pair_preferences_unchanged=True,previous_overrides_unchanged=True,
    other_conditional_local_permissions_unchanged=True,no_numeric_threshold_added=True,
    old_frozen_question_preserved=True,current_question_closed=True),all_checks_passed=True,
    source_hashes={rel(p):sha(p) for p in (Path(__file__),source,PREFS,PARENT_PREFS,MARKET,PREV/'questions.json')}))
ignore=ROOT/'.gitignore';content=ignore.read_text(encoding='utf-8');line='!/'+rel(OUT)+'/**/*.py'
if line not in content.splitlines():ignore.write_text(content.rstrip()+'\n'+line+'\n',encoding='utf-8')
print('Saved exact Dec29 high rejection, v44 and closed question; detector unchanged.',flush=True)
