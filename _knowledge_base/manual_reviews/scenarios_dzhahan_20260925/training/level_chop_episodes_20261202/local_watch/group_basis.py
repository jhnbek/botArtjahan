"""Separate the dates of the accepted formation and of the reactions used for its score."""
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
TRAINING = HERE.parent.parent
ROOT = next(parent for parent in TRAINING.parents if (parent / 'knowledge_bot').is_dir())
sys.path[:0] = [str(p) for p in (HERE.parent, ROOT, TRAINING/'level_chop_context_20261014',
                               TRAINING/'level_causal_lineage_20261014')]
from candidate.snapshot import discover_author_daily_levels

DAY = 86400000


def main():
    before = json.loads((HERE.parent/'J0190_2026-01-09.json').read_bytes())
    after = json.loads((HERE.parent/'J0190_2026-01-10.json').read_bytes())
    source = TRAINING/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
    asof = int(datetime(2026,1,10,tzinfo=timezone.utc).timestamp()*1000)
    market = [r for r in json.loads(source.read_bytes())['bars'] if r['open_time_ms']+DAY <= asof]
    snapshot = discover_author_daily_levels(market,asof)
    assert snapshot['no_teacher_inputs'] and snapshot['closed_D1_count'] == len(market)
    target = {(r['price'],r['origin']):r for r in after['matched']}
    previous = {(r['price'],r['origin']):r['selected'] for r in before['matched']}
    records = []
    for row in snapshot['selection_audit']:
        key = (row['price'],row['bsu_time'][:10])
        if key not in target:
            continue
        selected = row['decision']=='kept'
        assert selected == target[key]['selected']
        origin = row['origin_evidence']
        group = origin.get('separated_stopping_group') or {}
        indices = group.get('indices', [])
        assert all(i<len(market) for i in indices)
        history = row['independent_strength']['reaction_episodes']
        records.append(dict(price=row['price'],origin=key[1],present_before=key in previous,
            selected_before=previous.get(key),selected=selected,reasons=row['reasons'],
            stronger=row.get('stronger_price'), original_foundation=origin['original_foundation_valid'],
            same_side_group=[market[i]['open_time'][:10] for i in indices],
            group_includes_origin=row['bsu_index'] in indices,
            reaction_bars=[market[e['best']['index']]['open_time'][:10] for e in history],
            group_kind=group.get('kind'), role=group.get('holding_mode')))
    assert len(records)==len(target)
    result=dict(asof_utc=after['asof_utc'],stage=HERE.parent.name,source=source.relative_to(ROOT).as_posix(),
                candidates=records)
    (HERE/'january_group.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print([(r['price'],r['same_side_group'],r['selected']) for r in records])


if __name__ == '__main__':
    main()
