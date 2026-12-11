"""Bind the author's accumulation explanation without inventing a binary label."""
from pathlib import Path
from copy import deepcopy
import json,hashlib
OUT=Path(__file__).resolve().parent;T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE=T/'separated_holding_rule_20261022'
PARENT=BASE/'source_preferences_v30.json'
PREFS=OUT/'source_preferences_v31.json'
MARKET=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def rel(p):return Path(p).relative_to(ROOT).as_posix()
def write(p,obj):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def identity(bars,date,wick):
    hits=[(i,b) for i,b in enumerate(bars) if b['open_time'].startswith(date)]
    assert len(hits)==1
    i,b=hits[0]
    return dict(source_path=rel(MARKET),source_sha256=sha(MARKET),json_pointer=f'/bars/{i}',
        index=i,open_time_ms=b['open_time_ms'],bar_open_UTC=b['open_time'],
        actual_close_time_ms=b['open_time_ms']+86400000,OHLC={k:b[k] for k in ('open','high','low','close')},
        wick=wick,observed_wick_price=b[wick],price_identity_exact=True)
def main():
    for p in (ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json'):
        q=OUT/'source_checkpoint'/p.name
        if not q.exists():q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(p.read_bytes())
    for name in ('active_inputs_before.json','runtime_before.json'):
        data=read(BASE/name);assert all(sha(ROOT/p)==h for p,h in data.items())
        if name=='active_inputs_before.json':
            for p in [PARENT,*(BASE/'candidate_typed').rglob('*.py'),*(BASE/'result_typed').glob('*.json')]:data[rel(p)]=sha(p)
        write(OUT/name,data)
    author=dict(verbatim='6 августа 2026: не каждый уровень это начало силього движения. Сильное движение может начать и между уровнями. Здесь шло накопление энергии между уровнями 65 770 и 62 240.',
        question_id='BTC_64137_AUG6_AUG19_WORKING_ORIGIN',source_kind='direct_user_reply',
        author_assertions=dict(a_level_need_not_start_a_strong_move=True,
            strong_move_can_start_between_levels=True,accumulation_between_named_levels=True,
            lower=62240.,upper=65770.,named_date_UTC='2026-08-06'),
        interpretation_limits=dict(no_explicit_binary_working_selection_answer=True,
            no_automatic_reaction_credit_from_wick_coincidence=True,
            no_blanket_rejection_of_inside_channel_levels=True,
            no_claim_entire_move_belongs_to_channel_boundary=True,
            no_new_numeric_threshold=True,no_runtime_manual_price_override=True,
            mandatory_uninterrupted_holding_remains_revoked=True))
    write(OUT/'author_reply.json',author)
    bars=read(MARKET)['bars'];origin=identity(bars,'2026-08-06','low');reaction=identity(bars,'2026-08-19','low')
    assert origin['index']==653 and origin['observed_wick_price']==64137.1
    assert reaction['index']==666 and reaction['observed_wick_price']==64136.
    sid='A20261022_AUG6_CHANNEL_ACCUMULATION_NOT_AUTOMATIC_WICK_CAUSE'
    parent=read(PARENT);prefs=deepcopy(parent)
    prefs['sources'][sid]=dict(path=rel(OUT/'author_reply.json'),sha256=sha(OUT/'author_reply.json'),
        source_kind='direct_user_reply',json_pointer='/verbatim',quote=author['verbatim'],verified_verbatim_chat=True)
    prefs['parent_binding']=dict(path=rel(PARENT),sha256=sha(PARENT))
    prefs['version_note']='v31: Aug6 reply explains accumulation between62240/65770 and movement beginning between levels; no new binary origin or working-selection label.'
    entry=dict(id=sid+'_CONTEXT',source_id=sid,reviewed_origin=origin,reviewed_price=64137.1,
        prior_question_reaction= reaction,
        independent_author_level_origin=None,working_selection=None,existence=None,
        exact_working_selection_evaluation_eligible=False,
        author_context=deepcopy(author['author_assertions']),
        scope='context_and_reaction_attribution_only_no_exact_negative_or_positive',
        interpretation_limits=deepcopy(author['interpretation_limits']),
        context_annotation_is_not_a_numeric_detector=True,candidate_prices_or_dates_must_not_be_detector_conditions=True)
    prefs['author_directional_reaction_attribution_reviews'].append(entry)
    assert prefs['author_directional_reaction_attribution_reviews'][:-1]==parent['author_directional_reaction_attribution_reviews']
    allowed={'sources','parent_binding','version_note','author_directional_reaction_attribution_reviews'}
    assert all(prefs[k]==v for k,v in parent.items() if k not in allowed)
    assert all(prefs['sources'][k]==v for k,v in parent['sources'].items())
    write(PREFS,prefs)
    questions=read(BASE/'questions.json');assert questions['pending_count']==1
    q=questions['questions'][0];assert q['id']==author['question_id']
    q.update(status='answered_context_and_attribution_no_binary_label',answer=author['verbatim'],
        answer_source=rel(OUT/'author_reply.json'),author_selection_label=None,
        label_changed=False,repeat_same_cause_question_needed=False)
    questions.update(pending_count=0,new_question_asked_this_stage=False,supersedes=rel(BASE/'questions.json'))
    write(OUT/'questions.json',questions)
    checks=dict(verbatim_reply_saved=True,exact_OHLC_identities_verified=True,
        all_v30_existing_fields_preserved=True,all_prior_sources_preserved=True,
        no_new_binary_selection_or_existence_label=True,one_context_record_added=True,
        accumulation_not_automatic_causal_assignment=True,no_blanket_inside_channel_veto=True,
        named_boundaries_recorded_without_runtime_override=True,question_answered_without_repeat=True)
    write(OUT/'registration.json',dict(checks=checks,all_checks_passed=all(checks.values()),
        source_hashes={rel(p):sha(p) for p in [Path(__file__),PARENT,PREFS,MARKET,OUT/'author_reply.json',OUT/'questions.json']},
        identities=dict(reviewed_origin=origin,prior_question_reaction=reaction),
        automatic_general_attribution_fix_complete=False))
    print(dict(preferences='v31',pending_questions=0,new_binary_labels=0))
if __name__=='__main__':main()
