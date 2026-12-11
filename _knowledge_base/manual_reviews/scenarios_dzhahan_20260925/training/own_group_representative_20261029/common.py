"""Isolated experiment: an eligible own group may represent its price area."""
from pathlib import Path
import hashlib
import json

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
BASE = T / 'neighbor_structure_20261029'
PREVIOUS = T / 'author_88560_choice_20261029'
MARKET = T / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
PREFERENCES = PREVIOUS / 'source_preferences_v38.json'


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rel(path):
    return path.relative_to(ROOT).as_posix()


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def assert_bindings(bindings):
    for path, digest in bindings.items():
        assert sha(ROOT / path) == digest, path
