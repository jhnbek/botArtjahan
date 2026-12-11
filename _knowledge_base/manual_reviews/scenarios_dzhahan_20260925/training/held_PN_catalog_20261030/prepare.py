"""Preserve previous evidence and copy the unchanged research candidate."""
import shutil
from common import *

def main():
    assert not (OUT/'candidate').exists()
    runtime=read(PREVIOUS/'runtime_after.json')
    protected={**read(PREVIOUS/'protected_inputs.json'),**read(PREVIOUS/'manifest.json')}
    assert_bindings(runtime);assert_bindings(protected)
    save(OUT/'runtime_before.json',runtime)
    save(OUT/'protected_inputs.json',protected)
    for source in [ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json']:
        target=OUT/'source_checkpoint'/source.name
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(source.read_bytes())
    shutil.copytree(BASE/'candidate',OUT/'candidate',ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    save(OUT/'candidate_before.json',{p.relative_to(OUT/'candidate').as_posix():sha(p)
         for p in (OUT/'candidate').rglob('*.py')})
    print('Research candidate copied; previous sources and runtime194 frozen.')

if __name__=='__main__':main()
