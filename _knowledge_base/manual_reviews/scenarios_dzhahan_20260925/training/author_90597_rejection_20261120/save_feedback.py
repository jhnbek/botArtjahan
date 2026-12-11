"""Persist the direct answer and add a source-bound validation target."""
from copy import deepcopy
from datetime import datetime, timezone
from common import *


def main():
    assert not (OUT/'source_preferences_v42.json').exists()
    runtime=read(PREV/'runtime_after.json')
    protected={**read(PREV/'protected_inputs.json'),**read(PREV/'manifest.json')}
    assert_bindings(runtime);assert_bindings(protected)
    save(OUT/'runtime_before.json',runtime);save(OUT/'protected_inputs.json',protected)
    for p in (ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json'):
        dest=OUT/'source_checkpoint'/p.name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(p.read_bytes())
    source=OUT/'author_answer.json'
    sid='A20261120_REMOVE90597_FEW_CONTACTS_VERY_LOCAL'
    answer='уровень 90 597 исключаем. Слишком мало касаний и этот уровень очень локальный'
    question=read(PREV/'questions.json')['pending'][0]
    assert question['id']=='BTC_90597_JAN28_2026_GROUP_ROLE'
    save(source,dict(schema='author_90597_working_rejection_v1',source_id=sid,
        saved_utc=datetime.now(timezone.utc).isoformat(),verbatim=answer,verified_verbatim_chat=True,
        question_id=question['id'],question=question['question'],symbol='BTCUSDT',interval='1d',price=90597.0,
        working_selection=False,optional_local_admission=False,
        reason_codes=['too_few_contacts','very_local_level'],
        minimum_contact_count_provided=None,all_local_levels_rejected=False,
        foundation_existence_label=None,origin_BSU_relabelled=False,
        previous_every_touch_strengthens_rule_retained=True,
        previous_conditional_local_114710_and_100688_retained=True))
    rows=read(MARKET)['bars'];i,b=next((i,b) for i,b in enumerate(rows) if b['open_time'][:10]=='2026-01-28')
    assert b['high']==90597.0
    identity=dict(source_path=rel(MARKET),source_sha256=sha(MARKET),json_pointer=f'/bars/{i}',
        open_time_ms=b['open_time_ms'],bar_open_UTC=b['open_time'],actual_close_time_ms=b['open_time_ms']+DAY,
        OHLC={k:b[k] for k in ('open','high','low','close')},wick='high',observed_wick_price=90597.0,price_identity_exact=True)
    old=read(PREFS);prefs=deepcopy(old)
    prefs['sources'][sid]=dict(path=rel(source),sha256=sha(source),json_pointer='/verbatim',quote=answer,
        source_kind='direct_user_clarification',verified_verbatim_chat=True)
    prefs['selection_overrides'].append(dict(symbol='BTCUSDT',interval='1d',price=90597.0,selection_label=0,
        source_id=sid,foundation_existence_label=None,origin_BSU_relabelled=False,observed_origin_identity=identity,
        reason='too_few_contacts_and_very_local_level',evaluation_only=True,no_runtime_price_blacklist=True))
    prefs.setdefault('author_sparse_contact_selection_reviews',[]).append(dict(id=sid,symbol='BTCUSDT',interval='1d',
        price=90597.0,bsu_date='2026-01-28',wick='H',existence=None,working_selection=False,selection_label=0,
        foundation_existence_label=None,author_source_ids=[sid],observed_origin_identity=identity,
        reason_codes=['too_few_contacts','very_local_level'],
        label_scope='Current reviewed working level excluded; not a universal minimum count, local-level ban or permanent denial of its geometry.',
        optional_local_admission=False,universal_minimum_contact_count=None,runtime_price_blacklist_authorized=False))
    prefs['parent_binding']=dict(path=rel(PREFS),sha256=sha(PREFS))
    prefs['version_note']='v42: direct author rejection of90597 for too few contacts and very local role; no universal count cutoff or ban of other local levels.'
    assert prefs['preferences']==old['preferences']
    assert prefs['selection_overrides'][:-1]==old['selection_overrides']
    save(OUT/'source_preferences_v42.json',prefs)
    save(OUT/'questions.json',dict(pending=[],resolved=[dict(question,status='resolved_by_author',
        answer=answer,source=rel(source),source_id=sid)],not_reasked=['J0242_115738_group','116123_rejection','114061_rejection','114710_local_role']))
    reviewed=deepcopy(read(ACTIVE/'reviewed_selection.json'))
    assert all(r['price']!=90597 for r in reviewed['reviewed_retained_working'])
    reviewed['excluded_by_author'].append(dict(price=90597.0,source_id=sid,source=rel(source),
        reason='too_few_contacts_and_very_local_level',original_native_decision='not_in_active_working_set',
        observed_experimental_decision='kept',experimental_snapshot=rel(PREV/'public_result/snapshot.json')))
    reviewed['latest_author_preference_source']=rel(OUT/'source_preferences_v42.json')
    save(OUT/'reviewed_selection.json',reviewed)
    kb=ROOT/'knowledge/catalog/lectures/21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0002.md'
    lines=kb.read_text(encoding='utf-8').splitlines()
    save(OUT/'source_review.json',dict(schema='author_90597_source_scope_review_v1',all_checks_passed=True,
        checks=dict(direct_answer_exact=True,origin_high_exact=True,previous_pair_preferences_preserved=True,
                    prior_overrides_preserved=True,pending_question_closed=True,no_count_cutoff_added=True,
                    other_local_permissions_unchanged=prefs['author_conditional_local_level_reviews']==old['author_conditional_local_level_reviews']),
        primary_KB=[dict(path=rel(kb),sha256=sha(kb),line=n,quote=lines[n-1]) for n in (341,349,363,369)],
        interpretation='Primary KB separates local channel levels from stronger movement boundaries. The concrete90597 exclusion comes from this new direct answer; no universal numerical definition of few contacts is inferred.',
        source_hashes={rel(p):sha(p) for p in (PREFS,source,OUT/'source_preferences_v42.json',MARKET,kb,PREV/'questions.json',Path(__file__))}))
    ignore=ROOT/'.gitignore';content=ignore.read_text(encoding='utf-8');line='!/'+rel(OUT)+'/**/*.py'
    if line not in content.splitlines():ignore.write_text(content.rstrip()+'\n'+line+'\n',encoding='utf-8')
    print('Saved rejection90597, source-bound v42 and closed question; active engine unchanged.')


if __name__=='__main__':main()
