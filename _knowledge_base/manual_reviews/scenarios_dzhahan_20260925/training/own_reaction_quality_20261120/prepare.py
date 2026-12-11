"""Keep previous stages immutable; start an isolated general clock correction."""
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
    for source in (ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json'):
        target=OUT/'source_checkpoint'/source.name
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(source.read_bytes())
    shutil.copytree(BASE/'candidate',OUT/'candidate',ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    save(OUT/'candidate_before.json',{p.relative_to(OUT/'candidate').as_posix():sha(p)
        for p in (OUT/'candidate').rglob('*.py')})
    save(OUT/'parent_bindings.json',{rel(p):sha(p) for p in
        (PREFS,BASE/'public_result/snapshot.json',BASE/'selector_input.json',PREV/'author_instruction.json',PREV/'local_status_reply.json')})
    ignore=ROOT/'.gitignore'
    text=ignore.read_text(encoding='utf-8')
    line='!/'+rel(OUT)+'/**/*.py'
    if line not in text.splitlines():
        ignore.write_text(text.rstrip()+'\n'+line+'\n',encoding='utf-8')
    print('Isolated candidate prepared;194 runtime files and frozen sources preserved.')


if __name__=='__main__':main()
