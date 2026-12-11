"""Freeze previous results before changing any isolated candidate."""
from shutil import copy2
from common import *


def main():
    assert not (OUT / 'runtime_before.json').exists()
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
    for path in [ROOT / 'AGENTS.md', ROOT / 'TRAINING_HANDOFF.md', T / 'TRAINING_STATE.json', T / 'NEXT_MODEL_TASKS.json']:
        copy2(path, checkpoint / path.name)
    save(OUT / 'starting_state.json', dict(
        active_candidate=rel(ACTIVE / 'candidate_confirmations'),
        experimental_parent=rel(PREV / 'candidate'), preferences=rel(PREFS),
        runtime_files=len(runtime), pending_author_questions=[], automatic_promotion=False,
        source_hashes={rel(p): sha(p) for p in [PREFS, MARKET, PREV / 'public_result/snapshot.json',
            PREV / 'public_result/guarded_frames.json', Path(__file__)]}))
    ignore = ROOT / '.gitignore'
    content = ignore.read_text(encoding='utf-8')
    line = '!/' + rel(OUT) + '/**/*.py'
    if line not in content.splitlines():
        ignore.write_text(content.rstrip() + '\n' + line + '\n', encoding='utf-8')
    print('Isolated transition stage initialized; prior inputs and runtime verified.', flush=True)


if __name__ == '__main__':
    main()
