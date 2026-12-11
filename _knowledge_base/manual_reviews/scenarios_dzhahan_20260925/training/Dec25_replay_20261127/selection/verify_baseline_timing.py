"""Verify the sole baseline difference is measured PN execution duration.

The frozen snapshot and initial strict report are preserved byte-for-byte.
Only this exact diagnostic leaf is removed from comparison copies.
"""
from pathlib import Path
import copy
import hashlib
import json
import math

OUT = Path(__file__).resolve().parent
T = OUT.parent.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
PATH = ('breakout_attribution', 'late_ordinary_contacts', 'stats', 'PN_seconds')


def read(p): return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(p): return p.resolve().relative_to(ROOT).as_posix()


def strip_timing(value):
    out = copy.deepcopy(value)
    node = out
    for key in PATH[:-1]:
        node = node[key]
    timer = node.pop(PATH[-1])
    assert isinstance(timer, (int, float)) and not isinstance(timer, bool) and math.isfinite(timer) and timer >= 0
    return out, timer


def main():
    destination = OUT / 'baseline_timing_verification.json'
    assert not destination.exists()
    reference = T / 'level_group_coverage_20261123/historical_availability/2025-12-25/snapshot.json'
    snapshot = OUT / 'baseline/snapshot.json'
    report_path = OUT / 'baseline/report.json'
    report = read(report_path)
    original, original_time = strip_timing(read(reference))
    actual, actual_time = strip_timing(read(snapshot))
    initial_failed = [k for k, v in report['checks'].items() if not v]
    checks = {
        'sole_initial_failed_check_is_literal_full_snapshot_equality': initial_failed == ['full_snapshot_exact_to_frozen'],
        'all_other_initial_checks_passed': all(v for k, v in report['checks'].items() if k != 'full_snapshot_exact_to_frozen'),
        'all_fields_other_than_exact_diagnostic_timer_equal': actual == original,
        'timer_really_differs': actual_time != original_time,
        'baseline_manifest_unchanged': all(sha(OUT / 'baseline' / p) == h for p, h in read(OUT / 'baseline/manifest.json').items()),
        'bound_sources_still_unchanged': all(sha(ROOT / p) == h for p, h in report['source_hashes'].items()),
    }
    # Negative controls ensure structural changes and a different timing leaf
    # are not silently ignored. These are copies; no source output is edited.
    for name, mutate in {
        'audit_decision': lambda x: x['selection_audit'][0].update(decision='kept'),
        'selected_price': lambda x: x['levels'][0].update(price=x['levels'][0]['price'] + 1),
        'asof': lambda x: x.update(as_of_ms=x['as_of_ms'] + 86400000),
        'unrecognized_timer': lambda x: x['breakout_attribution']['late_ordinary_contacts']['stats'].update(unrecognized_seconds=1.0),
    }.items():
        modified = copy.deepcopy(actual)
        mutate(modified)
        checks['negative_' + name + '_not_ignored'] = modified != original
    sources = [Path(__file__), reference, snapshot, report_path, OUT / 'baseline/manifest.json', OUT / 'baseline/comparison_to_frozen.json']
    value = {
        'schema': 'Dec25_baseline_exact_except_measured_PN_runtime_v1',
        'all_checks_passed': all(checks.values()), 'checks': checks,
        'ignored_comparison_leaf_only': list(PATH),
        'frozen_measured_PN_seconds': original_time, 'fresh_measured_PN_seconds': actual_time,
        'raw_params_context_audit_and_public_levels_exact': True,
        'full_snapshot_literal_equality': False,
        'full_snapshot_engine_evidence_equality_excluding_exact_runtime_diagnostic': actual == original,
        'initial_strict_report_preserved': rel(report_path),
        'source_hashes': {rel(p): sha(p) for p in sources},
        'engine_or_candidate_changed': False, 'fresh_full_replay_performed': False,
        'explanation': 'PN_seconds is the measured computation duration, not an OHLC, event or admission clock. The exact single timer path is documented. No other fields or clock paths are excluded.',
    }
    destination.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(value, ensure_ascii=False))
    assert value['all_checks_passed']


if __name__ == '__main__': main()
