"""Run repository tests once against a frozen global PN implementation."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import time

OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())


def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    assert not (OUT/'full_tests.log').exists(), 'preserve prior test attempts'
    sources = [p for folder in ('knowledge_bot', 'tests') for p in (ROOT/folder).glob('*.py')]
    hashes = {p.relative_to(ROOT).as_posix(): sha(p) for p in sources}
    command = [sys.executable, '-X', 'utf8', '-m', 'unittest', 'discover', '-s', 'tests', '-v']
    start = time.monotonic()
    log = OUT/'full_tests.log'
    (OUT/'full_tests_start.json').write_text(json.dumps(dict(command=command,
        code_sha256=hashes, status='started'), indent=2)+'\n', encoding='utf8')
    with log.open('xb') as stream:
        result = subprocess.run(command, cwd=ROOT, stdout=stream, stderr=subprocess.STDOUT)
    output = log.read_bytes()
    changed = [name for name, value in hashes.items() if sha(ROOT/name) != value]
    match = re.search(rb'Ran (\d+) tests?', output)
    report = dict(command=command, exit_code=result.returncode,
        tests=int(match[1]) if match else None, duration_seconds=time.monotonic()-start,
        log_path=log.relative_to(ROOT).as_posix(), log_sha256=sha(log),
        code_sha256=hashes, source_changed_during_tests=changed, full_suite_rerun=True)
    (OUT/'full_tests_verification.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf8')
    print(output.decode('utf8', errors='replace')[-6500:], flush=True)
    assert not changed, changed
    raise SystemExit(result.returncode)


if __name__ == '__main__': main()
