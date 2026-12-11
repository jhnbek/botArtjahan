"""Source-bound design, computed results, integration API and limits."""
from pathlib import Path
import importlib.util
import json

HERE=Path(__file__).resolve().parent;STAGE=HERE.parent;T=STAGE.parent
spec=importlib.util.spec_from_file_location('_current_mirror_quality_freeze',T/'native_start_priority_20261120/common.py')
c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)
r=c.read(HERE/'result_v2.json');v1=c.read(HERE/'result.json')
source_review=c.read(STAGE/'source_review/report.json')
assert r['all_checks_passed'] and v1['all_checks_passed']
bindings_current=all(c.sha(c.ROOT/p)==h for p,h in r['source_hashes'].items())
assert bindings_current
controls=[]
for row in r['results']:
    controls.append(dict(price=row['price'],origin_index=row['origin_index'],baseline_reproduced=row['native_baseline_matches'],
        before=row['before'],after=row['after'],own_profile_unchanged=row['profile_unchanged'],
        accepted_new_routes=len(row['accepted_routes']),missing_frames=row['missing_counts']))

conditions=[
    dict(condition='Current admission and current native ordinary event',purpose='Only an already consumed reaction can lose part of its quality; this route cannot create a formation or turn an entry-only bar into a native ordinary contact.',
        counterexample='Missing current certificate, own LP, absent current event, wrong original-subject/profile identity all refuse.'),
    dict(condition='Own quote geometry from the contact-close guarded frame through existing own_geometry_params',purpose='An ordinary own-price touch and a foreign-line LP are different observations. Manual constraints remain; historical foreign native events are retained verbatim in the evidence and never rewritten.',
        limit='This own-only observation does not prove historical native admission or permit a trade.'),
    dict(condition='Current group geometric completion no later than contact close',purpose='Allows an already closed current endpoint to be evaluated retrospectively but refuses future group geometry. Actual evaluation remains at closed count701.',
        counterexample='Group completion after contact is refused; same-close458 is accepted only with exact dated endpoint and prior-cross frames460/464.'),
    dict(condition='Same independently qualified boundary and exact subject priority before both crosses',purpose='Prevents interpreting arbitrary later movement or an unsupported future boundary as evidence against the subject. The subject is its real earlier price endpoint, never a different quote or future identity.',
        counterexample='Equal/weaker boundary, future priority cutoff, wrong subject identity, or disputed contact in proof refuses.'),
    dict(condition='Dependency review for every qualification reaction',purpose='Prevents a boundary from winning credit by borrowing a qualification reaction across the same subject.',
        counterexample='A dependent reaction or missing matching dependency record refuses.'),
    dict(condition='Closed cross, closed reclaim, second closed cross within the existing reaction window',purpose='Conservative bounded evidence of a new boundary leg inside the old reaction. Both crossings must meet the existing proximity contract.',
        limit='An engineering hypothesis about path attribution, not an author-specified universal rule or exclusive causal proof.'),
    dict(condition='Subtract only positive expansion from the second crossing onward',purpose='Retains earlier movement and opposite-direction steps, respects prior LP deductions, and cannot increase distance or efficiency.',
        counterexample='LP overlap, reflection symmetry, unchanged pre-second-cross path and no early adjustment are tested.'),
    dict(condition='Current input and parameter binding',purpose='Cached proofs cannot migrate across changed events, contexts, profiles, original subjects, clean configuration or their three guarded parameter frames.',
        limit='OHLC owner data is immutable for one attribution instance; a new historical run constructs a new owner. Direct proof validation also binds the own-contact OHLC prefix.')]

kb=[dict(path='knowledge/catalog/lectures/00d0ea8bc60358b36eb8de36292e2cbfceac930309dd3fce34267774d0846d02/source_unit-0002.md',
    lines=[681,689,701,709],scope='Local levels inside stronger boundaries; contacts/existence alone do not settle working quality.'),
    dict(path='knowledge/catalog/lectures/21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0002.md',
    lines=[577,585,593,623,637,645],scope='Compare the full context, actual reaction/confirmations and executable entries, not merely a tail.'),
    dict(path='knowledge/catalog/lectures/21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0001.md',
    lines=[79,87],scope='Every additional touch strengthens an existing level; no contacts are removed by this consumer.')]
