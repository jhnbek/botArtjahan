"""Bounded collateral diagnosis from frozen results and exact author sources."""
from pathlib import Path
import hashlib
import json

OUT=Path(__file__).resolve().parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
T=ROOT/'_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training'
BASE=T/'limit_group_quality_20261023';TRIAL=OUT.parent/'priority_experiment'
HASHES={}
def bind(p):
    HASHES[p.relative_to(ROOT).as_posix()]=hashlib.sha256(p.read_bytes()).hexdigest();return p
def read(p):return json.loads(bind(p).read_text(encoding='utf-8-sig'))
def fields(r):return {k:r.get(k)for k in ('price','bsu_index','bsu_time','decision','reasons','strength_score','representative_price','stronger_price')}

def main():
    old=read(BASE/'result/snapshot.json');new=read(TRIAL/'result/snapshot.json')
    prior=read(BASE/'result/preselection.json');current=read(TRIAL/'result/preselection.json')
    read(TRIAL/'all_changes.json');read(TRIAL/'raw_changes.json');public=read(TRIAL/'public_report.json')
    registry=read(T/'author_correction_kb_alignment_20261007/levels/correction_registry.json')
    prefs=read(T/'author_one_ATR_spacing_20261026/source_preferences_v33.json')
    consensus=read(ROOT/'_knowledge_base/manual_reviews/price_consensus_20260923/review.json')
    corrections=read(ROOT/'_knowledge_base/manual_reviews/user_corrections_20260924/review.json')
    group_source=read(T/'distributed_limit_group_20261022/source_review/review.json')
    feedback=bind(ROOT/'_knowledge_base/user_level_feedback.jsonl')
    journal=[json.loads(line)for line in feedback.read_text(encoding='utf-8-sig').splitlines()if line.strip()]
    ob={r['price']:r for r in old['selection_audit']};na={r['price']:r for r in new['selection_audit']}
    rb={r['price']:r for r in prior};ra={r['price']:r for r in current}
    oldkept={p for p,r in ob.items()if r['decision']=='kept'};newkept={p for p,r in na.items()if r['decision']=='kept'}
    prices=[63743.7,63770.0,65769.3,65770.0,88560.1,88539.9,67307.3,67307.9]
    def signature(price):return [(e['index']+152,e['kind'])for e in ra[price]['structure']['events']if e.get('confirms_level')]
    exact_labels={str(p):[dict(id=r['id'],target=r['target'],source=r.get('author_source'),wording=r.get('author_text',{}).get('saved_wording'))for r in registry if r.get('target',{}).get('price')==p]for p in prices}
    J53,J104,J128=journal[52],journal[103],journal[127]
    cases=[]
    for p in prices:
        row=ra[p];cases.append(dict(price=p,kind=row['structure']['kind'],before=fields(ob[p]),after=fields(na[p]),
            ordinary_signature=signature(p),mirror_pair_global=[i+152 for i in row['structure'].get('mirror_pair',[])],
            raw_structural_score=row['structure']['strength_score'],raw_unchanged=rb[p]==ra[p],
            reaction_index_signature=[(e['index'],e['end_index'])for e in na[p]['reaction_episodes']]))
    P67293=next(r for r in prefs['preferences'] if r.get('id')=='P67293_67679') if 'preferences' in prefs else None
    if P67293 is None:
        def find(x):
            if isinstance(x,dict):
                if x.get('id')=='P67293_67679':return x
                for v in x.values():
                    result=find(v)
                    if result:return result
            elif isinstance(x,list):
                for v in x:
                    result=find(v)
                    if result:return result
        P67293=find(prefs)
    c09=next(x for x in consensus['channels']if x['id']=='C09')
    l04=next(x for x in consensus['levels']if x['id']=='L04')
    l05=next(x for x in consensus['levels']if x['id']=='L05')
    checks={
        'same687_identity_set':set(rb)==set(ra)and len(ra)==687,
        'exact_added_set':newkept-oldkept=={63743.7,65769.3,88560.1},
        'exact_removed_set':oldkept-newkept=={63770.0,65770.0,67307.3},
        'all_eight_target_working_scores_unchanged':all(ob[p]['strength_score']==na[p]['strength_score']for p in prices),
        '63743_63770_shared_ordinary_subset_and_mirror':set(signature(63743.7))<set(signature(63770.0))and ra[63743.7]['structure']['mirror_pair']==ra[63770.0]['structure']['mirror_pair'],
        '65769_65770_exact_ordinary_signature_same':signature(65769.3)==signature(65770.0),
        '65769_65770_same_reaction_indices':[(e['index'],e['end_index'])for e in na[65769.3]['reaction_episodes']]==[(e['index'],e['end_index'])for e in na[65770.0]['reaction_episodes']],
        '67307_pair_same_ordinary_signature':signature(67307.3)==signature(67307.9),
        '67307_3_lost_to_alias_before_spacing':na[67307.3]['reasons']==['same_area_qualified_origin']and na[67307.3]['representative_price']==67307.9,
        '67307_9_passed_spacing_but_failed_late_salience':na[67307.9]['neighbor_ATR_postfilter']['decision']=='kept'and na[67307.9]['reasons']==['mirror_alignment_without_salient_own_foundation'],
        'no_final_working_line_in_previously_covered_67k_area':not any(67000<=p<=68000 for p in newkept),
        'J104_positive_manual_not_exact67307_BSU':J104['label']=='human_accepted'and J104['price']==67276.00066598372 and 'bsu'not in J104,
        'P67293_remains_unbound_exact_origin':P67293['preferred']['author_explicitly_assigned_this_BSU']is False and P67293['exact_origin_learning_eligible']is False,
        'J53_exact_price_date_negative_preserved':J53['price']==88560.1 and J53['bsu']['time']==na[88560.1]['bsu_time']and J53['action']=='hide_robot_level'and J53['training_signal']=='negative',
        '88560_passes_where88539_previously_failed':na[88560.1]['decision']=='kept'and ob[88539.9]['reasons']==['mirror_alignment_without_salient_own_foundation'],
        'J128_is_marker_only_not65770_negative':J128['scope']=='bar_marker_only'and J128['bar']['open_time']=='2026-03-03T00:00:00Z',
        'C09_L04_corrected65770_context_retained':c09['upper']==65770 and l04['price_approx']==65770,
        '637xx_no_exact_top_price_label_in_scoped_registry':not exact_labels['63743.7']and not exact_labels['63770.0'],
        'public_v33_pass_is_not_full_collateral_approval':public['checks']['all_v33_constraints']is True,
    }
    for name in ['level_selection','level_structure','origin_salience','neighbor_spacing','held_boundary_priority']:
        bind(TRIAL/f'candidate/engine/{name}.py')
    bind(Path(__file__))
    report=dict(schema='priority_comparator_collateral_source_and_path_review_v1',all_checks_passed=all(checks.values()),checks=checks,source_hashes=HASHES,
        experiment_approved=False,scope='Saved full-replay comparison plus bounded385registry/246journal/direct manual reviews/v33 source checks. No native replay, chart, candidate edit or new labels. Not an exhaustive unindexed-conversation search.',
        actual_cases=cases,source_exact_labels=exact_labels,
        representative_changes=[
            dict(prior=63770.0,new=63743.7,gap=26.3,verdict='Nearby technical coordinate of overlapping native mirror/held evidence; no exact author choice found for either quote in reviewed registry/journal. Not an author-approved identical origin.',
                cause='Same first7 priorities; working6.22595 beats4.59528 even though old raw structural5.51321 was below7.71321. NewJul8H passes spacing and held-basis quality. Both share mirror and Feb23–25 held reaction;63770 additionally has later contacts. C09 interior position alone is not a negative label.'),
            dict(prior=65770.0,new=65769.3,gap=0.7,verdict='Same complete native ordinary-contact signature and three reaction episodes; the accepted C09/L04 upper area remains represented geometrically. Exact newJul20H BSU/coordinate is not a newly assigned author label.',
                cause='Equal raw structural18.34955; new working12.0722871500 narrowly beats12.0718444504. Old raw tie used earlierJun14H. Neither author nor this report defines a new numerical alias tolerance.'),
        ],
        true_area_loss=dict(price=67307.3,replacing_alias=67307.9,working_score_delta=na[67307.9]['strength_score']-na[67307.3]['strength_score'],
            path='Both eligible in initial structural/reaction admission. New working-score representative selectsFeb19H67307.9 overFeb7L67307.3; spacing and1ATR keep it; downstream own-origin salience rejects it. The already rejectedFeb7 coordinate is not restored, leaving no working representative in the former67k area.',
            source=J104,source_line=104,manual_L05=l05,comparison=P67293,
            interpretation='This is a regression in coverage of accepted manual historical evidence, not a newly created exact-positive BSU label for67307.3. Source already supplies the region and contacts; no repeated author question is needed to establish acceptance.67307.9 is additional native mirror evidence, not a date named byJ104.',
            descriptive_area_window_not_detector_threshold=[67000,68000]),
        known_negative_revival=dict(price=88560.1,source=J53,source_line=53,
            exact_identity_match=True,scope='hide_robot_level ofHighApr2 in inflection review, reason inside channel/noise. It is not merely a marker rejection, not the later88539Dec20 negative, and not a denial that any structural level can exist.',
            path='Previously suppressed by88539.9 before that alias failed salience. Working-score comparator promotes88560.1; its original_foundation_valid permits the final salience guard and it survives. The known J53 rejection is not covered by the passingv33 target set.',
            later_explicit_positive_found_in_reviewed_sources=False),
        marker_and_area_controls=dict(J128=J128,C09=c09,L04=l04),
        next_step='Treat full quality eligibility and representative choice consistently: a coordinate failing an existing later hard admission guard must not become the representative that suppresses a surviving alternative. This is a pipeline-order issue, not a price blacklist or permission for fallback resurrection afterspacing. Independently addressJ53 source/evaluator coverage and its quality mechanism before promotion; comparator consistency alone does not solve it.',
        limitations=['Shared contact signatures justify comparing alternate technical quotes; they do not assign exact authorBSUs.','Qualitative manual-region coverage is not enforced by all currentv33 binary targets.','637xx/657xx strength and historical episode attribution are not independently revalidated here.','62810 reaction attribution remains pending separately.'],
        no_new_price_or_date_filter=True,no_changes_to_frozen_helper=True)
    (OUT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'checks':len(checks),'all_checks_passed':report['all_checks_passed'],'failed':[k for k,v in checks.items()if not v],'sha256':hashlib.sha256((OUT/'report.json').read_bytes()).hexdigest()}))

if __name__=='__main__':main()
