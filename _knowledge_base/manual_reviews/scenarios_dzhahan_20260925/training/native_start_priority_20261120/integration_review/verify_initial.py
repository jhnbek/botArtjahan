"""Bounded integration audit; no PN, selector, candidate edits or provider audit."""
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import ast
import hashlib
import importlib
import importlib.util
import json
import sys

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
BASE = T / 'author_touch_entry_quality_20261120/candidate_confirmations'
NEW = OUT / 'candidate'
DAY = 86400000


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def package(path, name):
    sys.path[:0] = [str(ROOT), str(T / 'level_chop_context_20261014'),
                    str(T / 'level_causal_lineage_20261014')]
    spec = importlib.util.spec_from_file_location(name, path / '__init__.py',
        submodule_search_locations=[str(path)])
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return importlib.import_module(name + '.engine.level_selection')


def main():
    before = package(BASE, '_integration_initial_base')
    after = package(NEW, '_integration_initial_trial')
    discovery = importlib.import_module('_integration_initial_trial.engine.level_discovery')
    late = importlib.import_module('_integration_initial_trial.engine.late_contact_attribution')
    checks = {}
    checks['independent_comparison_module_byte_exact'] = (
        (BASE / 'engine/independent_strength.py').read_bytes()
        == (NEW / 'engine/independent_strength.py').read_bytes())
    checks['PN_body_and_origin_evidence_preserved_except_subject_binding'] = False
    old_tree = ast.parse((BASE / 'engine/level_evidence_strength.py').read_text(encoding='utf-8'))
    new_tree = ast.parse((NEW / 'engine/level_evidence_strength.py').read_text(encoding='utf-8'))
    for node in ast.walk(new_tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == 'ordinary_departures':
            node.keywords = [kw for kw in node.keywords if kw.arg not in ('subject_origin_index', 'subject_origin_kind')]
    checks['PN_body_and_origin_evidence_preserved_except_subject_binding'] = ast.dump(old_tree) == ast.dump(new_tree)
    params = discovery.DiscoveryParams()
    bars = [discovery.Bar(i * DAY, 100., 103., 99., 101.6, 0.) for i in range(12)]
    event = dict(index=0, kind='L', price=100., atr=1., known_index=0,
        role='touch', contact_rule='close_wick', confirms_level=True)
    contexts = {(0, 'L'): dict(basis='rejection_tail', known_index=0, arrival_atr=0.)}
    minimum_proof = dict(known_index=10, known_at_ms=11 * DAY)
    old = before.ordinary_departures(bars, 100., [event], params, 1.5,
        contexts=deepcopy(contexts), minimum_evidence=minimum_proof)
    new = after.ordinary_departures(bars, 100., [event], params, 1.5,
        contexts=deepcopy(contexts), minimum_evidence=minimum_proof)
    checks['no_attribution_legacy_reaction_exact'] = new == old and bool(new)
    best = new[0]['best']
    checks['minimum_evidence_does_not_backdate'] = (
        best['reaction_end_index'] == 0 and best['known_index'] == 10
        and best['known_at_ms'] == 11 * DAY and best['minimum_evidence'] == minimum_proof)

    # Exercise only the adapter. The priority provider is deliberately replaced
    # by a tiny typed stub and is neither reviewed nor executed here.
    full = [discovery.Bar(i * DAY, 101., 130., 90., 105., 0.) for i in range(12)]
    for i, close in ((7, 105.), (8, 112.), (9, 114.), (10, 108.)):
        full[i] = discovery.Bar(i * DAY, 101., 130., 90., close, 0.)
    rows = [dict(open_time_ms=b.open_time, open=b.open, high=b.high, low=b.low, close=b.close) for b in full]
    owner = SimpleNamespace(full=full, rows=rows, offset=5, lookup={}, refused={})
    boundary = dict(price=110., origin_index=1, origin_kind='H', known_index=4,
        known_at_ms=5 * DAY, proof_indices=[1, 4], source_field='synthetic_closed_proof',
        verification_known_index=6, source_closed_count=7)
    calls = []
    adapter = SimpleNamespace(owner=owner, frame_valid=True, observations={},
        stats={'screened_contacts': 0}, priority_observations={},
        guarded_discovery_params={7: object()}, applied={}, terminations={})
    adapter.screen = lambda *args: [(1, 'H', 110.)]
    adapter.certificates = lambda *args: [deepcopy(boundary)]
    adapter.priority = SimpleNamespace(compare=lambda subject, proof, **kwargs:
        (calls.append((deepcopy(subject), kwargs['cutoff'])) or {'supported': True}))
    subject = late.SubjectAttribution(adapter, 0, 100., 'L')
    touch = dict(event, index=2, known_index=2, atr=10.)
    context = dict(basis='rejection_tail', known_index=2)
    first = subject.adjust(touch, context, 100., 3, 10., {})
    checks['actual_contact_and_subject_offset_applied_once'] = calls == [(
        {'origin_index': 5, 'kind': 'L', 'price': 100.}, 7)]
    checks['positive_cross_partition_preserves_preboundary_gain'] = (
        first is not None and first['adjusted_displacement'] == 10.
        and first['breakout_excluded_positive_gain'] == 2.)
    continuation = subject.adjust(touch, context, 100., 4, 10., {})
    checks['continuation_excluded_after_first_cross'] = (
        continuation['adjusted_displacement'] == 10.
        and continuation['breakout_excluded_positive_gain'] == 4.)
    overlap = subject.adjust(touch, context, 100., 4, 10., {3: 2.})
    checks['existing_LP_gain_not_deducted_twice'] = (
        overlap['already_excluded_positive_gain'] == 2.
        and overlap['breakout_excluded_positive_gain'] == 2.
        and overlap['adjusted_displacement'] == 10.)
    reclaim = subject.adjust(touch, context, 100., 5, 10., {})
    checks['closed_reclaim_terminates_without_raw_credit'] = (
        reclaim['terminate_old_episode'] is True and reclaim['reclaim_index'] == 10
        and reclaim['known_at_ms'] == 11 * DAY)
    checks['no_next_closed_bar_no_adjustment'] = subject.adjust(touch, context, 100., 2, 10., {}) is None
    for name, origin, price, kind in (
        ('wrong_subject_price_refused', 0, 101., 'L'),
        ('missing_subject_kind_refused', 0, 100., None),
        ('non_late_origin_refused', 2, 100., 'L')):
        probe = late.SubjectAttribution(adapter, origin, price, kind)
        checks[name] = probe.adjust(touch, context, 100., 3, 10., {}) is None
    second = late.SubjectAttribution(adapter, 1, 100., 'L')
    second.prepare(touch, context, 100.)
    checks['same_quote_different_origin_not_same_priority_cache'] = (
        len(calls) == 2 and calls[-1][0]['origin_index'] == 6)
    third = late.SubjectAttribution(adapter, 0, 100., 'H')
    third.prepare(touch, context, 100.)
    checks['same_quote_different_origin_kind_not_same_priority_cache'] = (
        len(calls) == 3 and calls[-1][0]['kind'] == 'H')
    delayed = dict(touch, known_index=3)
    checks['delayed_contact_not_unadjustedly_partitioned'] = subject.adjust(delayed, context, 100., 4, 10., {}) is None
    owner.lookup[(7, 100., 'L')] = ['legacy']
    legacy = object()
    owner.adjust = lambda *args: legacy
    checks['legacy_origin_route_precedence_preserved'] = subject.adjust(touch, context, 100., 3, 10., {}) is legacy

    bounded_path = OUT / 'bounded_result/report.json'
    bounded = json.loads(bounded_path.read_text(encoding='utf-8'))
    checks['six_saved_own_comparisons_equal'] = len(bounded['own_comparisons']) == 6 and all(x['equal'] for x in bounded['own_comparisons'])
    checks['six_saved_native_baselines_exact'] = all(bounded['checks'][str(price) + '_baseline_episodes_exact'] for price in (83774.3, 67307.3, 71805.2, 74900.0, 90025.0, 117896.7))
    arithmetic = []
    for row in bounded['attribution']['applied_paths']:
        part = row['partition']
        raw = sum(step['directional_step'] for step in part['steps'])
        full_path = sum(abs(step['directional_step']) for step in part['steps'])
        prior = sum(step['already_excluded_positive_gain'] for step in part['steps'])
        removed = sum(step['breakout_excluded_positive_gain'] for step in part['steps'])
        arithmetic.append(abs(part['adjusted_displacement'] - max(0., raw-prior-removed)) < 1e-8
            and abs(part['adjusted_path'] - max(0., full_path-prior-removed)) < 1e-8)
    checks['all_47_saved_partition_arithmetic_consistent'] = len(arithmetic) == 47 and all(arithmetic)
    checks['bounded_result_has_no_full_selection_claim'] = (
        bounded['full701_or_selector_replayed'] is False and bounded['selected_levels_recomputed'] is False)
    checks['known_acceptance_controls_remain_unresolved'] = (
        bounded['September117896_native_episodes_unchanged'] is False
        and next(r for r in bounded['summary'] if r['price'] == 74900.)['after_contacts'] == [510, 694])
    sources = [Path(__file__), bounded_path, OUT / 'run_bounded.py',
        OUT / 'controls_review/report.json', BASE / 'engine/independent_strength.py',
        NEW / 'engine/independent_strength.py']
    for name in ('late_contact_attribution.py', 'breakout_attribution.py',
                 'level_selection.py', 'level_evidence_strength.py', 'breakout_path.py'):
        sources.append(NEW / 'engine' / name)
        if (BASE / 'engine' / name).exists():
            sources.append(BASE / 'engine' / name)
    report = dict(schema='native_start_priority_initial_integration_review_v1',
        all_checks_passed=all(checks.values()), checks=checks,
        promote_candidate=False, full_selection_verified=False,
        provider_implementation_audited=False, PN_or_selector_executed=False,
        scope='Four initial integration seams, synthetic adapter controls and saved six-consumer arithmetic.',
        initial_bounded_summary=bounded['summary'],
        findings=[
            dict(severity='acceptance_blocker', location='bounded_result/report.json:summary',
                 detail='Apr20 is removed and own strength is unchanged, but native Sep18 confirmation of 117896.7 and Apr29 reversal of 74900 are still removed. A higher precontact score alone does not establish exclusive movement ownership.'),
            dict(severity='clock_metadata_gap', location='candidate/engine/late_contact_attribution.py:211-217,274-276',
                 detail='Initial top-level boundary clock includes mirror and qualification, but not the later closed-start priority decision. Formation time and allocation availability must be represented separately; parent is addressing this in candidate_dependency.'),
        ],
        limitations=['No provider source inspection or provider hash binding in this initial review.',
            'Synthetic priorities are adapter stubs, not independent evidence of market ownership.',
            'Old working-selection exclusions remain separate; no new labels or entry permissions.',
            'Passing technical checks is not full v41 quality acceptance or promotion.'],
        source_hashes={str(p.relative_to(ROOT)).replace('\\', '/'): sha(p) for p in sources})
    target = HERE / 'initial_review.json'
    target.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'checks': len(checks), 'all_checks_passed': report['all_checks_passed'],
        'failed': [k for k, v in checks.items() if not v], 'report_sha256': sha(target)}))
    return 0 if report['all_checks_passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
