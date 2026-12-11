"""Independent whole-output review. Run only after the public pipeline ends.

No discovery/PN/model or selection run. Technical integrity is reported
separately from author constraints and the historical-group coverage gate.
"""
from __future__ import annotations

import ast
from copy import deepcopy
from datetime import datetime
import hashlib
import importlib.util
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
T = OUT.parent
ROOT = next(parent for parent in OUT.parents if (parent / "knowledge_bot").is_dir())
ACTIVE = T / "author_touch_entry_quality_20261120/confirmations_result"
TRIAL = T / "native_start_priority_20261120/public_result"
RESULT = OUT / "public_result"
DAY = 86400000


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def key(row):
    return row["price"], row["bsu_index"]


def rows(snapshot):
    return {key(row): row for row in snapshot["selection_audit"]}


def diff(before, after):
    old, new = rows(before), rows(after)
    changes = []
    for identity in sorted(old.keys() | new.keys()):
        a, b = old.get(identity, {}), new.get(identity, {})
        fields = sorted(field for field in a.keys() | b.keys() if a.get(field) != b.get(field))
        if fields:
            changes.append({"price": identity[0], "bsu_index": identity[1],
                "old_decision": a.get("decision"), "new_decision": b.get("decision"),
                "old_score": a.get("strength_score"), "new_score": b.get("strength_score"),
                "changed_fields": fields})
    return changes


def path_clock_checks(record, bars):
    """Read the two saved boundary contracts without conflating their clocks."""
    boundary, contact = record["boundary"], record["contact_index"]
    known = boundary.get("known_index")
    indices_valid = (type(known) is int and type(contact) is int
                     and 0 <= known < contact < len(bars))
    if not indices_valid:
        return False, False
    known_time_valid = boundary.get("known_at_ms") == bars[known]["open_time_ms"] + DAY
    if record.get("route") != "origin_touch_separate_formation_and_priority_clocks":
        formation = boundary.get("formation_known_index")
        return (type(formation) is int and 0 <= formation <= known and known_time_valid,
                known == contact - 1)

    # The original pre-origin certificate remains untouched. It has no
    # formation_known_index: source/verification/proof establish its older clock.
    origin = boundary.get("origin_index")
    proofs = boundary.get("proof_indices")
    kind = boundary.get("origin_kind")
    formation_valid = (type(origin) is int and 0 <= origin <= known
        and boundary.get("source_closed_count") == contact
        and boundary.get("verification_known_index") == contact - 1
        and known_time_valid and kind in ("H", "L")
        and boundary.get("price") == bars[origin]["high" if kind == "H" else "low"]
        and isinstance(proofs, (list, tuple)) and bool(proofs) and origin in proofs
        and all(type(index) is int and 0 <= index <= known for index in proofs))
    comparison = boundary.get("origin_closed_priority", {})
    clock = comparison.get("proof_clock", {})
    close_time = bars[contact]["open_time_ms"] + DAY
    priority_valid = (record.get("subject_origin_index") == contact
        and boundary.get("comparison_known_index") == contact
        and boundary.get("comparison_known_at_ms") == close_time
        and boundary.get("comparison_proof_clock_separate_from_boundary_clock") is True
        and comparison.get("status") == "supported" and comparison.get("supported") is True
        and comparison.get("cutoff") == contact + 1 and comparison.get("as_of_ms") == close_time
        and all(clock.get(field) == boundary.get(field) for field in (
            "known_index", "source_closed_count", "verification_known_index", "known_at_ms", "proof_indices")))
    return formation_valid, priority_valid


