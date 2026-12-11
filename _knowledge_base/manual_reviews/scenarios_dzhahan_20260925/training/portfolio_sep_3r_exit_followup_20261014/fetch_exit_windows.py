"""Locate October stop/target hours for the two unchanged September positions."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import sys
import urllib.request

OUT=Path(__file__).resolve().parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
sys.path.insert(0,str(ROOT))
from knowledge_bot.scenario_bybit_history import BybitHistoryClient
BASE=OUT.parent/'portfolio_sep_3r_current_20261014'
START=1790812800000
HOUR=3600000

def write(p,x):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf8')

def main():
    clock=json.loads(urllib.request.urlopen('https://api.bybit.com/v5/market/time',timeout=20).read())
    assert clock['retCode']==0
    write(OUT/'exchange_clock.json',clock)
    end=clock['time']//HOUR*HOUR
    assert end>START
    source=json.loads((BASE/'result_3R.json').read_text('utf8'))
    client=BybitHistoryClient(cache_dir=OUT/'data/cache')
    rows=[]
    for position in source['open_positions']:
        symbol=position['symbol']
        history=client.fetch_range(symbol,'1h',START,end,category='linear',as_of_ms=end)
        assert history['coverage_complete'] and history['bars'][-1]['close_time_ms']==end
        write(OUT/'data'/f'{symbol}_exit_search_1h.json',history)
        hits=[]
        for b in history['bars']:
            stop=(b['low']<=position['stop'] if position['direction']=='long' else b['high']>=position['stop'])
            target=(b['high']>=position['target'] if position['direction']=='long' else b['low']<=position['target'])
            if stop or target:
                hits.append(dict(open_time_ms=b['open_time_ms'],close_time_ms=b['close_time_ms'],
                    stop_touched=stop,target_touched=target,bar=b));break
        row=dict(symbol=symbol,signal_id=position['signal_id'],first_touch_hour=hits[0] if hits else None,
            still_unresolved_to_latest_closed_hour=not bool(hits))
        rows.append(row);print(json.dumps(row),flush=True)
    chosen_end=max(x['first_touch_hour']['close_time_ms'] if x['first_touch_hour'] else end for x in rows)
    write(OUT/'exit_windows.json',dict(base_result_sha256=hashlib.sha256((BASE/'result_3R.json').read_bytes()).hexdigest(),
        source_request='Нужно посчитать открытые позиции тоже: дождаться их закрытия в октябре и далее.',
        September_entries_only=True,new_entries_after_September=False,latest_closed_hour_end_ms=end,
        replay_end_ms=chosen_end,replay_end_utc=datetime.fromtimestamp(chosen_end/1000,timezone.utc).isoformat(),
        positions=rows,minute_exit_order_not_yet_resolved=True))

if __name__=='__main__':main()
