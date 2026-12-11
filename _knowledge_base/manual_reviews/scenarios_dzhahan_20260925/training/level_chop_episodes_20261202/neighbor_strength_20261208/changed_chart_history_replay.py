"""Replay both selectors using the full daily input on changed January 25 chart bands."""
from contextlib import nullcontext
from pathlib import Path

from candidate_validation import HERE, digest, market_input, read
from combined_daily_validation import algorithm
from dated_turn_price_distances import nearest
from dated_turn_transfer import rule, sources
from december_selection import publish_record
from final_peer_replay import raw_identity
from snapshot_runtime_check import cached_geometry


def replay(key, arm, line):
    fn, version, _ = algorithm('confirmed_returns')
    bars, at, _, refs = market_input(key)
    assert refs == line['market_sources'] and at == line['as_of_ms']
    folder = HERE / 'Jan25_changed_chart_full_history'
    folder.mkdir(exist_ok=True)
    file = folder / (key + '_' + arm + '.json')
    config = dict(key=key, arm=arm, clock=at, days=len(bars), algorithm=version, band=line['band'],
                  market_sources=refs, changes=sources(), method=digest(Path(__file__)))
    if file.exists() and read(file)['configuration'] == config:
        return read(file)
    blocked = []
    patch = rule(fn, blocked) if arm == 'guard' else nullcontext()
    with cached_geometry(fn), patch:
        snapshot = fn(bars, at)
    assert snapshot['no_teacher_inputs'] and snapshot['as_of_ms'] == at
    assert snapshot['closed_D1_count'] == len(bars)
    low, high = line['band']
    audit = snapshot['selection_audit']
    working = sorted(row['price'] for row in audit if row['decision'] == 'kept')
    shown = sorted(row['price'] for row in snapshot['levels'])
    assert set(shown) <= set(working)
    generated = [dict(price=row['price'], origin=row['bsu_time'], decision=row['decision'], reasons=row['reasons'])
                 for row in audit if low <= row['price'] <= high]
    result = dict(configuration=config, blocked_roles=blocked, raw_sha256=raw_identity(audit),
                  working=working, displayed=shown, nearest_working=nearest(working,low,high),
                  nearest_displayed=nearest(shown,low,high), generated=generated)
    publish_record(file, result)
    return result


def compare():
    plan = HERE / 'Jan25_changed_chart_line_origins.json'
    for key, line in sorted(read(plan)['lines'].items(),reverse=True):
        base = replay(key, 'baseline', line)
        print(key, 'baseline', base['nearest_working'], flush=True)
        changed = replay(key, 'guard', line)
        assert base['raw_sha256'] == changed['raw_sha256']
        print(key, 'guard', changed['nearest_working'], flush=True)


if __name__ == '__main__':
    compare()
