"""Read-only review of saved native reselection and optional candidate integration.

Does not rerun the selector, PN graph, discovery or the helper unit controls.
The geometry/helper implementation was authored by this reviewer; this report
independently reviews the root-owned wiring, exports and author evaluation.
"""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p / "knowledge_bot").is_dir())
T = OUT.parent
BASE = T / "contact_density_review_20261020"
DAY = 86_400_000
HASHES = {}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def bind(path):
    HASHES[path.relative_to(ROOT).as_posix()] = sha(path)
    return path


def read(path):
    return json.loads(bind(path).read_text(encoding="utf-8-sig"))


def validate_bindings(bindings):
    for name, expected in bindings.items():
        path = ROOT / name
        if not path.is_file() or sha(path) != expected:
            return False
        bind(path)
    return True


def contexts(record):
    return {(c["index"], c["kind"]): c for c in record.get("stopping_contacts", [])}


def main():
    bind(Path(__file__))
    replay_code = bind(OUT / "replay.py").read_text(encoding="utf-8-sig")
    report = read(OUT / "replay_report.json")
    evaluation = read(OUT / "candidate_author_evaluation.json")
    baseline = read(BASE / "result/snapshot.json")
    raw = read(BASE / "result/preselection.json")
    snapshot = read(OUT / "result/snapshot.json")
    audit = read(OUT / "result/audit_global.json")
    working = read(OUT / "result/working_selection.json")
    prefs = read(OUT / "source_preferences_v27.json")
    geometry = read(OUT / "geometry/review.json")
    source_scope = read(OUT / "source_scope/review.json")
    runtime = read(OUT / "runtime_before.json")
    bind(OUT / "geometry/proposal.py")
    fixture_code = bind(T / "confirmed_limit_strength_20261019/mechanism_experiment.py").read_text(encoding="utf-8-sig")
    selection_code = bind(BASE / "candidate/engine/level_selection.py").read_text(encoding="utf-8-sig")
    history_code = bind(BASE / "candidate/engine/level_history.py").read_text(encoding="utf-8-sig")
    market = read(T / "full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json")
    bars = [b for b in market["bars"] if b["open_time_ms"] + DAY <= snapshot["as_of_ms"]]
    before = {a["price"]: a for a in baseline["selection_audit"]}
    after = {a["price"]: a for a in audit}
    profiles = {a["price"]: a for a in raw}
    old_kept = {p for p, a in before.items() if a["decision"] == "kept"}
    new_kept = {p for p, a in after.items() if a["decision"] == "kept"}
    offset = report["context_diagnostics_offset"]
    diagnostics = report["context_diagnostics_local_indices"]
    changed = [d for d in diagnostics if d["changed"]]
    annotations = {(p, i, k): c for p, a in after.items()
                   for (i, k), c in contexts(a).items() if c.get("continuation_context")}
    diagnostic_ids = {(d["price"], d["contact_index"] + offset, d["kind"]) for d in changed}
    metadata_ok = causal_ok = local_geometry_ok = unchanged_contexts_ok = True
    for d in changed:
        price, index, kind = d["price"], d["contact_index"] + offset, d["kind"]
        prior, current = bars[index - 1], bars[index]
        direction = 1 if kind == "L" else -1
        original = contexts(before[price])[index, kind]
        observed = contexts(after[price])[index, kind]
        expected = deepcopy(original)
        expected["basis"] = None
        expected["continuation_context"] = {
            "reason": "ordinary_body_breakout_then_continuation",
            "prior_index": index - 1, "known_index": index, "removed_basis": "rejection_tail"}
        metadata_ok &= observed == expected
        local_geometry_ok &= (
            direction * (prior["open"] - price) < 0
            and direction * (prior["close"] - price) > 0
            and direction * (current["open"] - price) >= 0
            and direction * (current["close"] - current["open"]) > 0
            and d["previous_open"] == prior["open"] and d["previous_close"] == prior["close"]
            and d["current_open"] == current["open"] and d["current_close"] == current["close"])
        causal_ok &= (
            d["observation_known_index"] + offset == index
            and d["prior_index"] + offset == index - 1
            and original["known_index"] <= index
            and not d["causal_prior_own_entry_events"]
            and not d["unresolved_prior_own_entry_events"]
            and not d["refusals"]
            and current["open_time_ms"] + DAY <= snapshot["as_of_ms"]
            and any(e.get("index") == index - offset and e.get("kind") == kind
                    and e.get("confirms_level") is True and not e.get("entry_context_only")
                    and type(e.get("known_index")) is int and e["known_index"] <= index - offset
                    for e in profiles[price]["structure"].get("events", [])))
    for p in before:
        first, second = contexts(before[p]), contexts(after[p])
        unchanged_contexts_ok &= first.keys() == second.keys()
        unchanged_contexts_ok &= all(first[key] == second[key]
            for key in first if (p, *key) not in diagnostic_ids)
    exact_pairs = [p for p in prefs["preferences"] if p.get("exact_origin_learning_eligible")]
    selected_ids = {(a["bsu_index"], a["price"]) for a in audit if a["decision"] == "kept"}
    displayed_ids = {(a["bsu_index"], a["price"]) for a in snapshot["levels"]}
    observation_rows = (
        snapshot["historical_mirror_observation"]["eligibility"]
        + snapshot["historical_mirror_observation"]["relation_refusals"]
        + snapshot["historical_mirror_relations"])
    membership_ok = True
    for row in observation_rows:
        identity = (row.get("origin_index", row.get("index")),
                    row.get("quoted_price", row.get("price")))
        membership_ok &= (row["selected_in_working_snapshot"] == (identity in selected_ids)
                          and row["returned_in_snapshot"] == (identity in displayed_ids))
    changed_scores = sorted(p for p in before if before[p]["strength_score"] != after[p]["strength_score"])
    checks = {
        "replay_source_bindings_current": validate_bindings(report["source_hashes"]),
        "evaluation_bindings_current": validate_bindings(evaluation["source_bindings"]),
        "geometry_bindings_current": validate_bindings(geometry["source_hashes"]),
        "reported_native_baseline_and_raw_role_checks_pass": report["all_checks_passed"]
            and all(report["checks"].values()),
        "all598_raw_origin_identities_equal": len(raw) == len(before) == len(after) == 598
            and {(r["price"], r["bsu_index"] + offset) for r in raw}
                == {(p, a["bsu_index"]) for p, a in before.items()}
                == {(p, a["bsu_index"]) for p, a in after.items()},
        "saved_audit_and_snapshot_exactly_equal": audit == snapshot["selection_audit"],
        "all_report_before_after_rows_match_saved_audits": all(
            row["before"] == before[row["price"]] and row["after"] == after[row["price"]]
            for row in report["changes"])
            and {r["price"] for r in report["changes"]}
                == {p for p in before if before[p] != after[p]},
        "36_scores_and131_audit_rows_changed": len(changed_scores) == 36
            and sum(before[p] != after[p] for p in before) == 131,
        "25to23_exact_removals_no_resurrection": len(old_kept) == 25 and len(new_kept) == 23
            and sorted(old_kept-new_kept) == report["selected_removed"] == [68839., 95700.1]
            and sorted(new_kept-old_kept) == report["selected_added"] == [],
        "positive81787_July107432_Sep117896_and90025_retained":
            {81787., 107432.6, 117896.7, 90025., 85211.1} <= new_kept,
        "old10_exact_selection_preferences_pass": len(exact_pairs) == 10 and all(
            p["preferred"]["reference_price"] in new_kept
            and p["disfavored"]["reference_price"] not in new_kept for p in exact_pairs),
        "143_diagnostics119_changed_and119_annotations": len(diagnostics) == 143
            and len(changed) == len(annotations) == 119 and set(annotations) == diagnostic_ids,
        "119_changes_only_basis_and_explanatory_metadata": metadata_ok,
        "119_closed_bar_clocks_and_ordinary_contact_provenance": causal_ok,
        "119_predicates_match_actual_full_OHLC": local_geometry_ok,
        "all_other_stopping_contexts_unchanged": unchanged_contexts_ok,
        "working_order_count_and_asof_match": working["selection"] == sorted(
            [a for a in audit if a["decision"] == "kept"], key=lambda a: a["price"])
            and working["selection_count"] == 23
            and working["as_of_ms"] == snapshot["as_of_ms"] == baseline["as_of_ms"],
        "observer_selected_and_displayed_membership_correct": membership_ok,
        "displayed4_are_distinct_from_working23": len(snapshot["levels"]) == 4
            and displayed_ids <= selected_ids,
        "v27_only_known_Apr6_selection_failure_remains":
            evaluation["failed_unary_ids"] == ["A20261019_APR6_EXISTS_WEAK_LOCAL"]
            and evaluation["failed_pair_ids"] == evaluation["failed_manual_target_ids"]
                == evaluation["failed_scoped_selection_ids"] == []
            and all(evaluation["integrity"].values())
            and evaluation["passes_all_author_constraints"] is False,
        "v27_not_used_to_seed_or_score_helper":
            evaluation["labels_used_only_for_evaluation"] is True
            and evaluation["unknown_existence_converted_to_negative"] is False
            and "prefs=read(" in fixture_code
            and "c['prefs']" not in fixture_code.split("def replay(")[1].split("def experiment_selector")[0],
        "hook_recomputes_native_episodes_and_origin_strength":
            "selection.stopping_contexts = wrapper" in replay_code
            and "fixture.replay(c, selection.select_working_levels)" in replay_code
            and selection_code.index("contexts = stopping_contexts(bars, level.price")
                < selection_code.index("contexts, _ = recover_fresh_retests")
                < selection_code.index("episodes=ordinary_departures(bars,level.price")
                < selection_code.index("evidence=origin_evidence(bars,level,profile,contexts,episodes"),
        "nested_metadata_rebased_by_native_recursive_helper":
            "key.endswith('_index')" in history_code
            and 'c["h"].rebase_bar_indices(audit, c["offset"])' in replay_code,
        "production_runtime191_unchanged": len(runtime) == 191 and validate_bindings(runtime),
    }
    integration = None
    integration_path = OUT / "integration_review.json"
    if integration_path.exists():
        integration = read(integration_path)
        bind(OUT / "integrate_candidate.py")
        native_selection = bind(OUT / "candidate/engine/level_selection.py").read_text(encoding="utf-8-sig")
        addition = (
            "    # Separate an ordinary breakout's continuation from an independent\n"
            "    # rejection. Own LP/LP2 returns and clean holding remain intact.\n"
            "    from .continuation_context import separate_continuation_tail_contexts\n"
            "    contexts, _ = separate_continuation_tail_contexts(bars, price, events, contexts)\n"
        )
        actual_changes = []
        baseline_files = {p.relative_to(BASE / "candidate").as_posix(): p
            for p in (BASE / "candidate").rglob("*")
            if p.is_file() and "__pycache__" not in p.parts}
        native_files = {p.relative_to(OUT / "candidate").as_posix(): p
            for p in (OUT / "candidate").rglob("*")
            if p.is_file() and "__pycache__" not in p.parts}
        for name, path in native_files.items():
            bind(path)
            if name not in baseline_files or sha(path) != sha(baseline_files[name]):
                actual_changes.append(name)
        checks.update(
            integration_source_hashes_current=validate_bindings(integration["source_hashes"]),
            native_report_all598_shadow_equivalence_passed=integration["all_checks_passed"]
                and all(integration["checks"].values())
                and integration["working_count"] == 23,
            native_only_helper_and_single_stopping_hook_changed=sorted(actual_changes)
                == ["engine/continuation_context.py", "engine/level_selection.py"]
                and set(baseline_files) <= set(native_files)
                and native_selection.count(addition) == 1
                and native_selection.replace(addition, "") == selection_code,
            native_helper_identical_to_reviewed_proposal=sha(
                OUT / "candidate/engine/continuation_context.py") == sha(OUT / "geometry/proposal.py"),
            native_raw_and_full_PN_exports_byte_identical=sha(OUT / "result/preselection.json")
                == sha(BASE / "result/preselection.json")
                and sha(OUT / "result/historical_PN_context.json")
                == sha(BASE / "result/historical_PN_context.json"))
    checks["all_bound_inputs_still_frozen"] = all(sha(ROOT / p) == h for p,h in HASHES.items())
    review = dict(
        schema="independent_saved_continuation_wiring_and_export_review_v1",
        scope=dict(selector_or_PN_rerun=False, helper_unit_tests_repeated=False,
            reviewed_root_owned_replay_and_exports=True,
            helper_authorship_not_independent=True,
            native_candidate_integration_reviewed=integration is not None,
            native_equivalence_checked_by_root_report_not_independent_rerun=True,
            integration_report_available=integration is not None),
        counts=dict(raw598=598, baseline_working=25, working=23, displayed=4,
                    changed_scores=len(changed_scores), changed_audit_rows=131,
                    matched_context_diagnostics=len(diagnostics),
                    contexts_changed=len(changed), unchanged_contexts_checked=True),
        removed=sorted(old_kept-new_kept), added=sorted(new_kept-old_kept),
        changed_score_prices=changed_scores,
        source_scope=dict(
            author_confirmed="68839 is weak/frequently chopped; Aug20 uninterrupted rise is insufficient strength.",
            engineering_hypothesis="A rejection tail alone does not establish a stop after an ordinary previous-body crossing with current directional continuation; preserve causal own LP returns.",
            not_universal_author_rule=True,
            independent_retest_may_exist_after_body_breakout=True,
            rejection_tail_removal_requires_broader_validation_before_general_strategy_claim=True,
            no_new_price_or_date_blacklist=True, no_ATR_PN_or_arrival_threshold=True,
            no_foreign_role_mask=True, no_raw_existence_rejection=True,
            chopped_definition_coverage_remains_separate=True),
        findings=[
            "Root replay changes the context before native episodes and origin evidence; it does not subtract a manually chosen score.",
            "All119 explanatory annotations match the exact saved original context, actual OHLC and rebased closed-bar clocks.",
            "The existing full selector preserves all10 exact pairs and manual90025 while removing only68839 and95700.1.",
            "The saved v27 evaluation still fails Apr6/83774.3; this is not a complete strategy or all-author-constraints pass."],
        required_corrections=[],
        shadow_replay_review_passed=all(checks.values()),
        approved_for_research_candidate=integration is not None and all(checks.values()),
        production_promotion_allowed=False, all_author_constraints_passed=False,
        checks=checks, all_checks_passed=all(checks.values()), source_hashes=HASHES)
    (OUT / "independent_review.json").write_text(
        json.dumps(review, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(dict(all_checks_passed=review["all_checks_passed"],
                         checks=len(checks), bindings=len(HASHES),
                         failed=[k for k,v in checks.items() if not v])))
    if not review["all_checks_passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
