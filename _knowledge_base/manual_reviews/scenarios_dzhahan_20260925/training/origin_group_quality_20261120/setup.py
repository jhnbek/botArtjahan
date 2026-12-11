"""Capture the starting state without modifying historical experiments."""
from shutil import copy2
from common import *


def main():
    assert not (OUT / 'runtime_before.json').exists(), 'Stage already initialized'
    runtime = read(PREV / 'runtime_before.json')
    assert_bindings(runtime)
    save(OUT / 'runtime_before.json', runtime)
    protected = read(PREV / 'protected_inputs.json')
    for path in PREV.rglob('*'):
        if path.is_file() and '__pycache__' not in path.parts:
            protected[rel(path)] = sha(path)
    assert_bindings(protected)
    save(OUT / 'protected_inputs.json', protected)
    checkpoint = OUT / 'source_checkpoint'
    checkpoint.mkdir(parents=True, exist_ok=True)
    for path in [ROOT / 'AGENTS.md', ROOT / 'TRAINING_HANDOFF.md',
                 T / 'TRAINING_STATE.json', T / 'NEXT_MODEL_TASKS.json']:
        copy2(path, checkpoint / path.name)
    save(OUT / 'starting_state.json', dict(
        active_candidate=rel(ACTIVE / 'candidate_confirmations'),
        active_snapshot=rel(ACTIVE / 'confirmations_result/snapshot.json'),
        experimental_parent=rel(TRIAL / 'candidate_scope'),
        preferences=rel(PREFS), runtime_files=len(runtime),
        pending_author_questions=[], automatic_promotion=False,
        author_90597_exclusion_recorded=True,
        scope='origin_closed_clock_and_local_group_quality',
        source_hashes={rel(p): sha(p) for p in [PREFS, MARKET,
            TRIAL / 'public_result/snapshot.json',
            ACTIVE / 'confirmations_result/snapshot.json', Path(__file__)]}))
    ignore = ROOT / '.gitignore'
    content = ignore.read_text(encoding='utf-8')
    line = '!/' + rel(OUT) + '/**/*.py'
    if line not in content.splitlines():
        ignore.write_text(content.rstrip() + '\n' + line + '\n', encoding='utf-8')
    print('Isolated stage initialized; runtime and frozen inputs verified.', flush=True)


if __name__ == '__main__':
    main()
