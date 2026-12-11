"""Paths and immutable-source helpers for the new author comparison."""
from pathlib import Path
import hashlib
import json

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
PREV = T / 'qualified_boundary_20261120'
BASE = T / 'held_PN_catalog_20261030'
PREFS = T / 'author_88560_choice_20261029/source_preferences_v38.json'
MARKET = T / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
DAY = 86400000


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rel(path):
    return path.relative_to(ROOT).as_posix()


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')


def assert_bindings(bindings):
    for path, digest in bindings.items():
        assert sha(ROOT / path) == digest, path
