"""Isolate native mirror-group integration from the active candidate and runtime."""
from pathlib import Path
import json,hashlib

OUT=Path(__file__).resolve().parent;T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE=T/'reaction_credit_scope_20261023'
SOURCE=T/'author_71805_mirror_20261023'
PREFS=T/'author_mar2_noise_20261023/source_preferences_v32.json'
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def rel(p):return Path(p).relative_to(ROOT).as_posix()
def write(p,value):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf8')

def main():
    for p in (ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json'):
        q=OUT/'source_checkpoint'/p.name
        if not q.exists():q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(p.read_bytes())
    for name in ('runtime_before.json','active_inputs_before.json'):
        data=read(SOURCE/name);assert all(sha(ROOT/p)==h for p,h in data.items()),name
        if name=='active_inputs_before.json':
            paths=[PREFS,*SOURCE.rglob('*.py')]
            paths += [SOURCE/n for n in ('author_reply.json','group_supervision.json','group_assessment.json',
                'mirror_experiment/report.json','mirror_experiment/mirror_inventory.json',
                'mirror_experiment/source_pair_evaluation.json','confirmation_evidence/verification.json')]
            for p in paths:data[rel(p)]=sha(p)
        write(OUT/name,data)
    write(OUT/'scope.json',dict(schema='native_group_integration_scope_v1',
        active_candidate=rel(BASE/'candidate'),author_source=rel(SOURCE/'author_reply.json'),
        group_supervision=rel(SOURCE/'group_supervision.json'),preferences=rel(PREFS),
        purpose='Integrate independent mirror formation and separately timed reinforcement into native discovery and audit.',
        constraints=['No price/date/source-label conditions in detector',
            'Do not replace baseline598 own-price profiles or change PN graph with newly admitted mirrors',
            'Validate every lifted foreign association individually; preserve source ownership and clocks',
            'Mirror existence alone creates no price-origin body bonus or guaranteed working selection',
            'LP validation remains distinct from ordinary reaction/body credit and measured trade outcome',
            'Check all v32 decisions, exact author group roles and collateral additions'],
        production_promoted=False,overall_goal_complete=False))
    print(dict(prepared=True,active_working=19,source_group='BTC_L19_71805_MIRROR_GROUP'))

if __name__=='__main__':main()
