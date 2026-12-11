"""Bounded read-only audit of a rejected proposal; no selector or PN rerun.

Only independent_review.json is written. Validate saved differences, primary
source bindings and mutation scope; do not manufacture a complete after-audit.
"""
import ast
from hashlib import sha256
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=next(p for p in HERE.parents if (p/'knowledge_bot').is_dir())
BASE=HERE.parent/'author_90025_review_20261019'
hashes={}
checks=[]

def bind(path):
    hashes[path.relative_to(ROOT).as_posix()]=sha256(path.read_bytes()).hexdigest()
    return path

def read(path):
    return json.loads(bind(path).read_text(encoding='utf-8-sig'))

def check(name,condition):
    checks.append(dict(name=name,passed=bool(condition)))

def verify_bindings(name,mapping):
    check(name,all((ROOT/path).is_file() and sha256((ROOT/path).read_bytes()).hexdigest()==digest
                   for path,digest in mapping.items()))
    hashes.update(mapping)

def main():
    experiment=read(HERE/'experiment.json')
    source=read(HERE/'source_review.json')
    provenance=read(HERE/'experiment_provenance.json')
    for name,report,key in [('experiment',experiment,'source_hashes'),
                             ('source_review',source,'source_bindings'),
                             ('provenance',provenance,'source_hashes')]:
        verify_bindings(name+'_frozen_sources_match',report[key])
    raw=read(BASE/'result/preselection.json')
    snapshot=read(BASE/'result/snapshot.json')
    previous_review=read(BASE/'independent_review.json')
    prefs=read(BASE/'source_preferences_v15.json')
    author_eval=read(BASE/'candidate_author_evaluation.json')
    raw_by={r['price']:r for r in raw}
    baseline={r['price']:r for r in snapshot['selection_audit']}
    offsets={baseline[p]['bsu_index']-r['bsu_index'] for p,r in raw_by.items()}
    check('598_raw_and_audit_identities_unique',len(raw)==len(raw_by)==len(baseline)==598)
    check('one_verified_history_index_offset',offsets=={152})
    offset=next(iter(offsets))
    delta=experiment['audit_changes_local_indices']
    delta_by={r['price']:r for r in delta}
    compact_keys=('price','bsu_index','bsu_time','decision','reasons','strength_score',
                  'representative_price','stronger_price','weak_local_origin_hypothesis')
    for change in delta:
        row={k:v for k,v in baseline[change['price']].items() if k in compact_keys}
        row['bsu_index']-=offset
        check('before_delta_exact_'+str(change['price']),row==change['before'])
    check('all19_saved_deltas_preserve_score_and_raw_identity',len(delta_by)==len(delta)==19 and all(
        all(c['before'][k]==c['after'][k] for k in ('price','bsu_index','bsu_time','strength_score'))
        and c['after']['bsu_index']==raw_by[c['price']]['bsu_index'] for c in delta))
    old={p for p,r in baseline.items() if r['decision']=='kept'}
    after_decisions={p:r['decision'] for p,r in baseline.items()}
    after_decisions.update({p:r['after']['decision'] for p,r in delta_by.items()})
    new={p for p,decision in after_decisions.items() if decision=='kept'}
    check('saved_deltas_reconstruct_exact_three_working_replacements',sorted(old-new)==experiment['selected_removed']
          and sorted(new-old)==experiment['selected_added']
          and old-new=={68839.,83774.3,104203.9} and new-old=={68841.7,83755.3,104211.6})
    check('25_working_lines_preserved',len(old)==len(new)==25)
    check('Apr6_working_removed_but_raw_exists',83774.3 not in new and 83774.3 in raw_by
          and experiment['target_83774_excluded'] and experiment['target_83774_raw_preserved'])
    check('90025_working_preserved_85211_not_restored_Apr5_not_newly_selected',
          90025. in new and 85211.1 not in new and 84244. not in new-old
          and experiment['90025_selected'] and not experiment['85211_1_selected']
          and not experiment['unanswered_84244_newly_selected'])
    old10=experiment['old10_constraints']
    check('old10_unchanged_identity_rows_and_frozen_author_pass',len(old10)==10 and author_eval['exact_pairs_pass']
          and all(x['entire_audits_unchanged'] and x['preferred_price'] not in delta_by
                  and x['other_price'] not in delta_by for x in old10))
    active=BASE/'candidate/engine/level_selection.py'
    proposed=HERE/'proposal/level_selection_experiment.py'
    helper=HERE/'proposal/weak_local_origin.py'
    active_text=bind(active).read_text(encoding='utf8')
    proposed_text=bind(proposed).read_text(encoding='utf8')
    insertion='    eligible = mark_weak_local_origins(bars, eligible, records, profiles)\n'
    check('proposal_has_only_one_added_hook',proposed_text.count(insertion)==1
          and proposed_text.replace(insertion,'')==active_text)
    tree=ast.parse(bind(helper).read_text(encoding='utf8'))
    stores=[n for n in ast.walk(tree) if isinstance(n,ast.Subscript) and isinstance(n.ctx,ast.Store)]
    check('helper_subscript_writes_only_diagnostic_and_local_channel_cache',
          {(ast.unparse(n.value),ast.unparse(n.slice)) for n in stores}
          =={('channels','key'),('record',"'weak_local_origin_hypothesis'")})
    updates=[n for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute)
             and n.func.attr in ('update','append','extend','clear','pop','remove','insert','setdefault')]
    check('helper_only_mutates_decision_reasons_beside_diagnostic',len(updates)==1
          and ast.unparse(updates[0].func.value)=='record'
          and {k.arg for k in updates[0].keywords}=={'decision','reasons'})
    fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef))
    check('helper_no_author_labels_price_or_date_inputs',
          [a.arg for a in fn.args.args]==['bars','levels','records','profiles']
          and not any(isinstance(n,ast.Constant) and n.value in (83774.3,83755.3,85211.1,90025.,'2025-04-06')
                      for n in ast.walk(tree)))
    harness=bind(HERE/'experiment.py').read_text(encoding='utf8')
    check('saved_harness_assertions_cover_all598_scores_and_roles',
          "all(old[p]['strength_score']==new[p]['strength_score'] for p in old)" in harness
          and "all(old[p]['stopping_contacts']==new[p]['stopping_contacts']" in harness
          and "old[p]['reaction_episodes']==new[p]['reaction_episodes'] for p in old)" in harness
          and all(c['passed'] for c in experiment['checks'])
          and experiment['counts']['raw']==598)
    # Independent reaction-set calculation from baseline and saved additions.
    # This is provenance comparison, not a new proximity rule or selector run.
    additions={r['price']:r for r in experiment['newly_selected_identities']}
    for transition in provenance['transitions']:
        a,b=transition['old_price'],transition['new_price']
        old_reactions={(e['best']['index'],e['best']['kind']) for e in baseline[a]['reaction_episodes']}
        new_reactions={(e['best']['index']+offset,e['best']['kind']) for e in additions[b]['reaction_episodes']}
        shared=[dict(global_index=i,kind=k) for i,k in sorted(old_reactions & new_reactions)]
        check('reused_reactions_and_new_origin_'+str(b),new_reactions<=old_reactions
              and shared==transition['shared_best_reaction_bars']
              and baseline[a]['bsu_index']==transition['old_global_origin_index']
              and raw_by[b]['bsu_index']+offset==transition['new_global_origin_index']
              and baseline[a]['bsu_index']!=raw_by[b]['bsu_index']+offset)
    journal=ROOT/'_knowledge_base/user_level_feedback.jsonl'
    j16_line=bind(journal).read_text(encoding='utf-8-sig').splitlines()[15]
    j16=json.loads(j16_line)
    warning=source['J16_reselection_regression_warning']
    check('J16_exact_hidden_robot_price_no_BSU',j16==provenance['historical_author_record']['record']
          and j16['price']==83755.3 and j16['action']=='hide_robot_level' and j16['label']=='human_rejected'
          and not any('bsu' in k.lower() or 'origin' in k.lower() for k in j16)
          and sha256(j16_line.encode()).hexdigest()==warning['author_source']['record_line_sha256'])
    check('J16_price_rejection_not_fabricated_Dec1_exact_origin_negative',warning['BSU_date_in_source'] is None
          and warning['new_manual_fixed_BSU_label_created'] is False
          and source['Dec1_attribution_specific_missing_fact']['status']=='no_direct_author_answer_found_in_saved_source_review')
    check('v15_does_not_assign_new_J16_Dec1_exact_label',all(
        x.get('preferred',{}).get('reference_price')!=83755.3
        and x.get('disfavored',{}).get('reference_price')!=83755.3 for x in prefs['preferences']))
    for primary in source['primary_sources']:
        path=ROOT/primary['path']; lines=bind(path).read_text(encoding='utf8').splitlines()
        start,end=primary['full_context_read_lines']
        check('primary_context_and_quotes_'+primary['id'],sha256('\n'.join(lines[start-1:end]).encode()).hexdigest()==primary['full_context_sha256']
              and all(lines[e['line']-1]==e['exact_text'] for e in primary['excerpts']))
    geometry=experiment['Apr6_bar_geometry']
    check('quote_inside_channel_does_not_claim_whole_bar_inside',83518.5<geometry['high']<88560.1
          and geometry['low']<83518.5 and geometry['close']<83518.5
          and geometry['entire_bar_inside_that_channel'] is False)
    check('proposal_explicitly_rejected_and_unpromoted',experiment['promotion_allowed'] is False
          and experiment['production_promotion_allowed'] is False
          and provenance['status']=='diagnostic_rejected_candidate'
          and provenance['candidate_changed'] is False)
    candidate_bindings={p:v for p,v in previous_review['source_hashes'].items()
                        if p.startswith(BASE.relative_to(ROOT).as_posix()+'/candidate/')}
    verify_bindings('all_active_candidate_files_match_previously_reviewed_freeze',candidate_bindings)
    runtime=read(HERE/'runtime_before.json')
    check('all191_runtime_files_unchanged',len(runtime)==191
          and all(sha256((ROOT/p).read_bytes()).hexdigest()==v for p,v in runtime.items()))
    bind(Path(__file__))
    check('review_bound_files_unchanged_during_check',all(sha256((ROOT/p).read_bytes()).hexdigest()==v for p,v in hashes.items()))
    result=dict(schema='independent_rejected_weak_local_proposal_review_v1',
        all_checks_passed=all(c['passed'] for c in checks),checks=checks,source_hashes=hashes,
        review_method='Bounded read-only source/code/hash and saved-delta audit; selector, discovery and PN graph NOT rerun.',
        coverage_limits=[
            'The experiment persists19 compact changed audit rows, not an independent full after-audit. All598 score/role invariance is supported by frozen harness assertions and the only new hook mutation scope; this reviewer did not independently execute598 selection again.',
            'Hash validation of cited inputs is not an exhaustive independent reading of the192-source search inventory.',
            'Current-cutoff channel qualification is retrospective; early candidate or channel availability is not established.'
        ],
        assessment='Reject promotion of this proposal. Preserve active author_90025 research candidate and v15 labels.',
        findings=[
            'The saved deltas remove Apr6 working identity while preserving its raw existence, all ten exact-origin constraints and manual90025 working selection.',
            'Three working identities change:68839→68841.7,83774.3→83755.3,104203.9→104211.6. Each new identity reuses an existing best-reaction set. This does not establish improved author alignment.',
            'Robot85211.1 remains rejected; this observed wick must not be equated with an author-assigned unique BSU for manual85211.',
            'J16 is an explicit hide_robot_level record for83755.3, with few contacts/no strong reaction. It is not a manual drawing record and supplies no BSU date. Preserve its working-price warning without inventing a Dec1 exact-origin negative or blanket candle exclusion.',
            'Apr6 High lies inside the observed channel but the candle Low and Close leave it below. Quoted-price membership alone does not reproduce the complete primary-source local/chop distinction.',
            'Primary sources permit later strengthening and distinguish weak channel interiors, with contextual exceptions. They do not establish this proposal as a universal numerical selection law.'
        ],
        required_corrections=[],
        requirements_before_any_new_promotion=[
            'Resolve event attribution and full prewindow response/channel evidence before proposing another general gate.',
            'Retain unknown exact origins for newly selected lines; do not manufacture author approval or disapproval from proximity.',
            'If a revised proposal is later promoted, preserve a complete after-audit and independently exercise the revised selector.'
        ],
        counts=dict(raw=598,working_before=25,working_after=25,changed_audit_rows=19,working_replacements=3,runtime_files_checked=191),
        candidate_or_runtime_changed_by_review=False,promotion_allowed=False,
        appropriate_rejection=True,candidate_promotion_allowed=False)
    (HERE/'independent_review.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(dict(all_checks_passed=result['all_checks_passed'],checks=len(checks),source_hashes=len(hashes),
        failed=[c['name'] for c in checks if not c['passed']])))
    return 0 if result['all_checks_passed'] else 1

if __name__=='__main__':
    raise SystemExit(main())
