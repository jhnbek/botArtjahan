"""Locate real non-BTC turn candidates with contacts on both sides of their formation date."""
import argparse
from datetime import date, datetime, timezone
import json
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
TRAINING = HERE.parent.parent
ROOT = next(p for p in TRAINING.parents if (p/'knowledge_bot').is_dir())
sys.path[:0] = [str(p) for p in (TRAINING/'author_Aug29_neighbor_20261127',ROOT,
                                 TRAINING/'level_chop_context_20261014',TRAINING/'level_causal_lineage_20261014')]
from candidate.engine import confirmed_turn_neighbor, level_selection
from candidate.engine.level_discovery import Bar, DiscoveryParams, inflection_anchors, structure_params
from candidate.engine.level_structure import level_events
from candidate.snapshot import discover_author_daily_levels


def screen_path(start):
    return HERE/('screen_transfer.json' if start==date(2025,1,1) else f'screen_transfer_from_{start}.json')


def main(start):
    end=start.replace(year=start.year+1)
    days=(end-start).days
    first_ms=int(datetime.combine(start,datetime.min.time(),tzinfo=timezone.utc).timestamp()*1000)
    p = DiscoveryParams()
    markets = {}
    for path in sorted((TRAINING/'bybit_history').glob('bybit_linear_*_1d_*.json')):
        source=json.loads(path.read_bytes())
        symbol=source['identity']['symbol']
        if symbol=='BTCUSDT':
            continue
        rows=[b for b in source['bars'] if start.isoformat()<=b['open_time'][:10]<end.isoformat()]
        if len(rows)!=days:
            continue
        assert symbol not in markets and all(b['open_time_ms']==first_ms+i*86400000 for i,b in enumerate(rows))
        bars=[Bar(b['open_time_ms'],b['open'],b['high'],b['low'],b['close'],0.) for b in rows]
        turns=[]
        for (index,kind),proof in inflection_anchors(bars,p).items():
            if 'current_leg_reaction' not in proof or proof.get('status')!='confirmed':
                continue
            known=proof['confirmation_index']
            events=level_events(bars,proof['price'],structure_params(p))
            contacts=[e for e in events if e['kind']==kind and e.get('confirms_level')
                      and e['role'] in ('touch','near_touch')]
            prior=[e for e in contacts if e['known_index']<index]
            later=[e for e in contacts if e['index']>known]
            earlier_lp=any(e['role'] in ('false_breakout','false_breakout_two_bar')
                           and e['known_index']<index for e in events)
            turns.append(dict(origin=rows[index]['open_time'][:10],kind=kind,price=proof['price'],
                confirmation=rows[known]['open_time'][:10],
                prior_contacts=[rows[e['index']]['open_time'][:10] for e in prior],
                later_contacts=[rows[e['index']]['open_time'][:10] for e in later],
                prior_LP=earlier_lp, first_followup_date=rows[later[0]['known_index']]['close_time'][:10]
                    if prior and earlier_lp and later else None))
        markets[symbol]=dict(source=path.relative_to(TRAINING).as_posix(), turns=turns)
    period = dict(calendar_year=start.year) if start.month==1 and start.day==1 else dict(
        start_inclusive=start.isoformat(),end_exclusive=end.isoformat())
    screen_path(start).write_text(json.dumps(dict(**period,markets=markets,
        scope='Upstream turn proposals and ordinary same-side contacts. Full selection and independent author validation are separate.'),
        indent=2)+'\n',encoding='utf-8')
    print('markets',len(markets),'turns',sum(len(m['turns']) for m in markets.values()))
    print([(s,t['price'],t['first_followup_date']) for s,m in markets.items() for t in m['turns'] if t['first_followup_date']])


def followup(symbol, start, origin):
    market=json.loads(screen_path(start).read_bytes())['markets'][symbol]
    target,=[t for t in market['turns'] if t['first_followup_date'] and (origin is None or t['origin']==origin)]
    cutoff=target['first_followup_date']
    bars=[b for b in json.loads((TRAINING/market['source']).read_bytes())['bars']
          if start.isoformat()<=b['open_time'][:10]<cutoff]
    at=bars[-1]['close_time_ms']
    assert bars[-1]['close_time'][:10]==cutoff
    select=level_selection.select_working_levels
    compare=confirmed_turn_neighbor.prefer_confirmed_turn_group
    stage={}
    pairs=[]
    def inspect_inputs(series,levels,params,*args,**kwargs):
        stage['own_departure_validated']=any(w['price']==target['price'] and w['kind']==target['kind']
            and bars[w['index']]['open_time'][:10]==target['origin'] for w in params.own_current_leg_evidence)
        stage['exact_origin_before_selection']=any(lv.price==target['price'] and lv.bsu_time[:10]==target['origin']
            for lv in levels)
        stage['exact_price_representatives']=[]
        for lv in levels:
            if lv.price != target['price']:
                continue
            proof = lv.inflection_check or {}
            witness = proof.get('reinforcing_bsu') or {}
            stage['exact_price_representatives'].append(dict(origin=lv.bsu_time[:10],
                basis=list(lv.basis_tags),turn_status=proof.get('status'),
                reinforcing_origin=(witness.get('time') or '')[:10] or None))
        return select(series,levels,params,*args,**kwargs)
    def inspect_pair(challenger,incumbent,records,series):
        decision=compare(challenger,incumbent,records,series)
        pairs.append(dict(candidate=challenger.price,incumbent=incumbent.price,substituted=decision is not None,
                          candidate_confirmed_turn=bool((records[challenger.price].get('own_current_leg_evidence') or {}).get('status')=='confirmed'
                              and records[challenger.price]['confirmed_inflection']
                              and records[challenger.price]['independent_strength']['confirmed_inflection'])))
        return decision
    with patch.object(level_selection,'select_working_levels',inspect_inputs), patch.object(
            confirmed_turn_neighbor,'prefer_confirmed_turn_group',inspect_pair):
        snap=discover_author_daily_levels(bars,at)
    assert snap['no_teacher_inputs'] and snap['closed_D1_count']==len(bars)
    rows=[dict(price=r['price'],origin=r['bsu_time'][:10],decision=r['decision'],reasons=r['reasons'],
               stronger=r.get('stronger_price'), confirmed=r.get('confirmed_inflection'),
               group=(r['origin_evidence'].get('separated_stopping_group') or {}).get('indices'))
          for r in snap['selection_audit'] if r['price']==target['price']]
    # Ignore contacts visible only after the prospective decision when describing the dated setup.
    available_contacts=[day for day in target['later_contacts'] if day<cutoff]
    in_force=[r for r in snap['selection_audit'] if r['decision']=='kept']
    nearest=min(in_force, key=lambda r:abs(r['price']-target['price'])) if in_force else None
    report=dict(symbol=symbol, cutoff=cutoff, closed_D1=len(bars), target=target,preselection=stage,
        available_later_contacts=available_contacts, nearest_working=None if nearest is None else
            dict(price=nearest['price'],origin=nearest['bsu_time'][:10]),
                audit_rows_at_price=rows, comparisons=pairs, source=market['source'])
    name=f'{symbol}_{cutoff}.json' if start==date(2025,1,1) else f'{symbol}_{target["origin"]}_from_{start}.json'
    (HERE/name).write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(symbol,stage,rows,len(pairs),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('symbol',nargs='?')
    parser.add_argument('--start', type=date.fromisoformat, default=date(2025,1,1))
    parser.add_argument('--origin', help='Choose a dated origin if a market has multiple candidates')
    args=parser.parse_args()
    if args.symbol:
        followup(args.symbol,args.start,args.origin)
    else:
        main(args.start)
