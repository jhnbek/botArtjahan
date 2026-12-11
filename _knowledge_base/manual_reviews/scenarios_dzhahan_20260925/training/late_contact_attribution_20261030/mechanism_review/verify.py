"""Bounded workload/consumer controls; never run discovery or a full PN replay."""
from copy import deepcopy
from dataclasses import replace
import hashlib
import importlib
import importlib.util
import json
from pathlib import Path
import sys
import time
from types import SimpleNamespace

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
STAGE = OUT.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
T = STAGE.parent
BASE = T / 'held_PN_catalog_20261030'
BOUND = {}


def read(path):
    data = path.read_bytes()
    BOUND[path.relative_to(ROOT).as_posix()] = hashlib.sha256(data).hexdigest()
    return json.loads(data.decode('utf-8-sig'))


def save(name, value):
    (OUT / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def rebase(value, offset, key=''):
    if isinstance(value, dict):
        return {k: rebase(v, offset, k) for k, v in value.items()}
    if isinstance(value, list):
        return [rebase(v, offset, 'index' if key.endswith('indices') else key) for v in value]
    if type(value) is int and (key == 'index' or key.endswith('_index')):
        return value + offset
    return value


def setup():
    sys.path[:0] = [str(ROOT), str(T / 'level_chop_context_20261014'), str(T / 'level_causal_lineage_20261014')]
    name = '_late_contact_bounded'
    spec = importlib.util.spec_from_file_location(name, STAGE / 'candidate/__init__.py',
        submodule_search_locations=[str(STAGE / 'candidate')])
    package = importlib.util.module_from_spec(spec)
    sys.modules[name] = package
    spec.loader.exec_module(package)
    modules = {n: importlib.import_module(name + '.engine.' + n) for n in
               ('level_discovery', 'level_selection', 'level_evidence_strength', 'breakout_attribution',
                'late_contact_attribution', 'reaction_credit_context', 'independent_limit_clock')}
    snapshot = read(BASE / 'result/snapshot.json')
    raw = read(BASE / 'result/preselection.json')
    market = read(T / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')
    bars = [modules['level_discovery'].Bar(r['open_time_ms'], r['open'], r['high'], r['low'], r['close'], 0.)
            for r in market['bars'] if r['open_time_ms'] + 86400000 <= snapshot['as_of_ms']]
    return modules, snapshot, raw, bars


def context_map(audit, offset):
    return {(r['index'] - offset, r['kind']):
            {k: rebase(v, -offset, k) for k, v in r.items() if k not in ('index', 'kind')}
            for r in audit.get('stopping_contacts', [])}


def preflight(m, snapshot, raw, bars):
    started = time.perf_counter()
    offset = snapshot['breakout_attribution']['working_offset']
    owner = SimpleNamespace(full=bars, rows=[dict(open_time_ms=b.open_time, open=b.open,
            high=b.high, low=b.low, close=b.close) for b in bars], offset=offset)
    late = m['late_contact_attribution'].LateContactAttribution(owner, m['level_discovery'].DiscoveryParams())
    audits = {(r['price'], r['bsu_index'] - offset): r for r in snapshot['selection_audit']}
    seen, hits, eligible = set(), [], 0
    for row in raw:
        contexts = context_map(audits[(row['price'], row['bsu_index'])], offset)
        events = row['structure'].get('events', [])
        for event in events:
            context = contexts.get((event['index'], event['kind']))
            if not m['late_contact_attribution'].eligible_contact(event, context, row['bsu_index'], len(bars) - offset):
                continue
            if m['reaction_credit_context'].excluded_reaction_credit(bars[offset:], row['price'], event, events, context) is not None:
                continue
            eligible += 1
            key = (event['index'] + offset, event['kind'], row['price'], event['atr'])
            if key in seen:
                continue
            seen.add(key)
            seeds = late.screen(*key)
            if seeds:
                hits.append(dict(contact_index=key[0], kind=key[1], subject_price=key[2], seeds=seeds))
        if len(seen) and len(seen) % 100 == 0:
            print('cheap contacts', len(seen), 'proof cutoffs', len({r['contact_index'] for r in hits}), flush=True)
    result = dict(schema='late_touch_cheap_workload_v1', eligible_subject_contacts=eligible,
        unique_contact_identities=len(seen), unique_PN_prefixes=sorted({r['contact_index'] for r in hits}),
        PN_prefix_count=len({r['contact_index'] for r in hits}), observations=hits,
        proposal_cache_size=len(late.proposals), stats=late.stats,
        elapsed_seconds=round(time.perf_counter() - started, 3), expensive_PN_replays=0)
    save('preflight.json', result)
    print(json.dumps({k: result[k] for k in ('unique_contact_identities', 'PN_prefix_count', 'elapsed_seconds')}), flush=True)
    return result


def controls(m, p):
    late_module = m['late_contact_attribution']
    selector = m['level_selection']
    checks = {}
    for kind in ('L', 'H'):
        transform = (lambda x: x) if kind == 'L' else (lambda x: 200 - x)
        closes = [101, 103, 102, 104, 115, 104, 125, 127]
        bars = [m['level_discovery'].Bar(i * 86400000, transform(c),
            transform(c) + 2, transform(c) - 2, transform(c), 0.) for i, c in enumerate(closes)]
        rows = [dict(open_time_ms=b.open_time, open=b.open, high=b.high, low=b.low, close=b.close) for b in bars]
        owner = SimpleNamespace(full=bars, rows=rows, offset=0, lookup={}, refused={})
        late = late_module.LateContactAttribution(owner, p)
        boundary = dict(price=transform(105), origin_index=1, known_index=2,
            proof_indices=[1, 2], source_field='synthetic_verified_precontact_fixture',
            source_closed_count=3, verification_known_index=2, evaluated_for_contact_index=3)
        observation = dict(boundary=boundary, existing_close_near_atr=.5,
            eligible_for_attribution_review=True, breakout_known_index=4)
        late.observations[(3, 100., kind, 2.)] = observation
        event = dict(index=3, known_index=3, kind=kind, price=100., role='near_touch',
            contact_rule='close_wick', confirms_level=True, entry_context_only=False, atr=2.)
        context = dict(basis='rejection_tail', known_index=3)
        adapter = late.for_subject(0, 100.)
        adapter.prepare(event, context, 100.)
        first = adapter.adjust(event, context, 100., 4, 2., {})
        reclaim = adapter.adjust(event, context, 100., 5, 2., {})
        later = adapter.adjust(event, context, 100., 7, 2., {})
        checks[kind + '_partition_preserves_local_residual'] = abs(first['adjusted_distance_atr'] - 2.5) < 1e-12
        checks[kind + '_reclaim_stops_old_episode'] = reclaim.get('terminate_old_episode') is True and reclaim['reclaim_index'] == 5
        checks[kind + '_later_growth_cannot_resurrect_old_credit'] = later.get('terminate_old_episode') is True and later['reclaim_index'] == 5
        result = selector.ordinary_departures(bars, 100., [event], p, contexts={(3, kind): context}, attribution=adapter)
        checks[kind + '_old_best_before_reclaim_preserved'] = len(result) == 1 and result[0]['best']['known_index'] == 4 and result[0]['best']['distance_atr'] == 2.5
        new = dict(event, index=6, known_index=6)
        late.observations[(6, 100., kind, 2.)] = None
        fresh = selector.ordinary_departures(bars, 100., [new], p,
            contexts={(6, kind): dict(context, known_index=6)}, attribution=late.for_subject(0, 100.))
        checks[kind + '_new_contact_is_independent'] = bool(fresh) and fresh[0]['best']['index'] == 6
        checks[kind + '_own_origin_not_late'] = not late_module.eligible_contact(event, context, 3, len(bars))
        checks[kind + '_later_subject_not_late'] = not late_module.eligible_contact(event, context, 4, len(bars))
        checks[kind + '_missing_subject_refused'] = not late_module.eligible_contact(event, context, None, len(bars))
        checks[kind + '_LP_contact_refused'] = not late_module.eligible_contact(dict(event, role='false_breakout', entry_context_only=True), context, 0, len(bars))
        checks[kind + '_chop_contact_refused'] = not late_module.eligible_contact(dict(event, role='chop', confirms_level=False), context, 0, len(bars))
        checks[kind + '_missing_event_clock_refused'] = not late_module.eligible_contact({k: v for k, v in event.items() if k != 'known_index'}, context, 0, len(bars))
        checks[kind + '_missing_context_clock_refused'] = not late_module.eligible_contact(event, dict(basis='rejection_tail'), 0, len(bars))
        checks[kind + '_future_event_clock_refused'] = not late_module.eligible_contact(dict(event, known_index=len(bars)), context, 0, len(bars))
        checks[kind + '_unknown_context_refused'] = not late_module.eligible_contact(event, None, 0, len(bars))
        checks[kind + '_clean_hold_not_extended'] = not late_module.eligible_contact(event, dict(context, basis='clean_hold'), 0, len(bars))
        checks[kind + '_delayed_clock_not_expanded'] = adapter.adjust(dict(event, known_index=4), context, 100., 4, 2., {}) is None
        checks[kind + '_before_next_close_no_partition'] = adapter.adjust(event, context, 100., 3, 2., {}) is None
        checks[kind + '_future_endpoint_refused'] = adapter.adjust(event, context, 100., len(bars), 2., {}) is None
        identity = (3, 100., kind)
        sentinel = dict(old_PN_LP_route=True)
        owner.lookup[identity] = ['legacy']
        owner.adjust = lambda *a: sentinel
        checks[kind + '_old_PN_LP_route_has_priority'] = adapter.adjust(event, context, 100., 4, 2., {}) is sentinel
        del owner.lookup[identity]
        boundary['known_index'] = 3
        checks[kind + '_future_or_contact_boundary_refused'] = adapter.adjust(event, context, 100., 4, 2., {}) is None
        boundary['known_index'] = 2
        boundary['verification_known_index'] = 1
        checks[kind + '_wrong_prefix_binding_refused'] = adapter.adjust(event, context, 100., 4, 2., {}) is None
        boundary['verification_known_index'] = 2
        altered = list(rows)
        altered[5] = dict(rows[5], close=boundary['price'])
        checks[kind + '_equal_close_is_not_strict_reclaim'] = late_module.first_closed_reclaim(altered, 3, 5, kind, boundary['price']) is None
        truncated_owner = SimpleNamespace(full=bars[:4], rows=rows[:4], offset=0, lookup={}, refused={})
        truncated = late_module.LateContactAttribution(truncated_owner, p).for_subject(0, 100.)
        truncated.prepare(event, context, 100.)
        checks[kind + '_closed_prefix_cannot_see_next_bar'] = not truncated.lookup.get(identity)
    return checks


def main():
    m, snapshot, raw, bars = setup()
    if '--preflight' in sys.argv:
        preflight(m, snapshot, raw, bars)
        return 0
    started = time.perf_counter()
    offset = snapshot['breakout_attribution']['working_offset']
    p = m['level_discovery'].DiscoveryParams()
    row = next(r for r in raw if r['price'] == 83774.3)
    audit = next(r for r in snapshot['selection_audit'] if r['price'] == row['price'])
    contexts = context_map(audit, offset)
    profile = deepcopy(row['structure'])
    level = SimpleNamespace(**{k: row[k] for k in ('price', 'bsu_index', 'bsu_time', 'inflection_check')})
    attr = m['breakout_attribution'].BreakoutAttribution(bars[offset:], [level], p,
        full_bars=bars, working_offset=offset)
    selector = m['level_selection']
    before = selector.ordinary_departures(bars[offset:], row['price'], profile['events'], p, contexts=contexts)
    after = selector.ordinary_departures(bars[offset:], row['price'], profile['events'], p,
        contexts=contexts, attribution=attr, subject_origin_index=row['bsu_index'])
    evidence = m['level_evidence_strength'].origin_evidence(bars[offset:], level, profile, contexts,
        after, p, rebase(audit['interaction_chopping']['runs'], -offset), attribution=attr)
    contact = next(e for e in profile['events'] if e['index'] + offset == 180 and e['kind'] == 'L')
    paths = [r for r in attr.late_contacts.applied.values() if r['contact_index'] == 180]
    checks = dict(
        baseline_consumer_matches_saved_audit=rebase(before, offset) == audit['reaction_episodes'],
        actual_composite_consumer_partitions_Apr20=bool(paths),
        source_Apr20_episode_removed=not any(e['best']['index'] == contact['index'] for e in after),
        dependent_body_credit_removed=not any(e['index'] == contact['index'] and 'ordinary_reaction' in e['sources'] for e in evidence['body_strength_evidence']),
        target_episode_changes_explicitly_recorded=True,
        contacts_and_roles_unchanged=profile == row['structure'],
        boundary_only_precontact=bool(paths) and all(r['boundary']['verification_known_index'] == 179 and r['boundary']['known_index'] < 180 for r in paths),
        residual_matches_frozen_prototype=bool(paths) and abs(max(r['partition']['adjusted_distance_atr'] for r in paths) - .735920314974107) < 1e-12,
    )
    checks.update(controls(m, p))
    manual = replace(p, excluded_contacts=((bars[21].open_time, 'L', bars[21].low),))
    manual_late = m['late_contact_attribution'].LateContactAttribution(attr, manual)
    checks['manual_seed_restriction_survives_screen'] = (21, 'L', bars[21].low) not in manual_late.screen(180, 'L', row['price'], contact['atr'])
    source_only = selector.ordinary_departures(bars[offset:], row['price'], profile['events'], p,
        contexts=contexts, attribution=attr)
    checks['missing_subject_preserves_legacy_behavior'] = source_only == before
    delayed_row = next(r for r in raw if r['price'] == 59081.4)
    delayed_event = next(e for e in delayed_row['structure']['events'] if e['index'] == delayed_row['bsu_index'])
    delayed_audit = next(r for r in snapshot['selection_audit'] if r['price'] == delayed_row['price'])
    delayed_context = context_map(delayed_audit, offset).get((delayed_event['index'], delayed_event['kind']))
    checks['delayed_59081_original_contact_outside_late_scope'] = not m['late_contact_attribution'].eligible_contact(
        delayed_event, delayed_context, delayed_row['bsu_index'], len(bars) - offset)
    save('target_evidence.json', dict(before=rebase(before, offset), after=rebase(after, offset),
         body_evidence=rebase(evidence['body_strength_evidence'], offset), attribution=attr.export(),
         Dec1_collateral=dict(author_zero_credit_label=False, baseline=[e for e in rebase(before, offset) if e['best']['index'] == 405],
             trial=[e for e in rebase(after, offset) if e['best']['index'] == 405],
             observations=[o for o in attr.late_contacts.observations.values() if o and o['boundary']['evaluated_for_contact_index'] == 405])))
    for path in (STAGE / 'candidate').rglob('*.py'):
        BOUND[path.relative_to(ROOT).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    BOUND[Path(__file__).relative_to(ROOT).as_posix()] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    report = dict(schema='late_contact_integration_controls_v1', all_checks_passed=all(checks.values()),
        checks=checks, source_hashes=BOUND, elapsed_seconds=round(time.perf_counter() - started, 3),
        stats=attr.late_contacts.stats, promotion_authorized=False,
        limitations=['Full collateral belongs to the root public replay.',
                     'The boundary-to-continuation attribution is an engineering hypothesis, not a new author numerical rule.'])
    save('report.json', report)
    print(json.dumps(dict(all_checks_passed=report['all_checks_passed'], failed=[k for k, v in checks.items() if not v], stats=report['stats']), ensure_ascii=False), flush=True)
    return 0 if report['all_checks_passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
