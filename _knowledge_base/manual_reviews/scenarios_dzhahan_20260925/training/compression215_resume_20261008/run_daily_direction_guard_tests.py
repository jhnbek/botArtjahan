"""Final bounded guard/zone tests after the general D1 hierarchy clarification."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

STAGE = Path(__file__).resolve().parent
ROOT = next(p for p in STAGE.parents if (p/'knowledge_bot').is_dir())
MODULES = ('tests.test_daily_direction_guard', 'tests.test_reviewed_confirmation_zone')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sources():
    paths = list((ROOT/'knowledge_bot').glob('*.py'))
    paths += [ROOT/(name.replace('.', '/')+'.py') for name in MODULES]
    paths += [Path(__file__), STAGE/'author_307_D1_long_context.json', STAGE/'author_entry215_zone.json',
              STAGE/'reviewed_daily_direction_inputs.json', STAGE/'reviewed_confirmation_zone_inputs.json',
              STAGE/'direction_review_inputs.json',
              STAGE/'before_latest_307_guard/knowledge_bot/scenario_author_daily_atr.py']
    return {p.relative_to(ROOT).as_posix(): sha(p) for p in sorted(set(paths))}


def run():
    before = sources()
    command = [sys.executable, '-X', 'utf8', '-B', '-m', 'unittest', *MODULES, '-v']
    result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, encoding='utf-8')
    log = result.stdout+result.stderr
    log_path = STAGE/'daily_direction_guard_tests.log'
    log_path.write_text(log, encoding='utf-8')
    after = sources()
    changes = sorted(name for name in set(before)|set(after) if before.get(name) != after.get(name))
    count = re.search(r'Ran (\d+) tests', log)
    source = STAGE/'author_307_D1_long_context.json'
    author = json.loads(source.read_text(encoding='utf-8'))
    primary = ROOT/author['primary_KB_context']['path']
    report = dict(created_utc=datetime.now(timezone.utc).isoformat(),
        status='passed' if result.returncode == 0 and not changes else 'failed_or_sources_changed',
        command=command, exit_code=result.returncode, tests_run=int(count.group(1)) if count else None,
        source_sha256=after, sources_changed_during_tests=changes,
        log_path=log_path.relative_to(ROOT).as_posix(), log_sha256=sha(log_path),
        independent_code_review=dict(reviewer='root agent', kind='read-only review communicated before final freeze',
                                     result='No blocking findings in general guard and wrapper conceptual review'),
        author_instruction=dict(path=source.relative_to(ROOT).as_posix(), sha256=sha(source),
            quote=author['author_quote'], general_mirror_quote=author['author_general_mirror_quote']),
        primary_KB_context=dict(path=primary.relative_to(ROOT).as_posix(), sha256=sha(primary),
            lines=[[413,429],[445,469]],
            interpretation='Resolved original D1 context guides H1 direction. A local contrary H1 does not permit reversing direction when the intended D1 entry is not ready. The latest user explicitly confirms both directions.'),
        checks=[
            'Both D1 directions block opposite existing H1 execution across every family, including unknown future family names.',
            'A single contrary premise does not override an untied majority; tied/no-evidence D1 preserves existing H1 routes.',
            'Exact author context307 overrides partial automatic context without adding votes or manufacturing LONG.',
            'D1 facts remain frozen at original permission time; duplicate and future facts do not become votes.',
            'Source market/day/OHLC/level, ledger identity and original30h expiry are bound and validated.',
            'Reviewed adhesion264 and retained original-side cycle formats remain intact.',
            'Actual307 old03:30 SHORT is blocked; separately eligible06:01 LONG remains byte-identical.',
            'Reviewed215 zone behavior, source checks, causality and no-review parity still pass.',
        ],
        limitations=['Controlled quote tests do not establish that these exact prices occurred at the synthetic timestamps.',
                     'Full prepared-corpus and actual M1 comparisons are separate root evaluation artifacts.',
                     'No claim of profitability, independently unseen quality, or complete prerequisite detection.'],
        archive='before_latest_307_guard/manifest.json')
    target = STAGE/'daily_direction_guard_tests.json'
    target.write_text(json.dumps(report, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')
    print(json.dumps(dict(status=report['status'], tests_run=report['tests_run'], changes=changes,
                          report_sha256=sha(target))))
    return 0 if report['status'] == 'passed' else 1


if __name__ == '__main__':
    raise SystemExit(run())
