"""Independent checks of the saved complete Dec25 replays; no engine execution."""
from pathlib import Path
from datetime import datetime
from copy import deepcopy
import hashlib
import json
import math

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
ASOF = 1766620800000
DAY = 86400000
CLOCK_FIELDS = ('known_at_ms', 'available_at_ms', 'available_after_close_ms',
                'observed_closed_cutoff_ms', 'evaluated_after_close_ms', 'requested_as_of_ms')
READ_PATHS = set()


def read(path):
    READ_PATHS.add(path)
    return json.loads(path.read_text(encoding='utf-8-sig'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate(bindings, base=ROOT):
    return all(sha(base / name) == digest for name, digest in bindings.items())


def identity(row):
    return row['price'], row['bsu_time'], row['bsu_index']


def without_execution_duration(snapshot):
    result = deepcopy(snapshot)
    stats = result['breakout_attribution']['late_ordinary_contacts']['stats']
    value = stats.pop('PN_seconds')
    assert type(value) in (int, float) and math.isfinite(value) and value >= 0
    return result


def main():
    assert not (OUT / 'independent_result_review.json').exists()
    capture = read(OUT / 'capture/verification_final.json')
    baseline = read(OUT / 'selection/baseline/snapshot.json')
    trial = read(OUT / 'selection/trial/snapshot.json')
    reference_path = T / 'level_group_coverage_20261123/historical_availability/2025-12-25/snapshot.json'
    reference = read(reference_path)
    baseline_verification = read(OUT / 'selection/baseline_verification.json')
    market_path = T / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
    bars = [b for b in read(market_path)['bars'] if b['open_time_ms'] + DAY <= ASOF]
    checks = {
        'capture_verified': capture['all_checks_passed'],
        'capture_source_hashes_match': validate(capture['source_hashes']),
        'baseline_exact_except_one_execution_duration': without_execution_duration(baseline) == without_execution_duration(reference),
        'baseline_timing_verification_pass': baseline_verification['all_checks_passed'],
        'input_429_closed_D1': len(bars) == 429 and bars[-1]['open_time_ms'] + DAY == ASOF,
        'input_exact_market_prefix': bars == read(OUT / 'capture/closed_bars.json'),
        'prior_research_artifacts_unchanged': validate(read(OUT / 'baseline.json')),
        'runtime_223_sources_unchanged': validate(read(OUT / 'runtime_before.json')),
    }
    frame_facts = {}
    future_clocks = []

    def check_clocks(value, path):
        if isinstance(value, dict):
            for key, item in value.items():
                current = path + '.' + key
                if key in CLOCK_FIELDS:
                    if isinstance(item, (int, float)) and item > ASOF:
                        future_clocks.append({'path': current, 'value': item})
                check_clocks(item, current)
        elif isinstance(value, list):
            for i, item in enumerate(value):
                check_clocks(item, f'{path}[{i}]')

    for name, snapshot in [('baseline', baseline), ('trial', trial)]:
        folder = OUT / 'selection' / name
        report = read(folder / 'report.json')
        selected = read(folder / 'selector_selected_levels.json')
        raw = read(folder / 'preselection.json')
        audit = snapshot['selection_audit']
        kept = [r for r in audit if r['decision'] == 'kept']
        if name == 'baseline':
            checks[name + '_producer_data_checks_pass'] = all(v for k, v in report['checks'].items() if k != 'full_snapshot_exact_to_frozen')
        else:
            checks[name + '_producer_checks_pass'] = report['all_checks_passed']
        checks[name + '_producer_sources_match'] = validate(report['source_hashes'])
        checks[name + '_output_manifest_matches'] = validate(read(folder / 'manifest.json'), folder)
        checks[name + '_correct_cutoff'] = snapshot['as_of_ms'] == ASOF and snapshot['closed_D1_count'] == len(bars)
        checks[name + '_orders_and_active_model_off'] = not snapshot['automatic_orders_allowed'] and not snapshot['active_model_connected']
        checks[name + '_selector_and_audit_identical_set'] = {identity(x) for x in kept} == {identity(x) for x in selected}
        checks[name + '_selector_and_audit_equal_count'] = len(selected) == len(kept)
        checks[name + '_unique_selector_identities'] = len({identity(r) for r in selected}) == len(selected)
        checks[name + '_unique_audit_identities'] = len({identity(r) for r in audit}) == len(audit)
        checks[name + '_ordered_raw_and_audit_identities_match'] = [identity(r) for r in raw] == [identity(r) for r in audit]
        checks[name + '_origins_inside_closed_prefix'] = all(0 <= r['bsu_index'] < len(bars) for r in audit)
        checks[name + '_origin_dates_match_bar_indices'] = all(
            int(datetime.fromisoformat(r['bsu_time']).timestamp() * 1000) == bars[r['bsu_index']]['open_time_ms']
            for r in audit)
        checks[name + '_public_subset_of_working'] = {identity(x) for x in snapshot['levels']} <= {identity(x) for x in selected}
        checks[name + '_actual_full_API_not_suffix'] = report['scope']['full_public_API'] and report['scope']['complete_postselection_tail_executed']
        checks[name + '_no_cached_inputs_substituted'] = not report['scope']['frozen_raw_or_params_substituted'] and not report['scope']['PN_cache_substituted']
        check_clocks(snapshot, name)
        check_clocks(selected, name + '.selector_selected_levels')
        check_clocks(raw, name + '.preselection')
        check_clocks(read(folder / 'selection_params.json'), name + '.selection_params')
        frame_facts[name] = {'raw_count': report['raw_count'], 'working_count': len(kept),
                             'public_count': len(snapshot['levels']), 'working_prices': [r['price'] for r in kept],
                             'original_producer_all_checks_passed': report['all_checks_passed']}
    checks['recorded_availability_clocks_not_after_cutoff'] = not future_clocks
    old = {identity(r) for r in baseline['selection_audit'] if r['decision'] == 'kept'}
    new = {identity(r) for r in trial['selection_audit'] if r['decision'] == 'kept'}
    sources = sorted(READ_PATHS | {Path(__file__)})
    result = {'schema': 'independent_Dec25_full_output_review_v1', 'checks': checks,
              'all_checks_passed': all(checks.values()), 'frames': frame_facts,
              'removed_working': sorted(old - new), 'added_working': sorted(new - old),
              'future_clocks': future_clocks, 'clock_fields_checked': CLOCK_FIELDS,
              'baseline_full_snapshot_exact': baseline == reference,
              'sole_ignored_execution_metadata': 'breakout_attribution.late_ordinary_contacts.stats.PN_seconds',
              'historical_import_resolution_claimed': False,
              'all_historical_dates_verified': False, 'profitability_inference': False,
              'source_hashes': {p.relative_to(ROOT).as_posix(): sha(p) for p in sources}}
    (OUT / 'independent_result_review.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({k: result[k] for k in ('all_checks_passed', 'frames', 'removed_working', 'added_working')}, ensure_ascii=False))
    if not result['all_checks_passed']:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
