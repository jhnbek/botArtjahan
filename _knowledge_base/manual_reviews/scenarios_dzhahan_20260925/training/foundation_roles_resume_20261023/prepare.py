"""Checkpoint the active research candidate before role and limit-group review."""
import hashlib
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
BASE = T / 'mirror_native_integration_20261023'

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def read(p):
    return json.loads(p.read_text(encoding='utf-8-sig'))

def write(p, value):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')

def main():
    for p in (ROOT/'AGENTS.md', ROOT/'TRAINING_HANDOFF.md', T/'TRAINING_STATE.json', T/'NEXT_MODEL_TASKS.json'):
        target = OUT/'source_checkpoint'/p.name
        assert not target.exists(), 'Checkpoint already prepared'
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(p.read_bytes())
    for name in ('runtime_before.json', 'active_inputs_before.json'):
        bindings = read(BASE/name)
        assert all(sha(ROOT/p) == h for p, h in bindings.items())
        if name == 'active_inputs_before.json':
            for p in BASE.rglob('*'):
                if p.is_file() and '__pycache__' not in p.parts:
                    bindings[p.relative_to(ROOT).as_posix()] = sha(p)
        write(OUT/name, bindings)
    write(OUT/'scope.json', dict(
        active_candidate=(BASE/'candidate').relative_to(ROOT).as_posix(),
        active_result=(BASE/'integration/candidate').relative_to(ROOT).as_posix(),
        working_count=20, raw_count=687,
        author_general_rule=(BASE/'author_independent_foundations.json').relative_to(ROOT).as_posix(),
        goals=['Verify97963 historical mirror and own inflection roles in current native result',
               'Audit and recover independently verified separated same-side foundations where supported'],
        no_author_price_overrides=True, no_new_numerical_thresholds=True,
        production_promoted=False, overall_goal_complete=False))
    print('Checkpoint prepared; active687/20 and runtime preserved.')

if __name__ == '__main__':
    main()
