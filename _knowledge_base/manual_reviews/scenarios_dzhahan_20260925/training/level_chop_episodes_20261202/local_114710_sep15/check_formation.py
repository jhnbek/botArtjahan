"""Reconstruct the native chart before the daily setup and at its confirmation."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
TRAINING = HERE.parent.parent
ROOT = next(parent for parent in TRAINING.parents if (parent / 'knowledge_bot').is_dir())
sys.path[:0] = [str(p) for p in (HERE.parent, ROOT, TRAINING / 'level_chop_context_20261014',
                               TRAINING / 'level_causal_lineage_20261014')]
from candidate.snapshot import discover_author_daily_levels
from candidate.engine import level_selection

OPEN = 1757894400000
DAY = 86400000
LEVEL = 114710.0


def main(moment):
    source = TRAINING / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
    cutoff = OPEN if moment == 'before' else OPEN + DAY
    bars = [b for b in json.loads(source.read_bytes())['bars'] if b['open_time_ms'] + DAY <= cutoff]
    last = len(bars) - 1
    native = []
    original = level_selection.select_working_levels

    def observe(history, levels, params, *args, **kwargs):
        for level in levels:
            if level.price == LEVEL and history[level.bsu_index].open_time == 1753401600000:
                native.extend(e for e in level.structure['events']
                              if last in e['indices'] and e['known_index'] <= last)
        return original(history, levels, params, *args, **kwargs)

    level_selection.select_working_levels = observe
    try:
        snapshot = discover_author_daily_levels(bars, cutoff)
    finally:
        level_selection.select_working_levels = original
    assert snapshot['no_teacher_inputs'] and snapshot['closed_D1_count'] == len(bars)
    matches = [r for r in snapshot['selection_audit']
               if r['price'] == LEVEL and r['bsu_time'][:10] == '2025-07-25']
    assert len(matches) <= 1
    row = matches[0] if matches else None
    own = row['independent_strength']['profile']['events'] if row else []
    report = dict(cutoff_ms=cutoff, last_closed_bar=bars[-1]['open_time'], closed_bars=len(bars),
                  market_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                  discovered=bool(row), selected=row['decision'] == 'kept' if row else False,
                  reasons=row['reasons'] if row else [], stronger=row.get('stronger_price') if row else None,
                  origin=row['bsu_time'] if row else None, native_last_events=native,
                  independent_last_events=[e for e in own if last in e['indices'] and e['known_index'] <= last])
    (HERE / f'formation_{moment}.json').write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n',
                                                   encoding='utf-8')
    print(moment, report['discovered'], report['selected'], [e['role'] for e in native])


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('moment', choices=['before', 'close'])
    main(parser.parse_args().moment)
