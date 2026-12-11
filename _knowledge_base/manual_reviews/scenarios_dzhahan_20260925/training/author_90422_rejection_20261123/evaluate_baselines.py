"""Re-evaluate existing snapshots with v44 without repeating discovery."""
import subprocess
from common import *

for label,folder in [('active',ACTIVE/'confirmations_result'),('previous_trial',PREV/'public_result')]:
    target=OUT/f'{label}_evaluation_v44.json';assert not target.exists()
    args=[sys.executable,'-X','utf8','-B',str(ACTIVE/'evaluator_review/evaluate_working_targets.py'),
        '--preferences',str(PREFS),'--preselection',str(folder/'preselection.json'),
        '--snapshot',str(folder/'snapshot.json'),'--working-selection',str(folder/'working_selection.json'),
        '--symbol','BTCUSDT','--interval','1d','--preselection-offset','152','--output',str(target)]
    run=subprocess.run(args,cwd=ROOT,capture_output=True,text=True,encoding='utf-8')
    assert run.returncode in (0,1) and not run.stderr,(label,run.returncode,run.stderr)
    print(label,run.stdout,flush=True)
