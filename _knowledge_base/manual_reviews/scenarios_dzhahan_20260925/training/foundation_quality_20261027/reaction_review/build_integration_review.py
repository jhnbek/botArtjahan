"""Review frozen actual native integration and root fresh full public result."""
import ast
from copy import deepcopy
import hashlib
import json
from pathlib import Path
from analyze import T,ROOT,OUT,BASE
STAGE=OUT.parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def parse(p):return ast.parse(p.read_text(encoding='utf-8-sig'))
def dump(t):return ast.dump(t,include_attributes=False)
def main():
    controls=read(OUT/'integration_controls.json');public=read(STAGE/'public_report.json')
    author=read(STAGE/'result/author_evaluation.json');roles=read(STAGE/'role_evaluation/report.json')
    source=read(OUT/'review.json');guards=read(OUT/'guard_report.json')
    before=read(BASE/'result/snapshot.json');after=read(STAGE/'result/snapshot.json')
    old_raw=read(BASE/'result/preselection.json');raw=read(STAGE/'result/preselection.json')
    checks=[];bindings={}
    def check(name,ok,detail=None):checks.append(dict(name=name,passed=bool(ok),detail=detail))
    def hashes(name,report):
        bad=[p for p,h in report['source_hashes'].items() if not (ROOT/p).exists() or sha(ROOT/p)!=h]
        check(name,not bad,dict(count=len(report['source_hashes']),mismatches=bad))
    for name,report in [('frozen_source_report',source),('frozen32_guards',guards),('actual_consumer_controls',controls),('fresh_public',public),('full_author_evaluation',author),('known_role_evaluation',roles)]:
        hashes(name+'_bindings_current',report)
    check('actual_native9_controls_pass',controls['all_checks_passed'] and len(controls['checks'])==9)
    check('fresh_full12_controls_pass',public['all_checks_passed'] and all(public['checks'].values()))
    check('known_roles9_checks_pass',roles['all_checks_passed'] and all(roles['checks'].values()))
    check('full_v34_author_constraints_pass',author['passes_all_author_constraints'] is True)
    check('whole_public_snapshot_exact_baseline',after==before)
    check('all687_raw_profiles_exact_baseline',len(raw)==687 and raw==old_raw)
    check('all687_audits_and_scores_exact',after['selection_audit']==before['selection_audit'] and not public['score_changed'])
    check('exact20_working_set_unchanged',public['working_before']==public['working_after']==20 and not public['added_working'] and not public['removed_working'])
    check('fresh701_closed_PN_exact_baseline',after['closed_D1_count']==701 and public['full_PN_recomputed'] is True and public['saved_PN_used_by_algorithm'] is False and read(STAGE/'result/historical_PN_context.json')==read(BASE/'result/historical_PN_context.json'))
    check('helper_exact_final_frozen_proposal',(STAGE/'candidate/engine/reaction_termination.py').read_bytes()==(OUT/'termination_proposal.py').read_bytes() and sha(OUT/'termination_proposal.py')=='555f7455c12a219ce6dc388a346d31f39ba3dd3151b7386adf241b045403dee6')
    changed=[];added=[];missing=[]
    for p in (STAGE/'candidate').rglob('*.py'):
        a=BASE/'candidate'/p.relative_to(STAGE/'candidate')
        if not a.exists():added.append(p.relative_to(STAGE/'candidate').as_posix())
        elif p.read_bytes()!=a.read_bytes():changed.append(p.relative_to(STAGE/'candidate').as_posix())
    for p in (BASE/'candidate').rglob('*.py'):
        if not (STAGE/'candidate'/p.relative_to(BASE/'candidate')).exists():missing.append(p.relative_to(BASE/'candidate').as_posix())
    expected={'engine/level_selection.py','engine/level_evidence_strength.py','engine/fresh_retest_context.py'}
    check('only_three_consumer_seams_plus_one_helper_changed',set(changed)==expected and added==['engine/reaction_termination.py'] and not missing,dict(changed=changed,added=added,missing=missing))
    # Reverse only the reviewed AST seams. Exact equality rules out unrelated
    # score, channel, grouping, threshold, ordinary-mask or spacing changes.
    for name in ['level_evidence_strength.py','fresh_retest_context.py']:
        current=parse(STAGE/'candidate/engine'/name)
        removed=0
        for node in ast.walk(current):
            if isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id=='ordinary_departures':
                old=len(node.keywords);node.keywords=[k for k in node.keywords if k.arg!='role_events'];removed+=old-len(node.keywords)
        check(name+'_only_full_role_keyword_added',removed==1 and dump(current)==dump(parse(BASE/'candidate/engine'/name)))
    current=parse(STAGE/'candidate/engine/level_selection.py')
    fn=next(x for x in current.body if isinstance(x,ast.FunctionDef) and x.name=='ordinary_departures')
    pos=next(i for i,a in enumerate(fn.args.kwonlyargs) if a.arg=='role_events')
    del fn.args.kwonlyargs[pos];del fn.args.kw_defaults[pos]
    fn.body=[x for x in fn.body if not (isinstance(x,ast.ImportFrom) and x.module=='reaction_termination')
             and not (isinstance(x,ast.Assign) and any(isinstance(t,ast.Name) and t.id in ['pattern_known_indices','termination_witnesses'] for t in x.targets))]
    scan=next(x for x in ast.walk(fn) if isinstance(x,ast.For) and isinstance(x.target,ast.Name) and x.target.id=='i')
    scan.body=[x for x in scan.body if not (isinstance(x,ast.If) and any(isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='prior_entry_termination_at' for n in ast.walk(x.test)))]
    check('ordinary_consumer_remainder_AST_exact_baseline',dump(current)==dump(parse(BASE/'candidate/engine/level_selection.py')))
    audit={x['price']:x for x in after['selection_audit']}
    check('active62810_still_no_credited_Aug13_episode',audit[62810.]['decision']=='rejected' and audit[62810.]['reaction_episodes']==[])
    check('59081_physical_end_and_delayed_availability_exact',audit[59081.4]['reaction_episodes']==next(x for x in before['selection_audit'] if x['price']==59081.4)['reaction_episodes'])
    artifacts=[OUT/'integration_controls.json',OUT/'verify_integration.py',Path(__file__),OUT/'review.json',OUT/'diagnostic.json',OUT/'guard_report.json',OUT/'termination_proposal.py',
        STAGE/'public_report.json',STAGE/'run_public.py',STAGE/'result/snapshot.json',STAGE/'result/preselection.json',STAGE/'result/historical_PN_context.json',STAGE/'result/author_evaluation.json',STAGE/'result/working_selection.json',STAGE/'role_evaluation/report.json',
        STAGE/'candidate/engine/reaction_termination.py',STAGE/'candidate/engine/level_selection.py',STAGE/'candidate/engine/level_evidence_strength.py',STAGE/'candidate/engine/fresh_retest_context.py',
        BASE/'result/snapshot.json',BASE/'result/preselection.json',T/'author_62810_accumulation_20261026/source_preferences_v34.json']
    for p in artifacts:bindings[p.relative_to(ROOT).as_posix()]=sha(p)
    report=dict(schema='independent_native_reaction_termination_integration_review_v1',all_checks_passed=all(x['passed'] for x in checks),checks=checks,source_hashes=bindings,
        recommendation='Accept the frozen bounded research integration. It preserves a previously closed repeated-entry termination witness without changing current687 native results. This is not authorization to restore foreign-masked contacts generally, alter runtime, or claim all accumulation attribution solved.',
        actual_functional_test=dict(actual_candidate_used=True,AST_proposal_used_for_this_test=False,
            scoped62810_old_recovered_contact_episode_removed=True,deliberately_omitted_role_context_reproduces_old13_92=True,
            both_origin_only_consumers_receive_full_role_context=True,new_ordinary_contacts_added=False,
            active62810_was_not_previously_a_working_trade=True),
        public_validation=dict(source='root_fresh_full_public_replay_independently_compared',full_closed_D1_count=701,local_window_count=549,
            raw_count=687,all_native_profiles_scores_audits_exact=True,working_count=20,v34_pass=True,known71805_97963_roles_pass=True,
            independently_repeated_full_PN_or_selection=False),
        retained_limits=[
            'The separate scoped62810 fixture demonstrates the causal consumer repair. Active native62810 still has the foreign contact mask and was already rejected, with no Aug13 reaction episode.',
            'The rule only preserves a simultaneous previously closed current-entry plus historical-own-LP termination. A future LP2, a later unrelated entry, or two erased historical roles alone are insufficient.',
            'Current own chop remains chop. No positive displacement subtraction, general chop cutoff, permanent level ban or mandatory continuous holding was added.',
            'Full role context is supplied separately in both origin-only consumers; their ordinary contact inputs remain restricted.',
            'Physical reaction end and later proof availability remain separate, including59081 actual591→601 available610.',
            'Broad channel/accumulation quality and the other foundation-quality tasks remain open. No author price blacklist, new threshold, numerical penalty, trade outcome or earliest historical availability claim is introduced.'
        ],frozen_diagnostic_files_edited=False,candidate_or_runtime_edited_by_reviewer=False,production_promotion_claimed=False,overall_goal_complete=False)
    (OUT/'integration_review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(all_checks_passed=report['all_checks_passed'],checks=len(checks),bindings=len(bindings),failed=[x for x in checks if not x['passed']],sha256=sha(OUT/'integration_review.json')),ensure_ascii=False,indent=2))
if __name__=='__main__':main()
