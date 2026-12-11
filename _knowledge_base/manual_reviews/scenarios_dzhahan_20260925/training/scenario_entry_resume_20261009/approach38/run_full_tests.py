"""Archive a complete test run against the installed multi-premise ledger."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import time

OUT=Path(__file__).resolve().parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    code={p.relative_to(ROOT).as_posix():sha(p) for folder in ('knowledge_bot','tests')
          for p in (ROOT/folder).glob('*.py')}
    command=[sys.executable,'-X','utf8','-m','unittest','discover','-s','tests','-q']
    start=time.perf_counter()
    with (OUT/'full_tests.log').open('xb') as log:
        result=subprocess.run(command,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
    elapsed=time.perf_counter()-start
    text=(OUT/'full_tests.log').read_text(encoding='utf8')
    count=re.findall(r'Ran (\d+) tests? in',text)
    changed=[p for p,h in code.items() if sha(ROOT/p)!=h]
    report=dict(command=command,exit_code=result.returncode,elapsed_seconds=elapsed,
        tests=int(count[-1]) if count else None,all_checks_passed=result.returncode==0 and not changed,
        completed_utc=datetime.now(timezone.utc).isoformat(),source_changes_during_tests=changed,
        code_sha256=code,log_sha256=sha(OUT/'full_tests.log'))
    with (OUT/'full_tests_verification.json').open('x',encoding='utf8') as f:
        json.dump(report,f,indent=2);f.write('\n')
    print(json.dumps({k:v for k,v in report.items() if k!='code_sha256'}),flush=True)
    sys.exit(result.returncode or bool(changed))

if __name__=='__main__':main()
