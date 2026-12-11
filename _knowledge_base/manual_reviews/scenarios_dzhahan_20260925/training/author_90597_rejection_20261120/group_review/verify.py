"""Bounded source-linked validation; no selector, PN, or trading code is run."""
from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone, timedelta
import hashlib
import json
from pathlib import Path
import time

from group_identity import compare_reviewed_group, support_delta, wick_identity

OUT = Path(__file__).resolve().parent
ROOT = next(parent for parent in OUT.parents if (parent / "AGENTS.md").is_file())
T = ROOT / "_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training"
PREVIOUS = T / "native_start_priority_20261120"
DAY = 86400000


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def relative(path):
    return path.relative_to(ROOT).as_posix()


def save(name, value):
    (OUT / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main():
    start = time.perf_counter()
    source_review_path = PREVIOUS / "next_quality_review/new_level_source_review.json"
    source_review = read(source_review_path)
    source_scope_path = PREVIOUS / "next_quality_review/115738_group_scope.json"
    archived_review_path = ROOT / "_knowledge_base/manual_reviews/working_31_feedback_20260925/review.json"
    archived_review = read(archived_review_path)
    archived_snapshot_path = ROOT / archived_review["source_snapshot"]
    archived_snapshot = read(archived_snapshot_path)
    current_path = PREVIOUS / "public_result/preselection.json"
    current_snapshot_path = PREVIOUS / "public_result/snapshot.json"
    working_path = PREVIOUS / "public_result/working_selection.json"
    current = read(current_path)
    current_snapshot = read(current_snapshot_path)
    working = read(working_path)
    old_price = source_review["source_record"]["price"]
    old = next(item for item in archived_snapshot["inflection_levels"] if item["price"] == old_price)
    market = {key: archived_snapshot[key] for key in ("exchange", "market", "symbol", "interval")}
    core = source_review["group_identity"]["old_ordinary_contacts"]
    expected_alternative = core[0]["price"]
    actual = next(item for item in current if item["price"] == expected_alternative)
    original_inputs = deepcopy((old, actual, core))
    sources = [source_review_path, source_scope_path, archived_review_path,
               archived_snapshot_path, current_path, current_snapshot_path, working_path,
               OUT / "group_identity.py", OUT / "verify.py", OUT / "evaluate.py",
               OUT / "active_evaluation.json", OUT / "trial_evaluation.json"]
    bindings = {relative(path): sha(path) for path in sources}
    bindings.update(source_review["source_hashes"])
    checks = {}
    checks["source_bindings_verified_before_read"] = all(sha(ROOT / path) == digest for path, digest in bindings.items())
    checks["existing_source_scope_review_passed"] = source_review["all_checks_passed"] is True
    checks["archive_is_bound_by_original_review"] = sha(archived_snapshot_path) == archived_review["source_snapshot_sha256"]
    checks["source_record_matches_saved_review"] = archived_review["changes"][18]["price"] == old_price and archived_review["changes"][18]["journal_row"] == source_review["source_record"]["journal_line_1based"]

    def compare(profile, **kwargs):
        return compare_reviewed_group(old, profile, market, required_contacts=core, **kwargs)

    match = compare(actual)
    checks["actual_changed_representative_matches_source_group"] = match["historical_group_match"]
    checks["original_reviewed_profile_matches_itself"] = compare(old)["historical_group_match"]
    controls = {}
    for price in (90597.0, 114710.0, 117896.7):
        profile = next(item for item in current if item["price"] == price)
        controls[str(price)] = compare(profile)
        checks[f"no_group_transfer_to_{price}"] = not controls[str(price)]["historical_group_match"]

    def mutate_check(name, mutator, wanted=False):
        changed = deepcopy(actual)
        mutator(changed)
        result = compare(changed)
        checks[name] = result["historical_group_match"] is wanted

    mutate_check("missing_mirror_fails_closed", lambda p: p["structure"].pop("mirror_pair"))
    mutate_check("changed_mirror_endpoints_not_same_group", lambda p: p["structure"].update(mirror_pair=[129, 134]))
    mutate_check("reversed_mirror_fails_closed", lambda p: p["structure"].update(mirror_pair=list(reversed(p["structure"]["mirror_pair"]))))
    mutate_check("missing_core_contact_not_same_group", lambda p: p["structure"].update(events=[e for e in p["structure"]["events"] if e["index"] != 129]))
    mutate_check("LP_or_chop_cannot_impersonate_ordinary_core", lambda p: next(e for e in p["structure"]["events"] if e["index"] == 129).update(role="false_breakout", confirms_level=False))
    mutate_check("same_date_and_index_wrong_actual_wick_not_match", lambda p: next(e for e in p["structure"]["events"] if e["index"] == 129).update(price=1))
    mutate_check("same_price_different_date_not_match", lambda p: next(e for e in p["structure"]["events"] if e["index"] == 129).update(time="2001-01-01T00:00:00+00:00"))
    mutate_check("representative_price_is_not_a_matching_input", lambda p: p.update(price=1), wanted=True)
    mutate_check("nonfinite_wick_fails_closed", lambda p: next(e for e in p["structure"]["events"] if e["index"] == 129).update(price=float("nan")))
    mutate_check("boolean_wick_fails_closed", lambda p: next(e for e in p["structure"]["events"] if e["index"] == 129).update(price=True))
    mutate_check("ambiguous_local_index_fails_closed", lambda p: p["structure"]["events"].append({**p["structure"]["events"][1], "price": 1}))
    def reindex(profile):
        for event in profile["structure"]["events"]:
            event["index"] += 800
        profile["structure"]["mirror_pair"] = [index + 800 for index in profile["structure"]["mirror_pair"]]
    mutate_check("profile_index_offset_does_not_change_identity", reindex, wanted=True)
    checks["same_wicks_different_market_does_not_match"] = not compare(actual, current_market_identity={**market, "symbol": "ANOTHER"})["historical_group_match"]
    empty = compare_reviewed_group(old, actual, market, required_contacts=[])
    checks["empty_review_contract_fails_closed"] = empty["status"] == "unavailable"
    # A new independent support cannot silently turn this identity check into a lifelong veto.
    extended = deepcopy(actual)
    extra = {"index": 9999, "time": "2027-01-01T00:00:00+00:00", "kind": "H", "price": 100,
             "role": "touch", "confirms_level": True}
    extended["structure"]["events"].append(extra)
    extra_result = compare(extended)
    checks["extra_support_keeps_identity_but_requires_scope_review"] = (extra_result["historical_group_match"]
        and extra_result["requires_current_scope_review"] and not extra_result["automatic_working_rejection"]
        and not extra_result["material_new_support_evaluated"])
    # No specific asset price or date is encoded in the generic matcher.
    shifted_old, shifted_actual, shifted_core = deepcopy((old, actual, core))
    for profile in (shifted_old, shifted_actual):
        for event in profile["structure"]["events"]:
            if "price" in event:
                event["price"] *= 2
            event["time"] = (datetime.fromisoformat(event["time"]) + timedelta(days=1000)).isoformat()
    for event in shifted_core:
        event["price"] *= 2
        event["time"] = (datetime.fromisoformat(event["time"]) + timedelta(days=1000)).isoformat()
    checks["uniform_price_and_date_transform_still_matches"] = compare_reviewed_group(
        shifted_old, shifted_actual, market, required_contacts=shifted_core)["historical_group_match"]
    checks["input_profiles_unchanged"] = original_inputs == (old, actual, core)

    # Exact observation validation uses archived market bars, not near-price tolerance.
    archived_bars = {int(bar["open_time_ms"]): bar for bar in archived_snapshot["bars"]}
    core_matches_ohlc = []
    for contact in core:
        stamp, kind, _ = wick_identity(contact)
        core_matches_ohlc.append(archived_bars[stamp]["high" if kind == "H" else "low"] == contact["price"])
    checks["reviewed_core_ordinary_wicks_are_exact_archived_OHLC"] = all(core_matches_ohlc)

    working_prices = {item["price"] for item in working["selection"]}
    rows = []
    for profile in current:
        comparison = compare(profile)
        row = {"price": profile["price"], "bsu_time": profile.get("bsu_time"),
               "in_trial_working_selection": profile["price"] in working_prices, **comparison}
        if comparison["historical_group_match"]:
            row["support_delta"] = support_delta(old, profile,
                reviewed_as_of_ms=archived_snapshot["analysis_as_of_ms"],
                current_as_of_ms=current_snapshot["as_of_ms"], bar_duration_ms=DAY)
        rows.append(row)
    matches = [row for row in rows if row["historical_group_match"]]
    save("all_candidates.json", {"candidate_count": len(rows), "source_review_count": 1,
         "rows": rows, "no_level_selection_applied": True})
    actual_delta = next(row["support_delta"] for row in matches if row["price"] == expected_alternative)
    checks["all_687_profiles_checked_without_engine_run"] = len(rows) == 687
    checks["changed_representative_is_a_trial_working_conflict"] = any(row["price"] == expected_alternative and row["in_trial_working_selection"] for row in matches)
    checks["actual_changed_roles_are_on_already_closed_bars"] = bool(actual_delta["ordinary_wicks_with_changed_roles"]) and all(
        row["bar_was_closed_at_reviewed_market_cutoff"] for row in actual_delta["ordinary_wicks_with_changed_roles"])
    checks["actual_has_no_newly_closed_ordinary_bars"] = not actual_delta["ordinary_contacts_on_bars_closed_only_after_reviewed_cutoff"]
    checks["actual_ordinary_contacts_are_currently_closed"] = not actual_delta["ordinary_contacts_not_closed_at_current_cutoff"]
    active_gate = read(OUT / "active_evaluation.json")
    trial_gate = read(OUT / "trial_evaluation.json")
    checks["both_gate_inputs_are_valid"] = active_gate["all_input_checks_passed"] and trial_gate["all_input_checks_passed"]
    checks["both_gate_runs_cover_all687_own_profiles"] = active_gate["snapshot_candidate_count"] == trial_gate["snapshot_candidate_count"] == 687
    checks["active_does_not_have_selected_reviewed_group_conflict"] = active_gate["passes_current_review_gate"] and not active_gate["selected_historical_group_conflicts"]
    checks["trial_fails_gate_for_actual_changed_representative"] = not trial_gate["passes_current_review_gate"] and [row["price"] for row in trial_gate["selected_historical_group_conflicts"]] == [expected_alternative]
    checks["no_selected_unknown_mirror_evidence_in_either_run"] = not active_gate["selected_unresolved_mirror_evidence"] and not trial_gate["selected_unresolved_mirror_evidence"]
    checks["gate_source_bindings_unchanged"] = all(
        sha(ROOT / path) == digest for report in (active_gate, trial_gate)
        for path, digest in report["source_hashes"].items())
    checks["source_bindings_unchanged_after_test"] = all(sha(ROOT / path) == digest for path, digest in bindings.items())
    report = {
        "schema": "historical_review_group_coverage_validation_v1",
        "all_checks_passed": all(checks.values()), "check_count": len(checks), "checks": checks,
        "source_hashes": bindings,
        "review_contract": {"source_record": source_review["source_record"],
             "source_market_identity": market, "required_ordinary_contacts": core,
             "retained_source_mirror_pair": source_review["group_identity"]["old_mirror_pair"],
             "contract_scope": "Previously source-reviewed core, not all possible groups or a numeric proximity interval."},
        "actual_changed_representative": {"comparison": match, "support_delta": actual_delta},
        "control_results": controls,
        "required_gate_results": {
             "active": {"path": relative(OUT / "active_evaluation.json"), "passes_current_review_gate": active_gate["passes_current_review_gate"], "selected_group_conflicts": []},
             "trial": {"path": relative(OUT / "trial_evaluation.json"), "passes_current_review_gate": trial_gate["passes_current_review_gate"], "selected_group_conflicts": [row["price"] for row in trial_gate["selected_historical_group_conflicts"]]},
             "correctness_checks_are_distinct_from_semantic_PASS": True},
        "all_candidate_scan": {"candidate_count": len(rows), "source_review_count": 1,
             "matched_candidate_prices": [row["price"] for row in matches],
             "matched_trial_working_prices": [row["price"] for row in matches if row["in_trial_working_selection"]],
             "status_counts": {status: sum(row["status"] == status for row in rows) for status in sorted({row["status"] for row in rows})}},
        "source_coverage_conflict": "The trial working selection re-presents an already rejected historical group under a different ordinary wick representative. This is a coverage conflict, not a new negative author label.",
        "limitations": [
             "Validation only. No selection algorithm, score, model, runtime, or working target was changed.",
             "One source-reviewed group was checked against all687 current profiles. The entire385-record corpus has not been mapped.",
             "Historical core and mirror equality is not a universal lifelong rejection. Material new support, a distinct independently formed group, or a later author decision needs separate scope review.",
             "Changed classification of an old bar is reported separately from a newly closed bar. No new candle evidence is implied by updated ATR/LP/masking classifications.",
             "The old snapshot preserves obsolete ATR values. They are read only for provenance; no old ATR is used in any computation here.",
             "The source scope review already adjudicated the current115750 case. The helper itself does not independently decide whether all non-contact support is material.",
             "Matching does not erase contacts, LP opportunities, existence, own strength, or catalog membership. It does not authorize a trade."],
        "engine_runs": 0, "PN_runs": 0, "automatic_orders_allowed": False,
        "elapsed_seconds": time.perf_counter() - start,
    }
    save("report.json", report)
    print(json.dumps({"all_checks_passed": report["all_checks_passed"], "check_count": len(checks),
         "failed": [key for key, value in checks.items() if not value],
         "matches": report["all_candidate_scan"], "elapsed_seconds": report["elapsed_seconds"]}, ensure_ascii=False))
    return 0 if report["all_checks_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
