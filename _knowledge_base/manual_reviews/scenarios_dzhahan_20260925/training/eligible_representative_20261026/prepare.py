"""Isolate existing individual admission before neighbor suppression."""
import hashlib
import json
from pathlib import Path
import shutil

OUT=Path(__file__).resolve().parent
T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE=T/'full_contact_context_20261026'
AUTH=T/'author_62810_accumulation_20261026'

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def rel(p):return p.relative_to(ROOT).as_posix()
def save(p,v):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

if __name__=='__main__':
    for name in ('AGENTS.md','TRAINING_HANDOFF.md','TRAINING_STATE.json','NEXT_MODEL_TASKS.json'):
        source=ROOT/name if name.endswith('.md') else T/name
        target=OUT/'source_checkpoint'/name
        assert not target.exists()
        target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(source.read_bytes())
    guards=read(BASE/'active_inputs_before.json')
    guards.update(read(BASE/'manifest.json'))
    assert all(sha(ROOT/p)==h for p,h in guards.items())
    save(OUT/'active_inputs_before.json',guards)
    save(OUT/'runtime_before.json',read(BASE/'runtime_before.json'))
    shutil.copytree(BASE/'candidate',OUT/'candidate',ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    source=(BASE/'run_public.py').read_text(encoding='utf-8')
    source=source.replace('"""Fresh full-history replay of diagnostic contact provenance only."""',
        '"""Full replay of unchanged salience admission before neighbor suppression."""')
    source=source.replace("u[p]!=without_context(v.get(p))", "u[p]!=v.get(p)")
    source=source.replace("a[p]!=without_context(b.get(p))", "a[p]!=b.get(p)")
    source=source.replace("all_native_selection_fields_unchanged=not native_audit_changes,", 
        "all_strength_scores_unchanged=all(a[p]['strength_score']==b[p]['strength_score'] for p in a),")
    source=source.replace("exact_working_set_unchanged=old_kept==new_kept and len(new_kept)==20,", 
        "all_raw_context_records_unchanged=old_raw==captured['raw'],")
    source=source.replace("diagnostic_metadata_only=True", "diagnostic_metadata_only=False")
    (OUT/'run_public.py').write_text(source,encoding='utf-8')
    # Move the complete existing unary admission unchanged. It depends on no
    # selected neighbor; native spacing and late channel exception stay intact.
    path=OUT/'candidate/engine/level_selection.py'
    source=path.read_text(encoding='utf-8')
    start=source.index('    # Removing an insufficient working origin must not revive its previously')
    end=source.index('    # A stricter proof of a selected exception',start)
    block=source[start:end]
    block=block.replace('    # Removing an insufficient working origin must not revive its previously\n'
                        '    # rejected neighbors or displace an independently selected strong boundary.\n',
                        '    # An individually inadmissible candidate cannot suppress eligible neighbors.\n'
                        '    # Predicate, evidence, clocks and strength scores are unchanged.\n')
    block=block.replace('for level in selected:', 'for level in eligible:')
    block=block.replace("'previously_rejected_neighbors_not_restored':True", 
                        "'checked_before_neighbor_suppression':True")
    block=block.replace('    selected=retained', '    eligible=retained')
    source=source[:start]+source[end:]
    anchor='    # Keep the existing exact-price / held-limit / early-mirror priorities,'
    assert source.count(anchor)==1
    source=source.replace(anchor,block+'\n'+anchor)
    path.write_text(source,encoding='utf-8')
    save(OUT/'scope.json',dict(existing_admission_predicate_unchanged=True,
        prices_or_dates_added=False,scoring_unchanged=True,priority_unchanged=True,
        raw_discovery_unchanged=True,author_preferences_changed=False,
        hypothesis='Individually ineligible mirror origins must not suppress qualified neighbors.',
        experiment_not_promoted=True,overall_goal_complete=False))
    print('Existing individual salience moved before same-area suppression in isolated candidate.')
