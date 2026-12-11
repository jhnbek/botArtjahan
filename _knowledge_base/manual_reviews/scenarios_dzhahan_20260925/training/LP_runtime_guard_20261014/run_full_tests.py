"""Preserve every full-suite attempt and bind it to the actual runtime/tests."""
from pathlib import Path
import hashlib
import json
import re
import subprocess
import sys
import time

D=Path(__file__).resolve().parent
R=next(p for p in D.parents if (p/'knowledge_bot').is_dir())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
attempt=1
while (D/f'full_tests_attempt{attempt}.log').exists():attempt+=1
log=D/f'full_tests_attempt{attempt}.log'
paths=[p for f in ('knowledge_bot','tests') for p in (R/f).glob('*.py')]
hashes={p.relative_to(R).as_posix():sha(p) for p in paths}
command=[sys.executable,'-X','utf8','-B','-m','unittest','discover','-s','tests','-v']
start=time.monotonic()
with log.open('xb') as f:result=subprocess.run(command,cwd=R,stdout=f,stderr=subprocess.STDOUT)
output=log.read_text('utf8')
match=re.search(r'Ran (\d+) tests?',output)
changed=[p for p,digest in hashes.items() if sha(R/p)!=digest]
report=dict(attempt=attempt,command=command,exit_code=result.returncode,tests=int(match[1]) if match else None,
    duration_seconds=time.monotonic()-start,code_sha256=hashes,source_changed_during_tests=changed,
    log_path=log.relative_to(R).as_posix(),log_sha256=sha(log),full_suite_rerun=True)
(D/f'full_tests_attempt{attempt}.json').write_text(json.dumps(report,indent=2)+'\n','utf8')
print(output[-14000:],flush=True)
assert not changed,changed
raise SystemExit(result.returncode)
