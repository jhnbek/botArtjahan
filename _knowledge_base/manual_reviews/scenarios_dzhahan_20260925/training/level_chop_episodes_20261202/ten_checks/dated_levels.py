"""Audit dated formation and confirmation identities using the active research selector."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
TRAINING = HERE.parent.parent
ROOT = next(p for p in HERE.parents if (p/'knowledge_bot').is_dir())
ENGINE = TRAINING/'author_Aug29_neighbor_20261127'
sys.path[:0] = [str(p) for p in (ENGINE, ROOT, TRAINING/'level_chop_context_20261014',
                                  TRAINING/'level_causal_lineage_20261014')]
from candidate.snapshot import DAY, discover_author_daily_levels

MARKET = TRAINING/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
JOURNAL = ROOT/'_knowledge_base/user_level_feedback.jsonl'
GROUPS = {
    '89243': ((89243.1, 89255.1, 89262.), '2026-01-08', (188,234)),
    '110555': ((110555.3, 110551.), '2025-09-08', (203,)),
    '111968': ((111968.,111950.,111945.2,111935.8), '2025-08-21', (98,143,144)),
}


def selected_rows(snapshot, bars, include):
    rows = []
    for item in snapshot['selection_audit']:
        if not include(item['price']):
            continue
        day = bars[item['bsu_index']]['open_time'][:10]
        assert day == item['bsu_time'][:10]
        evidence = item['origin_evidence']
        group = evidence.get('separated_stopping_group') or {}
        members = [bars[i]['open_time'][:10] for i in group.get('indices', [])]
        reactions = [bars[e['best']['index']]['open_time'][:10]
                     for e in item['independent_strength']['reaction_episodes']]
        rows.append(dict(price=item['price'], origin=day, decision=item['decision'],
            reasons=item['reasons'], stronger=item.get('stronger_price'), confirmed_turn=item['confirmed_inflection'],
            group_dates=members, group_kind=group.get('kind'), group_includes_origin=day in members,
            reaction_dates=reactions))
    return rows


def perform(key):
    bars = json.loads(MARKET.read_bytes())['bars']
    journal = [json.loads(line) for line in JOURNAL.read_bytes().splitlines()]
    scope = {}
    if key == 'case1':
        # Original H1 calibration interval used for the blue trading line.
        states = TRAINING/'level_chop_episodes_20261202/daily_timeframe/training_states.jsonl'
        bounds = {tuple(row['snapshot']['sides']['long']['confirmation']['level_bounds'])
                  for line in states.read_bytes().splitlines() if (row:=json.loads(line))['scenario_id']==1}
        (low, high), = bounds
        scope.update(chart_price_bounds=[low,high], calibration=states.relative_to(TRAINING).as_posix())
        include = lambda price: low <= price <= high
        start = '2026-05-10'
        offsets = (0,2)
        journal_ids = ()
    else:
        prices, start, journal_ids = GROUPS[key]
        include = lambda price: price in prices
        scope['group_prices'] = list(prices)
        offsets = (0,1)
    scope['author_journal'] = [dict(line=i,action=r['action'],price=r['price'],
        scope=r.get('scope'),anchor=r['bsu']['time'][:10], review_mode=r.get('review_mode'),
        marker_day=(r.get('bar') or {}).get('open_time','')[:10] or None,
        author_text=r.get('note') or r.get('comment')) for i in journal_ids for r in [journal[i-1]]]
    frames = []
    midnight = int(datetime.fromisoformat(start).replace(tzinfo=timezone.utc).timestamp()*1000)
    for offset in offsets:
        at = midnight + offset*DAY
        history = [b for b in bars if b['open_time_ms']+DAY <= at]
        assert history[-1]['open_time_ms']+DAY == at
        snap = discover_author_daily_levels(history,at)
        assert snap['no_teacher_inputs'] and snap['closed_D1_count'] == len(history)
        rows = selected_rows(snap, history, include)
        frame = dict(cutoff_utc=datetime.fromtimestamp(at/1000,timezone.utc).isoformat(),
                     closed_days=len(history), raw_candidates=len(snap['selection_audit']), rows=rows)
        if key == 'case1':
            nearest = min(snap['selection_audit'], key=lambda r:abs(r['price']-(low+high)/2))
            frame['nearest_candidate'] = selected_rows(snap,history,lambda price:price==nearest['price'])[0]
            working = min((r for r in snap['selection_audit'] if r['decision']=='kept'),
                          key=lambda r:abs(r['price']-(low+high)/2))
            frame['nearest_working'] = selected_rows(snap,history,lambda price:price==working['price'])[0]
        frames.append(frame)
    if key != 'case1':
        final = ENGINE/'validation_plan/final_current/selection_audit.json'
        scope['reference_frame'] = dict(source=final.relative_to(TRAINING).as_posix(),
            rows=selected_rows({'selection_audit':json.loads(final.read_bytes())},bars,include))
    report = dict(task=key,market=MARKET.relative_to(TRAINING).as_posix(),
        market_sha256=hashlib.sha256(MARKET.read_bytes()).hexdigest(),
        engine=ENGINE.relative_to(TRAINING).as_posix(),journal_sha256=hashlib.sha256(JOURNAL.read_bytes()).hexdigest(),
        **scope,frames=frames)
    (HERE/f'{key}.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(key,[(f['cutoff_utc'],[(r['price'],r['decision']) for r in f['rows']]) for f in frames])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('key',choices=['case1',*GROUPS])
    perform(parser.parse_args().key)
