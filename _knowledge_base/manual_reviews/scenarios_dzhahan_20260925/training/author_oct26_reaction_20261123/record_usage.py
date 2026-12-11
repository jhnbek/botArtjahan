"""Add the author's conditional local role to a new source-preference version."""
from record_reply import *

assert not (OUT/'author_local_usage.json').exists()
qs=read(OUT/'questions.json'); q=qs['pending'][0]
reply=dict(id='A20261123_BTC_OCT26_LOCAL_ONLY_EXCELLENT_ENTRY',
    source='direct_user_question_reply', recorded_utc=datetime.now(timezone.utc).isoformat(),
    question_id=q['id'],question=q['question'],verbatim='Только локальный, при очень хорошей ТВХ',
    scope=dict(symbol='BTCUSDT',interval='D1',date='2025-10-26',kind='High',
        observed_price=115583.0,price_from_market_not_user_quote=True),
    local_reference_allowed=True,major_working_level_selected=False,
    entry_quality_requirement_verbatim='при очень хорошей ТВХ',
    numeric_or_machine_entry_quality_rule=None,automatic_entry_authorized=False,
    reaction_to_Nov4_preserved=True,neighbor_J0242_rejection_revoked=False)
save(OUT/'author_local_usage.json',reply)
q.update(status='resolved_local_only_excellent_entry',answer=reply['verbatim'],source='author_local_usage.json')
qs['resolved'].append(q);qs['pending']=[]
save(OUT/'questions.json',qs)
parent=T/'author_90422_rejection_20261123/source_preferences_v44.json'
prefs=read(parent)
market=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
bars=read(market)['bars'];bar=bars[369]
assert bar['open_time']=='2025-10-26T00:00:00Z' and bar['high']==115583.0
identity=dict(source_path=rel(market),source_sha256=sha(market),json_pointer='/bars/369',
    open_time_ms=bar['open_time_ms'],bar_open_UTC=bar['open_time'],actual_close_time_ms=bar['open_time_ms']+86400000,
    OHLC={k:bar[k] for k in ['open','high','low','close']},wick='high',observed_wick_price=bar['high'],price_identity_exact=True)
prefs['parent_binding']=dict(path=rel(parent),sha256=sha(parent))
prefs['version_note']='v45: exact High26Oct2025/115583 is a conditional local reference, only for a very good entry; retain the author-attributed reaction through4Nov. Different dated origin from115749/J0242; no numerical entry rule or automatic entry permission.'
for n in ['author_reply.json','author_local_usage.json']:
    p=OUT/n;data=read(p)
    prefs['sources'][data['id']]=dict(path=rel(p),sha256=sha(p),json_pointer='/verbatim',
        source_kind='direct_user_message_preserved_verbatim',quote=data['verbatim'])
prefs.setdefault('author_conditional_local_level_reviews',[]).append(dict(
    id='LOCAL115583_OCT26_CONDITIONAL_ENTRY_ONLY',source_id=reply['id'],symbol='BTCUSDT',interval='1d',
    price=115583.0,observed_origin_identity=identity,local_reference_allowed=True,
    major_working_level_selected=False,entry_quality_requirement_verbatim=reply['entry_quality_requirement_verbatim'],
    numeric_or_machine_entry_quality_rule=None,automatic_entry_authorized=False,
    raw_existence_relabelled=False,neighbor_J0242_rejection_revoked=False))
prefs.setdefault('author_directional_reaction_attribution_reviews',[]).append(dict(
    id='OCT26_LOCAL_LEVEL_REACTION_TO_NOV4',source_id=read(OUT/'author_reply.json')['id'],
    reviewed_origin=identity,reviewed_price=115583.0,independent_author_level_origin=True,
    working_selection=False,usage_role='conditional_local',
    author_reaction=dict(direction='down',start_date_UTC='2025-10-26',end_date_UTC='2025-11-04',end_wick='low'),
    no_general_reaction_cutoff_rule_inferred=True,context_annotation_is_not_a_numeric_detector=True,
    candidate_prices_or_dates_must_not_be_detector_conditions=True))
save(OUT/'source_preferences_v45.json',prefs)
print(json.dumps(dict(preferences='v45',local_only=True,automatic_entry_authorized=False,pending=[])))
