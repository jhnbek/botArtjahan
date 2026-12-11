"""Read-only April/December residual attribution audit; no selector experiment."""
from copy import deepcopy
import hashlib
import importlib.util
import json
from math import isclose
from pathlib import Path
import re
import sys

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
T = OUT.parent.parent
ROOT = next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
sys.path.insert(0,str(ROOT))
BASE = T/'weak_68839_continuation_20261020'
HASHES = {}
DAY = 86400000


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def bind(p,expected=None):
    p=Path(p)
    if not p.is_absolute():p=ROOT/p
    digest=sha(p)
    if expected is not None and expected!=digest:raise ValueError('source hash mismatch: '+str(p))
    HASHES[p.relative_to(ROOT).as_posix()]=digest
    return p


def read(p):
    return json.loads(bind(p).read_text(encoding='utf-8-sig'))


def module(p,name):
    spec=importlib.util.spec_from_file_location(name,bind(p))
    m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m)
    return m


def main():
    bind(Path(__file__))
    from knowledge_bot.paranormal_scale import prior_author_atr_observation
    bind(ROOT/'knowledge_bot/paranormal_scale.py')
    bind(ROOT/'knowledge_bot/scenario_author_atr.py')
    prefs=read(T/'sept20_breakout_attribution_20261021/source_preferences_v28.json')
    snap=read(BASE/'result/snapshot.json')
    raw=read(BASE/'result/preselection.json')
    market=read(T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')
    bars=[b for b in market['bars'] if b['open_time_ms']+DAY<=snap['as_of_ms']]
    audit={r['price']:r for r in snap['selection_audit']}
    target=audit[83774.3]
    target_raw=next(r for r in raw if r['price']==target['price'])
    offset=target['bsu_index']-target_raw['bsu_index']
    prior=read(T/'december_reaction_resume_20261020/geometry/review.json')
    source_scope=read(T/'december_reaction_resume_20261020/source_scope/review.json')
    kb=read(T/'strength_resume_20261020/kb_review.json')
    foundations=read(T/'causal_strength_resume_20261020/foundation_audit.json')
    partial=read(T/'directional_reaction_resume_20261020/causal_replay/report.json')
    wide=read(T/'december_reaction_resume_20261020/replay/report.json')
    boundaries=read(T/'december_reaction_resume_20261020/boundary_scan/ledger.json')
    baseline_new=read(T/'sept20_breakout_attribution_20261021/shadow/replay_report.json')
    new_chain=read(T/'sept20_breakout_attribution_20261021/chain_observer/ledger.json')
    replies={}
    for name,path in (
        ('Apr6',T/'author_local_strength_20261019/author_reply.json'),
        ('Dec1',T/'confirmed_limit_strength_20261019/author_reply.json'),
        ('Apr20',T/'breakout_strength_attribution_20261020/author_reply.json'),
        ('Sep18',T/'foreign_contact_scope_20261014/author_instruction.json')):
        replies[name]=read(path)
        expected=prior['source_hashes'].get(path.relative_to(ROOT).as_posix())
        if expected:bind(path,expected)
    primary=[]
    seen=set()
    for item in kb['primary_contexts']+source_scope['primary_contexts']:
        key=(item['path'],item['line_start'],item['line_end'])
        if key in seen:continue
        seen.add(key)
        p=bind(item['path'],item['sha256'])
        primary.append(dict(path=item['path'],start_line=item['line_start'],end_line=item['line_end'],
            exact_context='\n'.join(p.read_text(encoding='utf-8-sig').splitlines()[item['line_start']-1:item['line_end']]),
            supports=item['supports'],limit=item.get('does_not_establish',item.get('limit'))))
    helper=module(T/'breakout_strength_attribution_20261020/proposal/causal_breakout_observer.py','_april_remaining_partition')
    chain=module(T/'sept20_breakout_attribution_20261021/chain_observer/observer.py','_april_remaining_chain')
    selection_source=bind(BASE/'candidate/engine/level_selection.py').read_text(encoding='utf-8')
    discovery_source=bind(BASE/'candidate/engine/level_discovery.py').read_text(encoding='utf-8')
    detector_source=bind(BASE/'candidate/engine/detector_prototype.py').read_text(encoding='utf-8')
    proximity=float(re.search(r'^BREAKOUT_CLOSE_NEAR_LEVEL_ATR = ([0-9.]+)',detector_source,re.M)[1])
    penalty=float(re.search(r'working_interaction_chop_penalty: float = ([0-9.]+)',discovery_source)[1])
    evidence=target['origin_evidence']
    score_parts=dict(top_two_episode_quality=sum(sorted((e['best']['quality'] for e in target['reaction_episodes']),reverse=True)[:2]),
        episode_count_bonus=.4*min(len(target['reaction_episodes']),4),
        precise_contact_bonus=.35*min(target_raw['structure']['precise_contact_count'],4),
        mirror_geometry_bonus=1.0 if target_raw['structure']['mirror_pair'] else 0.,
        other_held_round_HTF_inflection_bonuses=0.,
        own_evidence_bonus=evidence['strength_bonus'],type_confluence_bonus=target['type_confluence']['strength_bonus'],
        interaction_chop_penalty=-penalty*target['interaction_chopping']['fraction'])
    episodes=[]
    for episode in target['reaction_episodes']:
        i=episode['best']['index'];end=episode['best']['known_index']
        atr=prior_author_atr_observation(bars,i,interval_ms=DAY)['value']
        pn=i-2;pn_atr=prior_author_atr_observation(bars,pn,interval_ms=DAY)['value']
        pn_range=(bars[pn]['high']-bars[pn]['low'])/pn_atr
        selected_boundary=(next(x for x in boundaries if x['observed_prefix_end_index']==i)['boundaries'][0])
        old_partition=next(d for d in wide['applied_path_diagnostics'] if d['price']==target['price']
            and d['contact_index']==i and d['evaluated_through_index']==end)
        prior_proofs=(prior['December']['saved_proof_inventory'] if i==405 else
            [dict(proof=p,relation_to_contact=('known_before_contact' if p['known_index']<i else 'contact_completes_proof'))
             for p in foundations['four_controls'][0]['proof_timeline'] if p['known_index']<=i])
        episodes.append(dict(contact_index=i,contact_date=bars[i]['open_time'][:10],
            best_known_index=end,best_available_after_close_ms=bars[end]['open_time_ms']+DAY,
            native_episode=episode,prior_author_ATR=atr,
            quote_to_contact_close_ATR=(bars[i]['close']-target['price'])/atr,
            later_close_step_ATRs=[(bars[j]['close']-bars[j-1]['close'])/atr for j in range(i+1,end+1)],
            ordinary_origin_is_fresh=False,original_BSU=target['bsu_index'],
            new_chain_screen_at_actual_wick=chain.screen_origin(bars,i,bars[i]['low'],'L'),
            strict_PN_i_minus2=dict(index=pn,date=bars[pn]['open_time'][:10],range_ATR=pn_range,
                paranormal=pn_range>=1.8,upward=bars[pn]['close']>bars[pn]['open']),
            prior_foundations=[dict(kind=p['proof']['kind'],known_index=p['proof']['known_index'],
                indices=p['proof']['indices'],relation=p['relation_to_contact']) for p in prior_proofs],
            previous_wide_trial_boundary={k:selected_boundary.get(k) for k in ('price','origin_index','known_index','proof_indices','source_field')},
            previous_wide_trial_remaining_distance_ATR=old_partition['partition']['adjusted_distance_atr'],
            previous_wide_trial_boundary_working_quality_established=False,
            closed_OHLC=[dict(index=j,date=bars[j]['open_time'][:10],
                actual_close_ms=bars[j]['open_time_ms']+DAY,**{k:bars[j][k] for k in ('open','high','low','close')})
                for j in range(i-2,end+1)]))
    native_upper=prior['native85211']
    known_mirror=next(p['proof'] for p in native_upper['saved_proof_inventory'] if p['proof']['kind']=='retained_profile_mirror_geometry')
    upper_certificate=dict(price=native_upper['price'],origin_index=native_upper['origin']['global_index'],
        known_index=known_mirror['known_index'],proof_indices=known_mirror['indices'],
        source_field='saved_native85211_mirror_geometry_not_working_strength',attribution_mode='known_origin')
    december_check=helper.observe_next_close_cross(bars,405,'L',target['price'],episodes[1]['prior_author_ATR'],
        [upper_certificate],proximity)
    april_boundary=next(x for x in boundaries if x['observed_prefix_end_index']==180)['boundaries'][0]
    april_check=helper.observe_next_close_cross(bars,180,'L',target['price'],episodes[0]['prior_author_ATR'],
        [april_boundary],proximity)
    control=prior['September_control']
    lp_roles=lambda row:[{k:r['full_retained_event'].get(k) for k in
        ('origin_price','origin_index','origin_known_index','index','kind','role','known_index')}
        for r in row['full_same_endpoint_roles']]
    partial_target=partial['reviewed_cases'][str(target['price'])]
    checks=dict(
        active598_and_closed701_offset152=len(audit)==598 and len(bars)==701 and offset==152,
        target_current_score_unchanged_after_september_shadow=baseline_new['reviewed_cases']['83774.3']['before']==target
            and baseline_new['reviewed_cases']['83774.3']['after']==target,
        current_score_reconstructed=isclose(sum(score_parts.values()),target['strength_score'],abs_tol=1e-12),
        exactly_April_and_December_quality4_episodes=[e['contact_index'] for e in episodes]==[180,405]
            and all(e['native_episode']['best']['quality']==4 for e in episodes),
        path_distances_reproduce_native=all(isclose(e['quote_to_contact_close_ATR']+sum(e['later_close_step_ATRs']),
            e['native_episode']['best']['distance_atr'],abs_tol=1e-12) for e in episodes),
        neither_episode_has_independent_clean_hold=all(e['native_episode']['best']['stopping_context']['basis']=='rejection_tail'
            and not e['native_episode']['best']['stopping_context']['hold_indices'] for e in episodes),
        late_contacts_fail_fresh_origin_and_PNchain=all(e['contact_index']!=target['bsu_index']
            and not e['strict_PN_i_minus2']['paranormal'] and e['new_chain_screen_at_actual_wick'] is None for e in episodes),
        target_not_in_new_chain_ledger=not any(r['origin_price']==target['price'] for r in new_chain['observations']),
        prior_one_April_cut_preserves_December_and_selection=partial_target['after_selected']
            and len(partial_target['after_episodes'])==1 and partial_target['after_episodes'][0]['index']==405,
        previous_wide_trial_rejected_with_5of10=len(wide['old10'])==10 and not wide['old10_pass']
            and sum(p['preferred_selected'] and not p['disfavored_selected'] for p in wide['old10'])==5,
        April_cross_observer_accepts_geometry_only=bool(april_check) and april_check[0]['eligible_for_attribution_review'],
        December85211_cross_observer_correctly_refuses=bool(december_check)
            and 'contact_close_already_beyond_exact_boundary' in december_check[0]['refusals'],
        December_held85211_is_only_later=all(p['proof']['known_index']==421>405
            for p in native_upper['saved_proof_inventory'] if p['proof']['kind']!='retained_profile_mirror_geometry'),
        December_is_ordinary_at83774_and_LP_at85211=prior['December']['native_event']['confirms_level']
            and native_upper['native_event']['role']=='false_breakout',
        accepted_September18_control_has_foreign_LP=control['native_event']['confirms_level']
            and any(r['role']=='false_breakout' for r in lp_roles(control)),
        no_active_source_modified=all(sha(ROOT/p)==h for p,h in HASHES.items()))
    report=dict(schema='April_December_remaining_attribution_gap_v1',
        scope=dict(read_only=True,baseline=BASE.relative_to(ROOT).as_posix(),preferences='v28',
            no_selector_or_PN_replay=True,no_new_labels_or_thresholds=True,no_active_edits=True,
            reviewed_prices_dates_are_diagnostic_targets_not_detector_inputs=True,
            conclusions_apply_to_saved598_case_not_universal_market_rule=True),
        current_target=dict(price=target['price'],origin_index=target['bsu_index'],selected=True,
            strength_score=target['strength_score'],score_parts=score_parts,
            original_foundation_valid=evidence['original_foundation_valid'],
            mirror_admission=evidence['own_mirror_research_route'],
            independently_confirmed_PN=evidence['confirmed_PN_research_route'],
            independently_confirmed_inflection=target['confirmed_inflection'],
            independent_held_basis=target.get('independent_held_limit_basis')),
        episodes=episodes,author_sources=replies,primary_contexts=primary,
        December_at_85211=dict(native_price=native_upper['price'],manual_quote_distinct=True,
            no_manual_quote_injection=True,event=native_upper['native_event'],
            precontact_mirror_geometry=upper_certificate,completed_hold_known_index=421,
            completed_hold_available_after_close_ms=bars[421]['open_time_ms']+DAY,
            existing_next_close_observer=december_check,
            interpretation='Same-bar downward false breakout and reclaim; contact closes already above the prior boundary. This is not the April next-close crossing contract.'),
        own_and_foreign_roles=dict(December=lp_roles(prior['December']),accepted_Sep18=lp_roles(control),
            Sep18_prior_foundation=[dict(kind=p['proof']['kind'],known_index=p['proof']['known_index'])
                for p in control['saved_proof_inventory']],foreign_role_alone_cannot_veto=True),
        old_experiments=dict(one_April_cut=dict(score=partial_target['after_score'],selected=partial_target['after_selected'],
                remaining_episode_indices=[e['index'] for e in partial_target['after_episodes']]),
            all_near_close_mirrors=dict(old10_pass=wide['old10_pass'],old10_pass_count=5,
                removed=wide['selected_removed'],added=wide['selected_added'],
                December_selected_boundary=episodes[1]['previous_wide_trial_boundary'],
                rejected=True,rerun=False),
            arrival_sign_mask='Rejected; it affects accepted90025/107432/104203 episodes and does not measure intrabar approach.',
            canonical_chop_fraction='Rejected; cannot repair attribution and previously restored excluded120321.',
            foreign_LP_or_chop_mask='Rejected; same-endpoint foreign role is not a universal ordinary-strength veto.'),
        concrete_code_gap=dict(
            current_path='ordinary_departures starts displacement at the quote and sums close movement; a rejection_tail gates the episode but does not identify which independent boundary owns its later expansion.',
            April='The exact primary answer supports a close-near upper-boundary break. Existing historical85150 gives a causal geometric candidate, but broad geometrical mirrors failed accepted controls: working significance remains a separate missing certificate.',
            December='The relevant85211 boundary has already been reclaimed inside the contact candle. No next-close crossing remains. The current helper deliberately refuses it; treating it as the same contract would erase a real scope boundary.',
            available_own_support='83774 has a mirror knownApr20, so absence of all prior foundation is false. It has no saved independent own-stop/held/confirmedPN/inflection proof that separates the later displacement from the two disputed episodes.',
            missing_general_rule='A causal comparison that allocates movement between an established LP/reclaim boundary and another admissible older mirror. Neither LP identity nor lack of clean_hold alone supplies that comparison.'),
        next_step=dict(
            safe_ready_score_correction_found=False,apply_new_PN_LP_chain=False,
            bounded_next_implementation='Add a separate observation-only same-bar LP-recovery ownership certificate: retain independent boundary proof, own LP/prebar clocks, prior ordinary foundation of the other line, and split quote-to-contact-close from later close expansion. Require a causal working-quality certificate for the boundary before any consumer; a current hold completed later is not that certificate.',
            decisive_controls=['Dec1/83774 versus own85211 LP/reclaim','Author-accepted Sep18/117896 ordinary confirmation with foreignLP117374.5','Prior true held/inflection controls90025/107432/104203'],
            stop_condition='If the known-before-contact certificate cannot distinguish the accepted same-endpoint case without new unsourced conditions, preserve both roles and stop before scoring. Do not repeat the rejected all-near-mirror or foreign-role replay.',
            complete_fix_claimed=False,new_author_question_required=False,
            scope_note='Current-cutoff comparative held strength can still be studied separately; the existing1.5%/1ATR neighbor rules must not be silently widened to remove83774.'),
        checks=checks,all_checks_passed=all(checks.values()),source_hashes=HASHES,
        promotion_allowed=False,production_allowed=False)
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(all_checks_passed=report['all_checks_passed'],checks=len(checks),bindings=len(HASHES),
        failed=[k for k,v in checks.items() if not v],score=target['strength_score'],ready_fix=False)))
    assert report['all_checks_passed']


if __name__=='__main__':main()