def reconcile_catalog(before, after, current_records):
    """Use only already reviewed aliases and the producer's PN proof reader."""
    evaluator_path = T / "formation_catalog_20261029/evaluate_catalog_coverage.py"
    spec = importlib.util.spec_from_file_location("_origin_full_frozen_catalog", evaluator_path)
    cov = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cov)
    source, market = cov.read(cov.SOURCE), cov.read(cov.MARKET)
    contract = cov.source_contract(source, cov.read(cov.PRIMARY), cov.read(cov.FIXTURE), market)
    alias_path = T / "own_strength_selection_20261120/same_area_review/collateral_alias_review.json"
    previous_review_path = T / "native_start_priority_20261120/integration_review/full_review.json"
    previous_review = read(previous_review_path)
    aliases = read(alias_path)
    revised_source = deepcopy(source)
    alias_checks = []
    for pair in aliases["pairs"]:
        origin = next(origin for origin in pair["origins"] if origin["price"] == pair["new_price"])
        match = current_records.get((origin["price"], origin["bsu_index"]))
        events = match["independent_strength"]["profile"]["events"] if match else []
        actual = {(event["index"], event["kind"], event["price"], event["role"])
                  for event in events if event.get("confirms_level")}
        named = {(event["index"], event["kind"], event["price"], event["role"])
                 for event in pair["shared_own_ordinary"]}
        valid = bool(match and match["decision"] == "kept" and match["bsu_time"] == origin["bsu_time"]
                     and named <= actual and pair["mapping_by_price_proximity_only"] is False
                     and pair["new_exact_author_price_or_BSU_assigned"] is False)
        alias_checks.append({"area_id": pair["source_area_id"], "valid": valid,
            "reviewed_source_identity": origin, "shared_contact_signature_preserved": named <= actual})
        if valid:
            source_row = next(row for row in revised_source["historical_manual_rows"] if row["id"] == pair["source_area_id"])
            source_row["native_quote"], source_row["native_origin_time"] = origin["price"], origin["bsu_time"]
    old_schema = "independent_ordinary_limit_group_under_delayed_foreign_chop_v1"
    pn_schema = "independent_ordinary_held_limit_under_foreign_PN_chop_v1"
    projected = deepcopy(after)
    projected["formation_catalog"]["proved_formation_records"] = [record for record in after["formation_catalog"]["proved_formation_records"] if record["certificate"]["schema"] == old_schema]
    reconciled = cov.evaluate(revised_source, projected, market, contract)
    original_baseline = cov.evaluate(source, before, market, contract)
    pn_reader_path = T / "held_PN_catalog_20261030/evaluate_result.py"
    tree = ast.parse(pn_reader_path.read_text(encoding="utf-8"))
    function = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "pn_integrity")
    namespace = {"DAY": DAY, "PN_SCHEMA": pn_schema, "datetime": datetime, "math": math}
    exec(compile(ast.Module(body=[function], type_ignores=[]), str(pn_reader_path), "exec"), namespace)
    # The source contains an incomplete row: pass only the701 closed bars.
    closed_bars = [bar for bar in market["bars"] if bar["open_time_ms"] + DAY <= after["as_of_ms"]]
    pn_reviews = [{"price": record["price"], **namespace["pn_integrity"](record, after, closed_bars)}
        for record in after["formation_catalog"]["proved_formation_records"] if record["certificate"]["schema"] == pn_schema]
    checked = {
        "prior_review_already_verified_M04_M05_aliases": previous_review["technical_checks"]["historically_reviewed_M04_M05_alias_contact_signatures_preserved"] is True,
        "same_reviewed_alias_signatures_preserved": len(alias_checks) == 2 and all(row["valid"] for row in alias_checks),
        "reconciled_catalog_areas_pass": reconciled["all_author_areas_represented_in_catalog"] is True,
        "additional_PN_catalog_integrity_pass": bool(pn_reviews) and all(row["all_checks_passed"] for row in pn_reviews),
        "no_unrecognized_catalog_schema": all(record["certificate"]["schema"] in (old_schema, pn_schema) for record in after["formation_catalog"]["proved_formation_records"]),
        "PN_reader_uses701_closed_rows": len(closed_bars) == 701,
    }
    report = {"checks": checked, "alias_checks": alias_checks,
        "old_reader_baseline_missing_area_ids": original_baseline["missing_catalog_area_ids"],
        "reconciled_coverage": reconciled, "PN_specific_integrity": pn_reviews,
        "input_or_original_evaluator_reports_changed": False,
        "no_new_source_alias_or_author_BSU_invented": True}
    paths = [evaluator_path, alias_path, previous_review_path, pn_reader_path,
             cov.SOURCE, cov.PRIMARY, cov.FIXTURE, cov.MARKET]
    return report, paths, market


