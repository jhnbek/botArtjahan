"""Exercise public raw=True snapshot API with a verified cached PN context.

Only this engineering harness replaces the expensive full PN producer. Native
discovery, raw API filtering, observer, and serialization all execute normally.
"""
from copy import deepcopy
from dataclasses import asdict
import importlib
from check_integration import NAME, C, d, o
from prepare import OUT, BASE, RAW, ROOT, read, write, sha


def main():
    daily = read(RAW)['bars']
    old_snapshot = read(BASE/'result/snapshot.json')
    asof = old_snapshot['as_of_ms']
    path = BASE/'result/historical_PN_context.json'
    bindings = read(OUT/'source_bindings.json')
    if sha(path) != bindings[path.relative_to(ROOT).as_posix()]:
        raise ValueError('cached_PN_context_checkpoint_hash_mismatch')
    context = read(path)
    closed = [bar for bar in daily if bar['open_time_ms']+o.DAY <= asof]
    if (context['diagnostics']['full_closed_count'] != len(closed)
            or context['diagnostics']['closed_cutoff_ms'] != closed[-1]['open_time_ms']+o.DAY):
        raise ValueError('cached_PN_context_cutoff_mismatch')
    producer = importlib.import_module(NAME+'.engine.historical_PN_context')
    api = importlib.import_module(NAME+'.snapshot')
    native_rows, build_calls = [], []
    def cached(full, local, history, params):
        if (len(full) != len(closed) or len(local) != context['diagnostics']['working_window_count']
                or local[-1].open_time+o.DAY != context['diagnostics']['closed_cutoff_ms']
                or any((bar.open_time, bar.open, bar.high, bar.low, bar.close) !=
                       (row['open_time_ms'], row['open'], row['high'], row['low'], row['close'])
                       for bar, row in zip(full, closed))):
            raise ValueError('cached_PN_context_market_identity_mismatch')
        build_calls.append(dict(full_count=len(full), local_count=len(local), offset=history['start_index']))
        return deepcopy(context)
    original_build = producer.build_historical_PN_context
    original_capture = o.capture_native_foundations
    def capture(levels):
        native_rows.extend(deepcopy([asdict(level) for level in levels]))
        return original_capture(levels)
    source_before = {p.relative_to(C).as_posix():sha(p) for p in C.rglob('*.py')}
    producer.build_historical_PN_context = cached
    o.capture_native_foundations = capture
    try:
        snapshot = api.discover_author_daily_levels(daily, asof, raw=True)
    finally:
        producer.build_historical_PN_context = original_build
        o.capture_native_foundations = original_capture
    reference = read(BASE/'result/preselection.json')
    by_identity = lambda rows: {(x['bsu_index'], x['price']): x for x in rows}
    metadata = snapshot['historical_mirror_observation']
    relations = snapshot['historical_mirror_relations']
    checks = dict(public_raw_api_called=snapshot['raw_candidates_requested'] is True,
        cached_PN_used_once=len(build_calls) == 1,
        raw_preselection_all_records_exactly_equal=by_identity(native_rows) == by_identity(reference),
        full_native_count_preserved=len(native_rows) == len(reference) == 598,
        all_raw_candidates_observed=len(metadata['eligibility']) == len(reference),
        selection_not_evaluated=metadata['working_selection_evaluated'] is False,
        raw_relations_have_unknown_selection=all(x['selected_in_working_snapshot'] is None for x in relations),
        all_raw_eligibility_has_unknown_selection=all(x['selected_in_working_snapshot'] is None for x in metadata['eligibility']),
        raw_refusals_have_unknown_selection=all(x['selected_in_working_snapshot'] is None for x in metadata['relation_refusals']),
        relation_current_closed_asof=all(x['known_at_ms'] == metadata['observed_closed_cutoff_ms'] for x in relations),
        full_PN_endpoint_coverage=metadata['coverage']['full_PN_endpoint_role_coverage_used'] is True,
        candidate_source_unchanged=source_before == {p.relative_to(C).as_posix():sha(p) for p in C.rglob('*.py')})
    write('raw_api_result/snapshot.json', snapshot)
    write('raw_api_result/preselection.json', native_rows)
    write('raw_api_result/summary.json', dict(checks=checks, all_checks_passed=all(checks.values()),
        raw_candidates=len(native_rows), returned_raw_levels=len(snapshot['levels']),
        relations=len(relations), geometric_relation_refusals=len(metadata['relation_refusals']),
        cached_context_build_calls=build_calls, source_bindings={p.relative_to(ROOT).as_posix():sha(p)
            for p in [RAW, path, BASE/'result/preselection.json']}, candidate_sha256=source_before,
        PN_producer_cache_used_in_harness_only=True, full_native_discovery_executed=True))
    if not all(checks.values()):
        raise AssertionError([name for name, passed in checks.items() if not passed])
    print(f'raw API: {len(native_rows)} unchanged native rows, {len(snapshot["levels"])} returned, '
          f'{len(relations)} typed relations; all checks passed.', flush=True)


if __name__ == '__main__':
    main()
