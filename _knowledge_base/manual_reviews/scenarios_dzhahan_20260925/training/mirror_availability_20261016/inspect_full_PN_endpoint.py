"""Read-only diagnosis of a full PN role omitted by the working projection."""
from copy import deepcopy
import json
from check_integration import fixture, d, h, o, r, s
from prepare import OUT, BASE, ROOT, RAW, read, write, sha


def main():
    bars, rows, params, atrs, lineage, context = fixture()
    baseline = read(OUT/'engineering/observation_from_frozen_preselection.json')
    target = baseline['relations'][0]
    old, later = target['old_index'], target['origin_index']
    offset = context['working_offset']
    global_old = old+offset
    resolution = lineage['full_history_resolution']
    full_events = [e for e in resolution['events']
                   if any(c['index'] == global_old and c['kind'] == target['old_kind']
                          for c in e.get('suppressed_contacts', []))]
    local_events = [e for e in params.automatic_origin_events
                   if any(c['index'] == old and c['kind'] == target['old_kind']
                          for c in e.get('suppressed_contacts', []))]
    retained = [a for a in resolution['retained_origins']
                if any(e['origin_index'] == a['index'] and e['origin_price'] == a['price']
                       for e in full_events)]
    ids = {a['lineage_node_id'] for a in retained}
    nodes = [node for node in resolution['nodes'] if node['id'] in ids]
    ledger = [entry for entry in resolution['causal_state_ledger'] if entry.get('node_id') in ids]
    relations = [entry for entry in resolution['historical_relations']
                 if entry.get('parent_id') in ids or entry.get('child_id') in ids]
    raw = read(RAW)['bars']
    proof = next(p for p in baseline['foundation_proofs'] if p['origin_index'] == later)
    full_for_guard = h.rebase_bar_indices(deepcopy(full_events), -offset)
    observed = r.historical_relation(bars, old, later, target['origin_kind'], foundation=proof,
        atrs=atrs, params=params, foreign_events=[*params.automatic_origin_events, *full_for_guard],
        prior_foundations=[], classify_piercing=o.classify_level_piercing,
        min_separation_bars=d.DiscoveryParams().paranormal_lookback,
        prehistory=context['prehistory'])
    guard = BASE/'november_research/historical_relation.py'
    lines = guard.read_text(encoding='utf-8').splitlines()
    guard_line = next(i+1 for i, line in enumerate(lines) if 'historical_endpoint_is_observed_foreign_false_breakout' in line)
    write('engineering/full_PN_endpoint_coverage_gap.json', dict(
        status='concrete_omitted_foreign_LP_blocks_existing_guard', candidate_changed=False,
        original_fixture_detection=target,
        old_endpoint_global=dict(index=global_old, **raw[global_old]),
        later_origin_global=dict(index=later+offset, **raw[later+offset]),
        full_PN_events=full_events, effective_local_endpoint_events=local_events,
        retained_parent_origins=retained, complete_parent_nodes=nodes,
        complete_parent_causal_ledger=ledger, parent_historical_relations=relations,
        projected_parent_present=any(a['index']+offset == full_events[0]['origin_index']
                                     and a['price'] == full_events[0]['origin_price']
                                     for a in lineage['retained_origins']),
        relation_with_full_endpoint_roles=observed,
        endpoint_scope='The omitted LP applies to the old Nov13 low, not to Jan14 origin.',
        ordinary_geometry=dict(low=raw[global_old]['low'], close=raw[global_old]['close'],
            foreign_quote=full_events[0]['origin_price'],
            closes_back_above_foreign_quote=raw[global_old]['close'] > full_events[0]['origin_price']),
        guard_source=dict(path=guard.relative_to(ROOT).as_posix(), sha256=sha(guard), line=guard_line,
            exact_context='\n'.join(lines[guard_line-3:guard_line+2]),
            authority='Existing conservative prototype engineering guard; not a new author quote.'),
        minimal_plan=[
            'Keep native PN graph, params, discovery, strength and selection unchanged.',
            'Read full_history_resolution.events and rebase a deep copy by minus working offset.',
            'Pass all causal full-PN roles involving either endpoint to the observer guard, retaining negative parent coordinates.',
            'Union with existing local events by exact role, endpoint/contact, parent identity and known-close identity; preserve both provenance records for semantic duplicates.',
            'For any ordinary-departure observer revalidation, include only intersecting in-window contact events; never use negative indices as Python bar subscripts.',
            'Explicitly report full-PN event coverage and test this omitted actual event, then rerun engineering and full raw/working snapshots.',
            'If the conservative guard rejects the known author-positive pair, keep author label and report scope unresolved; do not whitelist the price/date or weaken the guard to regain one positive.'
        ],
        source_bindings={p.relative_to(ROOT).as_posix():sha(p) for p in
                         [RAW, BASE/'result/historical_PN_context.json', guard]}))
    print(json.dumps(dict(full_events=len(full_events), projected_parent_present=False,
                          result=observed['reason']), ensure_ascii=False), flush=True)


if __name__ == '__main__':
    main()
