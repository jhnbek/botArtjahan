"""Copy the frozen prototype without changing the active selector."""
import shutil
from common import OUT,T,ROOT,BASE,read,save,assert_bindings

def main():
    assert not (OUT/'candidate').exists()
    protected={**read(BASE/'protected_inputs.json'),**read(BASE/'manifest.json')}
    runtime=read(BASE/'runtime_before.json')
    assert_bindings(protected)
    assert_bindings(runtime)
    save(OUT/'protected_inputs.json',protected)
    save(OUT/'runtime_before.json',runtime)
    for name in ['AGENTS.md','TRAINING_HANDOFF.md','TRAINING_STATE.json','NEXT_MODEL_TASKS.json']:
        source=ROOT/name if name.endswith('.md') else T/name
        target=OUT/'source_checkpoint'/name
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(source.read_bytes())
    shutil.copytree(BASE/'candidate',OUT/'candidate',ignore=shutil.ignore_patterns('__pycache__'))
    print('Frozen candidate copied; active selection unchanged.')

if __name__=='__main__':
    main()