def main():
    required = ["verification.json", "snapshot.json", "preselection.json", "historical_PN_context.json",
                "working_selection.json", "changes.json", "author_evaluation_v42.json", "group_evaluation.json",
                "causal_credit_acceptance.json", "role_evaluation/report.json", "catalog_coverage.json"]
    missing = [name for name in required if not (RESULT / name).is_file()]
    if missing:
        raise SystemExit("Public pipeline is incomplete; no review emitted: " + ", ".join(missing))
    before, parent, after = (read(path / "snapshot.json") for path in (ACTIVE, TRIAL, RESULT))
    verification, author, group, causal, roles, working, saved_changes = (read(RESULT / name) for name in (
        "verification.json", "author_evaluation_v42.json", "group_evaluation.json", "causal_credit_acceptance.json",
        "role_evaluation/report.json", "working_selection.json", "changes.json"))
    old, trial, current = rows(before), rows(parent), rows(after)
    raw_active, raw_trial, raw_current = (read(path / "preselection.json") for path in (ACTIVE, TRIAL, RESULT))
    current_kept = {identity for identity, row in current.items() if row["decision"] == "kept"}
    active_kept = {identity for identity, row in old.items() if row["decision"] == "kept"}
    parent_kept = {identity for identity, row in trial.items() if row["decision"] == "kept"}
    technical = {
        "701_closed_bars_and549_working_window": after["closed_D1_count"] == 701 and after["formation_catalog"]["local_window_offset"] == 152,
        "all687_identities_exact_against_active_and_parent": len(old) == len(trial) == len(current) == len(after["selection_audit"]) == 687 and old.keys() == trial.keys() == current.keys(),
        "raw687_entirely_exact_against_both": len(raw_current) == 687 and raw_current == raw_active == raw_trial,
        "independent_strength_all687_exact_against_both": all(current[identity].get("independent_strength") == old[identity].get("independent_strength") == trial[identity].get("independent_strength") for identity in current),
        "independent_scores_all687_exact_against_both": all(current[identity].get("strength_score") == old[identity].get("strength_score") == trial[identity].get("strength_score") for identity in current),
        "full701_PN_exact_against_both": read(RESULT / "historical_PN_context.json") == read(ACTIVE / "historical_PN_context.json") == read(TRIAL / "historical_PN_context.json"),
        "proved_and_pending_catalog_exact_against_both": all(after["formation_catalog"][field] == before["formation_catalog"][field] == parent["formation_catalog"][field] for field in ("proved_formation_records", "pending_candidates")),
        "working_export_is_full_kept_selection": working["as_of_ms"] == after["as_of_ms"] and working["selection"] == [row for row in after["selection_audit"] if row["decision"] == "kept"] and working["selection_count"] == len(current_kept),
        "saved_active_changes_complete": sorted(diff(before, after), key=key) == sorted(saved_changes["rows"], key=key),
        "saved_counts_and_sets_exact": verification["changed_rows"] == len(diff(before, after)) and verification["added"] == sorted(identity[0] for identity in current_kept-active_kept) and verification["removed"] == sorted(identity[0] for identity in active_kept-current_kept),
        "Apr20_causal_acceptance_still_passes": causal["all_checks_passed"] is True,
        "legacy_author_constraints_pass": author["legacy_evaluation"]["passes_all_author_constraints"] is True,
        "role_geometry_checks_pass": all(value for field, value in roles["checks"].items() if field != "existing_author_working_constraints_pass"),
        "role_combined_wrapper_tracks_actual_v42": roles["checks"]["existing_author_working_constraints_pass"] == author["passes_all_author_constraints"],
        "public_v42_summary_tracks_actual_result": verification["full_v42_pass"] == author["passes_all_author_constraints"],
        "group_gate_inputs_valid": group["all_input_checks_passed"] is True,
        "group_gate_checks_all687": group["snapshot_candidate_count"] == 687,
        "automatic_trading_and_model_connection_disabled": after["automatic_orders_allowed"] is False and after["active_model_connected"] is False,
    }
    controls = []
    for price in (74900.0, 117896.7, 88560.1, 85211.1):
        row = next(row for row in current.values() if row["price"] == price)
        prior = trial[key(row)]
        controls.append({"price": price, "kept": row["decision"] == "kept",
            "native_reactions_exact_against_parent": row["reaction_episodes"] == prior["reaction_episodes"],
            "native_origin_evidence_exact_against_parent": row["origin_evidence"] == prior["origin_evidence"],
            "own_strength_entirely_exact": row["independent_strength"] == prior["independent_strength"]})
    technical["all_required_author_controls_retained_without_losing_evidence"] = all(all(value for key_, value in row.items() if key_ != "price") for row in controls)
    target = next(row for row in current.values() if row["price"] == 90597.0)
    target_parent = trial[key(target)]
    origin_index = target["bsu_index"]
    origin_review = {"price": target["price"], "bsu_index": origin_index, "bsu_time": target["bsu_time"],
        "decision": target["decision"], "reasons": target["reasons"],
        "parent_native_episodes": target_parent["reaction_episodes"], "current_native_episodes": target["reaction_episodes"],
        "own_physical_episodes_unchanged": target["independent_strength"]["reaction_episodes"] == target_parent["independent_strength"]["reaction_episodes"],
        "own_origin_physical_episode_still_exists": any(episode["best"]["index"] == origin_index for episode in target["independent_strength"]["reaction_episodes"]),
        "native_origin_credit_removed": not any(episode["best"]["index"] == origin_index for episode in target["reaction_episodes"]),
        "current_native_origin_evidence": target["origin_evidence"],
        "selection_conclusion_separate_from_physical_price_movement": True}
    technical["90597_physical_own_reaction_preserved_but_native_origin_credit_removed"] = all(origin_review[field] for field in ("own_physical_episodes_unchanged", "own_origin_physical_episode_still_exists", "native_origin_credit_removed"))
    reconciliation, catalog_paths, market = reconcile_catalog(before, after, current)
    technical.update(reconciliation["checks"])

    # All old and new paths retain auditable arithmetic. Distinct clocks are
    # required for the new origin route; no inherited precontact-only assertion.
    late = after["breakout_attribution"]["late_ordinary_contacts"]
    partitions = late["applied_paths"]
    path_checks = []
    origin_paths = []
    for record in partitions:
        partition, boundary = record["partition"], record["boundary"]
        total = sum(step["directional_step"] for step in partition["steps"])
        path = sum(abs(step["directional_step"]) for step in partition["steps"])
        old_removed = sum(step["already_excluded_positive_gain"] for step in partition["steps"])
        new_removed = sum(step["breakout_excluded_positive_gain"] for step in partition["steps"])
        arithmetic_ok = (abs(partition["adjusted_displacement"] - max(0.0, total-old_removed-new_removed)) < 1e-8
                         and abs(partition["adjusted_path"] - max(0.0, path-old_removed-new_removed)) < 1e-8)
        contact = record["contact_index"]
        formation_ok, priority_ok = path_clock_checks(record, market["bars"])
        if record.get("route") == "origin_touch_separate_formation_and_priority_clocks":
            origin_paths.append(record)
        path_checks.append({"subject_price": record["subject_price"], "contact_index": contact,
            "arithmetic_ok": arithmetic_ok, "boundary_formation_precedes_contact": formation_ok,
            "route_specific_comparison_clock_valid": priority_ok})
    technical["all_saved_native_path_arithmetic_and_separate_clocks_valid"] = bool(path_checks) and all(
        row["arithmetic_ok"] and row["boundary_formation_precedes_contact"] and row["route_specific_comparison_clock_valid"] for row in path_checks)
    technical["new_origin_route_has_actual90597_path"] = any(row["subject_price"] == 90597.0 for row in origin_paths)

    sources = [Path(__file__), OUT / "run_public.py", *(RESULT / name for name in required),
               *(path / name for path in (ACTIVE, TRIAL) for name in ("snapshot.json", "preselection.json", "historical_PN_context.json")),
               *catalog_paths, T / "author_90597_rejection_20261120/group_review/evaluate.py",
               T / "author_90597_rejection_20261120/group_review/group_identity.py"]
    stale_producer = [path for path, digest in verification["source_hashes"].items() if not (ROOT / path).is_file() or sha(ROOT / path) != digest]
    stale_group = [path for path, digest in group["source_hashes"].items() if not (ROOT / path).is_file() or sha(ROOT / path) != digest]
    technical["public_and_group_inputs_remain_bound"] = not stale_producer and not stale_group
    semantic = {
        "passes_v42_exact_author_constraints": author["passes_all_author_constraints"] is True,
        "passes_historical_group_coverage_gate": group["passes_current_review_gate"] is True,
        "90597_excluded_from_current_working_set": target["decision"] != "kept",
    }
    report = {
        "schema": "origin_group_quality_full_independent_review_v1",
        "technical_checks_passed": all(technical.values()), "technical_checks": technical,
        "semantic_checks_passed": all(semantic.values()), "semantic_checks": semantic,
        "all_checks_passed": all(technical.values()) and all(semantic.values()),
        "recommendation_accept_research": False, "candidate_promotion_performed": False,
        "technical_PASS_is_not_author_quality_PASS": True,
        "author_failed_override_ids": author["selection_overrides_evaluation"]["failed_selection_override_ids"],
        "selected_historical_group_conflicts": group["selected_historical_group_conflicts"],
        "selected_unresolved_group_evidence": group["selected_unresolved_mirror_evidence"],
        "active_working_count": len(active_kept), "parent_working_count": len(parent_kept), "current_working_count": len(current_kept),
        "added_against_active": sorted(identity[0] for identity in current_kept-active_kept),
        "removed_against_active": sorted(identity[0] for identity in active_kept-current_kept),
        "added_against_parent": sorted(identity[0] for identity in current_kept-parent_kept),
        "removed_against_parent": sorted(identity[0] for identity in parent_kept-current_kept),
        "all_native_changes_against_parent": diff(parent, after),
        "retained_controls": controls, "origin90597": origin_review,
        "catalog_reader_reconciliation": reconciliation,
        "original_public_checks": verification["checks"],
        "original_catalog_missing_ids": read(RESULT / "catalog_coverage.json")["missing_catalog_area_ids"],
        "native_path_checks": path_checks, "origin_paths": origin_paths,
        "stale_producer_bindings": stale_producer, "stale_group_bindings": stale_group,
        "source_hashes": {path.relative_to(ROOT).as_posix(): sha(path) for path in sources},
        "reviewer_engine_or_PN_runs": 0, "runtime_changed": False,
        "limitations": [
            "This review checks saved complete outputs and source mappings; it does not rerun the selector or PN producer.",
            "Catalog aliases M04/M05 are the already reviewed dated ordinary groups, not new proximity matches or new author BSU assignments.",
            "The frozen old catalog reader does not understand the newer PN-held certificate schema; its original FAIL is preserved and reconciled separately.",
            "A native causal-credit correction does not erase physical own reaction, existence, or independent strength.",
            "Passing technical checks does not clear exact author constraints, the J0242 group conflict, or all remaining level-quality work.",
            "No model retraining, trading activation, backtest profitability, or live order is performed."],
    }
    target_path = HERE / "report.json"
    if target_path.exists():
        raise SystemExit("Review already exists; preserve it and write a separately named follow-up if inputs change.")
    target_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"technical_checks_passed": report["technical_checks_passed"],
        "semantic_checks_passed": report["semantic_checks_passed"],
        "failed_technical": [field for field, value in technical.items() if not value],
        "failed_semantic": [field for field, value in semantic.items() if not value],
        "changed_parent_rows": len(report["all_native_changes_against_parent"]),
        "report_sha256": sha(target_path)}, ensure_ascii=False))
    return 0 if report["all_checks_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
