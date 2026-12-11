"""Independent typed admission/bonus and retest-clock controls; no heavy replay."""
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import ast
import hashlib
import importlib
import importlib.util
import json
import sys

sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent
NEW=OUT.parent
T=NEW.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE=T/'distributed_limit_group_20261022'


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8'))


def functions(p):
    result={}
    for node in ast.parse(p.read_text(encoding='utf-8')).body:
        if not isinstance(node,ast.FunctionDef):continue
        if node.body and isinstance(node.body[0],ast.Expr) and isinstance(node.body[0].value,ast.Constant) and isinstance(node.body[0].value.value,str):node.body=node.body[1:]
        result[node.name]=node
    return result


def equivalent(a,b):
    a,b=deepcopy(a),deepcopy(b);a.name=b.name='same_function'
    return ast.dump(a,include_attributes=False)==ast.dump(b,include_attributes=False)


def main():
    package=NEW/'candidate_typed'
    sys.path[:0]=[str(ROOT),str(T/'level_chop_context_20261014'),str(T/'level_causal_lineage_20261014')]
    spec=importlib.util.spec_from_file_location('_typed_group_independent',package/'__init__.py',submodule_search_locations=[str(package)])
    module=importlib.util.module_from_spec(spec);sys.modules[spec.name]=module;spec.loader.exec_module(module)
    strength=importlib.import_module(spec.name+'.engine.level_evidence_strength')
    selection=importlib.import_module(spec.name+'.engine.level_selection')
    geometry=importlib.import_module(spec.name+'.engine.level_structure')
    fresh=importlib.import_module(spec.name+'.engine.fresh_retest_context')
    discovery=importlib.import_module(spec.name+'.engine.level_discovery')
    p=discovery.DiscoveryParams()
    helper=package/'engine/level_evidence_strength.py'
    old_helper=BASE/'candidate/engine/level_evidence_strength.py'
    first_helper=NEW/'candidate/engine/level_evidence_strength.py'
    typed,old,first=functions(helper),functions(old_helper),functions(first_helper)
    prior_review=read(OUT/'review.json')
    checks={
        'separated_helper_identical_to_33_control_review':equivalent(typed['separated_stopping_group'],first['dense_stopping_group']) and prior_review['all_checks_passed'] and sha(first_helper)==prior_review['source_hashes'][first_helper.relative_to(ROOT).as_posix()],
        'compact_density_algorithm_unchanged':equivalent(typed['dense_stopping_group'],old['dense_stopping_group']),
        'body_scoring_and_compact_price_geometry_unchanged':all(equivalent(typed[k],old[k]) for k in ('body_strength_evidence','progressive_body_strength','_dense_price_group')),
        'only_two_candidate_code_files_changed':sorted(str(pth.relative_to(package)).replace('\\','/') for pth in package.rglob('*.py') if not (BASE/'candidate'/pth.relative_to(package)).exists() or sha(pth)!=sha(BASE/'candidate'/pth.relative_to(package)))==['engine/fresh_retest_context.py','engine/level_evidence_strength.py'],
        'fresh_retest_consumer_guard_unchanged':equivalent(functions(package/'engine/fresh_retest_context.py')['recover_fresh_retests'],functions(BASE/'candidate/engine/fresh_retest_context.py')['recover_fresh_retests']),
    }
    bars=[SimpleNamespace(open_time=i*86400000,open=103.,high=104.,low=102.,close=103.) for i in range(16)]
    for i in (1,9,14):bars[i]=SimpleNamespace(open_time=i*86400000,open=103.,high=104.,low=100.,close=103.2)
    for i in (4,5):bars[i]=SimpleNamespace(open_time=i*86400000,open=98.,high=99.,low=97.,close=98.)
    bars[10]=SimpleNamespace(open_time=10*86400000,open=101.,high=102.,low=98.,close=99.)
    bars[11]=SimpleNamespace(open_time=11*86400000,open=99.,high=102.,low=98.,close=101.)
    def event(i):return dict(index=i,known_index=i,kind='L',price=100.,atr=10.,role='touch',confirms_level=True,entry_context_only=False)
    events=[event(i) for i in (1,9)]
    contexts=selection.stopping_contexts(bars,100.,events,p)
    profile=dict(events=events,kind='L',clean_limit_group=None,reinforced_round_origin=None)
    level=SimpleNamespace(price=100.,bsu_index=1,inflection_check={})
    args=[bars,level,profile,contexts,[],p]
    original=deepcopy(args)
    evidence=strength.origin_evidence(*args)
    group=evidence.get('separated_stopping_group')
    checks.update({
        'separated_group_admits_exact_own_origin':bool(evidence['valid'] and evidence['original_foundation_valid'] and group and group['indices']==[1,9]),
        'no_compact_group_across_body_breaks':evidence['dense_group'] is None,
        'no_density_bonus_from_separated_group':evidence['density_score']==0.,
        'no_automatic_own_body_bonus_despite_nonzero_body':evidence['bsu_body_atr']>0 and evidence['body_strength_score']==0. and evidence['body_strength_evidence']==[],
        'no_fabricated_reaction_or_arrival_gain':evidence['own_reactions']==[] and evidence['stopped_movements']==[] and evidence['stopped_movement_score']==0. and evidence['strength_bonus']==0.,
        'group_known_only_after_last_closed_member':bool(group and group['known_index']==9),
        'before_second_member_group_unavailable':strength.separated_stopping_group(events,contexts,100.,bars=bars[:9],events=events) is None,
        'admission_does_not_relabel_contexts_clean_hold':all(c['basis']=='rejection_tail' for c in contexts.values()),
        'no_input_mutation_by_origin_evidence':args==original,
    })
    wrong_level=SimpleNamespace(price=100.,bsu_index=0,inflection_check={})
    wrong=strength.origin_evidence(bars,wrong_level,profile,contexts,[],p)
    checks['same_quote_group_not_admission_for_nonparticipant_origin']=bool(wrong.get('separated_stopping_group')) and wrong['original_foundation_valid'] is False
    proofs=fresh.prior_original_foundations(bars,level,profile,contexts,p)
    expected=[dict(kind='separated_stopping_group',known_index=9,indices=[1,9])]
    checks['prior_foundation_exports_own_separated_proof_with_clock']=proofs==expected
    checks['prior_foundation_nonparticipant_origin_refused']=fresh.prior_original_foundations(bars,wrong_level,profile,contexts,p)==[]
    runs=[{'indices':[10,11]}]
    retest_profile=deepcopy(profile);retest_profile['events'].append(event(14))
    retest_contexts=selection.stopping_contexts(bars,100.,retest_profile['events'],p,runs)
    prior=deepcopy(retest_contexts)
    recovered,changes=fresh.recover_fresh_retests(bars,level,retest_profile,retest_contexts,p,runs)
    checks['native_retest_context_originally_blocked_by_old_chop']=retest_contexts[14,'L']['basis'] is None
    checks['causally_prior_separated_foundation_allows_existing_retest_route']=len(changes)==1 and changes[0]['contact_index']==14 and recovered[14,'L']['basis']=='rejection_tail'
    checks['recovery_retains_original_chop_and_does_not_mutate_input']=retest_contexts==prior and recovered[14,'L']['formation_chop']==runs and recovered[14,'L']['fresh_retest_after_chop']['historical_chop_retained'] is True
    for known,label in ((14,'same_bar'),(15,'later'),(16,'unclosed_future')):
        delayed=deepcopy(retest_contexts);delayed[9,'L']['known_index']=known
        _,changes=fresh.recover_fresh_retests(bars,level,retest_profile,delayed,p,runs)
        checks[label+'_foundation_cannot_recover_earlier_retest']=changes==[]
    lp=deepcopy(profile);lp['events'].append(dict(index=9,indices=[9],kind='L',role='false_breakout',entry_context_only=True))
    checks['LP_member_cannot_export_separated_foundation']=not any(r['kind']=='separated_stopping_group' for r in fresh.prior_original_foundations(bars,level,lp,contexts,p))
    checks['own_chop_member_cannot_export_separated_foundation']=not any(r['kind']=='separated_stopping_group' for r in fresh.prior_original_foundations(bars,level,profile,contexts,p,[{'indices':[8,9]}]))
    reflected=deepcopy(args)
    for b in reflected[0]:b.open,b.close,b.high,b.low=200-b.open,200-b.close,200-b.low,200-b.high
    for e in reflected[2]['events']:e['kind']='H'
    reflected[2]['kind']='H';reflected[3]={(i,'H'):c for (i,k),c in reflected[3].items()}
    high=strength.origin_evidence(*reflected)
    checks['HL_mirror_preserves_admission_and_zero_added_strength']=high['original_foundation_valid'] and high['strength_bonus']==0 and high['separated_stopping_group']['known_index']==9 and high['separated_stopping_group']['kind']=='H'
    weak=deepcopy(bars)
    for i in (1,9,14):weak[i].open=weak[i].close=100.5
    weak_profile=geometry.level_profile(weak,100.,1,'L',atrs=[10.]*len(weak))
    checks['raw_limit_type_still_independent_of_group_strength']='limit_level' in weak_profile['basis_tags']
    verification_path=NEW/'result_typed/verification.json'
    verification=read(verification_path) if verification_path.exists() else None
    files={Path(__file__),OUT/'review.json',helper,old_helper,first_helper,NEW/'author_reply.json',NEW/'source_preferences_v30.json',package/'engine/fresh_retest_context.py',BASE/'candidate/engine/fresh_retest_context.py'}
    files.update(package.rglob('*.py'))
    files.update(ROOT/p for p in prior_review['source_hashes'] if p.startswith('knowledge/catalog/lectures/'))
    for m in tuple(sys.modules.values()):
        path=Path(getattr(m,'__file__','') or '')
        if path.is_file() and path.is_relative_to(ROOT) and path.suffix=='.py':files.add(path)
    saved_result=None
    if verification is not None:
        files.update(NEW/'result_typed'/n for n in ('verification.json','author_evaluation.json','audit_global.json','working_selection.json'))
        files.update(BASE/'result'/n for n in ('snapshot.json','preselection.json'))
        before={r['price']:r for r in read(BASE/'result/snapshot.json')['selection_audit']}
        after={r['price']:r for r in read(NEW/'result_typed/audit_global.json')}
        def without_added_prior_proofs(value):
            if isinstance(value,dict):return {k:without_added_prior_proofs(v) for k,v in value.items()}
            if isinstance(value,list):return [without_added_prior_proofs(v) for v in value if not (isinstance(v,dict) and v.get('kind')=='separated_stopping_group')]
            return value
        score_fields=('density_score','body_strength_score','body_strength_evidence','stopped_movement_score','arrival_strength_score','strength_bonus')
        checks.update({
            'saved_all598_exact_origin_identities_retained':len(before)==len(after)==598 and set(before)==set(after) and all((before[p]['bsu_index'],before[p]['bsu_time'])==(r['bsu_index'],r['bsu_time']) for p,r in after.items()),
            'saved_all598_density_body_and_arrival_credits_unchanged':all(all(before[p]['origin_evidence'][k]==r['origin_evidence'][k] for k in score_fields) for p,r in after.items()),
            'saved_all598_reactions_and_contexts_unchanged_except_added_prior_proof_metadata':all(all(without_added_prior_proofs(before[p][k])==without_added_prior_proofs(r[k]) for k in ('reaction_episodes','stopping_contacts')) for p,r in after.items()),
            'saved_all_new_separated_proofs_are_closed_and_context_bound':all(g['known_index']==max(next(c['known_index'] for c in r['stopping_contacts'] if (c['index'],c['kind'])==(i,g['kind'])) for i in g['indices']) and max(g['indices'])<=g['known_index']<701 for r in after.values() if (g:=r['origin_evidence'].get('separated_stopping_group'))),
            'saved_full_public_and_native_checks_pass':verification['all_checks_passed'] and verification['full_public_pipeline_verified'],
            'saved_registered_v30_author_constraints_pass':verification['passes_all_author_constraints'] and not verification['failed_author_constraints'],
            'candidate_hashes_match_frozen_full_replay':all(verification['source_hashes'].get(p.relative_to(ROOT).as_posix())==sha(p) for p in package.rglob('*.py')),
        })
        saved_result={k:verification[k] for k in ('all_checks_passed','counts','added','removed','passes_all_author_constraints','failed_author_constraints','full_public_pipeline_verified')}
        saved_result['final_strength_score_changes']=[dict(price=p,before=before[p]['strength_score'],after=r['strength_score']) for p,r in after.items() if before[p]['strength_score']!=r['strength_score']]
        saved_result['final_score_change_scope']='Five newly admitted origins reach the preexisting 0.75 channel adjustment. No density/body/arrival component changes; do not claim every final score is unchanged.'
        saved_result['working_swap_is_not_new_author_label']=True
        saved_result['added_origin_group']={str(p):after[p]['origin_evidence'].get('separated_stopping_group') for p in verification['added']}
    report=dict(schema='typed_separated_foundation_independent_review_v1',all_checks_passed=all(checks.values()),checks=checks,
        scope='Pure integrated origin_evidence and fresh_retest_context with tiny closed OHLC fixtures, static footprint; root full replay is only read, not repeated.',
        source_hashes={p.relative_to(ROOT).as_posix():sha(p) for p in sorted(files)},
        fixture_origin_evidence=evidence,fixture_prior_foundations=proofs,saved_full_result=saved_result,
        conclusions=[
            'Separated ordinary stopping contacts are a typed original-foundation route. The BSU must itself belong to the group and the joint proof carries the last contact/context clock.',
            'Separated admission supplies neither dense/body credit nor a fabricated departure. Unchanged compact-series bonuses remain an optional separate quality route.',
            'Existing ordinary reaction, PN, inflection, mirror and clean_hold implementations are unchanged. Level type, foundation admission, comparative strength and final working selection remain different decisions.',
            'The fresh-retest consumer requires the exported own proof strictly before its new contact. Same-bar/future proof cannot recover that retest, and source chop metadata remains present.',
            'Saved 598 results retain all original identities and all density/body/arrival credits. Context/reaction differences at 90025 and 63833 only append causal prior-group metadata. Five final scores decrease through the preexisting downstream channel adjustment.',
            'The current working swap 71393.8 to 70066 is a comparison outcome, not an author label. The new 70066 foundation is known at its later member 666, not backdated to BSU496.',
            'The explicit author instruction removes compulsory continuity, but does not declare every two touches strong or prescribe the existing compact bonus formula.'],
        limitations=['The pure helper trusts native role/context production; no exhaustive malformed-input contract is introduced.','This review does not independently recompute 598 origins, public discovery or PN.','Other manual regions and the full historical teaching corpus are not completely covered by registered exact constraints.'],
        full_result_available=verification is not None,research_promotion_assessed=False,production_promotion_allowed=False)
    (OUT/'typed_review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(all_checks_passed=report['all_checks_passed'],checks=len(checks),failed=[k for k,v in checks.items() if not v],full_result_available=verification is not None,report_sha256=sha(OUT/'typed_review.json'))))
    return 0 if report['all_checks_passed'] else 1


if __name__=='__main__':raise SystemExit(main())
