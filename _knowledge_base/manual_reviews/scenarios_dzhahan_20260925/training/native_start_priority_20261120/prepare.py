"""Create an isolated experiment and protect all previous source checkpoints."""
import shutil
from common import *

def main():
    assert not (OUT/'candidate').exists()
    runtime=read(BASE/'runtime_after.json')
    protected={**read(BASE/'protected_inputs.json'),**read(BASE/'manifest.json')}
    assert_bindings(runtime);assert_bindings(protected)
    save(OUT/'runtime_before.json',runtime);save(OUT/'protected_inputs.json',protected)
    for source in (ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json'):
        target=OUT/'source_checkpoint'/source.name;target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(source.read_bytes())
    shutil.copytree(BASE/'candidate_confirmations',OUT/'candidate',ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    save(OUT/'candidate_before.json',{p.relative_to(OUT/'candidate').as_posix():sha(p)
        for p in sorted((OUT/'candidate').rglob('*.py'))})
    ignore=ROOT/'.gitignore';content=ignore.read_text(encoding='utf-8');line='!/'+rel(OUT)+'/**/*.py'
    if line not in content.splitlines():ignore.write_text(content.rstrip()+'\n'+line+'\n',encoding='utf-8')
    print('Isolated candidate created; active research/runtime unchanged.')

if __name__=='__main__':main()
