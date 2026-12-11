"""Checkpoint current state and rejected contact experiments before author update."""
import hashlib
import json
from pathlib import Path

OUT=Path(__file__).resolve().parent
T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE=T/'limit_group_quality_20261023'
PRIOR=T/'contact_62810_resume_20261026'
AUTH=T/'author_one_ATR_spacing_20261026'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def rel(p):return p.relative_to(ROOT).as_posix()
def save(p,v):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

def main():
    assert not (OUT/'source_checkpoint').exists()
    for name in ('AGENTS.md','TRAINING_HANDOFF.md','TRAINING_STATE.json','NEXT_MODEL_TASKS.json'):
        source=ROOT/name if name.endswith('.md') else T/name
        dest=OUT/'source_checkpoint'/name
        dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(source.read_bytes())
    for name in ('runtime_before.json','active_inputs_before.json'):
        guards=read(PRIOR/name)
        assert all(sha(ROOT/p)==h for p,h in guards.items()),name
        if name=='active_inputs_before.json':
            guards.update({rel(p):sha(p) for p in PRIOR.rglob('*') if p.is_file() and '__pycache__' not in p.parts})
        save(OUT/name,guards)
    save(OUT/'questions.json',dict(pending_count=0,pending=[],resolved=[dict(
        id=read(OUT/'author_reply.json')['question_id'],source=rel(OUT/'author_reply.json'),
        status='answered',reask=False)]))
    print('Answer recorded; previous experiments and runtime checkpointed.')

if __name__=='__main__':main()
