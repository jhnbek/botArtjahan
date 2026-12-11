"""Compare both public selectors using identical market history in separate processes."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in T.parents if (p/'knowledge_bot').is_dir())
MARKET = T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()


def run(version):
    engine = OUT if version == 'after' else T/'contact_LP_credit_20261202'
    sys.path[:0] = list(map(str,(engine,ROOT,T/'level_chop_context_20261014',T/'level_causal_lineage_20261014')))
    from candidate.snapshot import discover_author_daily_levels
    raw = json.loads(MARKET.read_bytes())['bars']
    rows = [r for r in raw if '2025-11-01' <= r['open_time'][:10] < '2026-04-23']
    asof = rows[-1]['open_time_ms']+86400000
    snapshot = discover_author_daily_levels(rows, asof)
    audit = snapshot['selection_audit']
    assert snapshot['no_teacher_inputs'] and snapshot['closed_D1_count'] == len(rows)
    episodes = {}
    for r in audit:
        own = r['independent_strength']
        if version == 'after':
            facts = own.pop('existing_level_consolidations')
            if facts:
                episodes[str(r['price'])] = facts
    result = dict(version=version,first=rows[0]['open_time'],last=rows[-1]['open_time'],asof_ms=asof,
                  bars=len(rows),raw=len(audit),selected=[r['price'] for r in audit if r['decision']=='kept'],
                  market_hash=digest(rows),prior_audit_hash=digest(audit),lines_with_episodes=len(episodes),
                  inspected=episodes.get('74900.0',[]))
    (OUT/f'public_{version}.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(version,len(rows),len(audit),result['selected'],len(episodes),flush=True)


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('version',choices=('before','after'))
    run(cli.parse_args().version)
