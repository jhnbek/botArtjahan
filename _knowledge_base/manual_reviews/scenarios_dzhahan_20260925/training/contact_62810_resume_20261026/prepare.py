"""Checkpoint the verified candidate before ordinary contact experiments."""
import hashlib
import json
from pathlib import Path
import shutil

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE = T/'limit_group_quality_20261023'
AUTH = T/'author_one_ATR_spacing_20261026'

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p): return json.loads(p.read_text(encoding='utf-8-sig'))
def rel(p): return p.relative_to(ROOT).as_posix()
def save(p,v):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

def main():
    assert not (OUT/'source_checkpoint').exists()
    for name in ('AGENTS.md','TRAINING_HANDOFF.md','TRAINING_STATE.json','NEXT_MODEL_TASKS.json'):
        source=ROOT/name if name.endswith('.md') else T/name
        destination=OUT/'source_checkpoint'/name
        destination.parent.mkdir(parents=True,exist_ok=True)
        destination.write_bytes(source.read_bytes())
    for name in ('runtime_before.json','active_inputs_before.json'):
        bindings=read(AUTH/name)
        assert all(sha(ROOT/p)==h for p,h in bindings.items()),name
        if name=='active_inputs_before.json':
            bindings.update({rel(p):sha(p) for p in AUTH.rglob('*')
                             if p.is_file() and '__pycache__' not in p.parts})
        save(OUT/name,bindings)
    shutil.copytree(BASE/'candidate',OUT/'candidate',ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    save(OUT/'scope.json',dict(
        active_candidate=rel(BASE/'candidate'),active_result=rel(BASE/'result'),
        active_preferences=rel(AUTH/'source_preferences_v33.json'),
        raw_count=687,working_count=20,
        goals=['Restore independently proved ordinary contacts on existing prices',
               'Separate confirmation evidence from attribution of later movement'],
        no_new_price_blacklist=True,no_new_author_numeric_threshold=True,
        candidate_is_experiment_until_full_validation=True,
        production_promoted=False,overall_goal_complete=False))
    print('Checkpoint and isolated candidate created; active result preserved.')

if __name__=='__main__': main()
