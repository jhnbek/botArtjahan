"""Prepare a bounded causal reaction-quality investigation from verified code."""
from pathlib import Path
import hashlib
import json
import shutil

OUT=Path(__file__).resolve().parent
T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE=T/'full_contact_context_20261026'
AUTH=T/'author_62810_accumulation_20261026'

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def rel(p):return p.relative_to(ROOT).as_posix()
def save(p,value):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

if __name__=='__main__':
    for name in ('AGENTS.md','TRAINING_HANDOFF.md','TRAINING_STATE.json','NEXT_MODEL_TASKS.json'):
        source=ROOT/name if name.endswith('.md') else T/name
        target=OUT/'source_checkpoint'/name
        assert not target.exists()
        target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(source.read_bytes())
    guards=read(BASE/'active_inputs_before.json')
    guards.update(read(BASE/'manifest.json'))
    guards.update(read(T/'eligible_representative_20261026/manifest.json'))
    assert all(sha(ROOT/p)==h for p,h in guards.items())
    save(OUT/'active_inputs_before.json',guards)
    runtime=read(BASE/'runtime_before.json')
    assert all(sha(ROOT/p)==h for p,h in runtime.items())
    save(OUT/'runtime_before.json',runtime)
    shutil.copytree(BASE/'candidate',OUT/'candidate',ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    save(OUT/'scope.json',dict(
        current_candidate=BASE.name+'/candidate',current_result=BASE.name+'/result',
        current_preferences=AUTH.name+'/source_preferences_v34.json',
        author_question62810_closed=True,under_one_author_D1_ATR_rule_preserved=True,
        rejected_general_chop_cutoff_not_repeated=True,
        no_universal_foreign_LP_ban=True,no_mandatory_second_strong_reaction=True,
        focus='Own entry-pattern reclassification and attribution of reaction credit.',
        baseline_raw_count=687,baseline_working_count=20,
        production_promoted=False,overall_goal_complete=False))
    print('Guarded foundation-quality stage prepared.')
