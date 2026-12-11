"""Freeze the current source view; no selector or trading changes in this audit."""
from pathlib import Path
import hashlib
import json

OUT=Path(__file__).resolve().parent
T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
PREVIOUS=T/'catalog_consumer_20261030'

def read(path):return json.loads(path.read_text(encoding='utf-8-sig'))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def save(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

def main():
    assert not (OUT/'runtime_before.json').exists()
    runtime=read(PREVIOUS/'runtime_after.json')
    for path,digest in runtime.items():assert sha(ROOT/path)==digest,path
    save(OUT/'runtime_before.json',runtime)
    protected={**read(PREVIOUS/'protected_inputs.json'),**read(PREVIOUS/'manifest.json')}
    for path,digest in protected.items():assert sha(ROOT/path)==digest,path
    save(OUT/'protected_inputs.json',protected)
    for source in [ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json']:
        dest=OUT/'source_checkpoint'/source.name
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(source.read_bytes())
    print(f'Frozen {len(runtime)} current runtime files and previous sources.')

if __name__=='__main__':main()
