"""Bounded saved-profile attribution review. No PN, discovery or selection."""
import hashlib
import importlib.util
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p / "AGENTS.md").is_file())
HASHES = {}


def bind(path):
    path = path.resolve()
    HASHES[path.relative_to(ROOT).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return path


def read(path):
    return json.loads(bind(path).read_text(encoding="utf-8"))


def module(path, name):
    spec = importlib.util.spec_from_file_location(name, bind(path))
    obj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj


def load_structure(base):
    sys.path[:0] = [str(ROOT), str(T / "level_chop_context_20261014"),
                    str(T / "level_causal_lineage_20261014")]
    name = "_breakout_observation_candidate"
    spec = importlib.util.spec_from_file_location(
        name, base / "candidate/__init__.py", submodule_search_locations=[str(base / "candidate")])
    package = importlib.util.module_from_spec(spec)
    sys.modules[name] = package
    spec.loader.exec_module(package)
    structure = __import__(name + ".engine.level_structure", fromlist=["level_structure"])
    for path in (base / "candidate/author_scale.py", base / "candidate/pn.py",
                 T / "level_chop_context_20261014/chop_context.py",
                 ROOT / "knowledge_bot/scenario_author_atr.py",
                 ROOT / "knowledge_bot/scenario_author_piercing.py"):
        bind(path)
    return structure


def full_prefix_geometry(structure, bars, objects, atrs, raw, history, example, proximity):
    """Current quotes, all prior OHLC; no author price/date or PN recomputation."""
    i = example["contact_index"]
    direction = 1 if example["contact_kind"] == "L" else -1
    prefix, prefix_atrs = objects[:i + 1], atrs[:i + 1]
    known_events = [e for e in history["full_history_resolution"]["events"]
                    if e["known_index"] <= i and e["origin_known_index"] <= i]
    constraints = sorted({(s["timestamp"], s["kind"], s["price"])
                          for e in known_events for s in e["suppressed_contacts"] if s["index"] <= i})
    retained = [o for o in history["full_history_resolution"]["retained_origins"] if o["known_index"] <= i]
    params = structure.StructureParams(
        automatic_origin_exclusions=tuple(constraints), automatic_origin_events=tuple(known_events),
        independent_confirmed_PN_origins=tuple(retained))
    rows, registry = [], []
    quotes = [r for r in raw if direction * (r["price"] - example["price"]) > 0
              and abs(r["price"] - bars[i]["close"]) / example["contact"]["atr"] <= proximity]
    for row in quotes:
        price = row["price"]
        contacts = []
        for j, bar in enumerate(prefix):
            if not prefix_atrs[j]:
                continue
            for kind, wick in (("H", bar.high), ("L", bar.low)):
                # Broad performance prefilter contains both existing near-contact gates.
                if abs(wick - price) > max(params.touch_atr * prefix_atrs[j],
                                          params.confirmed_near_price_fraction * price):
                    continue
                result = structure.confirming_contact(prefix, j, price, kind, params, prefix_atrs)
                if result is not None:
                    contacts.append({"index": j, "kind": kind, "price": wick, **result})
        mirrors = []
        for first in contacts:
            for second in contacts:
                if first["kind"] == second["kind"] or first["index"] >= second["index"] or i in (first["index"], second["index"]):
                    continue
                crosses = [j for j in range(first["index"] + 1, second["index"])
                           if (bars[j]["close"] > price if first["kind"] == "H" else bars[j]["close"] < price)]
                if crosses:
                    known = max(first["known_index"], second["known_index"], crosses[0])
                    mirrors.append({"indices": [first["index"], second["index"]], "known_index": known,
                                    "contacts": [first, second], "close_cross_index": crosses[0]})
        mirrors.sort(key=lambda m: (m["known_index"], m["indices"]))
        proof = mirrors[0] if mirrors else None
        origin = row["bsu_index"] + 152
        foreign = [
            {"endpoint_index": s["index"], "kind": s["kind"], "endpoint_price": s["price"],
             "role": e["role"], "known_index": e["known_index"],
             "parent_index": e["origin_index"], "parent_kind": e["origin_kind"],
             "parent_price": e["origin_price"], "parent_known_index": e["origin_known_index"],
             "not_an_author_negative_label": True}
            for e in known_events for s in e["suppressed_contacts"]
            if s["index"] <= i and prefix_atrs[s["index"]]
            and abs(price - s["price"]) <= params.merge_atr * prefix_atrs[s["index"]]]
        item = {"current_quote": price, "current_origin_index": origin,
                "historical_contacts": contacts, "earliest_retained_geometric_mirror": proof,
                "retained_foreign_context_near_quote": foreign,
                "actual_historical_candidate_availability_established": False,
                "current_quote_conditioned_retrospective_geometry": True,
                "full_retained_source_events_known_by_cutoff": len(known_events)}
        rows.append(item)
        if proof:
            registry.append({"price": price, "origin_index": origin,
                "known_index": proof["known_index"], "proof_indices": proof["indices"],
                "source_field": "full_prefix_existing_confirming_contact_plus_close_cross",
                "attribution_mode": "retrospective_quote_geometry", "source_closed_count": len(bars),
                "proof": proof, "actual_historical_candidate_availability_established": False})
    return {"cutoff_index": i, "source_event_count": len(known_events),
            "source_constraint_count": len(constraints), "quotes": rows, "registry": registry}


def main():
    bind(Path(__file__))
    observer = module(OUT / "proposal/causal_breakout_observer.py", "breakout_observer")
    foundations = module(T / "causal_strength_resume_20261020/foundation_audit.py", "saved_foundations")
    read(T / "causal_strength_resume_20261020/foundation_audit.json")
    author = read(OUT / "author_reply.json")
    base = T / "contact_density_review_20261020"
    raw = read(base / "result/preselection.json")
    snapshot = read(base / "result/snapshot.json")
    history = read(base / "result/historical_PN_context.json")
    market = read(T / "full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json")
    bars = [b for b in market["bars"] if b["open_time_ms"] + 86400000 <= snapshot["as_of_ms"]]
    detector_path = bind(base / "candidate/engine/detector_prototype.py")
    detector = detector_path.read_text(encoding="utf-8")
    proximity = float(re.search(r"^BREAKOUT_CLOSE_NEAR_LEVEL_ATR = ([0-9.]+)", detector, re.M)[1])
    very_near = float(re.search(r"^BREAKOUT_CLOSE_VERY_NEAR_LEVEL_ATR = ([0-9.]+)", detector, re.M)[1])
    discovery = bind(base / "candidate/engine/level_discovery.py").read_text(encoding="utf-8")
    minimum = float(re.search(r"working_min_reaction_atr: float = ([0-9.]+)", discovery)[1])
    bind(base / "candidate/engine/level_selection.py")
    bind(base / "candidate/engine/level_structure.py")
    structure = load_structure(base)
    objects = [SimpleNamespace(open_time=b["open_time_ms"], open=b["open"], high=b["high"],
                               low=b["low"], close=b["close"]) for b in bars]
    atrs = structure.atr_series(objects, 14)
    by_raw = {(r["price"], r["bsu_time"]): r for r in raw}
    records = snapshot["selection_audit"]
    offsets = {r["bsu_index"] - by_raw[r["price"], r["bsu_time"]]["bsu_index"] for r in records}
    assert offsets == {152}
    offset = offsets.pop()
    registry = []
    for record in records:
        original = by_raw[record["price"], record["bsu_time"]]
        proofs, ignored = foundations.proof_inventory(record, original, offset, bars)
        assert not ignored
        for proof in proofs:
            # A proof of some earlier pair at this later exact quote is not
            # availability of the later-origin boundary. Keep the origin clock.
            registry.append({
                "price": record["price"], "origin_index": record["bsu_index"],
                "origin_time": record["bsu_time"],
                "known_index": max(record["bsu_index"], proof["known_index"]),
                "proof_known_index": proof["known_index"], "proof_indices": proof["indices"],
                "source_field": proof["source_field"], "proof_kind": proof["kind"],
                "registry_scope": "retained native proof, candidate-conditioned current pool",
                "actual_earliest_discovery_established": False,
            })
    observations = []
    for record in records:
        original = by_raw[record["price"], record["bsu_time"]]
        events = foundations.ordinary_events(original, offset)
        for episode in record.get("reaction_episodes", []):
            best = episode["best"]
            i, kind = best["index"], best["kind"]
            event = next((e for e in events if e["index"] == i and e["kind"] == kind), None)
            if event is None:
                event = {"index": i, "kind": kind, "atr": atrs[i],
                         "identity_source": "saved_final_episode_only_missing_from_raw_structure",
                         "ordinary_contact_reconstructed": False}
            else:
                assert math.isclose(event["atr"], atrs[i], abs_tol=1e-8)
            nearby = observer.observe_next_close_cross(
                bars, i, kind, record["price"], event["atr"], registry, proximity)
            observations.append({
                "price": record["price"], "origin_index": record["bsu_index"],
                "decision": record["decision"], "contact_index": i, "contact_kind": kind,
                "contact_open": bars[i]["open_time"], "contact": event,
                "saved_episode": episode,
                "partition": observer.departure_partition(
                    bars, i, best["known_index"], kind, record["price"], event["atr"]),
                "eligible_boundary_observations": [o for o in nearby if o["eligible_for_attribution_review"]],
                "nearby_refusals": [o for o in nearby if not o["eligible_for_attribution_review"]],
            })
    examples = [next(o for o in observations if o["price"] == price and o["contact_index"] == i)
                for price, i in ((83774.3, 180), (95700.1, 197))]
    retrospective = []
    for example in examples:
        geometry = full_prefix_geometry(structure, bars, objects, atrs, raw, history, example, proximity)
        found = observer.observe_next_close_cross(
            bars, example["contact_index"], example["contact_kind"], example["price"],
            example["contact"]["atr"], geometry["registry"], proximity)
        geometry["breakout_observations"] = found
        geometry["conditional_path_partitions"] = [
            {"boundary_price": o["boundary"]["price"],
             "partition": observer.breakout_path_partition(
                 bars, example["contact_index"], example["saved_episode"]["best"]["known_index"],
                 example["contact_kind"], example["price"], example["contact"]["atr"], o)}
            for o in found if o["eligible_for_attribution_review"]]
        retrospective.append(geometry)

    # Historical PN nodes are recorded for coverage only. A retained subset
    # explicitly has no strength/selection vote; it is not an automatic winner.
    historical_near = []
    for example in examples:
        i = example["contact_index"]
        atr = example["contact"]["atr"]
        near = []
        for node in history["full_history_resolution"]["retained_origins"]:
            distance = abs(node["price"] - bars[i]["close"]) / atr
            if distance <= proximity:
                near.append({
                    "price": node["price"], "origin_index": node["index"], "kind": node["kind"],
                    "known_index": node["known_index"], "known_by_contact_close": node["known_index"] <= i,
                    "distance_close_atr": distance,
                    "contact_close_already_above_price": bars[i]["close"] > node["price"],
                    "node_id": node["lineage_node_id"], "evidence": node["evidence"],
                    "used_as_strength_boundary": False,
                })
        historical_near.append({"reviewed_price": example["price"], "contact_index": i, "near_nodes": near})

    # Small causal and H/L tests of the observer, not fabricated market results.
    fixture = [{"close": 100.0}, {"close": 109.0}, {"close": 113.0}, {"close": 115.0}]
    boundary = {"price": 110.0, "origin_index": 0, "known_index": 0, "proof_indices": [0],
                "source_field": "synthetic_independent_proof"}
    def eligible(result):
        return any(x["eligible_for_attribution_review"] for x in result)
    pos = observer.observe_next_close_cross(fixture, 1, "L", 100.0, 10.0, [boundary], proximity)
    mirrored = [{"close": 220.0 - b["close"]} for b in fixture]
    sym = observer.observe_next_close_cross(mirrored, 1, "H", 120.0, 10.0, [boundary], proximity)
    future = {**boundary, "known_index": 2}
    circular = {**boundary, "known_index": 1, "proof_indices": [0, 1]}
    late_origin = {**boundary, "origin_index": 2, "known_index": 2}
    checks = {
        "598_raw_and_audit": len(raw) == len(records) == 598,
        "701_closed_source_bars": len(bars) == snapshot["closed_D1_count"] == 701,
        "same_global_local_offset_152": offset == 152,
        "all_359_saved_episodes_observed": len(observations) == 359,
        "all_partition_arithmetic_closes": all(abs(o["partition"]["identity_error"]) < 1e-8 for o in observations),
        "existing_proximity_and_reaction_parameters_not_changed": proximity == .5 and very_near == .1 and minimum == 2,
        "independent_known_boundary_can_be_observed": eligible(pos),
        "high_low_reflection_equivalent": eligible(pos) == eligible(sym)
            and pos[0]["distance_close_to_boundary_atr"] == sym[0]["distance_close_to_boundary_atr"],
        "future_boundary_refused": not eligible(observer.observe_next_close_cross(
            fixture, 1, "L", 100, 10, [future], proximity)),
        "same_contact_boundary_proof_refused": not eligible(observer.observe_next_close_cross(
            fixture, 1, "L", 100, 10, [circular], proximity)),
        "later_quote_origin_not_backdated": not eligible(observer.observe_next_close_cross(
            fixture, 1, "L", 100, 10, [late_origin], proximity)),
        "unknown_next_bar_refused": observer.observe_next_close_cross(
            fixture[:2], 1, "L", 100, 10, [boundary], proximity) == [],
        "Apr20_contact_close_displacement_below_existing_2ATR": examples[0]["partition"]["contact_close_displacement_atr"] < minimum,
        "May7_contact_close_displacement_below_existing_2ATR": examples[1]["partition"]["contact_close_displacement_atr"] < minimum,
        "Apr21_only_subtraction_still_above_existing_2ATR": examples[0]["partition"][
            "net_displacement_minus_only_first_next_positive_step_atr"] > minimum,
        "Apr20_retrospective_boundary_has_prior_ordinary_pair": any(
            q["current_quote"] == 85211.1
            and q["earliest_retained_geometric_mirror"]["indices"] == [129, 137]
            and q["earliest_retained_geometric_mirror"]["known_index"] == 137
            for q in retrospective[0]["quotes"] if q["earliest_retained_geometric_mirror"]),
        "full_prefix_contact_clocks_do_not_use_future": all(
            c["known_index"] <= g["cutoff_index"] for g in retrospective
            for q in g["quotes"] for c in q["historical_contacts"]),
        "nine_saved_final_contacts_missing_raw_are_explicit": sum(
            o["contact"].get("ordinary_contact_reconstructed") is False for o in observations) == 9,
        "all_source_hashes_current": all(hashlib.sha256((ROOT / p).read_bytes()).hexdigest() == h for p, h in HASHES.items()),
    }
    eligible_obs = [o for o in observations if o["eligible_boundary_observations"]]
    report = {
        "schema": "breakout_vs_wick_strength_mechanism_review_v1",
        "scope": {
            "BASE": base.relative_to(ROOT).as_posix(),
            "read_only_saved_profiles": True, "all_indices_global_except_explicit_local": True,
            "ordinary_departures_recomputed": False, "selection_replayed": False,
            "PN_or_discovery_run": False, "candidate_state_or_labels_changed": False,
            "manual_prices_enter_observer": False, "author_answer_only_labels_review_examples": True,
            "actual_earliest_boundary_discovery_not_established": True,
        },
        "author_source": {"path": (OUT / "author_reply.json").relative_to(ROOT).as_posix(),
                          "interpretation": author["interpretation"]["general_distinction"]},
        "existing_helpers": {
            "ordinary_departures": "Credits displacement from the wick-level price across later closes; LP positive gains are already removed symmetrically from displacement/path. There is no separate other-boundary breakout attribution.",
            "stopping_contexts": "The rejection tail establishes local stopping context; it does not identify which boundary causes subsequent expansion.",
            "detect_breakout_preconditions": {"close_near_level_ATR": proximity, "close_very_near_ATR": very_near,
                "scope_warning": "These are existing setup heuristics. Applying them to attribution is a new engineering interpretation, not an author-specified strength threshold."},
            "attach_channels": "A saved channel has an explicit known_time including both origin and qualification clocks. A later current channel cannot be backdated.",
            "historical_boundary_confirmation": "Existing wider-context helper requires an earlier extreme reversal and opposite ordinary confirmation; arbitrary close-by wicks do not satisfy it.",
        },
        "proposed_observation_contract": [
            "Keep the original H/L contact, tail and native ordinary/LP/chop roles.",
            "A separate boundary must have an explicit independent proof known by contact close and an already observed origin quote. Do not borrow a later selected origin or a future qualification.",
            "Use the existing close-near measure and an actual next-close crossing in the departure direction; apply symmetrically to H/short and L/long.",
            "Do not count the same post-boundary expansion automatically as lower-wick reaction. If a consumer is later justified, partition both displacement and path, including continuation; preserve the pre-breakout segment.",
            "Missing causal boundary coverage is unknown. It must not become a blanket lower-wick veto or permission to use a manual target as an input.",
        ],
        "findings": [
            "The retained known-origin registry produces 153 potential observations among 359 saved episodes, but neither target. This broad count is not a causal assignment, a selection result or permission to remove all those gains.",
            "The bounded full-prefix scan uses every current quote in the existing close-proximity zone, not an author-price lookup. For April20 it finds current85211.1 through ordinary February28H and March8L contacts with an intervening close cross, known by March8 close. The current November origin is not backdated.",
            "At current85211.1 March16H is a retained foreign LP endpoint and April18H a retained foreign chop endpoint of85007.7. Those current engine exclusions are recorded, not converted to new author negatives; the independent earlier ordinary pair remains available.",
            "Conditionally cutting expansion beyond85211.1 leaves0.7686052981ATR of movement from83774.3, preserving the pre-boundary segment. It does not merely subtract April21: April22 continuation is also separated.",
            "For May7 the nearby97963.2 quote has four earlier ordinary H contacts, but this bounded mirror-proof contract supplies no opposite-side mirror or saved held proof. No alternate May upper level or new strength threshold is invented.",
            "Nine saved final episode contacts are absent from their raw structure rows; their partition uses the same author ATR directly and is explicitly marked saved-final-only. No ordinary contact is reconstructed or silently discarded.",
        ],
        "two_cases": examples,
        "historical_PN_subset_coverage_only": historical_near,
        "full_prefix_retrospective_quote_geometry_for_target_cases": retrospective,
        "all_saved_episode_observation": {
            "records": len(records), "episodes": len(observations), "registry_proofs": len(registry),
            "eligible_episode_count": len(eligible_obs),
            "eligible_kept_episode_count": sum(o["decision"] == "kept" for o in eligible_obs),
            "eligible_episodes": [
                {"price": o["price"], "origin_index": o["origin_index"], "contact_index": o["contact_index"],
                 "contact_kind": o["contact_kind"], "decision": o["decision"],
                 "boundaries": o["eligible_boundary_observations"]} for o in eligible_obs],
            "all_episode_partition_summary": [
                {"price": o["price"], "origin_index": o["origin_index"], "contact_index": o["contact_index"],
                 "decision": o["decision"], "partition": o["partition"],
                 "eligible_boundary_count": len(o["eligible_boundary_observations"])} for o in observations],
        },
        "decision": {
            "ready_strength_consumer": False, "selection_improvement_claimed": False,
            "candidate_promotion_allowed": False, "implemented_helper_is_observation_only": True,
            "target_case_causal_native_boundary_found": {
                str(o["price"]): bool(o["eligible_boundary_observations"]) for o in examples},
            "target_case_retrospective_quote_boundary_found": {
                str(e["price"]): any(o["eligible_for_attribution_review"] for o in g["breakout_observations"])
                for e, g in zip(examples, retrospective)},
            "remaining_requirement": "April has an independent retrospective boundary geometry for a bounded consumer experiment; compare the full changed set before authorizing any score change. May still needs a source-grounded non-mirror boundary proof contract. The current retained profiles alone are not a complete historical boundary registry.",
            "do_not_infer": "The observer's strict next-close-cross is a bounded sufficient observation, not a complete definition of breakout or a new universal rejection law.",
        },
        "checks": checks, "all_checks_passed": all(checks.values()), "source_hashes": HASHES,
    }
    (OUT / "mechanism_review.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"all_checks_passed": report["all_checks_passed"], "checks": len(checks),
                      "failed": [k for k, v in checks.items() if not v],
                      "eligible_episodes": len(eligible_obs),
                      "target_found": report["decision"]["target_case_causal_native_boundary_found"],
                      "bindings": len(HASHES)}, ensure_ascii=False))
    assert report["all_checks_passed"]


if __name__ == "__main__":
    main()
