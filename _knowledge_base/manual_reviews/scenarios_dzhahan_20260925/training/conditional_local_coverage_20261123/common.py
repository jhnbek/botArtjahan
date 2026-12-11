from pathlib import Path
import hashlib,json
OUT=Path(__file__).resolve().parent
T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
PREV=T/'author_oct26_reaction_20261123'
BASE=T/'author_90422_rejection_20261123'
COVERAGE=T/'level_group_coverage_20261123'
PREFS=PREV/'source_preferences_v45.json'
MARKET=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def rel(p):return Path(p).resolve().relative_to(ROOT).as_posix()
def save(p,d):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def validate(d):
    for p,h in d.items():assert sha(ROOT/p)==h,p
