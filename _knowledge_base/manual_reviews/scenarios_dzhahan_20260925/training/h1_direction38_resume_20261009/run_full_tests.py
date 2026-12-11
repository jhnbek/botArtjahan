"""Save exact native unittest output and source hashes for the H1 direction guard."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
from datetime import datetime, timezone

OUT=Path(__file__).resolve().parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
code={p.relative_to(ROOT).as_posix():sha(p) for sub in ('knowledge_bot','tests') for p in (ROOT/sub).glob('*.py')}
command=[sys.executable,'-X','utf8','-m','unittest','discover','-s','tests','-v']
with (OUT/'full_tests_final.log').open('xb') as log:
    result=subprocess.run(command,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
text=(OUT/'full_tests_final.log').read_text(encoding='utf8')
match=re.search(r'Ran (\d+) tests in ([\d.]+)s',text)
assert match is not None
assert all(sha(ROOT/k)==v for k,v in code.items()),'code_changed_during_suite'
report=dict(command=command,exit_code=result.returncode,test_count=int(match[1]),
    elapsed_seconds=float(match[2]),all_checks_passed=result.returncode==0 and text.rstrip().endswith('OK'),
    completed_utc=datetime.now(timezone.utc).isoformat(),code_sha256=code,
    log='full_tests_final.log',log_sha256=sha(OUT/'full_tests_final.log'),
    previous_verified_test_count=1293,previous_stage='entry_family_resume_20261009')
with (OUT/'full_tests_verification.json').open('x',encoding='utf8') as f:
    json.dump(report,f,indent=2);f.write('\n')
print(json.dumps({k:report[k] for k in ('exit_code','test_count','all_checks_passed','elapsed_seconds')}))
sys.exit(result.returncode)
