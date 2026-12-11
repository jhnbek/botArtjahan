"""Read-only presentation and explicit readiness for the proved catalog."""
from pathlib import Path
import json
import hashlib

OUT=Path(__file__).resolve().parent
T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE=T/'formation_catalog_20261029'
UI=ROOT/'knowledge_bot/desktop_app.py'

def read(path):return json.loads(path.read_text(encoding='utf-8-sig'))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def rel(path):return path.relative_to(ROOT).as_posix()
def save(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def assert_bindings(bindings):
    for path,digest in bindings.items():assert sha(ROOT/path)==digest,path
