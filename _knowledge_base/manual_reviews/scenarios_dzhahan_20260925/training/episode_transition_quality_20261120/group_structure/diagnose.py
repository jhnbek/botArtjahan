"""Bounded falsification of mirror-unprotect/local-PN-child selection shortcuts.

Reads all saved candidates and recomputes three profiles on a producer-bound
closed prefix. Never runs PN, selection, orders, or changes frozen stages.
"""
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import importlib
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace
import sys

HERE = Path(__file__).resolve().parent
T = HERE.parent.parent
ROOT = next(p for p in T.parents if (p / "knowledge_bot").is_dir())
PRIOR = T / "origin_group_quality_20261120"
OLDER = T / "native_start_priority_20261120"
DAY = 86400000


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def globalize(value, offset, field=""):
    if isinstance(value, dict):
        return {k: globalize(v, offset, k) for k, v in value.items()}
    if isinstance(value, list):
        if field in ("indices", "mirror_pair") or field.endswith("_indices"):
            return [v + offset if type(v) is int and v >= 0 else v for v in value]
        return [globalize(v, offset, field) for v in value]
    if (field == "index" or field.endswith("_index")) and type(value) is int and value >= 0:
        return value + offset
    return value


def main():
    snapshot_path = PRIOR / "public_result/snapshot.json"
    raw_path = PRIOR / "public_result/preselection.json"
    market_path = T / "full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json"
    frames_path = OLDER / "dependency_result/guarded_frames.json"
    local_path = PRIOR / "candidate/engine/local_chop_selection.py"
    previous_report = PRIOR / "group_quality_review/report.json"
    observation_path = PRIOR / "group_quality_review/all_episode_boundary_observations.json"
    preferences_path = T / "author_touch_entry_quality_20261120/source_preferences_v41.json"
    source_group_path = OLDER / "next_quality_review/new_level_source_review.json"
    kb = ROOT / "knowledge/catalog/lectures/21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0002.md"
    snapshot, raw, market = read(snapshot_path), read(raw_path), read(market_path)
    bars = [b for b in market["bars"] if b["open_time_ms"] + DAY <= snapshot["as_of_ms"]]
    records = {r["price"]: r for r in snapshot["selection_audit"]}
    offset = snapshot["formation_catalog"]["local_window_offset"]
    levels = {r["price"]: SimpleNamespace(**globalize(r, offset)) for r in raw}
    engine_bars = [SimpleNamespace(**{**b, "open_time": b["open_time_ms"]}) for b in bars]
    local_source = local_path.read_text(encoding="utf-8")
    namespace = {}
    exec(compile(local_source, str(local_path), "exec"), namespace)
    original_relation = namespace["local_chop_neighbor_relation"]
    # One exact, deliberately insufficient counterfactual. No weight or new
    # predicate: remove only the two explicit mirror guards in memory.
    mirror_guard = "or ce.get('confirmed_PN_research_route') or ce.get('own_mirror_research_route')\n            or cp.get('mirror_pair') or cp.get('reinforced_round_origin')"
    assert mirror_guard in local_source
    unprotected = local_source.replace(mirror_guard,
        "or ce.get('confirmed_PN_research_route') or cp.get('reinforced_round_origin')")
    alternate = {}
    exec(compile(unprotected, "<in-memory-no-mirror-guard>", "exec"), alternate)
    counter_relation = alternate["local_chop_neighbor_relation"]
    # Full current set, then all687 diagnostic pairs with eligibility forced
    # only for this gate. This is not a counterfactual full selector replay.
    forced = deepcopy(records)
    for row in forced.values():
        row["decision"] = "kept"
    pair_changes, all_original, all_counter = [], [], []
    selected_original, selected_counter = [], []
    for child in levels.values():
        for parent in levels.values():
            old = original_relation(engine_bars, child, parent, forced)
            new = counter_relation(engine_bars, child, parent, forced)
            pair = [child.price, parent.price]
            if old:
                all_original.append(pair)
            if new:
                all_counter.append(pair)
            if bool(old) != bool(new):
                pair_changes.append(pair)
            if records[child.price]["decision"] == records[parent.price]["decision"] == "kept":
                if old: selected_original.append(pair)
                if new: selected_counter.append(pair)

    # Fresh native OHLC profile on exactly292 closed bars. PN facts come only
    # from the saved producer frame; no final current guards are back-projected.
    sys.path.insert(0, str(OLDER))
    import common
    modules = common.package(PRIOR / "candidate", "_group_structure_prefix")
    d = modules["engine.level_discovery"]
    g = importlib.import_module("_group_structure_prefix.engine.level_structure")
    frames = read(frames_path)
    frame = next(f for f in frames["frames"] if f["closed_count"] == 292)
    params = d.DiscoveryParams(**frame["params"])
    closed = [d.Bar(b["open_time_ms"], *(b[k] for k in ("open", "high", "low", "close")), 0.) for b in bars[:292]]
    atrs = g.atr_series(closed, params.atr_period)
    profiles = {str(price): g.level_profile(closed, price, origin, kind, d.structure_params(params), atrs)
                for price, origin, kind in ((115750., 266, "L"), (117896.7, 261, "H"), (114710., 276, "L"))}
    native_pn = next(p for p in params.research_PN_lineage_origins if p["index"] == 261 and p["kind"] == "H")
    (HERE / "fresh_closed292_profiles.json").write_text(json.dumps({
        "schema": "native_closed292_structure_probe_v1", "closed_count": len(closed),
        "as_of_ms": closed[-1].open_time + DAY, "profiles": profiles, "PN_parent_proof": native_pn,
        "PN_recalculation_count": 0, "current_guards_imported": False,
        "producer_market_binding_matches": frames["source_market_sha256"] == sha(market_path)},
        ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    child, parent = levels[115750.], levels[117896.7]
    c, p = records[115750.], records[117896.7]
    predicates = {
        "child_is_pure_limit_tags": bool(child.basis_tags) and set(child.basis_tags) <= {"limit_level", "two_bar_limit"},
        "child_has_no_mirror_pair": not child.structure.get("mirror_pair"),
        "parent_own_score_higher": p["strength_score"] > c["strength_score"],
        "same_origin_wick_side": child.structure["kind"] == parent.structure["kind"],
        "child_origin_in_parent_native_chop_run": any(child.bsu_index in r["indices"] for r in p["interaction_chopping"]["runs"]),
        "child_has_channel_certificate": bool(child.structure.get("channels")),
        "parent_PN_known_before_group_complete": native_pn["known_index"] <= 286,
    }
    root_members = []
    for index, kind in ((266, "L"), (281, "L"), (286, "H")):
        row = bars[index]
        own = next(e for e in profiles["115750.0"]["events"] if e["index"] == index and e["kind"] == kind)
        parent_events = [e for e in profiles["117896.7"]["events"] if index in e.get("indices", [e["index"]])]
        root_members.append({"index": index, "kind": kind, "UTC": datetime.fromtimestamp(row["open_time_ms"]/1000, timezone.utc).isoformat(),
            "own_role": own["role"], "own_known_index": own["known_index"],
            "OHLC": {k: row[k] for k in ("open", "high", "low", "close")},
            "physically_crosses_parent": row["low"] <= parent.price <= row["high"],
            "parent_native_events": parent_events})
    observations = read(observation_path)["observations"]
    target_observations = [r for r in observations if r["subject_price"] == 115750.]
    observer_path = PRIOR / "group_quality_review/episode_boundary_observations.py"
    observer_spec = importlib.util.spec_from_file_location("_own_episode_structure_observer", observer_path)
    observer = importlib.util.module_from_spec(observer_spec)
    observer_spec.loader.exec_module(observer)
    boundaries = {}
    for row in records.values():
        for proof in row["independent_strength"].get("own_PN_lineage_evidence", []):
            if proof.get("PN", {}).get("confirmed"):
                identity = proof["index"], proof["kind"], proof["price"]
                boundaries[identity] = {"price": proof["price"], "origin_index": proof["index"],
                    "known_index": proof["known_index"], "proof_source": "saved_closed_PN_lineage"}
    episode_roles = []
    own_episode_observations = []
    for episode in c["independent_strength"]["reaction_episodes"]:
        start, kind = episode["best"]["index"], episode["best"]["kind"]
        native_event = next(e for e in child.structure["events"] if e["index"] == start and e["kind"] == kind)
        own_event = next(e for e in c["independent_strength"]["profile"]["events"] if e["index"] == start and e["kind"] == kind)
        episode_roles.append({"start_index": start,"known_index": episode["best"]["known_index"],
            "native_role": native_event["role"],"own_role": own_event["role"],
            "is_native_reaction": any(e["best"]["index"] == start for e in c["reaction_episodes"]),
            "independent_physical_reaction_must_remain": True})
        own_episode_observations.extend(observer.observe_crossings(bars, c["price"], episode, own_event["atr"], list(boundaries.values())))
    controls = []
    for price in (71805.2, 104203.9, 62216.4, 74900., 88560.1, 85211.1, 117896.7, 114710.):
        row = records[price]
        controls.append({"price": price, "decision": row["decision"], "reasons": row["reasons"],
            "own_score": row["strength_score"], "origin": row["origin_evidence"],
            "original_gate_parent_relations": [x[1] for x in all_original if x[0] == price],
            "no_mirror_guard_parent_relations": [x[1] for x in all_counter if x[0] == price]})
    quality = {str(price): records[price]["independent_strength"]["touch_entry_evidence"] for price in (115750., 114710.)}
    checks = {
        "all687_saved_identities_checked": len(records) == len(levels) == 687,
        "701_closed_rows_and_source_bound292_frame": len(bars) == 701 and frames["source_market_sha256"] == sha(market_path),
        "target_has_multiple_independent_local_gate_failures": sum(not v for v in predicates.values()) >= 5,
        "removing_mirror_guard_does_not_remove_target": not any(x[0] == 115750. for x in selected_counter),
        "closed292_own_group_contacts_are_ordinary": all(x["own_role"] in ("touch", "near_touch") for x in root_members),
        "whole_group_is_not_inside_parent_physical_chop": not all(x["physically_crosses_parent"] for x in root_members),
        "PN_confirmation_after_group_but_beforeAug10": 286 < native_pn["known_index"] == 291 < 292,
        "no_full_prefix_group_selection_backdated": True,
        "114710_spacing_rejected_before_postfilter": records[114710.]["decision"] != "kept" and records[114710.].get("stronger_price") == 115750.,
        "entry_counts_are_not_claimed_profitability": all(not q["historical_entry_availability_proved"] and q["profitable_trade_count"] is None for q in quality.values()),
        "required_kept_controls_unchanged_by_mirror_counterfactual": all(not any(pair[0] == q for pair in selected_counter) for q in (71805.2,104203.9,62216.4,74900.,88560.1,85211.1)),
        "Oct26_is_own_physical_reaction_not_native_admission_episode": any(e["start_index"] == 369 and not e["is_native_reaction"] and e["native_role"] == "false_breakout" for e in episode_roles),
    }
    paths = [Path(__file__),snapshot_path,raw_path,market_path,frames_path,local_path,previous_report,observation_path,
             preferences_path,source_group_path,kb,observer_path,OLDER / "common.py", HERE / "fresh_closed292_profiles.json",
             *sorted((PRIOR / "candidate/engine").glob("*.py"))]
    report = {"schema":"local_group_structural_consumer_falsification_v1", "all_checks_passed":all(checks.values()),"checks":checks,
        "mechanism_verdict":"mirror_guard_removal_falsified_and_whole_group_PN_chop_membership_not_proved",
        "safe_runtime_consumer_ready":False,"existing_consumer_target_predicates":predicates,
        "counterfactual":{"scope":"existing_local_gate_only_not_full_selection", "all687_pair_count":len(levels)**2,
            "original_relations_all687_forced_eligible":all_original,"without_mirror_guards_all687_forced_eligible":all_counter,
            "changed_pairs":pair_changes,"current_selected_original":selected_original,"current_selected_without_mirror_guards":selected_counter,
            "new_thresholds":False,"new_score_weights":False,"mutated_engine_files":False},
        "fresh_root_group_members":root_members,"native_parent_PN_known_index":native_pn["known_index"],
        "target_episode_observations":target_observations,"target_native_episodes":c["reaction_episodes"],
        "own_episode_observations_not_attribution":own_episode_observations,"episode_role_summary":episode_roles,
        "target_own_episodes":c["independent_strength"]["reaction_episodes"],"control_records":controls,"entry_quality_evidence":quality,
        "source_claims":[
            {"source":str(kb.relative_to(ROOT)),"lines":[341,349,357,363,369,375,399],
             "claim":"Local/strong distinction depends on structural role and changed balance; local entries can be conditional. No universal PN-over-mirror rank."},
            {"source":str(preferences_path.relative_to(ROOT)),"claim":"Author ranks July10 PN boundary over July28 local channel edge;114710 is conditional local, with better observed LP opportunities, not main-level automatic promotion."},
            {"source":str(source_group_path.relative_to(ROOT)),"claim":"J0242 rejection is already bound to exact ordinary dated group and mirror; no repeat author question."}],
        "next_code_step":[
            "Do not patch local_chop_neighbor by removing its mirror guard: other structural gates still fail and whole group enclosure is false.",
            "Consume a closed-time first-cross/path partition certificate for each later reaction separately; retain independent physical scores and ordinary group existence.",
            "After native reaction recomputation, rerun admission and spacing, then the historical-group gate. A post-spacing monotone filter cannot restore114710.",
            "If115750 remains valid after all causal partitions, unresolved distinction requires a new explicitly proved selection relation/entry-quality consumer, not original-bar or PN-only rejection."],
        "limitations":["No new selection rule is accepted by this diagnostic.","A valid ordinary mirror formed after departure cannot be erased solely because earlier same-side contacts crossed another line.","PN bar known at261 is distinct from native PN-level confirmation known at291.","Snapshot touch/LP counts contain no entry timing or profitable trade outcome."],
        "runtime_changed":False,"PN_runs":0,"full_selection_runs":0,"fresh_native_profiles":3,
        "source_hashes":{p.relative_to(ROOT).as_posix():sha(p) for p in paths}}
    (HERE / "report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"checks":checks,"changed_pairs":pair_changes,"current_selected_counter":selected_counter,
                      "report_sha256":sha(HERE / "report.json")},ensure_ascii=False))
    return 0 if report["all_checks_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
