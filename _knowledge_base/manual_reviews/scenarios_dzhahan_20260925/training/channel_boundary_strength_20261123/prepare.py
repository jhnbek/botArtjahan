from common import *
from datetime import datetime,timezone
import shutil

assert not (OUT/'baseline.json').exists()
validate(read(PREV/'manifest.json'));validate(read(BASE/'manifest.json'))
validate(read(PREV/'runtime_after.json'))
paths=[ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json',ROOT/'.gitignore']
for p in paths:
    dest=OUT/'source_checkpoint'/p.name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(p.read_bytes())
state=read(T/'TRAINING_STATE.json')
assert state['current_level_research_candidate']==BASE.name+'/candidate'
save(OUT/'runtime_before.json',read(PREV/'runtime_after.json'))
save(OUT/'frozen_previous_stage.json',read(PREV/'manifest.json'))
save(OUT/'frozen_baseline.json',read(BASE/'manifest.json'))
save(OUT/'baseline.json',dict(created_utc=datetime.now(timezone.utc).isoformat(),
    active_level_candidate=state['current_level_research_candidate'],
    source_hashes={rel(p):sha(p) for p in paths},
    unresolved_historical_dates=['2025-12-17','2025-12-25'],
    no_runtime_or_model_changes=True))
shutil.copytree(BASE/'candidate',OUT/'candidate',ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
print(json.dumps({'stage':OUT.name,'baseline_copied':True}))
