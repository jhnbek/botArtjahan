"""Isolate reaction credit from ordinary confirmation/group evidence."""
from pathlib import Path
from copy import deepcopy
import json,hashlib,shutil,importlib.util,sys,inspect
OUT=Path(__file__).resolve().parent;T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE=T/'author_mar2_noise_20261023';PREFS=BASE/'source_preferences_v32.json'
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
    f=module(T/'confirmed_limit_strength_20261019/mechanism_experiment.py','_credit_fixture')
    source=inspect.getsource(f.fixture).replace("BASE/'result/","BASE/'result_monotonic/")
    source=source.replace("T/'author_reaction_priority_20261016/source_preferences_v13.json'",'PREFS')
    ns=dict(f.__dict__,BASE=BASE,PREFS=PREFS)
    exec(compile(source,'<current_fixture>','exec'),ns)
    return ns['fixture'](candidate),f
def main():
    for p in (ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json'):
        q=OUT/'source_checkpoint'/p.name
        if not q.exists():q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(p.read_bytes())
    for name in ('runtime_before.json','active_inputs_before.json'):
        data=read(BASE/name);assert all(sha(ROOT/p)==h for p,h in data.items())
        if name=='active_inputs_before.json':
            for p in [PREFS,*(BASE/'candidate_monotonic').rglob('*.py'),*(BASE/'result_monotonic').glob('*.json')]:data[rel(p)]=sha(p)
        write(OUT/name,data)
    if not (OUT/'candidate').exists():shutil.copytree(BASE/'candidate_monotonic',OUT/'candidate')
    print('Prepared credit-only consumer experiment; v32 labels and active18 frozen.')
if __name__=='__main__':main()
