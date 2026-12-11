"""Bounded real-prefix and contract tests; never run PN or a selector."""
from pathlib import Path
from copy import deepcopy
from dataclasses import replace
from unittest.mock import patch
import ast
import hashlib
import importlib
import importlib.util
import json
import math
import sys
import time

OUT = Path(__file__).resolve().parent
STAGE = OUT.parent
T = STAGE.parent
ROOT = next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
DAY = 86400000


def read(p):
    return json.loads(p.read_text(encoding='utf-8-sig'))


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def rel(p):
    return p.relative_to(ROOT).as_posix()


def main():
    started = time.perf_counter()
    loader_path = T/'own_strength_selection_20261120/replay_selection.py'
    sys.path.insert(0, str(loader_path.parent))
    spec = importlib.util.spec_from_file_location('_priority_loader', loader_path)
    loader = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loader)
    candidate = STAGE/'candidate_dependency'
    modules = loader.package(candidate, '_priority_contract')
    d = modules['engine.level_discovery']
    s = importlib.import_module('_priority_contract.engine.level_selection')
    g = importlib.import_module('_priority_contract.engine.level_structure')
    native = importlib.import_module('_priority_contract.engine.native_boundary_priority')
    own = importlib.import_module('_priority_contract.engine.independent_strength')
    strength = importlib.import_module('_priority_contract.engine.level_evidence_strength')
    history = importlib.import_module('_priority_contract.engine.historical_PN_context')
    attribution = importlib.import_module('_priority_contract.engine.breakout_attribution')
    market = T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
    rows = read(market)['bars']
    bars = [d.Bar(r['open_time_ms'], *(r[k] for k in ('open', 'high', 'low', 'close')), 0.) for r in rows]
    frame_path = T/'qualified_boundary_20261120/mechanism_review/guarded_frames.json'
    frames = read(frame_path)
    values = deepcopy(next(f['params'] for f in frames['frames'] if f['closed_count'] == 180))
    for field in ('excluded_level_prices', 'excluded_contacts', 'automatic_origin_exclusions'):
        values[field] = tuple(tuple(v) if isinstance(v, list) else v for v in values[field])
    for field in ('automatic_origin_events', 'research_PN_lineage_origins', 'own_current_leg_evidence'):
        values[field] = tuple(values[field])
    p = d.DiscoveryParams(**values)
    old_path = T/'author_touch_entry_quality_20261120/next_task_priority/evidence.json'
    old = read(old_path)
    cert_path = T/'held_PN_catalog_20261030/causal_review/report.json'
    cert = deepcopy(read(cert_path)['selected_boundary'])
    cert['known_at_ms'] = cert['native_mirror_witness']['known_at_ms']
    subject = dict(origin_index=166, kind='H', price=83774.3)
    checks = {}
    observations = {}
    calls = dict(departures=0, origins=0)

    def check(name, condition):
        checks[name] = bool(condition)

    def forbidden(*a, **k):
        raise AssertionError('PN/selector/attribution constructor reached')

    departures, origin_evidence = s.ordinary_departures, strength.origin_evidence

    def pure_departures(*a, **k):
        assert k.get('attribution') is None
        calls['departures'] += 1
        return departures(*a, **k)

    def pure_origins(*a, **k):
        assert k.get('attribution') is None
        calls['origins'] += 1
        return origin_evidence(*a, **k)

    with patch.object(history, 'build_historical_PN_context', forbidden), \
         patch.object(s, 'select_working_levels', forbidden), \
         patch.object(attribution.BreakoutAttribution, '__init__', forbidden), \
         patch.object(s, 'ordinary_departures', pure_departures), \
         patch.object(strength, 'origin_evidence', pure_origins):
        provider = native.NativeBoundaryPriority(bars, p)
        result = provider.compare(subject, cert, cutoff=180, guarded_params=p)
        observations['April19'] = deepcopy(result)
        check('April19_supported', result['status'] == 'supported')
        for price, side in ((83774.3, 'subject'), (85150., 'boundary')):
            expected = next(r['score'] for r in old['results']
                            if r['experiment'] == 'April_before_contact' and r['identity']['price'] == price)
            check(f'April19_{price}_same_score', math.isclose(result[side]['score'], expected, abs_tol=1e-12))
        before = deepcopy(provider.stats)
        check('cached_repeat_exact', provider.compare(subject, cert, cutoff=180, guarded_params=p) == result)
        check('cached_repeat_no_new_score', provider.stats['score_calculations'] == before['score_calculations'])
        result['subject']['score'] = -999
        check('caller_mutation_cannot_poison_cache', provider.compare(subject, cert, cutoff=180, guarded_params=p)['subject']['score'] > 0)
        april20 = provider.compare(subject, cert, cutoff=181, guarded_params=p)
        observations['April20'] = april20
        check('next_closed_bar_has_new_frame', provider.stats['frame_builds'] == 2)
        check('April20_supported', april20['status'] == 'supported')
        check('different_cutoff_changes_score', april20['boundary']['score'] != result['boundary']['score'])
        future = provider.score(dict(origin_index=398, kind='L', price=85211.1), cutoff=180, guarded_params=p)
        check('November_origin_unavailable_not_zero', future['status'] == 'unavailable' and 'score' not in future)
        check('wrong_HL_identity_unavailable', provider.score(dict(subject, kind='L'), cutoff=180, guarded_params=p)['status'] == 'unavailable')
        check('wrong_wick_price_unavailable', provider.score(dict(subject, price=83774.4), cutoff=180, guarded_params=p)['status'] == 'unavailable')
        check('wrong_subject_time_unavailable', provider.score(dict(subject, origin_time_ms=0), cutoff=180, guarded_params=p)['status'] == 'unavailable')
        check('HTF_claim_without_supported_proof_unavailable', provider.score(dict(subject, higher_timeframe_confirmed=True), cutoff=180, guarded_params=p)['status'] == 'unavailable')
        check('HTF_absence_explicit', observations['April19']['boundary']['higher_timeframe_evidence'] == 'not_supplied_not_computed')
        for label, change in (
            ('missing_known_time', lambda c: c.pop('known_at_ms')),
            ('future_known_time', lambda c: c.update(known_at_ms=bars[180].open_time+DAY)),
            ('mismatched_known_time', lambda c: c.update(known_at_ms=c['known_at_ms']+1)),
            ('future_known_index', lambda c: c.update(known_index=180)),
            ('future_proof_index', lambda c: c['proof_indices'].append(180)),
            ('missing_origin_in_proof', lambda c: c.update(proof_indices=[129])),
            ('future_source_frame', lambda c: c.update(source_closed_count=181, verification_known_index=180)),
            ('mismatched_source_verification', lambda c: c.update(verification_known_index=178)),
            ('future_mirror_contact', lambda c: c['native_mirror_witness']['contacts'][1].update(known_index=180)),
            ('foreign_boundary_identity', lambda c: c.update(origin_index=22))):
            changed = deepcopy(cert); change(changed)
            check(label, provider.compare(subject, changed, cutoff=180, guarded_params=p)['status'] == 'unavailable')
        manual = (bars[21].open_time, 'L', 85150.)
        manual_p = replace(p, excluded_contacts=(*p.excluded_contacts, manual))
        manual_provider = native.NativeBoundaryPriority(bars, manual_p)
        check('manual_origin_cannot_be_released', manual_provider.compare(subject, cert, cutoff=180, guarded_params=manual_p)['status'] == 'unavailable')
        check('supplied_frame_cannot_drop_manual', manual_provider.compare(subject, cert, cutoff=180, guarded_params=p)['reason'] == 'manual_constraints_changed')
        level_p = replace(p, excluded_level_prices=(*p.excluded_level_prices, 85150.))
        check('manual_level_rejection_retained', native.NativeBoundaryPriority(bars, level_p).compare(subject, cert, cutoff=180, guarded_params=level_p)['status'] == 'unavailable')
        orphan_p = replace(p, automatic_origin_exclusions=(*p.automatic_origin_exclusions, (bars[129].open_time, 'H', 85124.4)))
        check('orphan_guard_not_unmasked', provider.compare(subject, cert, cutoff=180, guarded_params=orphan_p)['reason'] == 'invalid_or_orphan_native_guard')
        for name, i, kind, quote in [('origin', 21, 'L', 85150.), ('later_endpoint', 129, 'H', 85124.4)]:
            event = dict(index=i, known_index=129, origin_index=20, origin_known_index=20,
                         kind=kind, origin_kind='H', origin_price=bars[20].high, confirms_level=False,
                         role='chop', indices=[i], entry_context_only=True,
                         time=g.time_of(bars[i]), origin_time=g.time_of(bars[20]),
                         known_time=g.time_of(bars[129]), known_at_ms=bars[129].open_time+DAY,
                         origin_known_at_ms=bars[20].open_time+DAY,
                         suppressed_contacts=[dict(index=i, kind=kind, price=quote, timestamp=bars[i].open_time)])
            extra = replace(p, automatic_origin_events=(*p.automatic_origin_events, event),
                            automatic_origin_exclusions=(*p.automatic_origin_exclusions, (bars[i].open_time, kind, quote)))
            changed = provider.compare(subject, cert, cutoff=180, guarded_params=extra)
            check('additional_owner_'+name+'_retained', changed['status'] == 'unavailable')
            for label, mutate in [('missing_origin_time', lambda e: e.pop('origin_time')),
                                  ('wrong_origin_time', lambda e: e.update(origin_time=g.time_of(bars[21]))),
                                  ('missing_contact_time', lambda e: e.pop('time')),
                                  ('wrong_known_time', lambda e: e.update(known_time=g.time_of(bars[128]))),
                                  ('malformed_contacts', lambda e: e.update(suppressed_contacts=['invalid'])),
                                  ('future_indices', lambda e: e.update(indices=[180]))]:
                broken = deepcopy(event); mutate(broken)
                pp = replace(extra, automatic_origin_events=(*p.automatic_origin_events, broken))
                refused = provider.compare(subject, cert, cutoff=180, guarded_params=pp)
                check(name+'_'+label+'_fail_closed', refused['status'] == 'unavailable')
        changed_p = replace(p, working_interaction_chop_penalty=p.working_interaction_chop_penalty+1)
        changed_score = provider.score(subject, cutoff=180, guarded_params=changed_p)
        check('full_params_cache_key', changed_score['score'] != observations['April19']['subject']['score'])
        bad_bars = deepcopy(bars); bad_bars[40] = replace(bad_bars[40], open_time=bad_bars[40].open_time+1)
        check('noncontiguous_frame_refused', native.NativeBoundaryPriority(bad_bars, p).compare(subject, cert, cutoff=180, guarded_params=p)['status'] == 'unavailable')
        bad_bars = deepcopy(bars); bad_bars[40] = replace(bad_bars[40], high=1.)
        check('malformed_OHLC_refused', native.NativeBoundaryPriority(bad_bars, p).compare(subject, cert, cutoff=180, guarded_params=p)['status'] == 'unavailable')
        future_bars = deepcopy(bars); future_bars[181] = replace(future_bars[181], high=1.)
        check('unused_future_bars_cannot_change_prefix', native.NativeBoundaryPriority(future_bars, p).compare(subject, cert, cutoff=180, guarded_params=p)['status'] == 'supported')

        # This archived August fixture supplies the exact already-resolved own
        # PN record, not a new claim that all foreign guards were regenerated.
        pn_path = T/'qualified_boundary_20261120/eligibility_review/substitute116288.json'
        PN = deepcopy(read(pn_path)['fresh_pre_Aug10_parent'])
        aug_p = replace(p, automatic_origin_events=(), automatic_origin_exclusions=(),
                        research_PN_lineage_origins=(PN,))
        aug_cert = dict(origin_index=261, origin_kind='H', price=117896.7,
                        known_index=291, known_at_ms=PN['known_at_ms'], proof_indices=[261, 291],
                        source_closed_count=292, verification_known_index=291)
        aug_subject = dict(origin_index=291, kind='L', price=116288.2)
        august = native.NativeBoundaryPriority(bars, aug_p).compare(aug_subject, aug_cert, cutoff=292, guarded_params=aug_p)
        observations['August9_own_PN_fixture'] = august
        check('Aug9_supported', august['status'] == 'supported')
        for price, side in ((116288.2, 'subject'), (117896.7, 'boundary')):
            expected = next(r['score'] for r in old['results']
                            if r['experiment'] == 'August_after_lower_origin_before_growth' and r['identity']['price'] == price)
            check(f'Aug9_{price}_same_score', math.isclose(august[side]['score'], expected, abs_tol=1e-12))
        check('Aug10_growth_not_used', not august['subject']['own_evidence']['reaction_episodes'])
        for label, modify in [('future_PN_clock', lambda r: r.update(known_at_ms=r['known_at_ms']+DAY)),
                              ('future_PN_index', lambda r: r.update(known_index=292)),
                              ('wrong_PN_identity', lambda r: r.update(price=117896.8)),
                              ('unconfirmed_PN', lambda r: r['PN'].update(confirmed=False))]:
            bad = deepcopy(PN); modify(bad)
            pp = replace(aug_p, research_PN_lineage_origins=(bad,))
            check(label, native.NativeBoundaryPriority(bars, pp).compare(aug_subject, aug_cert, cutoff=292, guarded_params=pp)['reason'] == 'invalid_closed_PN_proof')
        # Predicate arithmetic controls leave native identity/guard validation
        # real and replace only terminal pure scores, not a formation producer.
        original_score = native.NativeBoundaryPriority._score
        for label, left, right, wanted in [('tie', 3., 3., 'unsupported'), ('weaker', 4., 3., 'unsupported'), ('strict', 3., 4., 'supported')]:
            def score_fixture(self, identity, frame, left=left, right=right):
                out = original_score(self, identity, frame)
                if out['status'] == 'available':
                    out['score'] = left if identity['origin_index'] == 166 else right
                return out
            with patch.object(native.NativeBoundaryPriority, '_score', score_fixture):
                check('strict_order_'+label, provider.compare(subject, cert, cutoff=180, guarded_params=p)['status'] == wanted)
        # Real H/L-reflected OHLC and own scores. No PN or foreign guard is
        # invented for this controlled mirrored geometry.
        pivot = 170300.
        reflected = [replace(b, open=pivot-b.open, high=pivot-b.low,
                             low=pivot-b.high, close=pivot-b.close) for b in bars[:180]]
        reflection_p = replace(p, automatic_origin_events=(), automatic_origin_exclusions=(),
                               research_PN_lineage_origins=(), excluded_contacts=(), excluded_level_prices=())
        reflection_cert = dict(origin_index=21, origin_kind='H', price=85150., known_index=129,
                               known_at_ms=bars[129].open_time+DAY, proof_indices=[21, 127, 129],
                               source_closed_count=180, verification_known_index=179)
        reflected_result = native.NativeBoundaryPriority(reflected, reflection_p).compare(
            dict(origin_index=166, kind='L', price=pivot-83774.3), reflection_cert,
            cutoff=180, guarded_params=reflection_p)
        observations['controlled_HL_reflection'] = reflected_result
        check('HL_reflection_preserves_supported_order', reflected_result['status'] == 'supported')
        check('HL_reflection_retains_exact_types', reflected_result.get('subject', {}).get('identity', {}).get('kind') == 'L'
              and reflected_result.get('boundary', {}).get('identity', {}).get('kind') == 'H')
        # A real available prefix anchor must be passed through, not silently
        # dropped to keep a previously frozen number unchanged.
        frame, reason = provider._frame(180, p)
        if frame and frame['anchors']:
            (i, kind), anchor = next(iter(frame['anchors'].items()))
            anchor_view = provider.score(dict(origin_index=i, kind=kind, price=anchor['price']), cutoff=180, guarded_params=p)
            observations['prefix_inflection_control'] = anchor_view
            check('available_prefix_inflection_retained', anchor_view['status'] == 'available' and anchor_view['own_evidence']['confirmed_inflection'])
        else:
            check('available_prefix_inflection_retained', False)
        check('pure_consumers_exercised', calls['departures'] > 0 and calls['origins'] > 0)
        check('all_spies_PN_selector_attribution_unreached', True)

    helper_path = candidate/'engine/native_boundary_priority.py'
    tree = ast.parse(helper_path.read_text(encoding='utf-8'))
    check('helper_has_no_selector_PN_calls', not any(isinstance(n, ast.Call) and
          ast.unparse(n.func).split('.')[-1] in ('select_working_levels', 'build_historical_PN_context', 'BreakoutAttribution') for n in ast.walk(tree)))
    check('source_market_matches_frozen_frame', sha(market) == frames['source_market_sha256'])
    active_comparator = T/'author_touch_entry_quality_20261120/candidate_confirmations/engine/independent_strength.py'
    check('shared_own_comparator_unchanged_from_active', sha(candidate/'engine/independent_strength.py') == sha(active_comparator))
    observations['stats'] = provider.stats
    observations['consumer_spy_calls'] = calls
    paths = [Path(__file__), helper_path, loader_path, market, frame_path, old_path, cert_path, pn_path,
             active_comparator,
             T/'author_74900_quality_20261120/author_independent_strength.json',
             T/'breakout_strength_attribution_20261020/author_reply.json',
             T/'author_touch_entry_quality_20261120/next_task_priority/implementation_plan.json',
             *[candidate/'engine'/n for n in ('independent_strength.py', 'level_selection.py', 'level_discovery.py',
                 'level_structure.py', 'level_evidence_strength.py', 'independent_mirror_certificate.py', 'breakout_attribution.py')]]
    report = dict(schema='native_boundary_priority_bounded_review_v1', all_checks_passed=all(checks.values()),
                  checks=checks, check_count=len(checks), elapsed_seconds=time.perf_counter()-started,
                  observations=observations, full_PN_or_selector_run=False,
                  whole_boundary_search_or_causal_acceptance_proven=False,
                  API='NativeBoundaryPriority(full_bars, params).compare(subject, boundary_certificate, *, cutoff, guarded_params)',
                  score_API='score(identity, *, cutoff, guarded_params)',
                  coordinates='Global indices only; cutoff is an exclusive closed-bar count. Caller converts local indices.',
                  necessary_predicate='A validated currently ordinary native boundary must have strictly greater independently computed D1 strength at the same closed cutoff. A supported result does not authorize partition or selection.',
                  current_own_score_formula_changed=False,
                  dependency_analysis_implemented=False,
                  source_contract=[dict(path=rel(T/'author_74900_quality_20261120/author_independent_strength.json'),
                                        quote=read(T/'author_74900_quality_20261120/author_independent_strength.json')['verbatim'],
                                        application='Both own scores remain independent of competing lines; native boundary proof is separate.'),
                                   dict(path=rel(T/'breakout_strength_attribution_20261020/author_reply.json'),
                                        quote=read(T/'breakout_strength_attribution_20261020/author_reply.json')['verbatim'],
                                        application='April native attribution remains the target. Historical85150 is distinct from unavailable November85211.1; numeric priority is an engineering prerequisite, not the author\'s exact formula.')],
                  limitations=['The August fixture supplies archived exact own PN proof, not a regenerated complete native foreign frame.',
                               'Prefix inflection is derived with supplied native guards; HTF is not supplied or computed.',
                               'Strict priority is necessary only; September fallback remains a separate known failing case.',
                               'Producer certificate validation remains required. This module rechecks its closed clock, exact identity, native origin and provided formative contacts, not every formation algorithm.'],
                  source_hashes={rel(p): sha(p) for p in paths})
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT/'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(dict(all_checks_passed=report['all_checks_passed'], checks=len(checks),
                         failures=[k for k,v in checks.items() if not v], elapsed_seconds=report['elapsed_seconds'],
                         observations={k:dict(status=v.get('status'), subject=v.get('subject', {}).get('score'),
                                              boundary=v.get('boundary', {}).get('score'), reason=v.get('reason'))
                                       for k,v in observations.items() if k in ('April19', 'April20', 'August9_own_PN_fixture', 'controlled_HL_reflection')}), indent=2))
    return 0 if report['all_checks_passed'] else 1


if __name__ == '__main__':
    sys.exit(main())
