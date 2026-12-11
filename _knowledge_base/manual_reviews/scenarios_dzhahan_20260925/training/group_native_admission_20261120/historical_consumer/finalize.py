"""Freeze consumer proposal and meaningful bounded native regression checks."""
import json
from pathlib import Path
from run import common,HERE,T,PREVIOUS,REVIEW,read,save,sha,rel

assert not (HERE/'report.json').exists()
first=read(HERE/'result.json');final=read(HERE/'result_v2.json')
sources={}
for report in (first,final):
    for name,digest in report['source_hashes'].items():
        assert sha(common.ROOT/name)==digest,name
        if name in sources:assert sources[name]==digest,name
        sources[name]=digest
for p in HERE.iterdir():
    if p.is_file():sources[rel(p)]=sha(p)
prior=read(REVIEW/'report.json')
for p in prior['primary_KB']:
    sources[p['path']]=sha(common.ROOT/p['path'])
source_answer=T/'author_90597_rejection_20261120/author_answer.json'
sources[rel(source_answer)]=sha(source_answer)
contract=final['prepared']['contract'];last=final['direct_partitions']['466']
report=dict(schema='historical_second_crossing_consumer_proposal_v1',
    status='bounded_native_consumer_checks_passed_full_population_integration_remaining',
    helper=dict(path=rel(HERE/'historical_second_crossing_v2.py'),sha256=sha(HERE/'historical_second_crossing_v2.py'),
        copy_as='engine/historical_second_crossing.py',
        integration='Wrap the existing SubjectAttribution once per exact (origin_index, price, kind) with HistoricalSecondCrossingSubject(base, level.structure, params.working_reaction_bars). Existing base routes keep precedence; export prepared/applied separately.',
        API=['prepare_transition(late,event,context,profile,reaction_bars=...)','transition_contract(...)',
             'partition_after_second_crossing(rows,contract,last_index,atr,already_excluded=None)',
             'HistoricalSecondCrossingSubject(base_subject,profile,reaction_bars)']),
    implemented_policy=[
        'Only an actual older ordinary close-wick contact of an already admitted current mirror group is considered; the existing rejection-tail context remains required.',
        'Reconstruct the earlier actual wick identity and its ordinary mirror witness with an exact shared earlier anchor. Never substitute the later selected price in the earlier strength comparison.',
        'Require the same native qualified boundary and strictly greater existing independent own score on the two closed prefixes before first and second crossing. Dependency checks and all foreign guards remain active.',
        'Require first close-cross, strict closed reclaim and second close-cross within the existing reaction window. Both crossings use the existing next-close/proximity observer and its unchanged0.5ATR parameter.',
        'Keep the whole path through the bar preceding second crossing. The existing breakout_path_partition arithmetic removes only the second crossing extension beyond the boundary and following positive continuation. Negative steps and previously deducted LP gains retain existing treatment.',
        'A later reclaim ends this old reaction under the existing reclaim policy. The ordinary native consumer retains any previously closed best reaction.',
        'Current evaluation time and historical physical transition time are separate. The current mirror geometry clock is not asserted to be earliest historical discovery admission or an early trading permission.'
    ],
    engineering_hypothesis=True,exclusive_cause_required=False,exclusive_cause_proved=False,
    user_universal_rule_claimed=False,new_weights_or_thresholds=False,hardcoded_prices_in_helper=False,
    actual_result=dict(subject_price=90597.,physical_identity=contract['physical_identity'],
        current_identity=contract['current_identity'],shared_prior_contacts=contract['shared_prior_contacts'],
        sequence=contract['sequence'],boundary_price=contract['second_boundary']['price'],
        first_prior_own_scores=dict(subject=contract['first_priority']['subject']['score'],boundary=contract['first_priority']['boundary']['score']),
        second_prior_own_scores=dict(subject=contract['second_priority']['subject']['score'],boundary=contract['second_priority']['boundary']['score']),
        current_evaluation_known_index=700,historical_transition_known_index=464,earliest_historical_admission=None,
        native_before=final['before'],native_after=final['after'],
        remaining_distance_atr=last['adjusted_distance_atr'],remaining_efficiency=last['adjusted_efficiency'],
        ordinary_close_path_positive_partition=last['breakout_excluded_positive_gain'],
        complete_own_view_unchanged=final['own_view_unchanged'],own_score=final['own_score'],
        exact_current_working_selection_recomputed=False),
    accepted_controls=final['accepted_controls'],
    checks=final['checks'],all_checks_passed=final['all_checks_passed'],
    verification=dict(new_single_PN_prefix459=True,PN459_seconds=8.92519810050726,
        full701PN_replayed=False,final_consumer_harness_new_PN_calls=0,
        missing_cached_prefixes=final['missing_cached_frames'],
        exact_rows='701closed; source cache contains one later unclosed row which is filtered before all native consumer calls.',
        preserved_first_attempt=dict(helper_sha256='b67a7066f8eca9fb77394bab0800d3f6d3780a4384c48a9a3225356a06937515',
            failure='Some second-crossing boundary proposals originated after the first crossing, causing an out-of-range prefix lookup.',
            corrected='Generic seed.origin_index < first_cross filter before any qualification or score request.'),
        preserved_initial_passed_result=rel(HERE/'result.json'),
        final_v2_changes='Added exact subject/profile BSU binding, existing first-cross proximity contract, corrected native-strength metadata and completed missing459frame;15checks expandedto21.'),
    cache_frames=[rel(HERE/'closed_459_guarded_frame.json'),rel(REVIEW/'closed_460_guarded_frame.json'),rel(PREVIOUS/'public_result/guarded_frames.json')],
    remaining=['Root integrates the helper into an isolated candidate and exports its evidence.',
        'Full population raw/own invariance, author-v42 selection, nearby/rejected controls and prior adjacent/late/origin routes remain integration checks; this bounded report does not claim a complete working-selector acceptance.'],
    primary_KB_context=prior['primary_KB'],
    active_runtime_changed=False,previous_stage_engine_changed=False,
    source_count=len(sources),source_hashes=sources)
save(HERE/'report.json',report)
print(json.dumps(dict(path=rel(HERE/'report.json'),sha256=sha(HERE/'report.json'),checks=len(report['checks']),sources=len(sources)),ensure_ascii=False))
