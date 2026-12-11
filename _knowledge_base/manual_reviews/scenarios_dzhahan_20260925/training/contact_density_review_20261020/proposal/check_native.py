"""One native-selector replay against the frozen held-only bounded result.

Uses cached raw profiles and PN context. Executes the unchanged native display
tail, without calling full discovery. Writes this stage only.
"""
from copy import deepcopy
from dataclasses import asdict
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import sys
sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent.parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p / "knowledge_bot").is_dir())
BASE = T / "author_90025_review_20261019"


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main():
    source = T / "confirmed_limit_strength_20261019/mechanism_experiment.py"
    spec = importlib.util.spec_from_file_location("_density_native_fixture", source)
    fixture = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = fixture
    spec.loader.exec_module(fixture)
    candidate = OUT / "candidate"
    c = fixture.fixture(candidate)
    levels, selected, audit = fixture.replay(c, c["selection"].select_working_levels)
    global_audit = c["h"].rebase_bar_indices(audit, c["offset"])
    expected = read(OUT / "proposal/held_only_audit_global.json")
    report = read(OUT / "mechanism_review.json")
    checked = []
    changed = []
    added = []
    for path in candidate.rglob("*"):
        if not path.is_file():
            continue
        relative = path.relative_to(candidate)
        old = BASE / "candidate" / relative
        if not old.exists():
            added.append(relative.as_posix())
        elif old.read_bytes() != path.read_bytes():
            changed.append(relative.as_posix())
        checked.append(path)
    # This existing suffix performs nearest-window/validator display only.
    discovery = candidate / "engine/level_discovery.py"
    text = discovery.read_text(encoding="utf-8")
    start = text.index("    # nearest-level flag = closest level to current price on each side")
    end = text.index("    if observation_audit is not None:", start)
    body = text[start:end] + "    return levels\n"
    namespace = dict(c["d"].__dict__)
    exec(compile("def saved_display(levels,bars,p,last_price):\n" + body,
                 "<unchanged_native_display_tail>", "exec"), namespace)
    shown = namespace["saved_display"](deepcopy(selected), c["bars"], c["params"], c["bars"][-1].close)
    global_shown = c["h"].rebase_bar_indices([asdict(x) for x in shown], c["offset"])
    snap = deepcopy(c["snap"])
    snap["selection_audit"] = global_audit
    snap["levels"] = global_shown
    kept_ids = {(r["bsu_index"], r["price"]) for r in global_audit if r["decision"] == "kept"}
    shown_ids = {(r["bsu_index"], r["price"]) for r in global_shown}
    obs = snap["historical_mirror_observation"]
    for group in [obs["eligibility"], obs["relation_refusals"], snap["historical_mirror_relations"]]:
        for row in group:
            identity = (row.get("origin_index", row.get("index")), row.get("quoted_price", row.get("price")))
            row["selected_in_working_snapshot"] = identity in kept_ids
            row["returned_in_snapshot"] = identity in shown_ids
    snap["bounded_reselection"] = {
        "method": "native_selector_saved598_and_unchanged_native_display_tail",
        "full_discovery_rerun": False, "PN_graph_recomputed": False,
        "raw_profiles_unchanged": True, "geometry_reused_membership_refreshed": True,
        "earliest_actual_engine_availability_claimed": False,
    }
    result = OUT / "result"
    result.mkdir(exist_ok=True)
    for name in ["preselection.json", "historical_PN_context.json"]:
        shutil.copyfile(BASE / "result" / name, result / name)
    write(result / "snapshot.json", snap)
    write(result / "working_selection.json", {
        "schema": "bounded_held_boundary_selection_v1", "candidate": "../candidate",
        "as_of_ms": snap["as_of_ms"], "selection_count": len(selected),
        "selection": sorted([x for x in global_audit if x["decision"] == "kept"], key=lambda x: x["price"]),
        "production_promoted": False, "automatic_orders_allowed": False,
    })
    baseline_rows = {r["price"]: r for r in c["snap"]["selection_audit"]}
    native_checks = {
        "native_matches_held_only_all598_exactly": global_audit == expected,
        "native_all598_scores_unchanged": all(r["strength_score"] == baseline_rows[r["price"]]["strength_score"] for r in global_audit),
        "native_raw_geometry_roles_unchanged": all(level.structure == row["structure"] for level, row in zip(levels, c["rows"])),
        "candidate_only_changes_spacing_hook": changed == ["engine/level_selection.py"] and added == ["engine/held_boundary_priority.py"],
        "native_discovery_source_unchanged": discovery.read_bytes() == (BASE / "candidate/engine/level_discovery.py").read_bytes(),
        "same_25_working_lines": len(selected) == 25,
        "same_sole_swap": {p for _, p in kept_ids} - {r["price"] for r in c["snap"]["selection_audit"] if r["decision"] == "kept"} == {85211.1}
        and {r["price"] for r in c["snap"]["selection_audit"] if r["decision"] == "kept"} - {p for _, p in kept_ids} == {86099.0},
    }
    paths = [Path(__file__), source, *checked, *result.glob("*.json")]
    for name in ["source_preferences_v21.json", "author_100688_exclusion.json"]:
        if (OUT / name).exists():
            paths.append(OUT / name)
    for path in paths:
        report["source_hashes"][path.relative_to(ROOT).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    report["native_integration"] = {
        "candidate_path": candidate.relative_to(ROOT).as_posix(),
        "integration": "select_working_levels calls native_holding_spacing at its existing minimum-spacing step",
        "known_scope": "existing current-closed held basis and channel, not earliest actual discovery",
        "source_files_changed": changed, "source_files_added": added,
        "raw_count": len(c["rows"]), "selected_count": len(selected), "displayed_count": len(shown),
        "checks": native_checks, "all_checks_passed": all(native_checks.values()),
        "result_paths": {p.stem: p.relative_to(ROOT).as_posix() for p in result.glob("*.json")},
        "full_discovery_or_PN_graph_rerun": False,
    }
    report["new_100688_answer"] = {
        "status": "explicit_contextual_working_exclusion_received_after_first_comparison_replay",
        "remaining_selected": 100688.0 in {x.price for x in selected},
        "implemented_by_this_consumer": False,
        "no_new_spacing_or_blacklist_added": True,
    }
    report["existing_unresolved_working_failures"] = [p for p in [83774.3, 95700.1, 100688.0] if p in {x.price for x in selected}]
    report["all_checks_passed"] = report["all_checks_passed"] and all(native_checks.values())
    write(OUT / "mechanism_review.json", report)
    print(json.dumps({
        "native_all_checks_passed": all(native_checks.values()), "native_checks": len(native_checks),
        "working": len(selected), "shown": len(shown),
        "report_sha256": hashlib.sha256((OUT / "mechanism_review.json").read_bytes()).hexdigest(),
    }))
    assert all(native_checks.values()), native_checks


if __name__ == "__main__":
    main()
