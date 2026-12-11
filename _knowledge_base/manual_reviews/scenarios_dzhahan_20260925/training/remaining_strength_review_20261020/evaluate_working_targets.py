"""Run legacy working constraints and explicit selection overrides together."""
import argparse
import importlib.util
import json
from pathlib import Path
from prepare import ROOT, T, OUT, BASE, PREFS, sha, rel
import evaluate_selection_overrides as supplemental

LEGACY = T / "confirmed_limit_strength_20261019/evaluate_working_targets.py"
spec = importlib.util.spec_from_file_location("_combined_working_constraints", LEGACY)
legacy = importlib.util.module_from_spec(spec)
spec.loader.exec_module(legacy)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preferences", type=Path, default=PREFS)
    parser.add_argument("--preselection", type=Path, default=BASE / "result/preselection.json")
    parser.add_argument("--snapshot", type=Path, default=BASE / "result/snapshot.json")
    parser.add_argument("--working-selection", type=Path, default=BASE / "result/working_selection.json")
    parser.add_argument("--preselection-offset", type=int, default=152)
    parser.add_argument("--symbol", required=True)
    parser.add_argument("--interval", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    sources = legacy.Sources(ROOT)
    prefs, raw, snap, working = [sources.read(p) for p in (
        args.preferences, args.preselection, args.snapshot, args.working_selection)]
    prior = legacy.evaluate(prefs, raw, snap, working, sources, offset=args.preselection_offset)
    extra = supplemental.evaluate(prefs, snap, working, symbol=args.symbol, interval=args.interval)
    passed = prior["passes_all_author_constraints"] and extra["passes"]
    bindings = dict(sources.bindings)
    bindings.update(supplemental.HASHES)
    for path in (Path(__file__), Path(supplemental.__file__), OUT / "prepare.py",
                 LEGACY, legacy.PARENT_PATH, legacy.parent.LEGACY_PATH):
        bindings[rel(path.resolve())] = sha(path)
    result = dict(
        schema="combined_author_working_and_selection_overrides_v1",
        legacy_evaluation=prior, selection_overrides_evaluation=extra,
        passes_all_author_constraints=bool(passed),
        objective_complete=False, role_strength_annotations_evaluated=False,
        source_hashes=bindings, runtime_or_preferences_changed=False)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(dict(
        working=extra["working_count"], passes_all_author_constraints=bool(passed),
        legacy_failed_unary_ids=prior["failed_unary_ids"],
        failed_selection_override_ids=extra["failed_selection_override_ids"])))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
