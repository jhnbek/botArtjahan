"""Shared immutable inputs and utilities for general closed-prefix research."""
from copy import deepcopy
import hashlib
import importlib.util
import inspect
import json
from pathlib import Path
import sys

sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent
T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE=T/'native_breakout_attribution_20261021'
PREVIOUS=T/'same_bar_recovery_20261021'
PREFS=T/'sept20_breakout_attribution_20261021/source_preferences_v28.json'
MARKET=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
DAY=86400000
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def rel(p):return Path(p).relative_to(ROOT).as_posix()
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def write(p,value):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def module(path,name,package=False):
    spec=importlib.util.spec_from_file_location(name,path,
        submodule_search_locations=[str(Path(path).parent)] if package else None)
    m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m
def fixture():
    f=module(T/'confirmed_limit_strength_20261019/mechanism_experiment.py','_general_native_fixture')
    text=inspect.getsource(f.fixture)
    needle="T/'author_reaction_priority_20261016/source_preferences_v13.json'"
    assert text.count(needle)==1
    ns=dict(f.__dict__,BASE=BASE,PREFS_PATH=PREFS)
    exec(compile(text.replace(needle,'PREFS_PATH'),'<general_native_fixture>','exec'),ns)
    return f,ns['fixture'](BASE/'candidate')
def active_bindings():
    paths=[p for name in ('candidate','result') for p in (BASE/name).rglob('*')
           if p.is_file() and '__pycache__' not in p.parts]
    paths.append(PREFS)
    return {rel(p):sha(p) for p in paths}

def prepare():
    import shutil
    for p in (ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json'):
        q=OUT/'source_checkpoint'/p.name;assert not q.exists()
        q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,q)
    write(OUT/'active_inputs_before.json',active_bindings())
    runtime=read(BASE/'runtime_before.json')
    assert all(sha(ROOT/p)==h for p,h in runtime.items())
    write(OUT/'runtime_before.json',runtime)

if __name__=='__main__':prepare()
