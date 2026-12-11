"""Preserve the current research checkpoint before the next bounded experiment."""
import hashlib
import json
from pathlib import Path
import shutil

OUT=Path(__file__).resolve().parent
T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE=T/'native_breakout_attribution_20261021'

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def write(p,value):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

def main():
    for p in (ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json'):
        dest=OUT/'source_checkpoint'/p.name
        assert not dest.exists()
        dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,dest)
    runtime=read(BASE/'runtime_before.json')
    assert len(runtime)==191 and all(sha(ROOT/p)==h for p,h in runtime.items())
    write(OUT/'runtime_before.json',runtime)
    paths=[p for name in ('candidate','result') for p in (BASE/name).rglob('*')
           if p.is_file() and '__pycache__' not in p.parts]
    paths.append(T/'sept20_breakout_attribution_20261021/source_preferences_v28.json')
    write(OUT/'active_inputs_before.json',{p.relative_to(ROOT).as_posix():sha(p) for p in paths})
    print(dict(active_files=len(paths),runtime_files=len(runtime),prepared=True))

if __name__=='__main__':main()
