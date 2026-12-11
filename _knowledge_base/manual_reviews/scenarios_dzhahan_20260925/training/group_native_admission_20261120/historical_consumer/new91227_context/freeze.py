"""Freeze a concise interpretation of the computed read-only diagnosis."""
from pathlib import Path
import importlib.util
import json

HERE=Path(__file__).resolve().parent
T=HERE.parents[2]
spec=importlib.util.spec_from_file_location('_new91227_freeze_common',T/'native_start_priority_20261120/common.py')
c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)
r=c.read(HERE/'report.json')
checks=dict(r['checks'])
checks.update(
    source_bindings_current=all(c.sha(c.ROOT/path)==digest for path,digest in r['source_hashes'].items()),
    stronger_boundary_at_both_prior_frames=all(v['existing_level_identity']['supported'] for v in r['comparisons'].values()),
    strict_subject_pair_proof_unavailable_at_both_frames=all(v['certificate'] is None for v in r['fresh_subject_pair_and_contact_proofs'].values()),
    physical_contact_not_a_historical_ordinary_mirror=all(v['physical458_mirror_diagnostic_not_subject_substitute'] is None for v in r['fresh_subject_pair_and_contact_proofs'].values()))
summary=dict(schema='new91227_context_frozen_interpretation_v1',checks=checks,all_checks_passed=all(checks.values()),
    subject=dict(price=91227.7,origin_index=391,origin_date='2025-11-17',kind='L'),
    native_basis=dict(contact_date='2026-01-23',contact_index=458,contact_wick_high=91180.,
        contact_atr=2475.1600000000008,end_index=467,end_date='2026-02-01',
        distance_atr=5.773040934727449,efficiency=0.7304794135389089,quality=2.9219176541556355),
    confirmed_current_route_limitation=dict(contact_close=89551.7,next_close=89177.1,boundary=88565.5,
        reason='Next close459 does not cross boundary. Existing late route screens only contact458 to459.',
        historical_v3_refusal='Contact458 is later than existing origin391, outside pre-origin delayed-contact route.'),
    later_sequence=[dict(index=460,date='2026-01-25',close=86625.6,role='first_cross'),
        dict(index=462,date='2026-01-27',close=89202.3,role='closed_reclaim'),
        dict(index=464,date='2026-01-29',close=84599.8,role='second_cross')],
    computed_priority=r['comparison_summary'],
    strict_historical_contract_gaps=[
        dict(scope='Existing subject mirror391/403',reason='Fresh closed-prefix group certificate rejects an additional LP2 owner.',
            endpoint_date='2025-11-17',endpoint_index=391,pattern_indices=[391,392],pattern_dates=['2025-11-17','2025-11-18'],
            owner_index=34,owner_date='2024-11-25',owner_price=92620.,owner_known_index=126,
            refusal='unsupported_or_invalid_foreign_provenance',specific_checks=['singleton_indices','singleton_participation','known_at_endpoint']),
        dict(scope='Actual ordinary contact458 / physical91180',reason='Fresh unscoped native profile marks contact458 as LP1 of two other boundaries; no ordinary physical mirror is returned.',
            foreign_owners=[dict(origin_index=44,date='2024-12-05',price=90530.),dict(origin_index=405,date='2025-12-01',price=90374.4)])],
    semantics=dict(current701_mirror_formation_not_disproved=True,earliest_historical_availability_not_claimed=True,
        current_local_history_projection_differs_from_460_464_full_prefix=True,
        explanation='A historical score and a native formation certificate are separate. Both own scores are calculable, but this does not waive old foreign guards or prove earliest admission.'),
    hypothetical_arithmetic=dict(positive_partition_starts_index=464,
        distance_atr=r['hypothetical_suffix_arithmetic']['adjusted_distance_atr'],
        efficiency=r['hypothetical_suffix_arithmetic']['adjusted_efficiency'],
        only_path_arithmetic=True,all_native_candidate_best_episodes_not_recomputed=True,consumer_authorized=False),
    next_step='A retrospective late-contact route would require an explicit contract for the already admitted current group and individually proved historical contact. Existing v3 guards cannot simply be reused or bypassed; strict historical ordinary-mirror proof fails here. No exclusion or author label inferred.',
    no_candidate_runtime_or_active_changes=True,
    source_hashes={c.rel(p):c.sha(p) for p in [Path(__file__),HERE/'diagnose.py',HERE/'report.json']})
c.save(HERE/'summary.json',summary)
print(json.dumps(dict(checks=checks,summary_sha256=c.sha(HERE/'summary.json')),ensure_ascii=False))
