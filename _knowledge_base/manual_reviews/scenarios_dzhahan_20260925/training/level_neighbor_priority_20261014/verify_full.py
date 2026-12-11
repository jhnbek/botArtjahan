"""Independently regenerate the frozen candidate and check replay parity.

The ablation is installed only during working selection. Future invalid OHLC
are deliberately appended after the cutoff and must be ignored by the public
closed-history entrypoint. No project module is edited.
"""
import importlib
import json
from pathlib import Path
import sys
import time

from replay import OUT, BASE, ROOT, read, write, sha, strength_before_mirror, geometry

sys.path[:0] = [str(BASE), str(ROOT)]
snapshot_module = importlib.import_module('candidate.snapshot')
selector = importlib.import_module('candidate.engine.level_selection')


def main():
    raw_path = OUT.parent / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
    frozen_path = BASE / 'candidate_experiment/snapshot.json'
    frozen = read(frozen_path)
    expected = read(OUT / 'ablation_decisions.json')
    original_select = selector.select_working_levels
    original_priority = geometry.profile_priority
    # The replay helper uses the original priority as its tuple construction.
    # Capture it before patching to avoid recursive calls through geometry.
    def alternate(profile):
        key = original_priority(profile)
        assert len(key) == 10
        return key[:5] + (key[7],) + key[5:7] + key[8:]

    calls = []
    def select(bars, levels, params, audit=None):
        calls.append(len(levels))
        geometry.profile_priority = alternate
        try:
            return original_select(bars, levels, params, audit=audit)
        finally:
            geometry.profile_priority = original_priority

    raw = read(raw_path)['bars']
    next_day = (frozen['as_of_ms'] // 86_400_000 + 1) * 86_400_000
    future = dict(open_time_ms=next_day, open=-1, high=-1,
                  low=-1, close=-1, deliberately_invalid_future=True)
    assert future['open_time_ms'] % 86_400_000 == 0
    started = time.perf_counter()
    selector.select_working_levels = select
    try:
        actual = snapshot_module.discover_author_daily_levels(
            raw + [future], frozen['as_of_ms'])
    finally:
        selector.select_working_levels = original_select
        geometry.profile_priority = original_priority
    actual_rows = {str(r['price']): r for r in actual['selection_audit']}
    assert actual_rows.keys() == expected.keys()
    for price, row in expected.items():
        assert all(actual_rows[price].get(k) == v for k, v in row.items()), (price, row)
    old = {str(r['price']): r for r in frozen['selection_audit']}
    invariant_fields = ['bsu_index', 'bsu_time', 'strength_score', 'origin_evidence',
                        'reaction_episodes', 'stopping_contacts', 'interaction_chopping']
    for price, row in actual_rows.items():
        for field in invariant_fields:
            assert row.get(field) == old[price].get(field), (price, field)
    assert calls == [len(expected)], calls
    write('full_ablation_snapshot.json', actual)
    write('full_verification.json', dict(
        full_regenerated_rows=len(actual_rows), all_decisions_match_replay=True,
        all_foundation_and_reaction_fields_unchanged=True,
        invalid_future_ignored=True, selector_calls=calls,
        seconds=time.perf_counter()-started, production_promoted=False,
        code_sha256={str(p.relative_to(ROOT)): sha(p) for p in
                     [Path(__file__), OUT/'replay.py']},
        data_sha256={str(p.relative_to(ROOT)): sha(p) for p in [raw_path, frozen_path]}))
    print(json.dumps(read(OUT/'full_verification.json'), ensure_ascii=False))


if __name__ == '__main__':
    main()
