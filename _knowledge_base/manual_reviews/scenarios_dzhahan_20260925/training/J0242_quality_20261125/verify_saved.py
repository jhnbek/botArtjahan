"""Read-only verification of the completed stage and current continuation pointers."""
from pathlib import Path
import hashlib
import json

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def verify(bindings):
    for path, digest in bindings.items():
        assert hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == digest, path


for name in ('manifest.json', 'baseline.json', 'runtime_after.json', 'root_after.json'):
    verify(read(OUT / name))
manifest = read(OUT / 'manifest.json')
actual = {p.relative_to(ROOT).as_posix() for p in OUT.rglob('*')
          if p.is_file() and p.name != 'manifest.json'
          and '__pycache__' not in p.parts and p.suffix != '.pyc'}
assert set(manifest) == actual, 'Manifest inventory differs'
for name in ('TRAINING_STATE.json', 'NEXT_MODEL_TASKS.json'):
    state = read(T / name)
    for key in ('current_level_research_candidate', 'current_level_latest_evaluated_candidate'):
        assert state[key] == OUT.name + '/candidate', key
    assert state['current_level_next_actions'] == OUT.name + '/next_actions.json'
    assert state['current_level_pending_author_questions'] == []
assert read(OUT / 'output_audit.json')['all_checks_passed']
assert read(OUT / 'december_selection/report.json')['all_checks_passed']
assert read(OUT / 'completion_report.json') == read(OUT / 'decision.json')
assert read(OUT / 'decision.json')['overall_goal_complete'] is False
print(json.dumps(dict(status='PASS', manifest_files=len(manifest),
    frozen_baseline_files=len(read(OUT / 'baseline.json')),
    runtime_files_unchanged=len(read(OUT / 'runtime_after.json')),
    continuation_pointers_valid=True)))
