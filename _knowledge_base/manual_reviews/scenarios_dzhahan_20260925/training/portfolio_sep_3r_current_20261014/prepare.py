"""Freeze this requested comparison and regenerate levels with current runtime."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import asdict
import hashlib
import json
import sys
import time

OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT/'knowledge_bot'))
T = OUT.parent
OLD = T/'portfolio_aug_sep_2026'
START, END, DAY = 1788220800000, 1790812800000, 86400000
SYMBOLS = ('BTCUSDT','ETHUSDT','SOLUSDT','BNBUSDT','XRPUSDT')

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,x):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf8')

def discover(job):
    from knowledge_bot.research_monthly_entries import load_bars
    from level_discovery import discover_levels, DiscoveryParams
    from scn002_strict_kb_backtest import Bar
    symbol,permission=job
    path=OUT/'levels'/f'{symbol}_{permission}.json'
    if path.exists(): return symbol,permission,'saved'
    t=time.monotonic()
    d=load_bars(symbol,'1d')
    cutoff=permission-DAY
    b=[Bar(x['open_time_ms'],x['open'],x['high'],x['low'],x['close'],x['volume']) for x in d if x['close_time_ms']<=cutoff]
    levels=discover_levels(b,DiscoveryParams(),as_of_ms=cutoff,interval='1d')
    result=dict(symbol=symbol,permission_ms=permission,level_information_cutoff_ms=cutoff,
        daily_history_sha256=sha(OLD/'data'/f'{symbol}_1d.json'),closed_daily_count=len(b),
        levels=[asdict(x) for x in levels],manual_review_levels_traded=False,
        source_sha256=json.loads((OUT/'request.json').read_text('utf8'))['runtime_sha256'])
    write(path,result)
    return symbol,permission,sum(x.kb_status=='pass' for x in levels),round(time.monotonic()-t,2)

def main():
    if not (OUT/'request.json').exists():
        for p in [ROOT/'TRAINING_HANDOFF.md',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json',T/'ACTIVE_SCENARIO_MODEL.json']:
            target=OUT/'source_checkpoint'/p.name
            target.parent.mkdir(parents=True,exist_ok=True)
            target.write_bytes(p.read_bytes())
        runtime={p.relative_to(ROOT).as_posix():sha(p) for p in (ROOT/'knowledge_bot').rglob('*.py')}
        manifest=json.loads((T/'ACTIVE_SCENARIO_MODEL.json').read_text('utf8'))
        write(OUT/'request.json',dict(period_utc=['2026-09-01T00:00:00Z','2026-10-01T00:00:00Z'],
            user_request='Проверить с учётом последних изменений процент успешных сделок; депозит 10000 долларов, риск 100 долларов, 3R.',
            user_followup='период сентябрь 2026; можешь проверить по старым монетам',symbols=SYMBOLS,
            initial_equity=10000,fixed_price_risk_money=100,target_r=3,max_gross_leverage=3,
            fee_rate_each_side=.00055,adverse_slippage_each_side=.0001,stop_variant='last_level_interaction',
            first_signal_only=True,initial_open_positions=[],scenario_lifetime_hours=30,
            active_model=manifest,runtime_sha256=runtime,full_strategy_complete=False,
            limitations=['Active automatic level selector still has legacy structural-distance scales; author ATR is used in active scenario features/rules and PN classification.',
            'Unpromoted level-learning experiments and unavailable manual scenario reviews are not fabricated.',
            'This repeats a previously examined month, not an independent blind holdout.']))
    jobs=[(s,p) for s in SYMBOLS for p in range(START-DAY,END,DAY)]
    with ProcessPoolExecutor(max_workers=3) as pool:
        futures=[pool.submit(discover,j) for j in jobs]
        for n,f in enumerate(as_completed(futures),1): print(json.dumps(dict(completed=n,total=len(jobs),result=f.result())),flush=True)

if __name__=='__main__': main()
