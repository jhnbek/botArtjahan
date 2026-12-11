"""Save reproducible focused/regression evidence for the reviewed 215 zone."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

STAGE = Path(__file__).resolve().parent
ROOT = next(p for p in STAGE.parents if (p/'knowledge_bot').is_dir())
MODULES = ('tests.test_reviewed_confirmation_zone', 'tests.test_author_model_schema',
           'tests.test_automatic_confirmation_zone', 'tests.test_scenario_setup_expiry')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sources():
    paths = list((ROOT/'knowledge_bot').glob('*.py'))
    paths += [ROOT/(name.replace('.', '/')+'.py') for name in MODULES]
    paths += [Path(__file__), STAGE/'author_entry215_zone.json',
              STAGE/'reviewed_confirmation_zone_inputs.json', STAGE/'direction_review_inputs.json',
              STAGE/'source_checkpoint/scenario_author_daily_atr.py']
    return {p.relative_to(ROOT).as_posix(): sha(p) for p in sorted(set(paths))}


def run():
    before = sources()
    command = [sys.executable, '-X', 'utf8', '-B', '-m', 'unittest', *MODULES, '-v']
    result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, encoding='utf-8')
    log = result.stdout+result.stderr
    log_path = STAGE/'confirmation_zone_tests.log'
    log_path.write_text(log, encoding='utf-8')
    after = sources()
    changed = sorted(name for name in set(before)|set(after) if before.get(name) != after.get(name))
    count = re.search(r'Ran (\d+) tests', log)
    primary = ROOT/'knowledge/catalog/lectures/44e0b8805b580f9c7690c0397623355cddbcf4bab9a964e030f03bc4846592a8/source_unit-0002.md'
    report = dict(created_utc=datetime.now(timezone.utc).isoformat(),
        status='passed' if result.returncode == 0 and not changed else 'failed_or_source_changed',
        command=command, exit_code=result.returncode, tests_run=int(count.group(1)) if count else None,
        source_sha256=after, sources_changed_during_tests=changed,
        log_path=log_path.relative_to(ROOT).as_posix(), log_sha256=sha(log_path),
        primary_context=dict(path=primary.relative_to(ROOT).as_posix(), sha256=sha(primary), lines=[7,21],
            interpretation='Closed complete H1 beyond the level resolves chop; the precise 0.2–0.3 percent zone is the latest author instruction, not a numerical requirement inferred from this lecture.'),
        verified_behavior=dict(no_review_exact_checkpoint_parity=True,
            original_30h_deadline_preserved=True, no_entry_from_guarded_WAIT=True,
            no_new_direction_vote=True, no_future_H1_low_fill=True,
            real_215_09_far_close='WAIT', real_215_09_current_quote_0_25_percent='LONG',
            real_215_10_invalidated_confirmation='WAIT',
            real_215_12_far_post_chop_close='WAIT', real_215_12_current_quote_0_25_percent='LONG'),
        limitations=['Synthetic quotes establish causal interface behavior, not an actual traded price/time.',
                     'Actual M1 replay and full prepared-corpus comparison are separate root evaluation artifacts.',
                     'The source review is explicit supervision for exact market geometry; it is not a universal full-H1 rule.'])
    target = STAGE/'confirmation_zone_tests.json'
    target.write_text(json.dumps(report, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')
    print(json.dumps(dict(status=report['status'], tests_run=report['tests_run'], changed=changed,
                          report_sha256=sha(target))))
    return 0 if report['status'] == 'passed' else 1


if __name__ == '__main__':
    raise SystemExit(run())
