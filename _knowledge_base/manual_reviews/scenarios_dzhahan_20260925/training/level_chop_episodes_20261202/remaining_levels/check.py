"""Dated level checks using the saved author reviews and closed exchange bars."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
STAGE = HERE.parent
TRAINING = STAGE.parent
ROOT = next(p for p in TRAINING.parents if (p/'knowledge_bot').is_dir())
sys.path[:0] = [str(p) for p in (STAGE, ROOT, TRAINING/'level_chop_context_20261014',
                                 TRAINING/'level_causal_lineage_20261014')]
from candidate.snapshot import discover_author_daily_levels
from knowledge_bot.active_scenario_model import predict_active_scenario
from knowledge_bot.false_breakout_context import separated_prebar, spans_level
from knowledge_bot.prepare_market_training import DAY, HOUR

MARKET = TRAINING/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
PREFS = TRAINING/'contact_LP_credit_20261202/source_preferences_v53.json'


def read(path):
    return json.loads(path.read_bytes())


def save(name, data):
    (HERE/name).write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')


def day_start(date):
    return int(datetime.fromisoformat(date).replace(tzinfo=timezone.utc).timestamp()*1000)


def group():
    bars = read(MARKET)['bars']
    source = read(PREFS)['author_group_confirmation_reviews'][0]
    assert source['price'] == 88560.1
    stages = {}
    for name in ('final_2025-12-17', 'final_2026-01-14', 'final_current'):
        path = TRAINING/'author_Aug29_neighbor_20261127/validation_plan'/name/'selection_audit.json'
        selected = []
        for row in read(path):
            if row['price'] not in (88560.1, 88571.6, 88565.5, 88539.9):
                continue
            at = row['independent_strength']['as_of_ms']
            origin = row['bsu_index']
            assert row['bsu_time'][:10] == bars[origin]['open_time'][:10]
            indices = (row['origin_evidence'].get('separated_stopping_group') or {}).get('indices', [])
            reactions = [e['best']['index'] for e in row['independent_strength']['reaction_episodes']]
            assert all(bars[i]['open_time_ms']+DAY <= at for i in [origin,*indices,*reactions])
            selected.append(dict(price=row['price'], origin=bars[origin]['open_time'][:10],
                group=[bars[i]['open_time'][:10] for i in indices], origin_in_group=origin in indices,
                reactions=[bars[i]['open_time'][:10] for i in reactions],
                decision=row['decision'], reasons=row['reasons']))
        stages[name]=dict(as_of_ms=at,rows=selected, source=path.relative_to(TRAINING).as_posix(),
                          audit_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    final={r['price']:r for r in stages['final_current']['rows']}
    assert len(final)==4 and len({tuple(r['group']) for r in final.values()})==1
    assert {r['price'] for r in final.values() if r['origin_in_group']}=={88560.1,88565.5}
    assert [r['price'] for r in final.values() if r['decision']=='kept']==[88560.1]
    save('group.json',dict(stages=stages,author_group_source=source['source_path'],
         KB='knowledge/catalog/lectures/21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0001.md',
         author_confirmations=[dict(date=o['date'],role=o['author_role']) for o in source['observations']],
         earlier_control='level_chop_episodes_20261202/local_watch/january_group.json',
         origin_participation_uniquely_selects_author_price=False))


def local():
    daily=[dict(b,close_time_ms=b['open_time_ms']+DAY) for b in read(MARKET)['bars']]
    watch=next(r for r in read(STAGE/'local_watch/watch_2025-10-30.json')['historical_local_watch']
               if r['price']==115583 and r['status']=='author_permitted_conditional_local_reference')
    start=daily[watch['native_qualified_global_index']]['close_time_ms']
    post=[b for b in daily if b['open_time_ms']>=start]
    assert post and post[0]['open_time_ms']==start and all(
        b['open_time_ms']==start+i*DAY for i,b in enumerate(post))
    closest=max(post,key=lambda b:b['high'])
    assert closest['high']<watch['price']
    result=dict(market=MARKET.relative_to(TRAINING).as_posix(),market_sha256=hashlib.sha256(MARKET.read_bytes()).hexdigest(),
        conditional_115583=dict(author_source=watch['author_source'],first_eligible_ms=start,
            first_D1=post[0]['open_time'][:10],last_D1=post[-1]['open_time'][:10],
            days=len(post),days_touching=0,maximum_high=closest['high'],closest_day=closest['open_time'][:10],
            minimum_distance_percent=100*(1-closest['high']/watch['price'])))
    source=read(TRAINING/'local_level_revision_20261020/author_reply.json')['local_level']
    price=source['price']
    first=day_start(source['origin_date_UTC'])
    hits=[(i,b) for i,b in enumerate(daily) if b['open_time_ms']>first and b['low']<=price<=b['high']]
    single_lp=[b for i,b in hits if separated_prebar(daily,i,price) and spans_level(b,price)
               and (b['open']-price)*(b['close']-price)>0]
    assert [b['open_time'][:10] for b in single_lp]==['2025-06-05','2025-06-22','2025-11-04']
    caches=sorted((TRAINING/'bybit_history').glob('bybit_linear_BTCUSDT_1h_*.json'))
    runs=[]
    for b in single_lp:
        so=b['open_time_ms']
        path=next(p for p in caches if int(p.stem.split('_')[-2])<=so-7*DAY
                  and int(p.stem.split('_')[-1])>=so+DAY+30*HOUR)
        hourly=read(path)['bars']
        closes={h['close_time_ms']:h for h in hourly}
        signals=[]
        for at in range(so+DAY,so+DAY+30*HOUR,HOUR):
            h=[bar for bar in hourly if bar['close_time_ms']<=at]
            d=[bar for bar in daily if bar['close_time_ms']<=at]
            quote=closes[at]['close']
            decision=predict_active_scenario(d,h,price,at,so,market_symbol='BTCUSDT',market_category='linear',
                price_event=dict(price=quote,observed_at_ms=at))
            if decision['execution_signal']:
                signals.append(dict(utc=datetime.fromtimestamp(at/1000,timezone.utc).isoformat(),
                    side=decision['action'],price=quote,setup=decision['selected_setup'],reason=decision['reason']))
        runs.append(dict(day=b['open_time'][:10],level=price,daily_low=b['low'],daily_close=b['close'],
            hourly_source=path.relative_to(TRAINING).as_posix(),hourly_states=30,signals=signals))
    result['local_100688']=dict(source='local_level_revision_20261020/author_reply.json',
        supplied_as_author_local=True,exact_minute_execution_tested=False,
        touch_days=[b['open_time'][:10] for _,b in hits],isolated_one_bar_LP_replays=runs)
    save('local.json',result)


def origin(date):
    from candidate.engine import level_selection
    from unittest.mock import patch
    at=day_start(date)
    bars=[b for b in read(MARKET)['bars'] if b['open_time_ms']+DAY<=at]
    original=level_selection.select_working_levels
    qualifications={}
    def observe(series, levels, *args, **kwargs):
        for lv in levels:
            if lv.price==100688 and lv.bsu_time[:10]=='2025-05-12':
                qualifications[lv.bsu_time]=lv.structure.get('qualified_index')
        return original(series,levels,*args,**kwargs)
    with patch.object(level_selection,'select_working_levels',observe):
        snap=discover_author_daily_levels(bars,at)
    assert snap['no_teacher_inputs'] and len(bars)==snap['closed_D1_count']
    rows=[dict(price=r['price'], origin=r['bsu_time'], decision=r['decision'], reasons=r['reasons'],
               stronger_price=r.get('stronger_price'), native_qualification_index=qualifications[r['bsu_time']],
               native_qualification_bar=(bars[qualifications[r['bsu_time']]]['open_time'][:10]
                    if qualifications[r['bsu_time']] is not None else None))
          for r in snap['selection_audit'] if r['price']==100688 and r['bsu_time'][:10]=='2025-05-12']
    save(f'origin_{date}.json',dict(utc=date, closed_D1=len(bars), raw_candidates=len(snap['selection_audit']),
                                    exact_robot_candidates=rows))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('task',choices=('group','local','origin'))
    parser.add_argument('date',nargs='?')
    args=parser.parse_args()
    if args.task=='origin':
        origin(args.date)
    elif args.task=='local':
        local()
    else:
        group()
