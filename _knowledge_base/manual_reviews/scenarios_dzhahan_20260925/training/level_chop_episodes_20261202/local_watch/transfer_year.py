"""Measure the composition of real neighbor comparisons on a disjoint calendar year."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
TRAINING = HERE.parent.parent
ROOT = next(parent for parent in TRAINING.parents if (parent/'knowledge_bot').is_dir())
ENGINE = TRAINING/'author_Aug29_neighbor_20261127'
sys.path[:0] = [str(p) for p in (ENGINE,ROOT,TRAINING/'level_chop_context_20261014',
                               TRAINING/'level_causal_lineage_20261014')]
from candidate.engine import confirmed_turn_neighbor
from candidate.snapshot import discover_author_daily_levels

DAY = 86400000


def check_history(symbol):
    p, = (TRAINING/'bybit_history').glob(f'bybit_linear_{symbol}_1d_*.json')
    src=json.loads(p.read_bytes())
    assert (src['identity']['interval'],src['identity']['symbol'],src['identity']['category'])==('1d',symbol,'linear')
    start, end = [int(datetime(y,1,1,tzinfo=timezone.utc).timestamp()*1000) for y in (2025,2026)]
    bars = [b for b in src['bars'] if start<=b['open_time_ms'] and b['close_time_ms']<=end]
    assert [b['open_time_ms'] for b in bars]==list(range(start,end,DAY))
    return p, bars, end


def run(symbol):
    p, bars, end = check_history(symbol)
    original = confirmed_turn_neighbor.prefer_confirmed_turn_group
    comparisons = []

    def observe(candidate,incumbent,records,series):
        result=original(candidate,incumbent,records,series)
        left,right=records[candidate.price],records[incumbent.price]
        proof=left.get('own_current_leg_evidence') or {}
        comparisons.append(dict(candidate=candidate.price,incumbent=incumbent.price,
            known_at_ms=series[-1].open_time+DAY,
            candidate_has_confirmed_turn=bool(left['confirmed_inflection'] and
                left['independent_strength']['confirmed_inflection'] and proof.get('status')=='confirmed'),
            incumbent_native_mirror_only_route=bool(right['origin_evidence'].get('own_mirror_research_route')
                and not right['origin_evidence'].get('original_foundation_valid')),
            preferred=result is not None, proof=result))
        return result

    confirmed_turn_neighbor.prefer_confirmed_turn_group=observe
    try:
        snap=discover_author_daily_levels(bars,end)
    finally:
        confirmed_turn_neighbor.prefer_confirmed_turn_group=original
    assert snap['no_teacher_inputs'] and snap['closed_D1_count']==365
    turns=[dict(price=row['price'],origin=row['bsu_time'],decision=row['decision'],reasons=row['reasons'],
                considered_as_challenger=any(c['candidate']==row['price'] for c in comparisons),
                considered_as_incumbent=any(c['incumbent']==row['price'] for c in comparisons))
           for row in snap['selection_audit'] if row.get('confirmed_inflection')
           and row['independent_strength']['confirmed_inflection']
           and (row.get('own_current_leg_evidence') or {}).get('status')=='confirmed']
    out=dict(symbol=symbol,archive=p.relative_to(ROOT).as_posix(),sha256=hashlib.sha256(p.read_bytes()).hexdigest(),
             period='2025-01-01/2026-01-01 exclusive, UTC',bars=len(bars),raw=len(snap['selection_audit']),
             engine=ENGINE.name,working=[r['price'] for r in snap['selection_audit'] if r['decision']=='kept'],
             comparisons=comparisons, confirmed_turns=turns, author_precision_measured=False)
    (HERE/f'transfer_{symbol}_2025.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8')
    print(symbol,len(comparisons),sum(c['preferred'] for c in comparisons))


if __name__=='__main__':
    args=argparse.ArgumentParser()
    args.add_argument('symbol', choices=['ETHUSDT','SOLUSDT','BNBUSDT','XRPUSDT','ADAUSDT','LTCUSDT','ONDOUSDT'])
    run(args.parse_args().symbol)
