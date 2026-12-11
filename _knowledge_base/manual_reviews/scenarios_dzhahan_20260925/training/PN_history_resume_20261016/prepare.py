"""Freeze continuation inputs before bounded historical-role research."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import shutil

OUT=Path(__file__).resolve().parent
T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE=T/'author_97963_roles_20261015'
PREVIOUS=T/'remaining_BTC_origins_20261015'
Q=T/'level_chop_context_20261014'
RAW=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'

def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(name,data):
    p=OUT/name;p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')

def main():
    cp=OUT/'source_checkpoint';cp.mkdir(exist_ok=False)
    for p in [ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',ROOT/'.gitignore',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json']:
        shutil.copy2(p,cp/p.name)
    shutil.copytree(BASE/'candidate',OUT/'candidate',ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    inputs=[RAW,BASE/'source_preferences_v12.json',BASE/'role_supervision.json',BASE/'candidate_checks/baseline_snapshot.json',
            PREVIOUS/'parent_admission_audit.json',Q/'pn_causal_lineage.py',Q/'automatic_PN_origins.py']
    inputs.extend((BASE/'candidate').rglob('*.py'))
    write('source_bindings.json',{p.relative_to(ROOT).as_posix():sha(p) for p in inputs})
    runtime=[*(ROOT/'knowledge_bot').glob('*.py'),T/'ACTIVE_SCENARIO_MODEL.json',T/'LP_runtime_guard_20261014/model.json']
    write('runtime_before.json',{p.relative_to(ROOT).as_posix():sha(p) for p in runtime})
    write('scope.json',dict(recorded_utc=datetime.now(timezone.utc).isoformat(),
        author_request='продолжай работать',continuation_from=BASE.name,
        objective='Preserve historical origin roles and causal admissions across calendar window shifts, then assess exact origins and roles.',
        source_preferences='author_97963_roles_20261015/source_preferences_v12.json',
        no_new_author_rule_or_threshold=True,no_live_trading=True,
        retain_stronger_neighbor_filter=True,do_not_promote_old_parent_removal_shadow=True,
        incomplete_or_unknown_is_not_an_author_negative=True))
    print('Checkpoint and isolated candidate created.',flush=True)

if __name__=='__main__':main()
