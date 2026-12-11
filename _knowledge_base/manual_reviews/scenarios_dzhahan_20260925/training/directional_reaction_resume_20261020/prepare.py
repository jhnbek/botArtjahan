"""Freeze the current v25 continuation before independent evidence work."""
import hashlib
import json
from pathlib import Path
import shutil

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p/"knowledge_bot").is_dir())
BASE = T/"contact_density_review_20261020"
RAW = T/"full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json"
PREFS = T/"breakout_strength_attribution_20261020/may7_clarification/source_preferences_v25.json"


def read(p): return json.loads(p.read_text(encoding="utf-8-sig"))
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(p): return p.relative_to(ROOT).as_posix()
def write(name, value):
    p = OUT/name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(value, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")


def main():
    for p in [ROOT/"AGENTS.md", ROOT/"TRAINING_HANDOFF.md", T/"TRAINING_STATE.json", T/"NEXT_MODEL_TASKS.json"]:
        dest = OUT/"source_checkpoint"/p.name
        dest.parent.mkdir(parents=True, exist_ok=True)
        if not dest.exists():
            shutil.copyfile(p, dest)
    runtime = read(T/"breakout_strength_attribution_20261020/runtime_before.json")
    assert len(runtime) == 191 and all(sha(ROOT/p) == h for p,h in runtime.items())
    write("runtime_before.json", runtime)
    paths = list((BASE/"candidate").rglob("*.py"))
    paths += [BASE/"result"/n for n in ["preselection.json", "snapshot.json", "working_selection.json", "historical_PN_context.json"]]
    paths += [RAW, PREFS]
    write("active_inputs_before.json", {rel(p):sha(p) for p in paths})
    print({"active_inputs":len(paths), "runtime_files":len(runtime), "frozen":True})


if __name__ == "__main__":
    main()
