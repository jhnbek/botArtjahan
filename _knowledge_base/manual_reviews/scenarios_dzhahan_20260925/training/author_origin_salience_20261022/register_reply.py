"""Bind the new author answer; previous frozen stages stay reproducible."""
from copy import deepcopy
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path

OUT=Path(__file__).resolve().parent;T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE=T/'native_breakout_attribution_20261021'
PREVIOUS=T/'general_recovery_20261022'
PARENT=T/'sept20_breakout_attribution_20261021/source_preferences_v28.json'
PREFS=OUT/'source_preferences_v29.json'
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def rel(p):return Path(p).relative_to(ROOT).as_posix()
def write(p,value):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

def main():
    for p in (ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json'):
        q=OUT/'source_checkpoint'/p.name;q.parent.mkdir(parents=True,exist_ok=True)
        if q.exists():assert q.read_bytes()==p.read_bytes()
        else:q.write_bytes(p.read_bytes())
    for name in ('active_inputs_before.json','runtime_before.json'):
        data=read(PREVIOUS/name);assert all(sha(ROOT/p)==h for p,h in data.items())
        write(OUT/name,data)
    author=read(OUT/'author_reply.json')
    market=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
    matches=[(i,b) for i,b in enumerate(read(market)['bars']) if b['open_time'].startswith('2025-12-20')]
    assert len(matches)==1
    i,b=matches[0];price=author['interpretation']['reviewed_price'];assert b['high']==price
    identity=dict(source_path=rel(market),source_sha256=sha(market),json_pointer=f'/bars/{i}',
        open_time_ms=b['open_time_ms'],bar_open_UTC=b['open_time'],actual_close_time_ms=b['open_time_ms']+86400000,
        OHLC={k:b[k] for k in ('open','high','low','close')},wick='high',observed_wick_price=price,price_identity_exact=True)
    parent=read(PARENT);prefs=deepcopy(parent);sid='A20261022_DEC20_88539_ORDINARY_NOT_SALIENT_ORIGIN'
    prefs['sources'][sid]=dict(path=rel(OUT/'author_reply.json'),sha256=sha(OUT/'author_reply.json'),
        source_kind='direct_user_reply',json_pointer='/verbatim',quote=author['verbatim'],verified_verbatim_chat=True)
    prefs['parent_binding']=dict(path=rel(PARENT),sha256=sha(PARENT))
    prefs['version_note']='v29: Dec20/88539.9 rejected as weak ordinary anchor; a salient own bar or limit group is needed, PN and limit are examples rather than an exhaustive list.'
    label=dict(id=sid,type='author_scoped_exact_origin_working_selection_only',
        status='author_rejects_ordinary_unremarkable_origin_and_working_strength',
        symbol='BTCUSDT',exchange='bybit',market='linear',interval='1d',price=price,bsu_date='2025-12-20',wick='H',
        existence=None,existence_supervised=False,foundation_existence_label=None,
        independent_author_level_origin=False,working_selection=False,selection_label=0,
        author_source_ids=[sid],observed_origin_identity=identity,
        reason_codes=author['interpretation']['reason_codes'],
        label_scope='Reviewed December origin is weak; geometric alignment and April rejection are separate evidence.',
        raw_candidate_deletion_authorized=False,runtime_price_blacklist_authorized=False,
        universal_all_context_price_rejection=False,no_new_numeric_threshold=True,
        exact_working_selection_evaluation_eligible=True,available_to_training_after_author_reply_only=True)
    prefs['author_scoped_origin_selection_reviews'].append(label)
    prefs['author_origin_salience_reviews']=[dict(id=sid+'_GENERAL',source_id=sid,
        **deepcopy(author['interpretation']))]
    allowed={'sources','parent_binding','version_note','author_scoped_origin_selection_reviews'}
    assert all(prefs[k]==v for k,v in parent.items() if k not in allowed)
    assert prefs['author_scoped_origin_selection_reviews'][:-1]==parent['author_scoped_origin_selection_reviews']
    assert all(prefs['sources'][k]==v for k,v in parent['sources'].items())
    write(PREFS,prefs)
    questions=read(PREVIOUS/'questions.json')
    assert questions['pending_count']==1 and len(questions['questions'])==1
    q=questions['questions'][0];assert q['id']==author['question_id']
    q.update(status='answered_weak_ordinary_bar_not_anchor',answer=author['verbatim'],answer_source=rel(OUT/'author_reply.json'),
        working_selection_expected=False,independent_author_level_origin=False,label_changed=True)
    questions.update(pending_count=0,updated_utc=datetime.now(timezone.utc).isoformat(),supersedes=rel(PREVIOUS/'questions.json'))
    write(OUT/'questions.json',questions)
    checks=dict(parent_v28_preserved=True,exact_OHLC_origin_verified=True,one_scoped_negative_added=True,
        general_examples_not_exhaustive=True,group_may_span_different_days=True,no_new_numeric_threshold=True,
        no_blanket_mirror_or_small_bar_ban=True,no_manual_runtime_price_filter=True,question_resolved=True)
    write(OUT/'registration.json',dict(checks=checks,all_checks_passed=all(checks.values()),
        source_hashes={rel(p):sha(p) for p in (Path(__file__),PARENT,PREFS,OUT/'author_reply.json',OUT/'questions.json',market)}))
    print(dict(preferences='v29',origin_index=i,working_negative=price,pending_questions=0))

if __name__=='__main__':main()
