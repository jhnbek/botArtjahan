"""Late-contact attribution trial and separate catalog display support."""
from pathlib import Path
import hashlib
import json

OUT=Path(__file__).resolve().parent
T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE=T/'held_PN_catalog_20261030'
MARKET=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
PREFERENCES=T/'author_88560_choice_20261029/source_preferences_v38.json'
DAY=86400000
ALLOWED_RUNTIME={'knowledge_bot/catalog_readiness.py','knowledge_bot/catalog_data.py'}

def read(path):return json.loads(path.read_text(encoding='utf-8-sig'))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def rel(path):return path.relative_to(ROOT).as_posix()
def save(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def assert_bindings(bindings,excluded=()):
    for path,digest in bindings.items():
        if path not in excluded:assert sha(ROOT/path)==digest,path
