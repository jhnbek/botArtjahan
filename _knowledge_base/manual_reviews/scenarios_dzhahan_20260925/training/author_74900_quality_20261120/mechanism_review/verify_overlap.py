"""Cheap closed-clock controls and six archived contrasts; no PN/selector run."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import runpy
from turn_overlap import DAY_MS, observe_turn_overlap

OUT = Path(__file__).resolve().parent
T = OUT.parent.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
OLD = T / 'qualified_boundary_20261120/mechanism_review'
HASHES = {}


def read(path):
    data = path.read_bytes()
    HASHES[path.relative_to(ROOT).as_posix()] = hashlib.sha256(data).hexdigest()
    return json.loads(data.decode('utf-8-sig'))


def episode(start, physical, known, side='H'):
    return dict(index=start, end_index=known, best=dict(index=start, kind=side,
        reaction_end_index=physical, known_index=known,
        stopping_context=dict(basis='clean_hold', known_index=start)))


def controls():
    bars = [dict(open_time_ms=i * DAY_MS, close=100. + i) for i in range(12)]
    checks = {}
    original = deepcopy(bars)
    for side in ('H', 'L'):
        a, b = episode(2, 6, 6, side), episode(3, 6, 6, side)
        value = observe_turn_overlap(a, b, closed_bars=bars, as_of_ms=12 * DAY_MS)
        checks[side + '_same_direction_shared_end_observed'] = value['relation'] == 'same_direction_shared_physical_end'
        checks[side + '_no_ownership_or_score_permission'] = all(value[k] is False for k in ('causal_ownership_proved','foundation_validity_changed','score_change_authorized','selection_change_authorized'))
        checks[side + '_available_only_after_both_known'] = value['known_index'] == 6 and value['known_at_ms'] == 7 * DAY_MS
        early = observe_turn_overlap(a, b, closed_bars=bars[:6], as_of_ms=6 * DAY_MS)
        checks[side + '_not_visible_before_known_close'] = early['status'] == 'refused'
        delayed = observe_turn_overlap(episode(1, 4, 8, side), episode(6, 9, 9, side), closed_bars=bars, as_of_ms=12 * DAY_MS)
        checks[side + '_delayed_availability_not_physical_overlap'] = delayed['relation'] == 'physical_intervals_disjoint'
        checks[side + '_no_overlap_is_not_independence_proof'] = delayed['overlap_absence_proves_independence'] is False
        checks[side + '_delayed_observation_not_backdated'] = delayed['known_index'] == 9
        opposite = observe_turn_overlap(a, episode(3, 6, 6, 'L' if side == 'H' else 'H'), closed_bars=bars, as_of_ms=12 * DAY_MS)
        checks[side + '_opposite_direction_distinguished'] = opposite['relation'] == 'opposite_direction_intervals_overlap'
        malformed = deepcopy(a); malformed['best'].pop('known_index')
        checks[side + '_missing_clock_refused'] = observe_turn_overlap(malformed, b, closed_bars=bars, as_of_ms=12 * DAY_MS)['status'] == 'refused'
        impossible = episode(3, 8, 6, side)
        checks[side + '_physical_after_availability_refused'] = observe_turn_overlap(a, impossible, closed_bars=bars, as_of_ms=12 * DAY_MS)['status'] == 'refused'
        future_context = deepcopy(a); future_context['best']['stopping_context']['known_index'] = 11
        checks[side + '_future_context_refused'] = observe_turn_overlap(future_context, b, closed_bars=bars, as_of_ms=12 * DAY_MS)['status'] == 'refused'
    missing_bar = bars[:4] + bars[5:]
    checks['noncontiguous_frame_refused'] = observe_turn_overlap(episode(2,6,6), episode(3,6,6), closed_bars=missing_bar, as_of_ms=12*DAY_MS)['reason'] == 'noncontiguous_daily_frame'
    checks['open_bar_refused'] = observe_turn_overlap(episode(2,6,6), episode(3,6,6), closed_bars=bars, as_of_ms=12*DAY_MS-1)['status'] == 'refused'
    malformed = deepcopy(bars); malformed[2]['open_time_ms'] = str(malformed[2]['open_time_ms'])
    checks['malformed_time_refused'] = observe_turn_overlap(episode(2,6,6), episode(3,6,6), closed_bars=malformed, as_of_ms=12*DAY_MS)['status'] == 'refused'
    checks['input_bars_unchanged'] = bars == original
    legacy = episode(2,6,6); legacy['best'].pop('reaction_end_index')
    checks['legacy_physical_assumption_explicit'] = observe_turn_overlap(legacy, episode(3,6,6), closed_bars=bars, as_of_ms=12*DAY_MS)['subject']['physical_end_source'] == 'legacy_known_index'
    return checks


def main():
    checks = controls()
    saved = read(OLD / 'consumer_evidence.json')
    frames = read(OLD / 'guarded_frames.json')
    market = read(T / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')['bars']
    read(T / 'held_PN_catalog_20261030/result/preselection.json')
    read(T / 'held_PN_catalog_20261030/result/snapshot.json')
    harness = runpy.run_path(str(OLD / 'verify.py'))
    modules, _, raw, bars = harness['setup']()
    d, g, selection = (modules[k] for k in ('level_discovery','level_structure','level_selection'))
    cases = []
    for consumer in saved['consumers']:
        price = consumer['price']
        paths = [x for x in saved['attribution']['applied_paths'] if x['subject_price'] == price]
        if not paths:
            cases.append(dict(subject_price=price, status='no_qualified_boundary_in_archived_search', overlaps=[]))
            continue
        path = paths[0]
        cutoff, origin = path['contact_index'], path['subject_origin_index']
        boundary = path['boundary']
        row = next(x for x in raw if x['price'] == price)
        params = d.DiscoveryParams(**next(x['params'] for x in frames['frames'] if x['closed_count'] == cutoff))
        prefix = bars[:cutoff]
        atrs = g.atr_series(prefix, params.atr_period)
        profile = g.level_profile(prefix, price, origin, row['structure']['kind'], d.structure_params(params), atrs)
        chop = selection.interaction_chopping(prefix, price, profile['events'], atrs, params)
        contexts = selection.stopping_contexts(prefix, price, profile['events'], params, chop['runs'], origin_index=origin)
        prior = selection.ordinary_departures(prefix, price, profile['events'], params,
            contexts=contexts, attribution=None, role_events=profile['events'], subject_origin_index=origin)
        boundary_reactions = [x['native_episode'] for x in boundary['native_boundary_qualification']['evidence']
            if x['kind'] == 'native_ordinary_departure']
        overlaps = [observe_turn_overlap(a, b, closed_bars=market[:cutoff], as_of_ms=prefix[-1].open_time+DAY_MS)
            for a in prior for b in boundary_reactions]
        checks[str(price) + '_only_precontact_evidence'] = all(x['status'] == 'observed' and x['known_index'] < cutoff for x in overlaps)
        cases.append(dict(subject_price=price, boundary_price=boundary['price'], cutoff=cutoff,
            guarded_subject_profile_ordinary_reactions=prior, boundary_qualification_reactions=boundary_reactions,
            subject_role_source='Native profile/context/ordinary_departures recomputed with saved exact precontact guards; attribution=None; no PN or selector run.',
            same_frame_subject_foundation_revalidated=False,
            overlaps=overlaps,
            overlap_count=sum(x.get('overlap_observed') is True for x in overlaps),
            limitation='A physical overlap feature alone cannot distinguish two valid levels, prove causal priority or require removal of either.'))
    target = next(x for x in cases if x['subject_price'] == 74900.)
    checks['real_74900_and_76053_share_March_turn_end'] = any(x.get('relation') == 'same_direction_shared_physical_end'
        and x['subject']['contact_index'] == 510 and x['boundary']['contact_index'] == 511 and x['subject']['physical_end_index'] == 516
        for x in target['overlaps'])
    checks['six_subjects_accounted_for'] = len(cases) == 6
    for path in (Path(__file__), OUT / 'turn_overlap.py', OLD / 'verify.py'):
        HASHES[path.relative_to(ROOT).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    # Bind the exact native code used in the cheap guarded subject reconstruction.
    for name in ('level_structure','level_selection','level_discovery','reaction_termination','reaction_credit_context'):
        path = Path(modules[name].__file__) if name in modules else OLD.parent / 'candidate/engine' / (name + '.py')
        HASHES[path.relative_to(ROOT).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    result = dict(schema='turn_overlap_bounded_controls_v1', all_checks_passed=all(checks.values()),
        checks=checks, source_hashes=HASHES, cases=cases,
        new_numeric_threshold=False, runtime_or_candidate_changed=False,
        full_PN_replay=False, full_selector_replay=False,
        expected_use='Record relation evidence beside qualification; do not turn overlap into an automatic rejection or ownership rule.')
    (OUT / 'turn_overlap_controls.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    print(json.dumps(dict(all_checks_passed=result['all_checks_passed'], checks=len(checks),
        failed=[k for k,v in checks.items()if not v],
        cases=[(x['subject_price'],x.get('boundary_price'),x.get('overlap_count'))for x in cases])))
    return 0 if result['all_checks_passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
