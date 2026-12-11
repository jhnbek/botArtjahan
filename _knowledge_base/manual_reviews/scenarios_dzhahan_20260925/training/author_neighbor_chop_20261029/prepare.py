"""Record the exact neighbour answer and 63770 working rejection, without date substitution."""
from pathlib import Path
from datetime import datetime, timezone
import copy
import hashlib
import json

OUT=Path(__file__).resolve().parent
T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
PREVIOUS=T/'author_neighbor_rejections_20261028'
BASE=T/'foundation_quality_20261027'
MARKET=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
rel=lambda p:p.relative_to(ROOT).as_posix()


def save(p,v):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


def main():
    assert not (OUT/'author_reply.json').exists()
    for name in ['AGENTS.md','TRAINING_HANDOFF.md','TRAINING_STATE.json','NEXT_MODEL_TASKS.json']:
        source=ROOT/name if name.endswith('.md') else T/name
        target=OUT/'source_checkpoint'/name
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(source.read_bytes())
    guards=read(PREVIOUS/'protected_inputs.json');guards.update(read(PREVIOUS/'manifest.json'))
    runtime=read(PREVIOUS/'runtime_before.json')
    for group in [guards,runtime]:
        assert all(sha(ROOT/p)==h for p,h in group.items())
    save(OUT/'protected_inputs.json',guards);save(OUT/'runtime_before.json',runtime)
    source_id='A20261029_88560_NEIGHBOR90025_63770_REPEATED_CHOP'
    answer=dict(id=source_id,date='2026-10-29',source='direct_user_message_in_current_conversation',
        verified_verbatim_chat=True,
        verbatim='По 88\u202f560,1  близость толкьо к 90 025\n\nуровень 63 770 я бы не учитывал. '
                 'Очень сильно пилят с  4 июня по 17 августа 2025 ,т.е. нету реакции от уровня ',
        question_source=rel(PREVIOUS/'questions.json'),question_source_sha256=sha(PREVIOUS/'questions.json'),
        neighbour_resolution=dict(excluded_price=88560.1,retained_comparison_price=90025.0,
                 compare_only_this_neighbour=True,comparison_to_85211_confirmed=False),
        working_exclusion=dict(price=63770.0,working_selection=False,
            reason_codes=['strong_repeated_chop','no_reaction'],
            geometric_existence_rejected=False,ordinary_contact_labels_changed=False,
            technical_origin_date_from_question='2026-08-02',technical_origin_wick='H'),
        author_written_period=dict(start='2025-06-04',end='2025-08-17'),
        year_clarification_pending=True,new_spacing_threshold_supplied=False,
        new_ATR_formula_or_reference_date_supplied=False)
    save(OUT/'author_reply.json',answer)
    bars=read(MARKET)['bars']
    observations=[]
    for year in [2025,2026]:
        selected=[b for b in bars if f'{year}-06-04'<=
                  datetime.fromtimestamp(b['open_time_ms']/1000,timezone.utc).date().isoformat()
                  <=f'{year}-08-17']
        observations.append(dict(year=year,count=len(selected),minimum=min(b['low'] for b in selected),
            maximum=max(b['high'] for b in selected),bars_spanning_63770=sum(
                b['low']<=63770<=b['high'] for b in selected)))
    save(OUT/'period_check.json',dict(observations=observations,
        interpretation='2026 matches the shown chart; awaiting explicit year correction. Working rejection is already clear.',
        assumed_year_not_used_as_author_training_fact=True,
        source_hashes={rel(MARKET):sha(MARKET),rel(OUT/'author_reply.json'):sha(OUT/'author_reply.json')}))
    prefs=read(PREVIOUS/'source_preferences_v35.json')
    prefs['parent_binding']=dict(path=rel(PREVIOUS/'source_preferences_v35.json'),sha256=sha(PREVIOUS/'source_preferences_v35.json'))
    prefs['version_note']='v36: exact63770 working exclusion for repeated chop/no reaction;88560 neighbour90025 resolved. Context year pending; no general thresholds inferred.'
    prefs['sources'][source_id]=dict(path=rel(OUT/'author_reply.json'),sha256=sha(OUT/'author_reply.json'),
        json_pointer='/verbatim',quote=answer['verbatim'],verified_verbatim_chat=True,source_kind='direct_user_reply')
    j53=next(v for v in prefs['author_scoped_origin_selection_reviews'] if v['id']=='J0053_APR02_88560_WORKING_REJECTION_RESTORED')
    j53.update(exact_rival_price=90025.0,neighbour_identity_source_id=source_id)
    j53['author_source_ids'].append(source_id)
    prior=next(v for v in prefs['author_scoped_origin_selection_reviews'] if v['id']=='A20261028_J46_JUL25_114710_WORKING_PROXIMITY_REJECTION')
    target=copy.deepcopy(prior)
    i=next(i for i,b in enumerate(bars) if datetime.fromtimestamp(b['open_time_ms']/1000,timezone.utc).date().isoformat()=='2026-08-02')
    b=bars[i];assert b['high']==63770
    target.update(id='A20261029_63770_AUG02_REPEATED_CHOP_WORKING_REJECTION',
        status='direct_author_working_exclusion_repeated_chop_no_reaction',price=63770.0,
        bsu_date='2026-08-02',wick='H',author_source_ids=[source_id],latest_author_source_id=source_id,
        reason_codes=['strong_repeated_chop','no_reaction'],
        label_scope='Reject the reviewed current63770 group from working selection. No geometric or contact rejection. '
                    'User-written2025 interval requires clarification; not silently changed to2026.',
        observed_origin_identity=dict(source_path=rel(MARKET),source_sha256=sha(MARKET),
            json_pointer=f'/bars/{i}',open_time_ms=b['open_time_ms'],bar_open_UTC='2026-08-02T00:00:00Z',
            actual_close_time_ms=b['open_time_ms']+86400000,OHLC={k:b[k] for k in ['open','high','low','close']},
            wick='high',observed_wick_price=63770.0,price_identity_exact=True),
        new_author_label=True,year_clarification_pending=True)
    for k in ['source_record_id','original_feedback_recorded_at','original_review_mode',
              'prior_typed_scope_resolved_by_direct_reply','exact_rival_price']:
        target.pop(k,None)
    prefs['author_scoped_origin_selection_reviews'].append(target)
    prefs['v36_extension']=dict(added_working_exclusion=target['id'],neighbour88560_resolved=90025.0,
        previous_constraints_preserved=True,raw_existence_labels_unchanged=True,
        unconfirmed_context_year_not_applied=True,algorithm_changed=False)
    save(OUT/'source_preferences_v36.json',prefs)
    print('v36 saved:63770 exclusion and88560/90025 relation; date ambiguity isolated.')


if __name__=='__main__':main()
