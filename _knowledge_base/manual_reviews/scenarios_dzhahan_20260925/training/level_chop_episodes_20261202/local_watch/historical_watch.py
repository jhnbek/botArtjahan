"""Project the existing conditional-local review onto a freshly calculated closed D1 chart."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
TRAINING = HERE.parent.parent
ROOT = next(parent for parent in TRAINING.parents if (parent / 'knowledge_bot').is_dir())
sys.path[:0] = [str(p) for p in (HERE.parent, ROOT, TRAINING / 'level_chop_context_20261014',
                               TRAINING / 'level_causal_lineage_20261014')]
from candidate.engine import level_selection
from candidate.snapshot import discover_author_daily_levels

DAY = 86400000
MARKET = TRAINING / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
PREFS = TRAINING / 'contact_LP_credit_20261202/source_preferences_v53.json'
PROJECTOR = TRAINING / 'conditional_local_coverage_20261123/conditional_review/evaluate.py'


def run(day):
    cutoff = int(datetime.strptime(day, '%Y-%m-%d').replace(tzinfo=timezone.utc).timestamp() * 1000)
    projection = runpy.run_path(str(PROJECTOR))
    sources = projection['Sources']()
    market = sources.load(MARKET)
    closed = [b for b in market['bars'] if b['open_time_ms'] + DAY <= cutoff]
    raw = []
    original = level_selection.select_working_levels

    def observe(bars, levels, params, *args, **kwargs):
        for level in levels:
            structure = level.structure
            raw.append(dict(price=level.price, bsu_time=level.bsu_time, bsu_index=level.bsu_index,
                            structure={k: structure.get(k) for k in
                                       ('kind', 'bsu_time', 'bsu_index', 'qualified_index', 'strong')}))
        return original(bars, levels, params, *args, **kwargs)

    level_selection.select_working_levels = observe
    try:
        snapshot = discover_author_daily_levels(closed, cutoff)
    finally:
        level_selection.select_working_levels = original
    audit = snapshot['selection_audit']
    assert snapshot['no_teacher_inputs'] and snapshot['closed_D1_count'] == len(closed)
    assert len(raw) == len(audit)
    kept = [row for row in audit if row['decision'] == 'kept']
    result = projection['project'](preferences=sources.load(PREFS), snapshot=snapshot, preselection=raw,
        working=dict(as_of_ms=cutoff, selection=kept, selection_count=len(kept)),
        market=market, symbol='BTCUSDT', interval='1d', sources=sources)
    watches = result['conditional_local_references']
    for row in watches:
        known = row.get('native_qualified_global_index')
        row['qualification_bar'] = closed[known]['open_time'] if known is not None else None
    report = dict(cutoff_utc=day+'T00:00:00Z', last_closed=closed[-1]['open_time'], raw=len(raw),
                  working=[k['price'] for k in kept], historical_local_watch=watches,
                  author_permission_is_review_metadata=True, main_chart_uses_teacher_inputs=False,
                  source_hashes=sources.bindings)
    (HERE / f'watch_{day}.json').write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n',encoding='utf-8')
    print(day, [(r['price'], r['status'], r['qualification_bar']) for r in watches])


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('date')
    run(parser.parse_args().date)
