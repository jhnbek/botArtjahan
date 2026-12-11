"""Diagnostic removal ablation, NOT a deployable provenance repair.

Remove only PN parents whose own closed admission cannot be reproduced with
the earlier history. Do not introduce old parents as new current vetoes, change
the 18-month candidate window, or disable the LP/prebar rule. This does not
re-resolve local descendants; therefore even a favorable result is not a fix.
Unknown full-prefix outcomes retain baseline behavior and remain unknown.
Later valid admissions are not re-timed here: this measures removal impact only.
"""
from copy import deepcopy
from dataclasses import asdict
import importlib
from time import monotonic
from prepare import OUT, T, ROOT, BASE, read, write, sha
from prefix_review import snapshot, discovery
import pn_causal_lineage as lineage


def key(bar, origin):
    return (bar.open_time, origin['kind'], origin['price'])


def main():
    started = monotonic()
    audit = read(OUT/'parent_admission_audit.json')
    records = {(r['identity']['open_time_ms'], r['identity']['kind'], r['identity']['price']):r
               for r in audit['parents']}
    output = OUT/'shadow_removal'
    output.mkdir(exist_ok=True)
    old = read(BASE/'own_origin/snapshot.json')
    rows = read(T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')['bars']
    real = lineage.discover_PN_lineage
    trace = []

    def removal_only(bars, *, as_of_ms, external_origin_events=()):
        local = real(bars, as_of_ms=as_of_ms, external_origin_events=external_origin_events)
        assert as_of_ms <= audit['as_of_ms'] and not local['blocked_external_late_reclassification']
        assert len(local['retained_origins']) == len(records)
        allowed, removed = [], []
        for origin in local['retained_origins']:
            record = records[key(bars[origin['index']], origin)]
            assert record['local_origin'] == origin
            assert record['admission_known_at_ms'] <= as_of_ms
            if record['verdict'] in ('origin_suppressed_in_historical_context',
                                     'PN_confirmation_not_established_at_local_admission'):
                removed.append(record)
            else:
                allowed.append(origin)
        constraints, events = lineage.scanner.historical_false_breakouts(bars, allowed, as_of_ms=as_of_ms)
        for event in events:
            event.update(context_source='research_causally_retained_PN_subset',
                         origin_status='locally_verified_PN_subset_not_global_level_proof',
                         scope_complete_for_all_foundation_types=False)
        trace.append(dict(parents_before=len(records), parents_after=len(allowed),
                          removed_parents=removed,
                          incomplete_descendant_resolution=True,
                          later_valid_admissions_not_retimed=True,
                          returned_nodes_and_diagnostics_are_baseline_metadata=True,
                          unknowns_retain_baseline_behavior=True))
        return {**local, 'retained_origins':allowed, 'constraints':constraints, 'events':events}

    selector = importlib.import_module(discovery.__package__+'.level_selection')
    select = selector.select_working_levels
    captured = {}

    def capture(bars, levels, params, audit=None):
        captured['preselection'] = deepcopy(levels)
        return select(bars, levels, params, audit=audit)

    lineage.discover_PN_lineage = removal_only
    selector.select_working_levels = capture
    try:
        new = snapshot.discover_author_daily_levels(rows, old['as_of_ms'])
    finally:
        lineage.discover_PN_lineage = real
        selector.select_working_levels = select
    assert len(trace) == 1
    previous = {r['price']:r for r in old['selection_audit']}
    current = {r['price']:r for r in new['selection_audit']}
    kept = lambda records:{p for p, r in records.items() if r['decision']=='kept'}
    prior_set, now_set = kept(previous), kept(current)
    changes = [dict(price=p, before=previous.get(p), after=current.get(p))
               for p in sorted(set(previous)|set(current)) if previous.get(p)!=current.get(p)]
    protected = [107432.6, 123742.2, 125849.7, 94000., 81787., 117896.7, 58042.6]
    negative = [119844.9, 120321., 117374.5, 116998.]
    result = dict(
        schema='PN_parent_removal_diagnostic_ablation_v1',
        candidate_count_before=len(previous), candidate_count_after=len(current),
        selected_before=len(prior_set), selected_after=len(now_set),
        selected_removed=sorted(prior_set-now_set), selected_added=sorted(now_set-prior_set),
        protected_price_preserved={str(p):p in now_set for p in protected},
        protected_origin_and_type_preserved={str(p):p in now_set and all(
            previous[p].get(k)==current[p].get(k) for k in ['bsu_time','bsu_index','confirmed_inflection'])
            for p in protected},
        protected_evidence_changed={str(p):p in current and any(
            previous[p].get(k)!=current[p].get(k) for k in ['origin_evidence','own_current_leg_evidence'])
            for p in protected},
        rejected_neighbors_stay_rejected={str(p):p not in now_set for p in negative},
        focus={str(p):{k:current.get(p,{}).get(k) for k in ['price','bsu_time','decision','reasons','strength_score']}
               for p in [97963.2, 74900., 59081.4]},
        mechanism=trace[0], elapsed_seconds=monotonic()-started,
        deployment_verdict='diagnostic_only_incomplete_provenance_graph_do_not_activate',
        runtime_unchanged=all(sha(ROOT/p)==h for p,h in read(OUT/'runtime_before.json').items()),
        model_retrained=False, production_promoted=False)
    write('shadow_removal/snapshot.json', new)
    write('shadow_removal/preselection.json', [asdict(r) for r in captured['preselection']])
    write('shadow_removal/changed_records.json', changes)
    write('shadow_removal/result.json', result)
    print({k:v for k,v in result.items() if k!='mechanism'}, flush=True)


if __name__ == '__main__':
    main()
