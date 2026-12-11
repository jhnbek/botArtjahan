"""Paths for the corrected July2025 author comparison."""
import hashlib
import json
from pathlib import Path

OUT=Path(__file__).resolve().parent
T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
PREV=T/'own_strength_selection_20261120'
PREFS=T/'author_74900_quality_20261120/source_preferences_v39.json'
MARKET=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
DAY=86400000

def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))

def save(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def rel(path):
    return path.relative_to(ROOT).as_posix()

def assert_bindings(bindings):
    for path,digest in bindings.items():
        assert sha(ROOT/path)==digest,path
