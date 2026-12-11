"""Scan the remaining markets after daily level generation completes."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
import time
from scan_current import scan_symbol, START, END, DAY, STAGE

if __name__=='__main__':
    symbols=('SOLUSDT','BNBUSDT','XRPUSDT')
    expected=[STAGE/'levels'/f'{s}_{p}.json' for s in symbols for p in range(START-DAY,END,DAY)]
    while not all(p.exists() for p in expected): time.sleep(5)
    with ProcessPoolExecutor(max_workers=2) as pool:
        futures=[pool.submit(scan_symbol,s) for s in symbols]
        for f in as_completed(futures): print(json.dumps(dict(completed=f.result())),flush=True)
