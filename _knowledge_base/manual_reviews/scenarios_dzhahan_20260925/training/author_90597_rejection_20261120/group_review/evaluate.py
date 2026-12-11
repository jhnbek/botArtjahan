"""Source-specific J0242 coverage adapter; the matcher itself is generic.

CLI: python evaluate.py --snapshot SNAPSHOT.json --output RESULT.json
This is a required review-coverage gate, never a runtime price filter.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from group_identity import InvalidEvidence, ORDINARY_ROLES, compare_reviewed_group, support_delta, wick_identity

OUT = Path(__file__).resolve().parent
ROOT = next(parent for parent in OUT.parents if (parent / "AGENTS.md").is_file())
T = ROOT / "_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training"
REVIEW_PATH = T / "native_start_priority_20261120/next_quality_review/new_level_source_review.json"
ARCHIVE_REVIEW_PATH = ROOT / "_knowledge_base/manual_reviews/working_31_feedback_20260925/review.json"
MARKET_PATH = T / "full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json"
DAY = 86400000


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def evaluate(snapshot_path):
    snapshot = read(snapshot_path)
    source_review = read(REVIEW_PATH)
    old_review = read(ARCHIVE_REVIEW_PATH)
    archive_path = ROOT / old_review["source_snapshot"]
    archive = read(archive_path)
    producer_verification_path = snapshot_path.parent / "verification.json"
    producer_verification = read(producer_verification_path)
    target = source_review["source_record"]
    old = next(row for row in archive["inflection_levels"] if row["price"] == target["price"])
    core = source_review["group_identity"]["old_ordinary_contacts"]
    core_ids = {wick_identity(event) for event in core}
    market = {key: archive[key] for key in ("exchange", "market", "symbol", "interval")}
    # Frozen source evidence is verified before its reviewed contract is used.
    source_bindings = dict(source_review["source_hashes"])
    for path in (REVIEW_PATH, ARCHIVE_REVIEW_PATH, archive_path, OUT / "group_identity.py", OUT / "evaluate.py", snapshot_path, MARKET_PATH, producer_verification_path):
        source_bindings[path.relative_to(ROOT).as_posix()] = sha(path)
    checks = {
        "frozen_source_bindings_valid": all(sha(ROOT / path) == digest for path, digest in source_review["source_hashes"].items()),
        "source_scope_review_passed": source_review["all_checks_passed"] is True,
        "reviewed_archive_hash_valid": sha(archive_path) == old_review["source_snapshot_sha256"],
        "source_action_is_working_selection_rejection": target["action"] == "hide_robot_level",
        "snapshot_producer_binds_same_market_history": producer_verification.get("source_hashes", {}).get(
            MARKET_PATH.relative_to(ROOT).as_posix()) == sha(MARKET_PATH),
        "snapshot_has_full_selection_audit": isinstance(snapshot.get("selection_audit"), list) and bool(snapshot["selection_audit"]),
        "snapshot_has_explicit_market_cutoff": isinstance(snapshot.get("as_of_ms"), int),
    }
    rows, missing_profiles = [], []
    for audit in snapshot.get("selection_audit", []):
        profile = audit.get("independent_strength", {}).get("profile")
        row = {"price": audit.get("price"), "bsu_time": audit.get("bsu_time"),
               "current_working_decision": audit.get("decision"),
               "selected": audit.get("decision") == "kept"}
        if not isinstance(profile, dict):
            missing_profiles.append(row)
            rows.append({**row, "status": "missing_independent_profile", "historical_group_match": False})
            continue
        adapted = {"structure": profile}
        result = compare_reviewed_group(old, adapted, market, required_contacts=core)
        row.update(result)
        try:
            observed_core = {wick_identity(event) for event in profile.get("events", [])
                if event.get("role") in ORDINARY_ROLES and event.get("confirms_level") is True}
            row["core_present_but_mirror_unresolved"] = core_ids.issubset(observed_core) and result["status"] == "unavailable"
        except InvalidEvidence:
            row["core_present_but_mirror_unresolved"] = True
        if result["historical_group_match"]:
            row["support_delta"] = support_delta(old, adapted,
                reviewed_as_of_ms=archive["analysis_as_of_ms"], current_as_of_ms=snapshot["as_of_ms"], bar_duration_ms=DAY)
        rows.append(row)
    checks["all_audit_rows_have_independent_profile"] = not missing_profiles
    selected_conflicts = [row for row in rows if row["selected"] and row["historical_group_match"]]
    unresolved_selected = [row for row in rows if row["selected"] and row.get("core_present_but_mirror_unresolved")]
    checks["inputs_unchanged"] = all(sha(ROOT / path) == digest for path, digest in source_bindings.items())
    input_valid = all(checks.values())
    return {
        "schema": "historical_review_group_required_gate_v1",
        "all_input_checks_passed": input_valid, "checks": checks,
        "passes_current_review_gate": input_valid and not selected_conflicts and not unresolved_selected,
        "pass": input_valid and not selected_conflicts and not unresolved_selected,
        "source_review_id": target["registry_id"], "source_review_count": 1,
        "source_record": target, "market_identity": market,
        "snapshot_as_of_ms": snapshot.get("as_of_ms"),
        "snapshot_market_identity_source": "Project BTC adapter requires the input producer verification to bind the same full market history by SHA256. Audit snapshot schema itself has no instrument field.",
        "snapshot_candidate_count": len(rows), "selected_count": sum(row["selected"] for row in rows),
        "matched_prices": [row["price"] for row in rows if row["historical_group_match"]],
        "selected_historical_group_conflicts": selected_conflicts,
        "selected_unresolved_mirror_evidence": unresolved_selected,
        "candidate_results": rows, "missing_profiles": missing_profiles,
        "source_hashes": source_bindings,
        "validation_only": True, "runtime_filter_applied": False,
        "numeric_price_radius_used": False, "algorithm_quality_improved_by_this_gate": False,
        "engine_runs": 0, "PN_runs": 0,
        "semantic_scope": "A selected historical group requires reconciliation with its existing rejection. PASS means no conflict with this one checked contract, not full author approval or quality of the algorithm.",
        "material_new_support_caveat": "Same dated core plus mirror is historical identity, not lifelong exclusion. New bars, changed classification, new independent formation, other material support, or a later author decision need a separate scope resolution before clearing a conflict. Never delete new evidence just to force the old decision.",
        "source_provenance_caveat": target["provenance_warning"],
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--snapshot", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = evaluate(args.snapshot.resolve())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"all_input_checks_passed": result["all_input_checks_passed"],
        "passes_current_review_gate": result["passes_current_review_gate"],
        "snapshot_candidate_count": result["snapshot_candidate_count"],
        "selected_conflict_prices": [row["price"] for row in result["selected_historical_group_conflicts"]]}, ensure_ascii=False))
    return 0 if result["passes_current_review_gate"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
