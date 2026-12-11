"""Run the existing source-bound evaluators against the latest author labels."""
import argparse
import importlib.util
import json
from pathlib import Path
import sys

from prepare_review import OUT, T, ROOT, read, sha, rel, write


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    old_prepare = sys.modules.pop("prepare", None)
    sys.path.insert(0, str(path.parent))
    try:
        spec.loader.exec_module(module)
    finally:
        sys.path.pop(0)
        sys.modules.pop("prepare", None)
        if old_prepare is not None:
            sys.modules["prepare"] = old_prepare
    return module


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--result", type=Path, required=True)
    parser.add_argument("--name", required=True)
    args = parser.parse_args()
    result_dir = args.result.resolve()
    paths = [result_dir / n for n in ["preselection.json", "snapshot.json", "working_selection.json"]]
    preference_path = OUT / "source_preferences_v21.json"
    working_path = T / "confirmed_limit_strength_20261019/evaluate_working_targets.py"
    pair_path = T / "author_reaction_priority_20261016/evaluate_preferences.py"
    role_path = T / "author_97963_roles_20261015/evaluate_roles.py"
    working_eval = load("_contact_working", working_path)
    pair_eval = load("_contact_pairs", pair_path)
    role_eval = load("_contact_roles", role_path)
    sources = working_eval.Sources(ROOT)
    pref, raw, snapshot, working = [sources.read(p) for p in [preference_path, *paths]]
    labels = working_eval.evaluate(pref, raw, snapshot, working, sources)
    pairs = pair_eval.assess(paths[1])
    roles = role_eval.assess(T / "author_97963_roles_20261015/role_supervision.json", paths[1], paths[0])
    new_ids = ["A20261020_APR13_SPARSE_MIRROR_NOT_WORKING", "A20261020_100688_CONTEXTUAL_EXCLUSION"]
    fresh = [r for r in labels["scoped_selection_reviews"] if r["id"] in new_ids]
    assert len(fresh) == 2
    assert all(r["existence_supervised"] is False and r["existence_pass"] is None for r in fresh)
    bound = {rel(p): sha(p) for p in [*paths, preference_path, working_path, pair_path, role_path, Path(__file__)]}
    bound.update(sources.bindings)
    for report in [pairs, roles]:
        bound.update(report.get("input_bindings", {}))
    report = dict(
        working_targets=labels,
        exact_pairs=pairs,
        existing_roles=roles,
        new_selection_only_targets=fresh,
        source_bindings=bound,
        all_author_targets_solved=labels["passes_all_author_constraints"],
        interpretation="Individual author-target failures remain failures; unchanged pre-existing role gaps are not hidden by an aggregate pass.",
        labels_used_by_selection=False,
        new_contact_density_feature_claimed=False,
        model_retrained=False,
    )
    write(args.name + "_evaluation.json", report)
    print(json.dumps(dict(
        name=args.name, selected=labels["counts"]["working"],
        old_pairs_pass=pairs["passes_author_selection_constraints"],
        failed_unary=labels["failed_unary_ids"],
        failed_scoped=labels["failed_scoped_selection_ids"],
        fresh=[dict(id=r["id"], selected=r["observed"]["audit_selected"], passed=r["passes"]) for r in fresh],
        roles_match=roles["matches_all_reviewed_roles"]), ensure_ascii=False))


if __name__ == "__main__":
    main()
