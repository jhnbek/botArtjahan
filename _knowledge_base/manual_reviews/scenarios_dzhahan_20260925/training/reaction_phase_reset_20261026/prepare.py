"""Isolate own-chop episode boundaries from contact and ranking experiments."""
import hashlib
import json
from pathlib import Path
import shutil

OUT=Path(__file__).resolve().parent
T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE=T/'limit_group_quality_20261023'
AUTH=T/'author_62810_accumulation_20261026'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def rel(p):return p.relative_to(ROOT).as_posix()
def save(p,v):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

if __name__=='__main__':
    for name in ('AGENTS.md','TRAINING_HANDOFF.md','TRAINING_STATE.json','NEXT_MODEL_TASKS.json'):
        source=ROOT/name if name.endswith('.md') else T/name
        dest=OUT/'source_checkpoint'/name
        assert not dest.exists();dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(source.read_bytes())
    for name in ('runtime_before.json','active_inputs_before.json'):
        bindings=read(AUTH/name)
        assert all(sha(ROOT/p)==h for p,h in bindings.items())
        save(OUT/name,bindings)
    shutil.copytree(BASE/'candidate',OUT/'candidate',ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    source=(T/'contact_62810_resume_20261026/run_public.py').read_text(encoding='utf-8')
    source=source.replace("source_preferences_v33.json","source_preferences_v34.json").replace('all_v33_constraints','all_v34_constraints')
    (OUT/'run_public.py').write_text(source,encoding='utf-8')
    save(OUT/'scope.json',dict(
        parent_candidate=rel(BASE/'candidate'),parent_result=rel(BASE/'result'),
        author_source=rel(AUTH/'author_reply.json'),author_sha256=sha(AUTH/'author_reply.json'),
        hypothesis='A confirmed own chop bounds extension of an earlier ordinary contact; fresh later contacts remain eligible.',
        contact_recovery_and_priority_trials_included=False,
        preserves_existing_strength_coefficients=True,new_numeric_threshold=False,
        no_manual_prices_or_dates_in_algorithm=True,production_promoted=False))
    print('Isolated phase candidate prepared.')
