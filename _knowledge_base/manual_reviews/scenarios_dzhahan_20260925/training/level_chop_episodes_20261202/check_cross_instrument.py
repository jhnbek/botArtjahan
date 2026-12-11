"""Transfer check for the open cross-instrument task on the first complete cached year of other liquid assets."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

OUT=Path(__file__).resolve().parent
T=OUT.parent
ROOT=next(p for p in T.parents if (p/'knowledge_bot').is_dir())
DAY=86400000


def run(symbol,version):
    engine=T/('J0242_quality_20261125' if version=='before' else 'author_Aug29_neighbor_20261127')
    sys.path[:0]=list(map(str,(engine,ROOT,T/'level_chop_context_20261014',T/'level_causal_lineage_20261014')))
    from candidate.snapshot import discover_author_daily_levels
    cache,=(T/'bybit_history').glob(f'bybit_linear_{symbol}_1d_*.json')
    archive=json.loads(cache.read_bytes())
    identity=archive['identity']
    assert (identity['symbol'],identity['category'],identity['interval'])==(symbol,'linear','1d')
    start=int(datetime(2024,1,1,tzinfo=timezone.utc).timestamp()*1000)
    cutoff=int(datetime(2025,1,1,tzinfo=timezone.utc).timestamp()*1000)
    bars=[b for b in archive['bars'] if start<=b['open_time_ms'] and b['close_time_ms']<=cutoff]
    assert [b['open_time_ms'] for b in bars]==list(range(start,cutoff,DAY))
    assert all(b['close_time_ms']==b['open_time_ms']+DAY for b in bars)
    comparisons=[]
    if version=='after':
        from candidate.engine import confirmed_turn_neighbor
        compare=confirmed_turn_neighbor.prefer_confirmed_turn_group
        def observe(candidate,incumbent,records,bars):
            result=compare(candidate,incumbent,records,bars)
            comparisons.append(dict(candidate=candidate.price,incumbent=incumbent.price, preferred=result is not None,
                                    cutoff=bars[-1].open_time+DAY))
            return result
        confirmed_turn_neighbor.prefer_confirmed_turn_group=observe
    snap=discover_author_daily_levels(bars,cutoff)
    assert snap['no_teacher_inputs'] and snap['closed_D1_count']==len(bars)
    audit=snap['selection_audit']
    inputs=[(r['price'],r['bsu_time'],r['bsu_index'],r['origin_evidence'],r['independent_strength']) for r in audit]
    def hash_json(x):
        return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
    out=dict(archive=cache.relative_to(ROOT).as_posix(),archive_sha256=hashlib.sha256(cache.read_bytes()).hexdigest(),
             symbol=symbol, market='Bybit linear',as_of_ms=cutoff,closed_bars=len(bars),raw=len(audit),
             public_api='discover_author_daily_levels',raw_identity_and_own_evidence_digest=hash_json(inputs),
             working=[r['price'] for r in audit if r['decision']=='kept'],direct_comparisons=comparisons,
             final_frame_direct_comparisons=[c for c in comparisons if c['cutoff']==cutoff],
             no_teacher_inputs=snap['no_teacher_inputs'],engine=engine.name, author_precision_measured=False)
    (OUT/f'{symbol}_2025-01-01_{version}.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(version,len(bars),len(audit),len(out['working']),len(comparisons))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('symbol',choices=('SOLUSDT','BNBUSDT','XRPUSDT'))
    parser.add_argument('version',choices=('before','after'))
    args=parser.parse_args()
    run(args.symbol,args.version)
