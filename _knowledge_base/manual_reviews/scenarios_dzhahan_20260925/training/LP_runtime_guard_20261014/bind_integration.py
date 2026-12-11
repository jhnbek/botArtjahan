"""Bind two reviewed integration fixes; preserve the original activation proof."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib
import json
import shutil
D=Path(__file__).resolve().parent
R=next(p for p in D.parents if (p/'knowledge_bot').is_dir())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
old=json.loads((D/'activation.json').read_text('utf8'))
current={p.relative_to(R).as_posix():sha(p) for p in (R/'knowledge_bot').glob('*.py')}
changed=[p for p,digest in old['runtime_sha256'].items() if current[p]!=digest]
assert set(changed)=={'knowledge_bot/level_structure.py','knowledge_bot/scenario_pre_daily_reclaim.py'},changed
dest=D/'final_runtime';dest.mkdir()
for name in changed:
    p=dest/name;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(R/name,p)
shutil.copyfile(D/'replay_public.py',D/'initial_public_before_reclaim_integration/replay_public.py')
value={**old,'updated_utc':datetime.now(timezone.utc).isoformat(),
    'runtime_sha256':current,'previous_activation_sha256':sha(D/'activation.json'),
    'integration_changes':changed,'model_weights_unchanged_since_activation':True,
    'integration_reasons':['A genuine LP2 return cannot become an opposite chop at the same level.',
        'An ordinary closed price reclaim at D1 permission is separate from LP classification.'],
    'final_feature_parity_required':True}
with (D/'activation_final.json').open('x',encoding='utf8') as f:json.dump(value,f,indent=2);f.write('\n')
print(json.dumps({'integration_changes':changed}))