sources=[Path(__file__),HERE/'retrospective_late_transition.py',HERE/'check.py',HERE/'result.json',
    HERE/'current_mirror_reaction_quality_v2.py',HERE/'check_v2.py',HERE/'result_v2.json',
    STAGE/'author_answer.json',STAGE/'source_review/report.json',STAGE/'source_review/group_contract.json',
    T/'group_native_admission_20261120/historical_consumer/new91227_context/summary.json',
    *(c.ROOT/k['path'] for k in kb)]
report=dict(schema='current_mirror_reaction_quality_review_v2',all_checks_passed=True,
    bounded_v1_checks=len(v1['checks']),bounded_v2_checks=len(r['checks']),source_bindings_current=bindings_current,
    current_author_scope=c.read(STAGE/'author_answer.json'),
    engineering_change=dict(negative_quality_consumer=True,new_author_numeric_rule=False,new_weights_or_thresholds=False,
        price_or_date_whitelist=False,current_contacts_and_foreign_roles_preserved=True,own_comparative_formula_unchanged=True,
        current_admission_does_not_assert_historical_admission=True),
    contract_conditions=conditions,primary_KB_context=kb,
    distinction_from_previous_blocker='The prior diagnostic correctly refused historical native mirror admission at391/403. This consumer does not reuse that refused authorization: it observes own quote geometry separately, requires the current already admitted event, and can only reduce current retrospective path quality. All original full-prefix LP1/LP2 facts remain visible.',
    computed_scope=dict(evaluation_closed_count=701,evaluation_known_index=700,
        contact_index=458,contact_date='2026-01-23',first_cross=460,reclaim=462,second_cross=464,
        boundary_price=88565.5,boundary_origin_index=429,exact_subjects=[dict(origin=391,kind='L',price=91227.7),dict(origin=458,kind='H',price=91180.)],
        subject_91227_prior_scores=[2.12,2.12],subject_91180_prior_scores=[7.749593458328338,7.749593458328338],
        boundary_prior_scores=[11.144311081425078,11.22764441475841],
        adjusted_91227_distance=r['direct_partitions']['467']['adjusted_distance_atr'],
        adjusted_91227_efficiency=r['direct_partitions']['467']['adjusted_efficiency'],
        earliest_historical_admission=None,entry_permission=False),
    tested_candidates=controls,
    integration_api=dict(module_file='current_mirror_reaction_quality_v2.py',class_name='CurrentMirrorReactionSubject',
        constructor='CurrentMirrorReactionSubject(existing_outer, original_subject, profile, reaction_bars)',
        expected_chain='SubjectAttribution -> existing HistoricalSecondCrossingSubject(v3) -> CurrentMirrorReactionSubject',
        precedence='Existing outer adjust is called exactly once and its non-None result wins; existing prepare is still called.',
        exports_separate=['prepared','applied','input_refusals'],
        forwarded=['lookup','refused','origin_index','origin_kind','price','offset','owner','late'],
        helper_sha256=c.sha(HERE/'current_mirror_reaction_quality_v2.py')),
    validation_limits=['This bounded check covers six candidates, not all687 selection.',
        'The protected incoming_stop reaction81787 is outside the narrow rejection_tail route, and is preserved; there is no universal incoming_stop veto.',
        'Own mirror existence, current native quality and independent comparative strength remain different consumers.',
        'All687 replay, full PN/public pipeline, v43/group gates and source alias evaluation remain the parent task.',
        'The author did not supply a new numerical reaction threshold or an instruction to delete own contacts.'],
    runtime_candidate_or_active_modified=False,full_PN_recomputed=False,
    source_hashes={c.rel(p):c.sha(p) for p in sources})
c.save(HERE/'review_report.json',report)
print(json.dumps(dict(review_sha256=c.sha(HERE/'review_report.json'),helper_sha256=report['integration_api']['helper_sha256'],checks=len(r['checks'])),ensure_ascii=False))
