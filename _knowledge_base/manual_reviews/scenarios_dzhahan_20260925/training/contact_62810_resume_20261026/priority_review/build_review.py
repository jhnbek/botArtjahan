"""Bind independent tie-break controls to the completed frozen public experiment."""
import hashlib
import json
from pathlib import Path

OUT=Path(__file__).resolve().parent
STAGE=OUT.parent
T=STAGE.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
HASHES={}


def bind(p):
    HASHES[p.relative_to(ROOT).as_posix()]=hashlib.sha256(p.read_bytes()).hexdigest()
    return p
def read(p):return json.loads(bind(p).read_text(encoding='utf-8-sig'))
def bound(report):return all(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h for p,h in report['source_hashes'].items())


def main():
    controls=read(OUT/'verification.json')
    bind(OUT/'verify.py')
    public=read(STAGE/'priority_experiment/public_report.json')
    initial_public=read(STAGE/'public_report.json')
    evaluation=read(STAGE/'priority_experiment/result/author_evaluation.json')
    initial_evaluation=read(STAGE/'result/author_evaluation.json')
    priority=read(STAGE/'priority_experiment/result/snapshot.json')
    initial=read(STAGE/'result/snapshot.json')
    baseline=read(T/'limit_group_quality_20261023/result/snapshot.json')
    priority_raw=read(STAGE/'priority_experiment/result/preselection.json')
    initial_raw=read(STAGE/'result/preselection.json')
    author=read(T/'author_one_ATR_spacing_20261026/author_confirmation.json')
    read(T/'author_one_ATR_spacing_20261026/source_preferences_v33.json')
    reaction=read(STAGE/'reaction_review/review.json')
    scope=read(STAGE/'priority_experiment/scope.json')
    for folder in ['candidate','candidate_priority']:
        for module in ['level_selection.py','level_structure.py','neighbor_spacing.py','held_boundary_priority.py','local_chop_selection.py']:
            bind(STAGE/folder/'engine'/module)
    old={x['price']:x for x in initial['selection_audit']}
    new={x['price']:x for x in priority['selection_audit']}
    active={x['price']:x for x in baseline['selection_audit']}
    kept=lambda rows:{p for p,r in rows.items() if r['decision']=='kept'}
    added=sorted(kept(new)-kept(active));removed=sorted(kept(active)-kept(new))
    same_scores=all(old[p].get('strength_score')==new[p].get('strength_score') for p in old)
    checks={
        '58_independent_AST_controls_pass':controls['all_checks_passed'] and controls['check_count']==58,
        'control_code_bindings_current':bound(controls),
        'public_eight_checks_pass':public['all_checks_passed'] and all(public['checks'].values()),
        'public_44_bindings_current':len(public['source_hashes'])==44 and bound(public),
        'v33_evaluation_passes':evaluation['passes_all_author_constraints'],
        'initial_regression_preserved_as_history':initial_evaluation['passes_all_author_constraints'] is False and initial_public['all_checks_passed'] is False,
        'same_raw_preselection_as_contact_only_experiment':priority_raw==initial_raw,
        'same_all687_working_scores_as_contact_only_experiment':len(old)==len(new)==687 and set(old)==set(new) and same_scores,
        'selection_counts_agree':len(kept(active))==20 and len(kept(new))==20,
        'working_collateral_exactly_reported':added==public['added_working'] and removed==public['removed_working'] and added==[63743.7,65769.3,88560.1] and removed==[63770.,65770.,67307.3],
        'source_known117896_preserved_and119844_rejected':new[117896.7]['decision']=='kept' and new[119844.9]['decision']=='rejected',
        '62810_remains_unresolved_chop_rejected':new[62810.]['decision']=='rejected' and 'unresolved_chop' in new[62810.]['reasons'],
        'source_attribution_review_not_silently_resolved':reaction['question_recommendation']['needed_for_author_confirmed_causal_allocation'] is True,
        'experiment_still_explicitly_not_promoted':public['experiment_not_promoted'] is True and scope['production_promoted'] is False,
        'new_author_rule_does_not_change_strength_formula':author['rule']['strength_formula_changed'] is False and author['rule']['equal_strength_not_weaker'] is True,
    }
    examples=[]
    for p in [62810.,117896.7,119844.9,63770.,63743.7,65770.,65769.3,67307.3,88560.1]:
        def compact(row):return {k:row.get(k) for k in ['decision','strength_score','reasons','representative_price']}
        examples.append({'price':p,'active_baseline':compact(active[p]),'contact_only_experiment':compact(old[p]),'priority_experiment':compact(new[p])})
    bind(Path(__file__))
    report={
        'all_checks_passed':all(checks.values()),'checks':checks,'source_hashes':HASHES,
        'scope':'Independent bounded ranking-helper review plus saved full-public-result verification; no full OHLC/PN replay performed here; candidate and frozen reaction review untouched.',
        'technical_verdict':'The implemented change matches its stated scope: seven structural priority fields remain byte-for-byte derived from the unchanged native profile_priority; only the eighth strength field uses current working score; the bsu_index and price suffix remain. All58 isolated controls and15 final source/result controls pass.',
        'change':{'source':'candidate_priority/engine/level_selection.py:572',
            'old_key':'profile_priority(profiles[level.price])',
            'new_key':'(*order[:7], -scores[level.price], *order[8:])',
            'first_seven':controls['first_seven_criteria'],
            'eighth':'higher current assessed working score, already including existing channel penalty',
            'last_two':['earlier bsu_index','lower price'],
            'only_changed_python_source_between_candidate_variants':'engine/level_selection.py',
            'score_formula_changed':False,'profile_priority_changed':False,'same_price_zone_changed':False,
            'eligibility_waived':False,'channel_0_75_changed':False,'neighbor_1ATR_changed':False,
            'raw_candidate_population_or_profiles_changed_by_this_tie_break':False,
            'parent_contact_recovery_experiment_is_a_separate_prior_change':True},
        'source_authority':{'path':'author_one_ATR_spacing_20261026/author_confirmation.json',
            'exact_quote':author['verbatim'],
            'confirmed_meaning':'Within less than one existing daily ATR, remove the strictly weaker working neighbor. The current author answer excludes59081, preserves historical existence, does not redefine strength or treat equal score as weaker.',
            'implementation_limit':'This source does not prescribe this ten-element lexicographic tuple, the same-area merge width, or use of an inferred numeric working score. Substituting assessed strength for raw structural strength in its existing tie-break is an engineering hypothesis, not a new verbatim author rule.'},
        'controls':{'isolated_check_count':58,'final_check_count':len(checks),
            'method':'Exact AST functions extracted from candidate files. Restoring only the nested helper and sorted-key edit reproduces the previous complete module AST.',
            'coverage':['All seven structural criteria defeat an arbitrarily higher score at their respective earlier field.','Exact/group/mirror priorities tested for both price positions and both input orders.','Higher working score defeats opposing raw score for HH/HL/LH/LL and both price positions/orders.','Equal working score falls through to existing bsu_index then price; zero score behaves identically.','Input dictionaries remain unchanged.','Unchanged greedy same-area grouping can retain one center versus two separated edges depending on the elected winner; collateral replay is necessary.']},
        'result':{'fresh_public_seconds':public['seconds'],'public_checks':public['checks'],
            'raw_count':687,'closed_D1':701,'local_D1':549,
            'all687_scores_unchanged_vs_contact_only_experiment':same_scores,
            'raw_preselection_unchanged_vs_contact_only_experiment':priority_raw==initial_raw,
            'working_count_before':20,'working_count_after':20,
            'added_vs_active_baseline':added,'removed_vs_active_baseline':removed,
            'all_v33_pass':True,'new_collateral_author_approved':False,
            'comparative_examples':examples},
        'material_limits':[
            'v33 passes cover existing author constraints, not all three current working substitutions. In particular, changing65770 to65769.3 is not automatically an author-approved boundary relabel.',
            'This remains a general same-area ordering change. Restoring117896.7/119844.9 does not limit its effects to that pair.',
            'Equal working scores can still collapse to one same-area representative through bsu/price. That is unchanged alias-dedup behavior, not a new equal-strength rejection in the separate1ATR rule.',
            'A tiny assessed-score difference can decide slot7; no new tie tolerance was added or author-approved.',
            'The unchanged region relation is used greedily and is not transitive. Changing a representative can affect later region membership and downstream neighbor pruning.',
            '62810 is still rejected for unresolved_chop. Its13.920577ATR episode is not causally validated by this ranking change or by v33PASS; the frozen bar-specific author question remains outstanding.' ],
        'activation_advice':{'promote':False,'keep_as_bounded_experiment':True,
            'reason':'Technical comparator scope is verified, but three working substitutions need collateral interpretation and62810 reaction attribution remains unresolved. Preserve the active limit_group_quality_20261023 baseline and pending author question.',
            'do_not_invent_new_threshold_or_targeted_price_override':True},
        'overall_training_complete':False}
    (OUT/'review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'all_checks_passed':report['all_checks_passed'],'final_checks':len(checks),'bindings':len(HASHES),'failed':[k for k,v in checks.items() if not v],'sha256':hashlib.sha256((OUT/'review.json').read_bytes()).hexdigest()},ensure_ascii=False))


if __name__=='__main__':main()
