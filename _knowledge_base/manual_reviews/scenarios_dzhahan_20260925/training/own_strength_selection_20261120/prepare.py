"""Start a separate selection trial from the verified independent-strength code."""
import shutil
from common import *

def main():
    assert not (OUT/'candidate').exists()
    runtime=read(PREV/'runtime_after.json')
    protected={**read(PREV/'protected_inputs.json'),**read(PREV/'manifest.json')}
    assert_bindings(runtime)
    assert_bindings(protected)
    save(OUT/'runtime_before.json',runtime)
    save(OUT/'protected_inputs.json',protected)
    for source in [ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json']:
        dest=OUT/'source_checkpoint'/source.name
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(source.read_bytes())
    shutil.copytree(PREV/'candidate',OUT/'candidate',ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    save(OUT/'candidate_before.json',{p.relative_to(OUT/'candidate').as_posix():sha(p)
        for p in (OUT/'candidate').rglob('*.py')})
    for name in ('selector_input.json','replay_selection.py'):
        (OUT/name).write_bytes((PREV/name).read_bytes())
    save(OUT/'parent_bindings.json',{rel(p):sha(p) for p in [PREFS,PREV/'final_decision.json',
        PREV/'result/snapshot.json',PREV/'selector_input.json',PREV/'author_independent_strength.json']})
    ignore=ROOT/'.gitignore'
    line='!/'+rel(OUT)+'/**/*.py'
    text=ignore.read_text(encoding='utf-8')
    if line not in text.splitlines():
        ignore.write_text(text.rstrip()+'\n'+line+'\n',encoding='utf-8')
    print('Continuation prepared; source preferences, prior artifacts and194 runtime files preserved.')

if __name__=='__main__':main()
