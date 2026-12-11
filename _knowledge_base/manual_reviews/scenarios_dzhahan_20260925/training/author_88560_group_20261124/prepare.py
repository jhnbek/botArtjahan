from common import *
from datetime import datetime,timezone
assert not (OUT/'baseline.json').exists()
validate(read(PREV/'manifest.json'));validate(read(PREV/'root_after.json'))
validate(read(PREV/'runtime_after.json'));validate(read(BASE/'manifest.json'))
paths=[ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json',ROOT/'.gitignore']
for p in paths:
    dest=OUT/'source_checkpoint'/p.name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(p.read_bytes())
save(OUT/'baseline.json',dict(created_utc=datetime.now(timezone.utc).isoformat(),
    source_hashes={rel(p):sha(p) for p in paths},active_candidate=BASE.name+'/candidate',preferences=rel(PREFS)))
save(OUT/'frozen_previous_stage.json',read(PREV/'manifest.json'))
save(OUT/'frozen_baseline.json',read(BASE/'manifest.json'))
save(OUT/'runtime_before.json',read(PREV/'runtime_after.json'))
print('Source, candidate, runtime and resume files checkpointed.')
