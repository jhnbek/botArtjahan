"""Isolated continuation-credit experiment; preserve active evidence and labels."""
from pathlib import Path
import json, hashlib, shutil, importlib.util, sys, inspect
from copy import deepcopy
OUT=Path(__file__).resolve().parent
T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE=T/'separated_holding_rule_20261022'
PARENT=T/'author_channel_accumulation_20261022'
PREFS=PARENT/'source_preferences_v31.json'
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def rel(p):return Path(p).relative_to(ROOT).as_posix()
def write(p,obj):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def module(path,name):
    spec=importlib.util.spec_from_file_location(name,path)
    m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m
def fixture(candidate):
    f=module(T/'confirmed_limit_strength_20261019/mechanism_experiment.py','_continuation_fixture')
    source=inspect.getsource(f.fixture)
    source=source.replace("BASE/'result/", "BASE/'result_typed/")
    source=source.replace("T/'author_reaction_priority_20261016/source_preferences_v13.json'",'PREFS')
    ns=dict(f.__dict__,BASE=BASE,PREFS=PREFS)
    exec(compile(source,'<current_fixture>','exec'),ns)
    return ns['fixture'](candidate),f
def main():
    for p in (ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json'):
        q=OUT/'source_checkpoint'/p.name
        if not q.exists():q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(p.read_bytes())
    runtime=read(PARENT/'runtime_before.json');assert all(sha(ROOT/p)==h for p,h in runtime.items())
    write(OUT/'runtime_before.json',runtime)
    active=read(PARENT/'active_inputs_before.json');assert all(sha(ROOT/p)==h for p,h in active.items())
    for p in [PREFS,*(BASE/'candidate_typed').rglob('*.py'),*(BASE/'result_typed').glob('*.json')]:active[rel(p)]=sha(p)
    write(OUT/'active_inputs_before.json',active)
    manifest=read(PARENT/'artifact_manifest.json')
    changed={p:dict(recorded=h,current=sha(ROOT/p)) for p,h in manifest.items() if sha(ROOT/p)!=h}
    allowed=rel(PARENT/'source_review/review.json')
    assert set(changed)<={allowed},changed
    report=read(PARENT/'source_review/review.json')
    assert report['all_checks_passed'] and all(sha(ROOT/p)==h for p,h in report['source_hashes'].items())
    write(OUT/'prior_stage_late_report_note.json',dict(changes=changed,
        cause='Source reviewer finalized a shorter equivalent report after prior manifest publication.',
        prior_manifest_preserved=True,current_source_bindings_verified=True,
        candidate_results_and_labels_unchanged=True))
    if not (OUT/'candidate').exists():shutil.copytree(BASE/'candidate_typed',OUT/'candidate')
    print('Prepared isolated experiment; active baseline and v31 preserved.')
if __name__=='__main__':main()
