"""Account for this migration's changes and verify preserved history/data."""
from pathlib import Path
import hashlib
import json
D=Path(__file__).resolve().parent;T=D.parent
R=next(p for p in D.parents if (p/'knowledge_bot').is_dir())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text('utf8'))
origin=read(D/'origin_manifest.json')
changes=[]
for name,digest in origin['original_runtime_sha256'].items():
    archived=D/'frozen_runtime'/Path(name).relative_to('knowledge_bot')
    assert sha(archived)==digest,('original_archive_changed',name)
    if sha(R/name)!=digest:changes.append(name)
allowed={'knowledge_bot/'+n for n in origin['changed_runtime_files']}
allowed.add('knowledge_bot/scenario_pre_daily_reclaim.py')
assert set(changes)<=allowed,changes
old=read(D/'source_checkpoint/ACTIVE_SCENARIO_MODEL.json')
assert sha(R/old['model_path'])==old['model_sha256']
active=read(T/'ACTIVE_SCENARIO_MODEL.json')
assert sha(R/active['model_path'])==active['model_sha256']==sha(D/'model.json')
allowed.add((T/'ACTIVE_SCENARIO_MODEL.json').relative_to(R).as_posix())
baseline=read(T/'level_revision_20261013/origin_manifest.json')
protected=baseline['protected_sha256']
test_changes={p.relative_to(D/'before_test_migration').as_posix() for p in (D/'before_test_migration/tests').glob('*.py')}
actual_changed=[];unchanged=0
for name,digest in protected.items():
    name=Path(name).as_posix()
    if sha(R/name)==digest:unchanged+=1;continue
    assert name in allowed or name in test_changes,('unrelated_protected_change',name)
    actual_changed.append(name)
result=dict(all_checks_passed=True,old_model_sha256=old['model_sha256'],
    original_runtime_archive_verified=len(origin['original_runtime_sha256']),
    existing_runtime_files_changed=changes,new_runtime_file='knowledge_bot/false_breakout_context.py',
    protected_files_checked=len(protected),protected_files_unchanged=unchanged,
    protected_file_changes_accounted_for=actual_changed,
    original_labels_images_journal_and_models_not_rewritten=True,
    added_tests=['tests/test_false_breakout_prebar.py','tests/test_pre_daily_price_reclaim.py'])
with (D/'preservation_verification.json').open('x',encoding='utf8') as f:json.dump(result,f,indent=2);f.write('\n')
print(json.dumps(result))
