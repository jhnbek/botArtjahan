"""Wait for complete market scans, then run only offline account arithmetic."""
from pathlib import Path
import subprocess
import sys
import time
import json

OUT=Path(__file__).resolve().parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
if __name__=='__main__':
    expected=[OUT/'signals'/f'{s}USDT.json' for s in ('BTC','ETH','SOL','BNB','XRP')]
    while not all(p.exists() for p in expected): time.sleep(5)
    with (OUT/'portfolio.log').open('w',encoding='utf8') as f:
        r=subprocess.run([sys.executable,'-X','utf8','-B',str(OUT/'portfolio.py')],cwd=ROOT,stdout=f,stderr=subprocess.STDOUT)
    (OUT/'portfolio_exit.json').write_text(json.dumps(dict(exit_code=r.returncode)),encoding='utf8')
    print(r.returncode,flush=True)
    sys.exit(r.returncode)
