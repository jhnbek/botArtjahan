"""Read-only source coverage work after the verified BTC v44 candidate."""
from pathlib import Path
import hashlib
import json

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE = T/'author_90422_rejection_20261123'

def read(p):
    return json.loads(p.read_text(encoding='utf-8-sig'))

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def rel(p):
    return p.relative_to(ROOT).as_posix()

def save(p, obj):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

def validate(bindings):
    for path,digest in bindings.items():
        assert sha(ROOT/path)==digest, path
