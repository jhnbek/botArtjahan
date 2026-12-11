"""Prepare a diagnostic full-history contact ledger with unchanged selection."""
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
        p=ROOT/name if name.endswith('.md') else T/name
        dest=OUT/'source_checkpoint'/name
        assert not dest.exists();dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(p.read_bytes())
    for name in ('runtime_before.json','active_inputs_before.json'):
        guards=read(AUTH/name)
        assert all(sha(ROOT/p)==h for p,h in guards.items())
        if name=='active_inputs_before.json':
            for p in (AUTH/'author_reply.json',AUTH/'source_preferences_v34.json',AUTH/'evaluator_review/report.json',
                      AUTH/'reaction_scope_review/review.json',AUTH/'J53_review/report.json'):
                guards[rel(p)]=sha(p)
        save(OUT/name,guards)
    shutil.copytree(BASE/'candidate',OUT/'candidate',ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    source=(T/'contact_62810_resume_20261026/run_public.py').read_text(encoding='utf-8')
    source=source.replace('source_preferences_v33.json','source_preferences_v34.json').replace('all_v33_constraints','all_v34_constraints')
    source=source.replace("requires_reaction_attribution_review=True", "requires_reaction_attribution_review=True, diagnostic_metadata_only=True")
    (OUT/'run_public.py').write_text(source,encoding='utf-8')
    save(OUT/'scope.json',dict(
        active_candidate=rel(BASE/'candidate'),active_result=rel(BASE/'result'),
        change='Record causal full-history foreign contact associations without applying exclusions or scores.',
        full_closed_history_preserved=True,old_working_window_preserved=True,
        old_sources_not_added_as_working_levels=True,new_numeric_thresholds=False,
        phase_reset_or_priority_experiments_included=False,
        expected_working_count=20,expected_all687_working_scores_unchanged=True,
        production_promoted=False,overall_goal_complete=False))
    print('Full contact context candidate prepared from unchanged active baseline.')
