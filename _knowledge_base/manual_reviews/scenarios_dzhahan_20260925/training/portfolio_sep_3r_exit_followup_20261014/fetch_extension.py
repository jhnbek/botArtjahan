"""Obtain complete October M1/funding data through the final exit hour."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import sys
from fetch_exit_windows import OUT,ROOT,START,write
sys.path.insert(0,str(ROOT))
from knowledge_bot.scenario_bybit_history import BybitHistoryClient
from knowledge_bot.research_funding_history import FundingHistoryClient,fetch_mark_hourly,join_mark_open_prices

def fetch(symbol):
    end=json.loads((OUT/'exit_windows.json').read_text('utf8'))['replay_end_ms']
    client=BybitHistoryClient(cache_dir=OUT/'data/cache')
    minute=client.fetch_range(symbol,'1m',START,end,category='linear',as_of_ms=end)
    assert minute['coverage_complete'] and minute['bars'][0]['open_time_ms']==START and minute['bars'][-1]['close_time_ms']==end
    write(OUT/'data'/f'{symbol}_1m.json',minute)
    mark=fetch_mark_hourly(symbol,START,end)
    mark_path=OUT/'data'/f'{symbol}_mark_1h.json'
    write(mark_path,mark)
    funding=FundingHistoryClient(cache_dir=None).fetch_funding(symbol,START,end)
    funding=join_mark_open_prices(funding,mark_path)
    assert funding['pagination_exhausted_for_requested_range'] and funding['requested_end_observed']
    write(OUT/'data'/f'{symbol}_funding.json',funding)
    return dict(symbol=symbol,minute_count=len(minute['bars']),funding_events=len(funding['events']))

if __name__=='__main__':
    with ThreadPoolExecutor(max_workers=2) as pool:
        for f in as_completed([pool.submit(fetch,s) for s in ('BTCUSDT','ETHUSDT','SOLUSDT','BNBUSDT','XRPUSDT')]):
            print(json.dumps(f.result()),flush=True)
