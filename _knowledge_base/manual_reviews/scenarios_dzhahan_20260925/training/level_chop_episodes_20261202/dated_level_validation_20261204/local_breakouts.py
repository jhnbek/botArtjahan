"""Find fresh D1 crossings at the three author-labelled local BTC levels and replay first M1 opens."""
import sys
from contextlib import contextmanager, ExitStack, nullcontext
from unittest.mock import patch
from replay import HERE, TRAINING, DAY, date_of, read, save
from knowledge_bot.false_breakout_context import spans_level
from knowledge_bot.prepare_market_training import closed_prefix
from knowledge_bot.scenario_author_daily_geometry import analyze_prerequisites_with_author_atr
from knowledge_bot.scenario_bybit_history import BybitHistoryClient
from knowledge_bot.scenario_daily_chop import unresolved_daily_chop

sys.path.insert(0,str(HERE.parent/'local_watch'))
import replay_setup

CACHE=HERE/'market'
HOUR=3_600_000
MINUTE=60_000


@contextmanager
def before_intraday_revision():
    """Reproduce the original five comparisons after the execution rule changed."""
    def unchanged(decision, *args, **kwargs):
        return decision

    with ExitStack() as context:
        for module in ('scenario_intraday_breakout','scenario_author_daily_atr'):
            for name in ('apply_intraday_breakout','apply_breakout_entry_distance'):
                context.enter_context(patch(f'knowledge_bot.{module}.{name}', unchanged))
        yield


def candidates():
    history=read(TRAINING/'bybit_history/bybit_linear_BTCUSDT_1d_1704067200000_1790467200000.json')['bars']
    result=[]
    for price, first in [(114710.,'2025-08-21'),(100688.,'2025-05-14'),(115583.,'2025-10-30')]:
        for b in history:
            day=b['open_time'][:10]
            cutoff=b['close_time_ms']
            if day<first or not spans_level(b,price) or unresolved_daily_chop(history,price,cutoff):
                continue
            closed=closed_prefix(history,cutoff,DAY)
            previous=closed[-2]['close']
            if not (previous<price<b['close'] or previous>price>b['close']):
                continue
            events=analyze_prerequisites_with_author_atr(closed,price)['evidence']
            if any(events.values()):
                continue
            result.append(dict(price=price,day=day,start=cutoff,end=cutoff+30*HOUR,
                daily_close=b['close'],side='long' if b['close']>price else 'short'))
    return result


def load(interval,start,end,allow_fetch=False):
    paths=[]
    for folder in (CACHE,TRAINING/'bybit_history',HERE.parent/'local_watch/market',HERE.parent/'remaining_levels/market',
                   HERE.parent/'market',HERE.parent/'local_114710_sep15/market'):
        for path in folder.glob(f'bybit_linear_BTCUSDT_{interval}_*.json'):
            a,b=map(int,path.stem.rsplit('_',2)[-2:])
            if a<=start and end<=b:paths.append((b-a,a,b,path))
    if paths:
        _,a,b,path=min(paths)
    elif allow_fetch:
        a,b=start,end
        path=CACHE/f'bybit_linear_BTCUSDT_{interval}_{a}_{b}.json'
    else:
        raise FileNotFoundError(f'No saved {interval} bars for {start} through {end}')
    client=BybitHistoryClient(cache_dir=path.parent,timeout=15,retries=2)
    data=client.fetch_range('BTCUSDT',interval,a,b,category='linear',as_of_ms=end)
    if not allow_fetch:
        assert data['cache_hit']
    bars=[r for r in data['bars'] if start<=r['open_time_ms']<end]
    step=HOUR if interval=='1h' else MINUTE
    assert [r['open_time_ms'] for r in bars]==list(range(start,end,step))
    return bars,dict(file=path.relative_to(replay_setup.ROOT).as_posix(),digest=data['source_cache_sha256'])


if __name__=='__main__':
    scenarios=candidates()
    save(HERE/'local_breakout_cases.json',dict(source='Bybit BTCUSDT, independently supplied local watch lines',
        criteria='Closed D1 crossed the supplied line, closes switched sides, no current D1 chop or D1 LP. '
                 '100688 is conditional on author-supplied admission. No result-based selection.',cases=scenarios))
    if sys.argv[1]=='fetch':
        for c in scenarios:
            for interval,start in [('1h',c['start']-15*DAY),('1m',c['start']-MINUTE)]:
                bars,src=load(interval,start,c['end'],allow_fetch=True)
                print(c['day'],interval,len(bars),src['file'],flush=True)
    elif sys.argv[1] in ('replay','replay_current'):
        baseline = sys.argv[1]=='replay'
        folder=HERE/('local_entries' if baseline else 'local_entries_current')
        folder.mkdir(exist_ok=True)
        for c in scenarios:
            with patch.object(replay_setup,'load_bars',load), (before_intraday_revision() if baseline else nullcontext()):
                replay_setup.run(c['day'],c['price'],folder/f"BTC_{int(c['price'])}_{c['day']}.json")
    elif sys.argv[1]!='plan':
        raise ValueError(sys.argv[1])
