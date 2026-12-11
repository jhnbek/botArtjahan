from common import *
from datetime import datetime,timezone

assert not (OUT/'baseline.json').exists()
checkpoint=OUT/'source_checkpoint'
checkpoint.mkdir(exist_ok=True)
paths=[ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json',ROOT/'.gitignore']
for p in paths:
    (checkpoint/p.name).write_bytes(p.read_bytes())
state=read(T/'TRAINING_STATE.json')
assert state['current_level_research_candidate']==BASE.name+'/candidate'
validate(read(BASE/'runtime_after.json'))
save(OUT/'runtime_before.json',read(BASE/'runtime_after.json'))
save(OUT/'frozen_baseline.json',read(BASE/'manifest.json'))
save(OUT/'baseline.json',dict(created_utc=datetime.now(timezone.utc).isoformat(),
    active_level_candidate=state['current_level_research_candidate'],
    preference_source=state['current_level_preference_source'],
    scope='Level source groups and evaluation coverage; entry-policy work remains a separate saved follow-up.',
    source_hashes={rel(p):sha(p) for p in paths},
    baseline_manifest=rel(BASE/'manifest.json'),baseline_manifest_sha256=sha(BASE/'manifest.json')))
print(json.dumps({'baseline_saved':True,'active_candidate':state['current_level_research_candidate']}))
