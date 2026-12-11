"""Regression, provenance and causal-prefix checks for own-origin classification."""
from copy import deepcopy
from dataclasses import replace
from datetime import datetime, timezone
import importlib.util
import json
from prepare import OUT, T, ROOT, BASE, read, write, sha
from probe_anchors import discovery


def main():
    checks = {}
    def check(name, value):
        checks[name] = bool(value)
        assert value, name
    before = read(BASE/'snapshot.json')
    after = read(OUT/'own_origin/snapshot.json')
    old = {r['price']:r for r in before['selection_audit']}
    new = {r['price']:r for r in after['selection_audit']}
    result = read(OUT/'own_origin/result.json')
    selected = lambda rows:{p for p,r in rows.items() if r['decision']=='kept'}
    check('same546prices_and_origin_identities',set(old)==set(new) and all(old[p]['bsu_time']==new[p]['bsu_time'] for p in old))
    check('all_preselection_geometry_unchanged',result['all_preselection_geometry_identical_to_baseline'])
    check('only_expected_selection_changes',selected(new)==(selected(old)-{107134.3,108850.})|{107432.6})
    check('all_protected_preserved',all(result['protected_preserved'].values()))
    check('all_rejected_neighbors_preserved',all(result['rejected_neighbors_stay_rejected'].values()))
    check('Aug29_chosen_over_May19',new[107432.6]['decision']=='kept' and new[107134.3]['representative_price']==107432.6)
    check('May19_own_geometry_and_score_preserved',old[107134.3]['origin_evidence']==new[107134.3]['origin_evidence'] and old[107134.3]['strength_score']==new[107134.3]['strength_score'])
    check('own_roles_do_not_rewrite_contact_or_LP_geometry',all(
        all(old[p].get(k)==new[p].get(k) for k in ['origin_evidence','reaction_episodes','interaction_chopping','clean_contact_count','stopping_contacts']) for p in old))
    check('new_roles_only_independently_eligible',all(old[p]['decision']=='kept' or old[p]['reasons'] in [['same_area_qualified_origin'],['too_close_to_stronger_level']]
        for p,r in new.items() if r.get('own_current_leg_evidence')))
    for p, row in new.items():
        evidence = row.get('own_current_leg_evidence')
        if not evidence:
            continue
        validation = evidence['closed_ordinary_departure_validation']
        check(f'closed_ordinary_departure_validated_{p}',
            validation['origin_is_ordinary_contact'] and validation['reaction_window_bars']==15
            and validation['threshold_ATR']==1.5
            and validation['known_index']<=evidence['confirmation_index']
            and validation['ordinary_reaction_atr']>=validation['threshold_ATR'])
        check(f'baseline_channel_admission_score_preserved_{p}',
            abs(row['ordinary_strength_before_current_leg']-old[p]['strength_score'])<1e-9)
    check('no_unqualified_100350_admission',new[100350.]['decision']=='rejected' and not new[100350.]['confirmed_inflection'])
    check('108850_is_spacing_only',new[108850.]['reasons']==['too_close_to_stronger_level'] and old[108850.]['strength_score']==new[108850.]['strength_score'])
    check('existing_spacing_threshold_unchanged',all(old[p]['min_distance_percent']==new[p]['min_distance_percent'] for p in old))
    check('LP_wick_not_new_selected_origin',new[107202.]['decision']=='rejected')

    raw=read(T/'origin_followthrough_20261015/current_context_inputs.json')['daily']
    bars=[discovery.Bar(r['open_time_ms'],r['open'],r['high'],r['low'],r['close'],0.) for r in raw]
    params=discovery.DiscoveryParams()
    anchors=discovery.inflection_anchors(bars,params)
    prefix_details=[]
    for key, a in anchors.items():
        if 'current_leg_reaction' not in a:
            continue
        i,kind=key; known=a['confirmation_index']
        prefix=discovery.inflection_anchors(bars[:known+1],params)
        prior=discovery.inflection_anchors(bars[:known],params)
        check(f'prefix_same_witness_{i}_{kind}',key in prefix and prefix[key]['confirmation_index']==known
              and prefix[key]['context']==a['context'] and prefix[key]['current_leg_reaction']==a['current_leg_reaction'])
        check(f'not_available_before_confirmation_{i}_{kind}',key not in prior)
        parent=a['context'];parent_key=(parent['parent_index'],parent['parent_kind'])
        ready=discovery.inflection_anchors(bars[:i],params)
        check(f'parent_preexists_origin_{i}_{kind}',parent_key in ready and ready[parent_key]['confirmation_index']<i)
        prefix_details.append({'origin_index':i,'kind':kind,'price':a['price'],
            'known_at_UTC':datetime.fromtimestamp((bars[known].open_time+86400000)/1000,timezone.utc).isoformat(),
            'ordinary_reversal_atr':a['current_leg_reaction']['ordinary_reversal_atr']})
    target=anchors[159,'L']
    check('Aug29_excludes_LP_positive_gain',abs(target['current_leg_reaction']['LP_positive_gain_excluded']-1417.2)<1e-8)
    check('Aug29_not_backdated',target['confirmation_time'][:10]=='2025-09-11' and target['context']['known_index']==160)
    check('no_new_countertrend_Aug22_Aug23_July28',all(abs(a['price']-p)>1e-8 for a in anchors.values() if 'current_leg_reaction' in a
        for p in [117374.5,116998.,119844.9]))
    # Freeze the observation time before reading poisoned future OHLC.
    known=target['confirmation_index'];cutoff=bars[known].open_time+86400000
    poison=deepcopy(raw)
    for r in poison[known+1:]:
        r.update(open=None,high='not_observed',low=-1,close=float('nan'))
    closed=[discovery.Bar(r['open_time_ms'],r['open'],r['high'],r['low'],r['close'],0.)
        for r in poison if r['open_time_ms']+86400000<=cutoff]
    check('unobserved_future_cannot_change_closed_prefix',discovery.inflection_anchors(closed,params)[159,'L']==discovery.inflection_anchors(bars[:known+1],params)[159,'L'])
    check('runtime_and_model_preserved',all(sha(ROOT/p)==h for p,h in read(OUT/'runtime_before.json').items()))
    spec=importlib.util.spec_from_file_location('_current_leg_metrics',T/'own_stop_selection_20261014/selection_ablation.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    facts=read(T/'level_origin_learning_20261014/label_eligibility.json')['facts']
    metrics={k:module.exact_evaluation(v,v,facts) for k,v in [('baseline',old),('candidate',new)]}
    check('no_loss_of_exact_positive_facts',metrics['candidate']['retained_exact']>=metrics['baseline']['retained_exact'])
    check('no_new_known_rejected_levels',metrics['candidate']['rejected_exact']<=metrics['baseline']['rejected_exact'])
    check('108850_not_author_positive_or_negative_in_frozen_facts',not any(float(f['identity']['wick_price'])==108850. for f in facts))
    pairs=read(OUT/'own_origin/exact_pair_evaluation.json')
    matching=[r for r in pairs if all(r[s]['exact_candidate_present'] for s in ['preferred','disfavored'])]
    pair_correct=sum(r['preferred']['decision']=='kept' and r['disfavored']['decision']=='rejected' for r in matching)
    write('own_origin/verification.json',{'checks':checks,'all_passed':True,'check_count':len(checks),
        'new_anchor_prefix_details':prefix_details,'metrics':metrics,
        'exact_author_pairs':len(pairs),'both_origins_present':len(matching),'correct_matched_pairs':pair_correct,
        'known_role_time_is_not_final_selection_time':True,'model_trained':False})
    print(json.dumps({'checks':len(checks),'metrics':{k:{n:v[n] for n in ['retained_exact','rejected_exact']} for k,v in metrics.items()},
        'matched_pairs':len(matching),'correct_matched_pairs':pair_correct}),flush=True)


if __name__=='__main__':main()
