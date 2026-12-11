"""Bounded saved-data J53 diagnosis; no native selector or PN recomputation."""
from pathlib import Path
import hashlib
import json
import math

OUT=Path(__file__).resolve().parent
T=OUT.parent.parent
ROOT=next(p for p in OUT.parents if (p/'AGENTS.md').exists())
BASE=T/'limit_group_quality_20261023/result'
TRIAL=T/'contact_62810_resume_20261026/priority_experiment/result'
CODE=TRIAL.parent/'candidate/engine'
MARKET=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
BINDINGS={}


def bind(path):
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    BINDINGS[path.relative_to(ROOT).as_posix()]=digest
    return digest


def read(path):
    bind(path)
    return json.loads(path.read_text(encoding='utf-8'))


def source(path,start,end):
    path=ROOT/path;bind(path)
    lines=path.read_text(encoding='utf-8').splitlines()
    return dict(path=path.relative_to(ROOT).as_posix(),line_start=start,line_end=end,
                text='\n'.join(lines[start-1:end]))


def main():
    bind(Path(__file__))
    baseline=read(BASE/'snapshot.json'); trial=read(TRIAL/'snapshot.json')
    oldraw=read(BASE/'preselection.json');raw=read(TRIAL/'preselection.json')
    market=read(MARKET);bars=market['bars'];offset=152
    pn=read(TRIAL/'historical_PN_context.json'); full=pn['full_history_resolution']
    byprice={r['price']:r for r in raw}; oldby={r['price']:r for r in oldraw}
    audit={r['price']:r for r in trial['selection_audit']};oldaudit={r['price']:r for r in baseline['selection_audit']}
    row=byprice[88560.1];profile=row['structure'];a=audit[88560.1];old=oldaudit[88560.1]
    journal=ROOT/'_knowledge_base/user_level_feedback.jsonl';bind(journal)
    j53=json.loads(journal.read_text(encoding='utf-8').splitlines()[52])
    registry=read(T/'author_correction_kb_alignment_20261007/levels/correction_registry.json')
    registry53=next(r for r in registry if r['id']=='LEVEL-J0053')
    v34=read(OUT.parent/'source_preferences_v34.json')
    c02=next(c for c in read(ROOT/'_knowledge_base/manual_reviews/price_consensus_20260923/review.json')['channels'] if c['id']=='C02')
    foreign=next(e for e in full['events'] if e['origin_price']==85007.7 and e['index']==161)
    parent=next(o for o in full['retained_origins'] if o['index']==131 and o['price']==85007.7)
    suppressed=next(e for e in foreign['suppressed_contacts'] if e['index']==162 and e['kind']=='H')
    episode=a['reaction_episodes'][0];atr=profile['atr_at_bsu'];price=row['price']
    path=[];previous=price;distance_path=0
    for i in range(episode['index'],episode['end_index']+1):
        close=bars[i]['close'];step=previous-close;distance_path+=abs(step)
        path.append(dict(index=i,date=bars[i]['open_time'][:10],OHLC={k:bars[i][k] for k in ('open','high','low','close')},
            signed_down_step=step,signed_down_step_ATR=step/atr,
            cumulative_down_displacement_ATR=(price-close)/atr,path_ATR=distance_path/atr))
        previous=close
    contacts=[dict(global_index=e['index']+offset,date=e['time'][:10],kind=e['kind'],price=e['price'],
        role=e['role'],reaction_atr=e['reaction_atr'],known_global_index=e['known_index']+offset,
        reaction_confirmed_global_index=(e['reaction_confirmed_index']+offset if e['reaction_confirmed_index'] is not None else None))
        for e in profile['events'] if e.get('confirms_level')]
    channels={tuple(c[k] for k in ('lower','upper','start_index','end_index'))
        for r in raw for c in r['structure'].get('channels',[])}
    containing=[c for c in channels if c[0]<price<c[1] and c[2]<=row['bsu_index']<=c[3]]
    # Association inventory only: exact (global index, kind, observed wick quote).
    # Full retained PN parents are structural evidence, not author working labels.
    owners={}
    for e in full['events']:
        if e.get('origin_index',offset)>=offset:continue
        for c in e.get('suppressed_contacts',[]):
            if c['index']>=offset:
                owners.setdefault((c['index'],c['kind'],c['price']),[]).append(e)
    overlap=[]
    for r in raw:
        matches=[]
        for e in r['structure'].get('events',[]):
            if not e.get('confirms_level'):continue
            key=(e['index']+offset,e['kind'],e['price'])
            for owner in owners.get(key,[]):
                matches.append(dict(contact_index=key[0],contact_kind=key[1],contact_price=key[2],
                    parent_index=owner['origin_index'],parent_price=owner['origin_price'],
                    parent_known_index=owner['origin_known_index'],role=owner['role'],
                    event_indices=owner['indices'],known_index=owner['known_index']))
        if matches:overlap.append(dict(price=r['price'],technical_origin_index=r['bsu_index']+offset,
            selected_in_trial=audit[r['price']]['decision']=='kept',matches=matches))
    prior_own_chop=[e['index']+offset for e in profile['events'] if e['role']=='chop' and e['index']+offset>=162]
    controls=[]
    for p in (90025.0,104203.9,107432.6,117896.7,100688.0,71805.2):
        r=byprice[p];q=audit[p]
        controls.append(dict(price=p,technical_origin_index=r['bsu_index']+offset,
            selected=q['decision']=='kept',original_foundation_valid=q['origin_evidence']['original_foundation_valid'],
            confirmed_PN_route=q['origin_evidence']['confirmed_PN_research_route'],
            reaction_episodes=[dict(index=x['index'],end_index=x['end_index'],basis=x['best']['stopping_context']['basis'],
                distance_ATR=x['best']['distance_atr']) for x in q['reaction_episodes']],
            full_foreign_overlap=next((x['matches'] for x in overlap if x['price']==p),[])))
    primary=[source('knowledge/catalog/lectures/21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0002.md',337,381),
        source('knowledge/catalog/lectures/59bd9099ece6a803e2f1460c815f6c98c1efb10611fa54e0dbfb7dd89a368ed4/source_unit-0002.md',267,287),
        source('knowledge/catalog/lectures/70ed711006c5d8f5a994be9450227b5e47ba37417760d0a24e7be5c841b35777/source_unit-0001.md',559,633)]
    direct_sep18=read(T/'foreign_contact_scope_20261014/author_instruction.json')
    direct_100688=read(T/'local_level_revision_20261020/author_reply.json')
    code_refs=[]
    for f,first,last,note in [
        ('historical_PN_context.py',16,44,'Parent projection explicitly excludes origins before the configured working window.'),
        ('historical_PN_context.py',58,79,'External reversal scanner differs from full PN ledger; local PN roles are rescanned using only projected parents.'),
        ('level_selection.py',204,297,'Ordinary departure begins at contact quote; positive same-bar recovery and later closes count subject to existing own-entry/attribution guards.'),
        ('level_evidence_strength.py',183,222,'Original valid from independent structural group OR ordinary origin reaction; PN bar tag is not confirmed PN lineage proof.'),
        ('level_selection.py',510,560,'Weak interior considers stronger boundary channels containing scored reaction start; none contains Apr2 at this price.'),
        ('level_selection.py',566,604,'Working-score tie-break replaces only structural score component; this changes representative, not raw quality.'),
        ('origin_salience.py',81,105,'Mirror-only guard skips original_foundation_valid; J53 is not mirror-only under current evidence.'),
        ('channel_reaction_evidence.py',28,42,'Downstream exception check needs an already recorded internal channel.')]:
        bind(CODE/f);code_refs.append(dict(path=(CODE/f).relative_to(ROOT).as_posix(),line_start=first,line_end=last,meaning=note))
    checks=dict(
        exact_journal_and_registry_match=j53['price']==price and j53['bsu']['index']==162 and registry53['target']['bsu']==j53['bsu'],
        exact_v34_guard_present=any(x['id']=='J0053_APR02_88560_WORKING_REJECTION_RESTORED' and x['working_selection'] is False for x in v34['author_scoped_origin_selection_reviews']),
        target_raw_profile_byte_semantics_unchanged=row==oldby[price],
        target_score_and_reaction_unchanged=a['strength_score']==old['strength_score'] and a['reaction_episodes']==old['reaction_episodes'],
        only_representation_admission_exposes_J53=old['reasons']==['same_area_qualified_origin'] and old['representative_price']==88539.9 and a['decision']=='kept',
        later_contacts_no_fast_strong_episode=len(a['reaction_episodes'])==1 and max(c['reaction_atr'] for c in contacts[1:])<1,
        actual_path_reproduces_native_distance=math.isclose(path[-1]['cumulative_down_displacement_ATR'],episode['best']['distance_atr'],abs_tol=1e-12),
        nativePN_range_criterion_met=(bars[162]['high']-bars[162]['low'])/atr>=1.8,
        PN_type_not_confirmed_origin_route=not a['origin_evidence']['confirmed_PN_research_route'],
        full_parent_retained_and_known_before_pattern=parent['known_index']==132<161 and parent['known_at_ms']==bars[132]['open_time_ms']+86400000,
        exact_suppressed_HighApr2_matches=suppressed['price']==bars[162]['high']==price and suppressed['kind']=='H',
        LP2_pattern_verified_OHLC=bars[160]['high']<parent['price'] and bars[161]['open']<parent['price']<bars[161]['close'] and bars[162]['close']<parent['price']<bars[162]['open'],
        event_available_only_after_return_close=foreign['known_index']==162 and foreign['known_at_ms']==bars[162]['open_time_ms']+86400000,
        missing_local_parent_is_explicit_window_policy=parent['index']<offset and not any(x['price']==parent['price'] for x in pn['retained_origins']) and pn['diagnostics']['outside_origins_not_added_as_local_vetoes'],
        no_projected_LP2_owner_association=not any(e.get('origin_price')==parent['price'] and 10 in e.get('indices',[]) for e in pn['events']),
        no_current_channel_interior_witness=not containing,
        own_chop_reset_does_not_change_Apr2_path=min(prior_own_chop)>episode['end_index'],
        selected_positive_controls_preserved=all(x['selected'] for x in controls))
    result=dict(schema='J53_exact_origin_quality_and_projection_review_v1',all_checks_passed=all(checks.values()),checks=checks,
        source_hashes=BINDINGS,source_scope='Exact J53 + saved BASE/priority artifacts + three primary contexts; bounded read-only review, not exhaustive author corpus or full native replay.',
        original_feedback=dict(journal_line=53,record=j53,registry_id='LEVEL-J0053',new_author_label=False),
        selection=dict(base_decision=old['decision'],base_reason=old['reasons'],base_representative=old['representative_price'],
            trial_decision=a['decision'],working_score=a['strength_score'],old_raw_structural_score=profile['strength_score'],
            competitor88539=dict(working_score=audit[88539.9]['strength_score'],raw_structural_score=byprice[88539.9]['structure']['strength_score']),
            missing_quality='No independent causal owner/working-quality certificate for the sole Apr2 return-bar reaction; original_valid is not a complete working-quality guarantee.'),
        own_contacts=contacts,scored_reaction=episode,reaction_path=path,
        decomposition=dict(author_prior_ATR=atr,range_ATR=(bars[162]['high']-bars[162]['low'])/atr,
            upper_wick_to_body_ATR=(price-max(bars[162]['open'],bars[162]['close']))/atr,
            same_bar_quote_to_close_ATR=(price-bars[162]['close'])/atr,
            later_net_close_movement_ATR=(bars[162]['close']-bars[168]['close'])/atr,
            source_LP_level_to_tail_ATR=(price-parent['price'])/atr,
            source_long_tail_exception_numerically_possible=True,long_tail_does_not_prove_strong_working_quality=True),
        full_foreign_event=foreign,full_retained_parent=parent,
        projection=dict(window_offset=offset,subject_local_index=10,parent_would_be_negative_local_index=-21,
            cause='Explicit parent-origin window gate, followed by local rescan; not kind mismatch, missing full proof, or orphan owner.',
            external_origin_events_is_not_fullPN_union=True,complete_parent_association_in_full_ledger=True,
            safe_transport='Retain full/global owner identity and local contact coordinates separately; never reinterpret negative parent index as a local bar.',
            adding_current_foreign_constraints_is_policy_expansion=True),
        native_channels=dict(containing_scored_Apr2_reaction=containing,own_channels=profile['channels'],
            own_channel_is_retrospective_geometry_not_precontact_working_proof=True),
        author_C02_context=dict(record=c02,upper_is_below_J53=True,
            scope='Apr2 high protrudes above this annotated channel; it is not literally an interior price. Do not rename C02 as an enclosing 88560 channel.'),
        association_inventory=dict(raw_profiles=len(raw),profiles_with_pre_window_fullPN_exact_endpoint_overlap=len(overlap),
            selected_profiles_with_overlap=sum(x['selected_in_trial'] for x in overlap),rows=overlap,
            score_or_label_change_claimed=False,retained_parent_is_not_author_selected=True),
        controls=controls,primary_contexts=primary,code_refs=code_refs,
        proposed_next_step=dict(status='bounded diagnostic association proposal, no automatic veto authorized',
            first='Expose full retained prewindow PN event-owner associations at exact current H/L endpoints with original proof clocks and current owner validation; keep ordinary contact geometry and level existence separate.',
            second='For recovered/original tail coordinates, distinguish initial foreign LP recovery from independently evidenced later own stopping/holding/mirror reinforcement before reusing initial recovery as working strength. Existence exceptions stay available.',
            narrow_test='LP2 return-bar at an independently known parent, own scored start equals exact suppressed endpoint, no earlier independent own formation: audit causal path attribution; do not blanket-delete every LP2 tail.',
            not_yet_safe='J53 long-tail existence exception is applicable and later touches exist. Primary text supplies no universal scalar rule that removes this entire reaction; a causal attribution/quality contract remains engineering work.',
            required_controls=['Sep18/117896 ordinary confirmation despite foreign LP117374 must survive.',
                '100688 long-tail level explicitly retained as local; long-tail existence must not disappear.',
                'Own LP2/81787 protection and delayed mirror/71805 confirmations retain roles and clocks.',
                'Late independent hold/104203 and group90025 survive; no mandatory single PN bar or continuous hold.',
                'All prewindow owners, orphan/manual guards and source-specific kind identity must be checked; never transfer parent selection labels.'],
            historical_AVAILABILITY='Full current retained PN provenance and saved prefix checks do not establish earliest full-engine working discovery.',
            new_question_needed_now=False,question_reason='J53 working rejection is already explicit. The next task is causal context transport/attribution, not asking again whether Apr2 is weak.'),
        native_code_changed=False,selector_or_PN_recomputed=False,automatic_fix_proven=False,candidate_promotion_allowed=False)
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(checks=len(checks),all_checks_passed=result['all_checks_passed'],overlap_profiles=len(overlap),selected_overlap=sum(x['selected_in_trial'] for x in overlap),
        report_sha256=hashlib.sha256((OUT/'report.json').read_bytes()).hexdigest()),ensure_ascii=False))
    if not result['all_checks_passed']:raise AssertionError([k for k,v in checks.items() if not v])


if __name__=='__main__':main()
