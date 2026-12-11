"""Freeze continuation inputs; this stage does not alter the active selector."""
import hashlib
import json
from pathlib import Path
import shutil

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p/"knowledge_bot").is_dir())
BASE = T/"contact_density_review_20261020"
RAW = T/"full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json"


def read(p): return json.loads(p.read_text(encoding="utf-8-sig"))
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(p): return p.relative_to(ROOT).as_posix()
def write(name, data):
    p = OUT/name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")


def main():
    for p in [ROOT/"AGENTS.md", ROOT/"TRAINING_HANDOFF.md",
              T/"TRAINING_STATE.json", T/"NEXT_MODEL_TASKS.json"]:
        target = OUT/"source_checkpoint"/p.name
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists():
            shutil.copyfile(p, target)
    runtime = read(T/"local_level_revision_20261020/runtime_before.json")
    assert len(runtime) == 191 and all(sha(ROOT/p) == h for p, h in runtime.items())
    write("runtime_before.json", runtime)
    paths = list((BASE/"candidate").rglob("*.py"))
    paths += [BASE/"result"/n for n in
              ["snapshot.json", "preselection.json", "working_selection.json", "historical_PN_context.json"]]
    paths += [T/"local_level_revision_20261020/source_preferences_v22.json", RAW]
    write("active_inputs_before.json", {rel(p): sha(p) for p in paths})
    print({"active_inputs": len(paths), "runtime_files": len(runtime), "frozen": True})


if __name__ == "__main__":
    main()
