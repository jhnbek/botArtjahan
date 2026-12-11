"""Create a new research candidate, preserving all prior artifacts."""
import hashlib
import json
from pathlib import Path
import shutil

OUT=Path(__file__).resolve().parent
T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE=T/'weak_68839_continuation_20261020'
PREVIOUS=T/'sept20_breakout_attribution_20261021'
PREFS=PREVIOUS/'source_preferences_v28.json'

def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(p):return p.relative_to(ROOT).as_posix()
def write(p,obj):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

def main():
    for p in (ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json'):
        target=OUT/'source_checkpoint'/p.name
        target.parent.mkdir(parents=True,exist_ok=True)
        assert not target.exists()
        shutil.copyfile(p,target)
    paths=[PREFS]
    paths.extend(p for folder in ('candidate','result') for p in (BASE/folder).rglob('*')
                 if p.is_file() and '__pycache__' not in p.parts)
    write(OUT/'active_inputs_before.json',{rel(p):sha(p) for p in paths})
    runtime=read(PREVIOUS/'runtime_before.json')
    assert len(runtime)==191 and all(sha(ROOT/p)==h for p,h in runtime.items())
    write(OUT/'runtime_before.json',runtime)
    assert not (OUT/'candidate').exists()
    shutil.copytree(BASE/'candidate',OUT/'candidate',ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    shutil.copyfile(PREVIOUS/'chain_observer/observer.py',OUT/'candidate/engine/breakout_chain.py')
    shutil.copyfile(T/'breakout_strength_attribution_20261020/proposal/causal_breakout_observer.py',
                    OUT/'candidate/engine/breakout_path.py')
    write(OUT/'preparation.json',dict(source_hashes={rel(p):sha(p) for p in paths},
        active_candidate_changed=False,production_promoted=False))
    print(dict(prepared=True,active_files=len(paths),runtime_files=191))

if __name__=='__main__':main()
