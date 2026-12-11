"""Isolated research continuation; frozen inputs and runtime stay unchanged."""
from pathlib import Path
import hashlib
import importlib
import importlib.util
import json
import sys

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
PREV = T / 'author_90597_rejection_20261120'
TRIAL = T / 'native_start_priority_20261120'
ACTIVE = T / 'author_touch_entry_quality_20261120'
PREFS = PREV / 'source_preferences_v42.json'
MARKET = T / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
DAY = 86_400_000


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


def package(path, name):
    sys.path[:0] = [str(ROOT), str(T / 'level_chop_context_20261014'),
                   str(T / 'level_causal_lineage_20261014')]
    spec = importlib.util.spec_from_file_location(
        name, path / '__init__.py', submodule_search_locations=[str(path)])
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return {key: importlib.import_module(name + '.' + key) for key in (
        'snapshot', 'engine.level_discovery', 'engine.level_selection',
        'engine.level_history', 'engine.independent_strength')}
