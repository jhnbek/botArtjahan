"""Copy current research candidate without changing earlier evidence or runtime."""
import shutil
from common import OUT, T, ROOT, BASE, PREVIOUS, PREFERENCES, read, save, sha, rel, assert_bindings


def main():
    assert not (OUT / 'candidate').exists()
    protected = {**read(PREVIOUS / 'protected_inputs.json'), **read(PREVIOUS / 'manifest.json')}
    runtime = read(PREVIOUS / 'runtime_before.json')
    assert_bindings(protected)
    assert_bindings(runtime)
    save(OUT / 'protected_inputs.json', protected)
    save(OUT / 'runtime_before.json', runtime)
    for filename in ['AGENTS.md', 'TRAINING_HANDOFF.md', 'TRAINING_STATE.json', 'NEXT_MODEL_TASKS.json']:
        source = ROOT / filename if filename.endswith('.md') else T / filename
        destination = OUT / 'source_checkpoint' / filename
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(source.read_bytes())
    shutil.copytree(BASE / 'candidate', OUT / 'candidate', ignore=shutil.ignore_patterns('__pycache__'))
    shutil.copy2(BASE / 'run_public.py', OUT / 'run_public.py')
    save(OUT / 'preparation.json', dict(active_candidate_unchanged=True, research_experiment_only=True,
        protected_count=len(protected), runtime_count=len(runtime),
        source_hashes={rel(p): sha(p) for p in [BASE / 'completion_report.json', PREFERENCES]}))
    print('Isolated own-group representative candidate prepared.')


if __name__ == '__main__':
    main()
