"""Independent bounded held-priority review; no full selector/PN rerun.

Checks frozen replay equivalence, source footprint, current-cutoff proofs and
small helper controls. Writes only independent_review.json.
"""
import ast
from copy import deepcopy
from datetime import datetime,timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
from types import SimpleNamespace as NS
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
ROOT=next(p for p in HERE.parents if (p/'knowledge_bot').is_dir())
T=HERE.parent;BASE=T/'author_90025_review_20261019';bindings={};checks={}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def bind(p):bindings[p.relative_to(ROOT).as_posix()]=sha(p)
def read(p):bind(p);return json.loads(p.read_text(encoding='utf-8-sig'))
def check(k,v):checks[k]=bool(v)
def functions(p):
    bind(p);tree=ast.parse(p.read_text(encoding='utf-8-sig'))
    return {n.name:ast.dump(n,include_attributes=False) for n in tree.body if isinstance(n,ast.FunctionDef)}
def main():
    report=read(HERE/'mechanism_review.json');b=read(BASE/'result/snapshot.json');a=read(HERE/'result/snapshot.json')
    raw=read(HERE/'result/preselection.json');oldraw=read(BASE/'result/preselection.json')
    expected=read(HERE/'proposal/held_only_audit_global.json');working=read(HERE/'result/working_selection.json')
    eb=read(HERE/'baseline_evaluation.json');ea=read(HERE/'candidate_evaluation.json')
    labels=read(HERE/'source_preferences_v21.json');explicit=read(HERE/'author_100688_exclusion.json')
    mismatches=[]
    for parent,key in [(report,'source_hashes'),(eb,'source_bindings'),(ea,'source_bindings')]:
        for relative,want in parent[key].items():
            p=ROOT/relative
            if not p.exists() or sha(p)!=want:mismatches.append(relative)
            if p.exists():bind(p)
    check('frozen_report_and_three_evaluator_source_hashes_current',not mismatches)
    check('bounded_native_replay_equivalence_passes',report['all_checks_passed'] and report['native_integration']['all_checks_passed'] and a['selection_audit']==expected)
    before={x['price']:x for x in b['selection_audit']};after={x['price']:x for x in a['selection_audit']}
    oldkept={p for p,r in before.items() if r['decision']=='kept'};kept={p for p,r in after.items() if r['decision']=='kept'}
    check('raw598_byte_exact_BASE',raw==oldraw and len(raw)==len(before)==len(after)==598 and sha(HERE/'result/preselection.json')==sha(BASE/'result/preselection.json'))
    check('full_PN_context_byte_exact_BASE',sha(HERE/'result/historical_PN_context.json')==sha(BASE/'result/historical_PN_context.json'))
    check('working25_only86099_replaced_by85211',len(kept)==len(oldkept)==25 and kept-oldkept=={85211.1} and oldkept-kept=={86099.})
    check('all598_strength_and_role_evidence_unchanged',all(all(before[p].get(k)==after[p].get(k) for k in ['strength_score','origin_evidence','reaction_episodes','stopping_contacts','confirmed_inflection','independent_held_limit_basis','type_confluence']) for p in before))
    allowed={'decision','reasons','stronger_price','gap_percent','neighbor_ATR_postfilter','held_boundary_comparison'}
    changed={str(p):sorted(k for k in before[p].keys()|after[p].keys() if before[p].get(k)!=after[p].get(k)) for p in before if before[p]!=after[p]}
    check('eight_audit_changes_only_comparison_fields',len(changed)==8 and all(set(v)<=allowed for v in changed.values()))
    # Six otherwise unchanged rejects differ only by float order in gap_percent.
    check('six_nonselection_changes_are_roundoff_only',all(abs(before[p]['gap_percent']-after[p]['gap_percent'])<1e-12 for p in before if str(p) in changed and p not in (85211.1,86099.)))
    check('working_file_and_four_display_levels_match',working['selection']==sorted([r for r in after.values() if r['decision']=='kept'],key=lambda r:r['price']) and len(a['levels'])==4 and all(r['price'] in kept for r in a['levels']))
    changed_files=[];added=[]
    for p in (HERE/'candidate').rglob('*'):
        if not p.is_file():continue
        bind(p);old=BASE/'candidate'/p.relative_to(HERE/'candidate')
        if not old.exists():added.append(p.relative_to(HERE/'candidate').as_posix())
        elif p.read_bytes()!=old.read_bytes():changed_files.append(p.relative_to(HERE/'candidate').as_posix())
    check('candidate_only_spacing_hook_and_helper',changed_files==['engine/level_selection.py'] and added==['engine/held_boundary_priority.py'])
    helperpath=HERE/'candidate/engine/held_boundary_priority.py';hfn=functions(helperpath)
    archived=functions(T/'confirmed_limit_strength_20261019/proposal/isolated_reaction_strength.py')
    check('comparison_functions_AST_exact_archived_no_foreign_consumer',all(hfn[k]==archived[k] for k in ['holding_preference_edges','spacing_with_holding_preference']) and set(hfn)=={'holding_preference_edges','spacing_with_holding_preference','native_holding_spacing'})
    src=(HERE/'candidate/engine/level_selection.py').read_text(encoding='utf-8-sig');old=(BASE/'candidate/engine/level_selection.py').read_text(encoding='utf-8-sig')
    replacement='    from .held_boundary_priority import native_holding_spacing\n    selected,spacing=native_holding_spacing(eligible,records,profiles,p,bars,scores)'
    check('sole_selector_mutation_is_existing_spacing_call',src.replace(replacement,'    selected,spacing=enforce_minimum_spacing(eligible,p.min_level_distance_fraction,scores)')==old)
    check('no_spacing_floor_or_density_threshold_added','btc_spacing' not in src and '.035' not in helperpath.read_text() and 'density' not in helperpath.read_text())
    edges=report['comparison_edges_global'];n=a['closed_D1_count']
    check('actual_edges_have_closed_current_witnesses',len(edges)==2 and all(0<=e['held_foundation_known_index']<=e['comparison_known_index']<n and 0<=e['channel_observation_end_index']<=e['comparison_known_index']<n and e['gap_fraction']<.015 for e in edges))
    proof=report['85211_evidence_global']['independent_held_limit_basis']
    check('native_support_is_NovDec_not_new_FebApr_witness_injection',proof['indices']==[398,420,421] and proof['known_index']==421 and all(e['comparison_known_index']==439 for e in edges))
    check('Dec2_raw_wick_identity_correct',report['86099_evidence_global']['origin_evidence']['own_mirror_witness']['contacts'][1]['price']==86148.4)
    spec=importlib.util.spec_from_file_location('_independent_held_priority',helperpath);h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)
    levels=[NS(price=100.,bsu_index=1),NS(price=101.,bsu_index=2)]
    records={100.:dict(independent_held_limit_basis={'known_index':5}),101.:dict(origin_evidence={'own_mirror_research_route':True},confirmed_inflection=False,reaction_episodes=[{'best':{'index':4}}])}
    profiles={100.:dict(clean_limit_group={'indices':[1,5]},channels=[{'end_index':6}]),101.:{}}
    params=NS(min_level_distance_fraction=.015);bars=[None]*10
    def produce(r=records,p=profiles,lv=levels):return h.holding_preference_edges(lv,r,p,params,bars)
    e=produce();check('independent_held_comparison_has_no_score_requirement',len(e)==1 and e[0]['comparison_known_index']==6)
    guards={}
    for name in ['future_held','future_channel','missing_group','missing_channel','confirmed_PN','original_valid','inflection','own_reaction','independent_held_other','not_mirror','own_channel']:
        r=deepcopy(records);p=deepcopy(profiles)
        if name=='future_held':r[100.]['independent_held_limit_basis']['known_index']=10
        elif name=='future_channel':p[100.]['channels'][0]['end_index']=10
        elif name=='missing_group':p[100.]['clean_limit_group']=None
        elif name=='missing_channel':p[100.]['channels']=[]
        elif name=='confirmed_PN':r[101.]['origin_evidence']['confirmed_PN_research_route']=True
        elif name=='original_valid':r[101.]['origin_evidence']['original_foundation_valid']=True
        elif name=='inflection':r[101.]['confirmed_inflection']=True
        elif name=='own_reaction':r[101.]['reaction_episodes'][0]['best']['index']=2
        elif name=='independent_held_other':r[101.]['independent_held_limit_basis']={'known_index':5}
        elif name=='not_mirror':r[101.]['origin_evidence']['own_mirror_research_route']=False
        elif name=='own_channel':p[101.]['channels']=[{'end_index':6}]
        guards[name]=not produce(r,p)
    check('all11_causal_and_independent_foundation_controls',all(guards.values()))
    original=lambda *args:('fallback','fallback')
    result=h.spacing_with_holding_preference(levels,.015,{100.:1.,101.:10.},edges=e,original=original)
    check('verified_held_preference_beats_only_higher_score_mirror',[x.price for x in result[0]]==[100.] and result[1][1]['reasons']==['nearby_independent_held_boundary'])
    check('no_edges_and_cycle_restore_original',h.spacing_with_holding_preference(levels,.015,{},edges=[],original=original)==('fallback','fallback') and h.spacing_with_holding_preference(levels,.015,{},edges=e+[{'preferred':101.,'other':100.}],original=original)==('fallback','fallback'))
    check('no_input_record_mutation',records=={100.:dict(independent_held_limit_basis={'known_index':5}),101.:dict(origin_evidence={'own_mirror_research_route':True},confirmed_inflection=False,reaction_episodes=[{'best':{'index':4}}])})
    check('old10_and_manual90025_pass',ea['working_targets']['exact_pairs_pass'] and ea['exact_pairs']['passes_author_selection_constraints'] and ea['working_targets']['manual_working_targets_pass'] and 90025. in kept)
    check('explicit86099_target_now_passes',ea['new_selection_only_targets'][0]['passes'] and not eb['new_selection_only_targets'][0]['passes'])
    check('Apr6_J237_100688_failures_visible',set(report['existing_unresolved_working_failures'])=={83774.3,95700.1,100688.} and all(p in kept for p in [83774.3,95700.1,100688.]) and not ea['all_author_targets_solved'] and explicit['working_selection'] is False and not ea['new_selection_only_targets'][1]['passes'])
    br={k:v for k,v in eb['existing_roles'].items() if k!='input_bindings'};ar={k:v for k,v in ea['existing_roles'].items() if k!='input_bindings'}
    check('known97963_role_gap_unchanged_not_claimed_solved',br==ar and ar['matches_all_reviewed_roles'] is False)
    check('protected97963_125849_117896_entire_audits_unchanged',all(before[p]==after[p] for p in [97963.2,125849.7,117896.7]))
    # The observer geometry stays frozen; only actual working/display membership changes.
    def stripmembers(x):
        if isinstance(x,list):return [stripmembers(v) for v in x]
        if isinstance(x,dict):return {k:stripmembers(v) for k,v in x.items() if k not in ['selected_in_working_snapshot','returned_in_snapshot']}
        return x
    check('mirror_geometry_unchanged_membership_only',stripmembers(a['historical_mirror_observation'])==stripmembers(b['historical_mirror_observation']) and a['historical_mirror_relations']==b['historical_mirror_relations'])
    bind(Path(__file__))
    answer=dict(schema='independent_held_boundary_current_cutoff_review_v1',all_checks_passed=all(checks.values()),checks=checks,helper_guard_controls=guards,
        source_hashes=bindings,source_binding_mismatches=mismatches,changed_candidate_files=changed_files,added_candidate_files=added,changed_audit_fields=changed,
        counts=dict(raw=598,working_before=25,working_after=25,display_before=len(b['levels']),display_after=len(a['levels'])),selected_added=[85211.1],selected_removed=[86099.],
        causal_scope=dict(current_closed_count=n,as_of_ms=a['as_of_ms'],held_known_index=421,channel_end_index=439,comparison_known_index=439,
            interpretation='All referenced bars are closed at the current cutoff. Index439 is the Jan4 2026 bar and is available only after its close. This does not establish the first actual discovery date or availability on the original April/November dates.'),
        review_scope='Hash-bound native replay already proves598 audit equivalence. This independent review rechecks outputs, AST/code footprint and isolated helper guards; it does not duplicate the full selector replay or run PN/discovery.',
        limitations=['This reuses the existing Nov24/Dec16/Dec17 held proof and existing observed channel. It does not automatically recognize or score the four newly named Feb/Mar/Apr author witnesses.','The priority is a bounded engineering comparison of an independently held boundary against an adjacent mirror with only later reactions. It is not a universal density formula, a max-days rule or a ban on sparse historical mirrors.','Apr6, J23795700.1 and the new100688 working exclusions remain unfulfilled. Their raw existence is retained.','The existing97963 ordinary-role evaluator gap remains false exactly as before; no source role is rewritten.','Generic malformed-record validation is outside this internal helper contract; inputs are native independently generated proof records. Synthetic controls cover future held/channel bounds and independent alternatives.'],
        required_corrections=[],bounded_research_candidate_update_allowed=all(checks.values()),research_candidate_update_allowed=all(checks.values()),diagnostic_publication_allowed=all(checks.values()),all_author_targets_solved=False,production_promotion_allowed=False,full_PN_or_discovery_run=False,algorithm_or_frozen_artifacts_modified=False)
    (HERE/'independent_review.json').write_text(json.dumps(answer,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(dict(all_checks_passed=answer['all_checks_passed'],checks=len(checks),failed=[k for k,v in checks.items() if not v],bindings=len(bindings),sha256=sha(HERE/'independent_review.json'))))

if __name__=='__main__':main()
