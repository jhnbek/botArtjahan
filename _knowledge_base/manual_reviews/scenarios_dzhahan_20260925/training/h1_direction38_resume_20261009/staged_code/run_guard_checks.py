"""Run the staged module tests without installing or rewriting runtime files."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys


ROOT = next(p for p in Path(__file__).resolve().parents if (p / "knowledge_bot").is_dir())
STAGED = Path(__file__).resolve().parent
OUT = STAGED.parent


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    log_path = OUT / "staged_guard_tests_v2.log"
    report_path = OUT / "staged_guard_verification_v2.json"
    if log_path.exists() or report_path.exists():
        raise FileExistsError("staged guard evidence already exists; preserve it")
    before = {p.relative_to(ROOT).as_posix(): sha(p) for p in (ROOT / "knowledge_bot").glob("*.py")}
    program = """
import sys,importlib.util,unittest
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8');sys.stderr.reconfigure(encoding='utf-8')
sys.dont_write_bytecode=True
stage=Path(sys.argv[1])
for name,path in [('knowledge_bot.scenario_hourly_direction_guard',stage/'scenario_hourly_direction_guard.py'),
                  ('staged_hourly_direction_tests',stage/'test_hourly_direction_guard.py')]:
 spec=importlib.util.spec_from_file_location(name,path)
 module=importlib.util.module_from_spec(spec);sys.modules[name]=module;spec.loader.exec_module(module)
suite=unittest.defaultTestLoader.loadTestsFromModule(module)
result=unittest.TextTestRunner(verbosity=2).run(suite)
sys.exit(not result.wasSuccessful())
"""
    command = [sys.executable, "-B", "-c", program, str(STAGED)]
    run = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    log = run.stdout + run.stderr
    log_path.write_text(log, encoding="utf-8", newline="\n")
    after = {p.relative_to(ROOT).as_posix(): sha(p) for p in (ROOT / "knowledge_bot").glob("*.py")}
    changes = sorted(k for k in before.keys() | after.keys() if before.get(k) != after.get(k))
    count = re.search(r"Ran (\d+) tests", log)
    inputs = [STAGED / "scenario_hourly_direction_guard.py", STAGED / "test_hourly_direction_guard.py",
              Path(__file__), OUT / "hourly_direction_review_inputs.json", OUT / "author_retest_variant.json",
              ROOT / "tests/corpus_fixture.py"]
    report = dict(schema="staged_H1_direction_guard_tests_v1", command=command,
        reproducible_command=[sys.executable, "-B", str(Path(__file__))],
        exit_code=run.returncode, tests_run=int(count.group(1)) if count else None,
        tests_passed=run.returncode == 0, production_installed=False,
        production_source_changes=changes,
        previous_tested_code_archive="staged_code/before_retest_strength",
        code_sha256={p.relative_to(ROOT).as_posix(): sha(p) for p in inputs if p.suffix == ".py"},
        source_sha256={p.relative_to(ROOT).as_posix(): sha(p) for p in inputs if p.suffix != ".py"},
        production_source_sha256=before, artifacts_sha256={log_path.name: sha(log_path)})
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(dict(exit_code=run.returncode, tests_run=report["tests_run"],
        production_source_changes=changes, report=report_path.relative_to(ROOT).as_posix(),
        report_sha256=sha(report_path), module_sha256=sha(inputs[0]), test_sha256=sha(inputs[1]))))
    if run.returncode or changes:
        print(log)
        raise SystemExit(run.returncode or 1)


if __name__ == "__main__":
    main()
