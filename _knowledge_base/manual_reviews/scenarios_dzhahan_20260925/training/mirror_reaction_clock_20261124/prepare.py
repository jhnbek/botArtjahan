"""Freeze sources and isolate the delayed-mirror reaction experiment."""
from pathlib import Path
import hashlib, json, shutil

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE = T/'author_88560_group_20261124'

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p, value): p.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

assert not (OUT/'baseline.json').exists(), 'already prepared'
sources=[ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',ROOT/'.gitignore',
         T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json',
         *BASE.rglob('*.py'),BASE/'manifest.json',BASE/'source_preferences_v46.json',
         BASE/'author_reply.json',
         ROOT/'knowledge/catalog/lectures/21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0001.md']
save(OUT/'baseline.json',{p.relative_to(ROOT).as_posix():sha(p) for p in sources})
save(OUT/'runtime_before.json',{p.relative_to(ROOT).as_posix():sha(p)
    for folder in ('knowledge_bot','knowledge_core') for p in (ROOT/folder).rglob('*.py')})
shutil.copytree(BASE/'candidate',OUT/'candidate',ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
print('Isolated candidate prepared; previous artifacts unchanged.')
