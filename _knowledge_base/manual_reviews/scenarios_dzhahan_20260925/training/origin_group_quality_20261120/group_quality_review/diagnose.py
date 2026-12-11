"""Bounded diagnosis of an admitted historical local group. No selector replay."""
from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import importlib
import json
from pathlib import Path
import sys
import time

from episode_boundary_observations import observe_crossings

OUT = Path(__file__).resolve().parent
ROOT = next(parent for parent in OUT.parents if (parent / "AGENTS.md").is_file())
T = ROOT / "_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training"
PRIOR = T / "native_start_priority_20261120"
DAY = 86400000


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(name, content):
    (OUT / name).write_text(json.dumps(content, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def compact(record):
    own = record["independent_strength"]
    proof = record["origin_evidence"]
    return {"price": record["price"], "decision": record["decision"], "reasons": record["reasons"],
        "native_admission_score": record["native_admission_strength_score"], "own_score": own["score"],
        "native_episodes": record["reaction_episodes"], "own_episodes": own["reaction_episodes"],
        "native_origin_evidence": proof, "native_held_limit": record.get("independent_held_limit_basis"),
        "own_contact_counts": {k: own["touch_entry_evidence"][k] for k in (
            "ordinary_contact_count", "LP_pattern_count", "confirmation_count")},
        "own_interaction_chopping": own["interaction_chopping"],
        "confirmed_inflection": record["confirmed_inflection"],
        "channel_context": record.get("channel_context"), "own_current_leg_evidence": record.get("own_current_leg_evidence"),
        "stronger_price": record.get("stronger_price"), "gap_percent": record.get("gap_percent"),
    }


def main():
    started = time.perf_counter()
    source_paths = [
        PRIOR / "public_result/snapshot.json", PRIOR / "public_result/preselection.json",
        PRIOR / "dependency_result/guarded_frames.json", PRIOR / "common.py",
        PRIOR / "next_quality_review/new_level_source_review.json",
        T / "full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json",
        T / "author_touch_entry_quality_20261120/source_preferences_v41.json",
        T / "author_touch_entry_quality_20261120/README.md",
        T / "author_116123_rejection_20261120/README.md",
        ROOT / "knowledge/catalog/lectures/21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0002.md",
        OUT / "episode_boundary_observations.py", Path(__file__),
        *sorted((PRIOR / "candidate_scope").rglob("*.py")),
    ]
    bindings = {path.relative_to(ROOT).as_posix(): sha(path) for path in source_paths}
    snapshot = read(source_paths[0])
    raw = read(source_paths[1])
    market = read(source_paths[5])
    bars = [bar for bar in market["bars"] if bar["open_time_ms"] + DAY <= snapshot["as_of_ms"]]
    records = snapshot["selection_audit"]
    by_price = {row["price"]: row for row in records}
    source_review = read(source_paths[4])
    checks = {
        "historical_source_group_review_is_valid": source_review["all_checks_passed"],
        "full701_closed_market_used": len(bars) == 701,
        "all687_native_records_present": len(records) == 687,
    }
    # Reuse the producer-bound historical frame; no PN calculation is invoked.
    sys.path.insert(0, str(PRIOR))
    import common
    modules = common.package(PRIOR / "candidate_scope", "_group_quality_diagnostic")
    discovery = modules["engine.level_discovery"]
    engine_bars = [discovery.Bar(bar["open_time_ms"], *(bar[k] for k in ("open", "high", "low", "close")), 0.0) for bar in bars]
    frames = read(source_paths[2])
    checks["closed_prefix_fixture_market_hash_matches"] = frames["source_market_sha256"] == sha(source_paths[5])
    values = next(frame["params"] for frame in frames["frames"] if frame["closed_count"] == 292)
    params = discovery.DiscoveryParams(**values)
    provider = importlib.import_module("_group_quality_diagnostic.engine.native_boundary_priority").NativeBoundaryPriority(engine_bars, params)
    prefix = [provider.score({"origin_index": index, "kind": kind, "price": price},
        cutoff=292, guarded_params=params) for index, kind, price in ((266, "L", 115750.0), (261, "H", 117896.7))]
    save("prefix292_scores.json", {"closed_count": 292, "market_as_of_ms": bars[291]["open_time_ms"] + DAY,
        "records": prefix, "new_PN_runs": 0, "current_tags_imported": False})
    checks["both_closed_prefix_scores_available"] = all(record["status"] == "available" for record in prefix)
    checks["existing_higher_prior_score_gate_does_not_assign_upper_boundary"] = prefix[1]["score"] < prefix[0]["score"]

    boundaries = {}
    for record in records:
        for proof in record["independent_strength"].get("own_PN_lineage_evidence", []):
            index, known = proof.get("index"), proof.get("known_index")
            kind, price = proof.get("kind"), proof.get("price")
            if (type(index) is not int or type(known) is not int or not 0 <= index <= known < len(bars)
                    or kind not in ("H", "L") or not proof.get("PN", {}).get("confirmed")
                    or proof.get("known_at_ms") != bars[known]["open_time_ms"] + DAY
                    or price != bars[index]["high" if kind == "H" else "low"]):
                continue
            boundaries[index, kind, price] = {"price": price, "origin_index": index,
                "known_index": known, "proof_source": "frozen_native_closed_PN_lineage_exact_wick"}
    observations = []
    offset = snapshot["breakout_attribution"]["working_offset"]
    raw_by_price = {row["price"]: row for row in raw}
    for record in records:
        if not record["reaction_episodes"]:
            continue
        events = raw_by_price[record["price"]].get("structure", {}).get("events", [])
        for episode in record["reaction_episodes"]:
            start = episode["best"]["index"]
            kind = episode["best"]["kind"]
            event = next((event for event in events if event["index"] + offset == start and event["kind"] == kind), None)
            if event is None:
                continue
            observations.extend(observe_crossings(bars, record["price"], episode, event["atr"], list(boundaries.values())))
    save("all_episode_boundary_observations.json", {
        "candidate_count": len(records), "boundary_proof_count": len(boundaries),
        "observation_count": len(observations), "observations": observations,
        "selection_recalculated": False, "candidate_rejections_proposed": [],
        "ordinary_contacts_or_own_strength_changed": False,
    })
    target = [row for row in observations if row["subject_price"] == 115750.0
        and row["contact_index"] == 290 and row["boundary_price"] == 117896.7]
    checks["Aug8_episode_crosses_closed_proved_upper_boundary_onAug10"] = len(target) == 1 and target[0]["body_cross_index"] == 292
    checks["boundary_is_known_before_cross_not_before_contact"] = bool(target) and target[0]["closed_before_cross"] and not target[0]["boundary_known_before_contact"]
    checks["cross_is_not_current_next_close_route"] = bool(target) and not target[0]["cross_is_next_bar"]
    checks["before_cross_less_than_existing_two_ATR_reaction_minimum"] = bool(target) and target[0]["raw_max_pre_cross_close_displacement_ATR"] < params.working_min_reaction_atr

    # Falsify a tempting structural shortcut without applying it to the engine.
    # No new threshold: it requires one of already recorded native witnesses.
    required_strong_origin = lambda row: bool(row["confirmed_inflection"]
        or row["origin_evidence"].get("confirmed_PN_research_route")
        or row["origin_evidence"].get("own_reactions")
        or row.get("independent_held_limit_basis"))
    would_remove = [row["price"] for row in records if row["decision"] == "kept" and not required_strong_origin(row)]
    checks["shortcut_would_remove_target"] = 115750.0 in would_remove
    checks["shortcut_is_rejected_for_accepted_mirror71805"] = 71805.2 in would_remove
    checks["shortcut_is_rejected_for_accepted104203"] = 104203.9 in would_remove
    controls = [compact(by_price[price]) for price in (74900.0, 117896.7, 88560.1, 85211.1, 114710.0)]
    checks["required_controls_have_other_native_witnesses"] = all(required_strong_origin(by_price[price]) for price in (74900.0, 117896.7, 88560.1, 85211.1, 114710.0))
    checks["114710_remains_structurally_valid_but_spacing_rejected"] = by_price[114710.0]["origin_evidence"]["valid"] and by_price[114710.0]["stronger_price"] == 115750.0
    checks["target_has_no_own_origin_reaction"] = not by_price[115750.0]["origin_evidence"]["own_reactions"]
    checks["target_native_admits_two_later_reactions"] = len(by_price[115750.0]["reaction_episodes"]) == 2
    checks["target_has_more_own_total_contacts_but_fewerLP_than114710"] = (
        by_price[115750.0]["independent_strength"]["touch_entry_evidence"]["confirmation_count"] > by_price[114710.0]["independent_strength"]["touch_entry_evidence"]["confirmation_count"]
        and by_price[115750.0]["independent_strength"]["touch_entry_evidence"]["LP_pattern_count"] < by_price[114710.0]["independent_strength"]["touch_entry_evidence"]["LP_pattern_count"])
    checks["PN117896_has_more_own_chop_than_target_so_plain_chop_rank_insufficient"] = by_price[117896.7]["independent_strength"]["interaction_chopping"]["fraction"] > by_price[115750.0]["independent_strength"]["interaction_chopping"]["fraction"]
    synthetic_bars = [{"open": 10.2, "close": 10.5}, {"open": 10.5, "close": 11}, {"open": 11, "close": 13}]
    synthetic_episode = {"index": 0, "end_index": 2, "best": {"index": 0, "kind": "L", "distance_atr": 3}}
    synthetic_boundary = {"price": 12, "known_index": 1, "origin_index": 0, "proof_source": "synthetic_test"}
    synthetic_before = deepcopy((synthetic_bars, synthetic_episode, synthetic_boundary))
    long_case = observe_crossings(synthetic_bars, 10, synthetic_episode, 1, [synthetic_boundary])
    short_case = observe_crossings([{key: 20 - value for key, value in bar.items()} for bar in synthetic_bars],
        10, {**synthetic_episode, "best": {**synthetic_episode["best"], "kind": "H"}}, 1,
        [{**synthetic_boundary, "price": 8}])
    checks["observer_is_HL_symmetric"] = len(long_case) == len(short_case) == 1 and long_case[0]["body_cross_index"] == short_case[0]["body_cross_index"] and long_case[0]["raw_max_pre_cross_close_displacement_ATR"] == short_case[0]["raw_max_pre_cross_close_displacement_ATR"]
    checks["observer_refuses_boundary_only_known_at_cross_close"] = not observe_crossings(synthetic_bars, 10, synthetic_episode, 1, [{**synthetic_boundary, "known_index": 2}])
    checks["observer_identifies_return_without_claiming_exclusive_credit"] = observe_crossings(
        [{"open": 13, "close": 11}, {"open": 11, "close": 13}], 10,
        {"index": 0, "end_index": 1, "best": {"index": 0, "kind": "L"}}, 1,
        [{**synthetic_boundary, "known_index": 0}])[0]["contact_body_lost_boundary"]
    checks["observer_does_not_mutate_supplied_evidence"] = synthetic_before == (synthetic_bars, synthetic_episode, synthetic_boundary)
    checks["all_source_bindings_unchanged"] = all(sha(ROOT / path) == digest for path, digest in bindings.items())
    report = {
        "schema": "origin_group_quality_causal_diagnosis_v1",
        "all_checks_passed": all(checks.values()), "checks": checks, "check_count": len(checks),
        "source_hashes": bindings,
        "source_record": source_review["source_record"],
        "current_target": compact(by_price[115750.0]), "controls": controls,
        "diagnosis": [
            "115750 passes raw foundation via two separated ordinary stops266/281. This existence proof is not itself a high-quality working-level verdict.",
            "Native eligibility receives later reactions290-295 and306-311; own comparison also includes369-378. No own-origin reaction is recorded.",
            "The independent score12.329 beats114710 score8.060. Spacing then rejects114710 at0.9066 percent. The independent-view rule intentionally preserves all own contacts/LP and must not be weakened through foreign masks.",
            "The Aug8 reaction is below the existing reaction minimum before the Aug10 body crosses117896.7. Its closed PN confirmation becomes available afterAug9, between contact and cross. Current next-close-only/precontact-only route cannot inspect this transition.",
            "Even a later-cross scanner alone would not fix it: at the closed292 frame115750 has2.2 own points versus117896.7 at0.712714; the current stronger-prior-score guard refuses allocation. A new ownership proof, not a chosen numerical bonus, is required.",
            "Removing that one reaction would leave Aug24 native reaction and the existing separated group. Full selection change is therefore not proved by this diagnosis.",
            "Simple contact count, generic chop ranking, mandatory strongBSU, and deleting all separated groups do not implement the author logic. Controls disprove these shortcuts."],
        "counterfactual_rejected": {
            "hypothesis": "Require inflection, native PN, own-origin reaction, or independent held-limit for every working level.",
            "uses_new_numeric_threshold": False, "working_prices_it_would_remove": would_remove,
            "reason_not_applied": "It also removes accepted group/mirror levels, including71805.2 and104203.9. A single strong origin is not universally required.",
            "selection_replayed": False, "mechanical_boolean_counterfactual_only": True},
        "causal_observer": {"target": target, "observation_count_all687": len(observations),
            "code": "episode_boundary_observations.py", "exclusive_ownership_claimed": False,
            "score_or_algorithm_changed": False},
        "primary_KB": [
            {"path": source_paths[9].relative_to(ROOT).as_posix(), "lines": [51, 57], "supports": "A level may stop a fall and hold through accumulation; a successful return confirms existence."},
            {"path": source_paths[9].relative_to(ROOT).as_posix(), "lines": [93, 101, 109], "supports": "An impulse while crossing a level can confirm that crossed boundary; it should not automatically be assigned to an unrelated earlier wick."},
            {"path": source_paths[9].relative_to(ROOT).as_posix(), "lines": [341, 349, 357, 363, 369, 375], "supports": "Local interior lines differ from boundaries that changed the balance of forces; ordinary local entries can stop frequently."},
            {"path": source_paths[9].relative_to(ROOT).as_posix(), "lines": [399], "supports": "Local trading can be conditional rather than a universal ban; current author114710 permission remains a separate limited label."}],
        "next_step": {
            "concrete_native_code_surface": ["engine/late_contact_attribution.py:prepare/adjust", "engine/native_boundary_priority.py:compare", "engine/level_selection.py:ordinary_departures"],
            "implementation_order": [
                "Use the read-only observer to identify the earliest materially used later crossing within an existing native episode, retaining physical contact and reaction availability clocks separately.",
                "For each proposed boundary, reproduce its proof from a closed prefix ending before that crossing; proof that appears after the contact is not backdated to the contact.",
                "Add a separately proven structural transition relation for causality. Do not substitute a larger own score, unconditional PN priority, or source rejection identity for this proof.",
                "Partition only causally justified native expansion, then recompute native origin/group eligibility. Keep independent own scores and contacts byte-identical.",
                "Replay all687 and required source/group gates, plus the listed controls and114710 conditional role. Reconcile any later support before a final working rejection."],
            "requires_new_author_question_for_J0242": False,
            "current_quality_fix_complete": False},
        "engine_selection_runs": 0, "new_PN_runs": 0, "closed_prefix_score_runs": 2,
        "runtime_or_active_changed": False, "elapsed_seconds": time.perf_counter() - started,
    }
    save("report.json", report)
    print(json.dumps({"all_checks_passed": report["all_checks_passed"], "checks": len(checks),
        "failed": [key for key, value in checks.items() if not value], "observations": len(observations),
        "target": target, "rejected_shortcut_collateral": would_remove}, ensure_ascii=False))
    return 0 if report["all_checks_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
