"""Isolated level-comparison research; frozen baseline and trading code stay fixed."""
from pathlib import Path
import hashlib, importlib, importlib.util, json, sys

OUT=Path(__file__).resolve().parent
T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE=T/'author_90422_rejection_20261123'
PREV=T/'conditional_local_coverage_20261123'
MARKET=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
PREFS=T/'author_oct26_reaction_20261123/source_preferences_v45.json'
DAY=86400000

def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(p):return p.relative_to(ROOT).as_posix()
def save(p,obj):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def validate(bindings):
    for p,h in bindings.items():assert sha(ROOT/p)==h,p
def package(path,name):
    sys.path[:0]=[str(ROOT),str(T/'level_chop_context_20261014'),str(T/'level_causal_lineage_20261014')]
    spec=importlib.util.spec_from_file_location(name,path/'__init__.py',submodule_search_locations=[str(path)])
    module=importlib.util.module_from_spec(spec);sys.modules[name]=module;spec.loader.exec_module(module)
    return {k:importlib.import_module(name+'.'+k) for k in
        ('snapshot','engine.level_discovery','engine.level_selection','engine.level_history','engine.independent_strength')}
