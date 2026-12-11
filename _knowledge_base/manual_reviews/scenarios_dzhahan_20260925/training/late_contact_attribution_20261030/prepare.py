"""Freeze the research baseline and allowed display-only runtime edits."""
import shutil
from common import *

def main():
    assert not (OUT/'candidate').exists()
    runtime=read(BASE/'runtime_after.json')
    protected={**read(BASE/'protected_inputs.json'),**read(BASE/'manifest.json')}
    assert_bindings(runtime);assert_bindings(protected)
    save(OUT/'runtime_before.json',runtime);save(OUT/'protected_inputs.json',protected)
    save(OUT/'allowed_runtime_changes.json',dict(paths=sorted(ALLOWED_RUNTIME),
         purpose='Read verified new PN-held catalog proof schema for offline display; no trading permission.',
         protected_path_overlap=sorted(ALLOWED_RUNTIME & protected.keys())))
    for source in [ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json',
                   ROOT/'knowledge_bot/catalog_readiness.py',ROOT/'knowledge_bot/catalog_data.py',ROOT/'tests/test_catalog_data.py']:
        dest=OUT/'source_checkpoint'/source.name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(source.read_bytes())
    shutil.copytree(BASE/'candidate',OUT/'candidate',ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    save(OUT/'candidate_before.json',{p.relative_to(OUT/'candidate').as_posix():sha(p) for p in (OUT/'candidate').rglob('*.py')})
    print('Candidate copied; runtime194 frozen. Display-only changes authorized:',sorted(ALLOWED_RUNTIME))

if __name__=='__main__':main()
