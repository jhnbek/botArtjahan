"""Audit PN parent admissions using history closed at each admission.

This does not change discovery. A pending full-history node is not an author
negative; it only fails to establish the particular PN-parent justification.
The frozen resolver's late-conflict block is preserved as unknown, never
bypassed by reading its proposed graph as accepted output.
"""
from dataclasses import replace
from datetime import datetime, timezone
from time import monotonic
from prepare import OUT, T, ROOT, BASE, read, write, sha
from prefix_review import discovery as d, geometry as g
from pn_causal_lineage import discover_PN_lineage

DAY = 86_400_000


def context(bars):
    params = replace(d.DiscoveryParams(), current_leg_inflection=False)
    structural = d.structure_params(params)
    atrs = g.atr_series(bars, params.atr_period)
    anchors = d.inflection_anchors(bars, params)
    origins = d.pending_reversal_origins(
        bars, params, structural,
        lambda i, kind, atr: d.inflection_context(bars, i, kind, atr, params),
        lambda i, kind, atr: d.historical_mirror_confirmation(bars, i, kind, atr, params),
        anchors, atrs)
    _, events = d.prior_origin_false_breakouts(bars, origins, structural, atrs)
    return events


def identity(bars, origin):
    return (bars[origin['index']].open_time, origin['kind'], origin['price'])


def main():
    started = monotonic()
    source = T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
    rows = read(source)['bars']
    as_of = read(BASE/'own_origin/snapshot.json')['as_of_ms']
    full = [d.Bar(r['open_time_ms'], r['open'], r['high'], r['low'], r['close'], 0.)
            for r in rows if r['open_time_ms']+DAY <= as_of]
    history = __import__(d.__package__+'.level_history', fromlist=['daily_level_history'])
    local, window = history.daily_level_history(full, interval='1d', as_of_ms=as_of)
    offset = window['start_index']
    local_result = discover_PN_lineage(local, as_of_ms=as_of, external_origin_events=context(local))
    assert not local_result['blocked_external_late_reclassification']
    raw_results = OUT/'parent_prefixes'
    raw_results.mkdir(exist_ok=True)
    cache = {}
    audit = []
    for ordinal, origin in enumerate(local_result['retained_origins'], 1):
        known = offset+origin['known_index']
        if known not in cache:
            closed = full[:known+1]
            cutoff = closed[-1].open_time+DAY
            computed = discover_PN_lineage(closed, as_of_ms=cutoff,
                                            external_origin_events=context(closed))
            name = f'parent_prefixes/closed_{known}.json'
            write(name, computed)
            cache[known] = computed, name
        result, name = cache[known]
        target = identity(local, origin)
        nodes = [n for n in result['nodes'] if identity(full, n['origin']) == target]
        assert len(nodes) <= 1
        node = nodes[0] if nodes else None
        blocked = result['blocked_external_late_reclassification']
        retained = [a for a in result['retained_origins'] if identity(full, a) == target]
        if blocked:
            status = 'unknown_resolver_late_conflict'
        elif retained:
            assert retained[0]['known_index'] <= known
            status = 'PN_admission_reproduced'
        elif node and node['status'] == 'suppressed':
            status = 'origin_suppressed_in_historical_context'
        elif node and node['status'] == 'pending':
            status = 'PN_confirmation_not_established_at_local_admission'
        else:
            status = 'unknown_not_same_PN_candidate'
        record = dict(
            identity=dict(open_time_ms=target[0], kind=target[1], price=target[2]),
            date_UTC=datetime.fromtimestamp(target[0]/1000, timezone.utc).date().isoformat(),
            local_origin=origin, original_window_offset=offset,
            admission_global_index=known,
            admission_known_at_ms=full[known].open_time+DAY,
            full_prefix_count=known+1, verdict=status,
            historical_node=node, resolver_blocked=blocked,
            prefix_result=name, prefix_sha256=sha(OUT/name),
            no_author_negative_label_inferred=True)
        audit.append(record)
        print(f'{ordinal}/{len(local_result["retained_origins"])} {target[2]} {status}', flush=True)
    counts = {name:sum(r['verdict']==name for r in audit)
              for name in sorted({r['verdict'] for r in audit})}
    report = dict(
        schema='closed_admission_full_history_PN_parent_audit_v1',
        scope='Read-only PN subset diagnosis, not complete origin truth or a revised selector.',
        as_of_ms=as_of, local_window=window, counts=counts, parents=audit,
        separate_prefixes=len(cache), elapsed_seconds=monotonic()-started,
        no_future_knowledge_used=True, frozen_late_conflict_guard_preserved=True,
        candidate_modified=False, working_model_replaced=False,
        source_bindings={source.relative_to(ROOT).as_posix():sha(source),
                         str((BASE/'own_origin/snapshot.json').relative_to(ROOT).as_posix()):sha(BASE/'own_origin/snapshot.json')})
    write('parent_admission_audit.json', report)
    print(counts, flush=True)


if __name__ == '__main__':
    main()
