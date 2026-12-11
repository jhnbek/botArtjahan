"""Read-only100688 attribution and historical LP-only reanchoring diagnosis.

No new selector, PN graph, native discovery, threshold or candidate mutation.
The named prices identify review cases; no detector uses them.
"""
import hashlib
import json
import math
from pathlib import Path

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p / "knowledge_bot").is_dir())
BASE = T / "contact_density_review_20261020"
BINDINGS = {}


def bind(path):
    path = path.resolve()
    BINDINGS[path.relative_to(ROOT).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return path


def read(path):
    return json.loads(bind(path).read_text(encoding="utf-8-sig"))


def pick(rows, price):
    found = [r for r in rows if r["price"] == price]
    assert len(found) == 1
    return found[0]


def parts(record, raw):
    profile = raw["structure"]
    result = {
        "top_two_reaction_quality": sum(sorted([e["best"]["quality"] for e in record["reaction_episodes"]], reverse=True)[:2]),
        "episode_count": .4 * min(len(record["reaction_episodes"]), 4),
        "precise_contact_count": .35 * min(profile["precise_contact_count"], 4),
        "mirror": 1.0 if profile.get("mirror_pair") else 0,
        "clean_limit": 1.0 if profile.get("clean_limit_group") else 0,
        "round_origin": 1.0 if profile.get("reinforced_round_origin") else 0,
        "inflection": 4.0 if record["confirmed_inflection"] else 0,
        "round_price": .5 if profile.get("round_price_context") else 0,
        "higher_timeframe": 1.0 if raw["higher_timeframe_confirmed"] else 0,
        "origin_evidence_bonus": record["origin_evidence"]["strength_bonus"],
        "type_confluence_bonus": record["type_confluence"]["strength_bonus"],
        "existing_interaction_chop_penalty": -4.0 * record["interaction_chopping"]["fraction"],
    }
    return {"components": result, "sum": max(0, sum(result.values())), "saved": record["strength_score"]}


def main():
    bind(Path(__file__))
    snapshot = read(BASE / "result/snapshot.json")
    raw = read(BASE / "result/preselection.json")
    history = read(BASE / "result/historical_PN_context.json")
    prefs = read(BASE / "source_preferences_v21.json")
    answer = read(BASE / "author_100688_exclusion.json")
    trial = read(T / "collateral_level_review_20261019/proposal/no_foreign_chop_audit_global.json")
    old_report = read(T / "collateral_level_review_20261019/proposal/no_foreign_chop_ablation.json")
    source_report = read(T / "collateral_level_review_20261019/source_review.json")
    old_mechanism = read(T / "collateral_level_review_20261019/mechanism_review.json")
    market = read(T / "full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json")
    oldprefs = read(T / "author_reaction_priority_20261016/source_preferences_v13.json")
    for path in [
        BASE / "candidate/engine/level_selection.py",
        BASE / "candidate/engine/level_evidence_strength.py",
        BASE / "candidate/engine/neighbor_spacing.py",
        BASE / "candidate/engine/held_boundary_priority.py",
        T / "confirmed_limit_strength_20261019/proposal/isolated_reaction_strength.py",
    ]:
        bind(path)
    audit = snapshot["selection_audit"]
    before, after = ({x["price"]: x for x in rows} for rows in [audit, trial])
    oldkept, trialkept = ({x["price"] for x in rows if x["decision"] == "kept"} for rows in [audit, trial])
    target, lp, rawtarget = before[100688.0], after[100688.0], pick(raw, 100688.0)
    offset = target["bsu_index"] - rawtarget["bsu_index"]
    bars = market["bars"][:snapshot["closed_D1_count"]]
    diagnostic = lp["full_history_isolated_reaction_strength"]
    own = next(e for e in target["reaction_episodes"] if e["best"]["index"] == target["bsu_index"])
    ownbody = next(x for x in target["origin_evidence"]["body_strength_evidence"] if x["index"] == target["bsu_index"])
    removed_parts = {
        "own_May12_episode_quality": own["best"]["quality"],
        "one_episode_count_term": .4,
        "own_May12_body_strength": ownbody["weight"],
        "own_May12_arrival_strength": 0.0,
    }
    ordinary = [e for e in rawtarget["structure"]["events"] if e.get("confirms_level")]
    role_events = [
        e for e in history["full_history_resolution"]["events"]
        if any(c.get("index") in (202, 242) and c.get("kind") == "L" for c in e.get("suppressed_contacts", []))
    ]
    geometries = []
    for event in ordinary:
        i = event["index"] + offset
        matching = [e for e in role_events if any(c.get("index") == i and c.get("kind") == event["kind"] for c in e.get("suppressed_contacts", []))]
        geometries.append({
            "global_index": i, "kind": event["kind"], "OHLC": bars[i],
            "native_event_local_indices": event,
            "own_quote_gap_price": abs(event["price"] - target["price"]),
            "own_quote_gap_fraction": abs(event["price"] - target["price"]) / target["price"],
            "own_quote_gap_ATR": abs(event["price"] - target["price"]) / event["atr"],
            "full_foreign_events": matching,
            "foreign_parent_to_wick_ATR": [
                {"parent": e["origin_price"], "role": e["role"],
                 "distance_ATR": abs(e["origin_price"] - event["price"]) / event["atr"]}
                for e in matching
            ],
            "working_episode": [e for e in target["reaction_episodes"] if e["best"]["index"] == i],
        })
    neighbor_atr = target["neighbor_ATR_postfilter"]["author_ATR"]
    neighbors = []
    for p in [97963.2, 104203.9, 101333.0]:
        gap = abs(p - target["price"])
        neighbors.append({
            "price": p, "origin_index": before[p]["bsu_index"], "origin_time": before[p]["bsu_time"],
            "score": before[p]["strength_score"],
            "gap_price": gap, "gap_percent_by_min_price": 100 * gap / min(p, target["price"]),
            "gap_current_author_ATR": gap / neighbor_atr,
            "existing_1_5_percent_conflict": gap / min(p, target["price"]) < .015,
            "existing_1_current_ATR_conflict": gap < neighbor_atr,
            "active_decision": before[p]["decision"], "historical_LP_only_decision": after[p]["decision"],
        })
    primary = []
    for context in source_report["primary_contexts"]:
        # Read the local-between-boundaries source and both long-tail exceptions.
        if not any(word in context["supports"] for word in ["small local", "usual refusal", "30–40"]):
            continue
        path = bind(ROOT / context["path"])
        assert BINDINGS[context["path"]] == context["sha256"]
        lines = path.read_text(encoding="utf-8").splitlines()
        primary.append({
            "path": context["path"], "line_start": context["line_start"], "line_end": context["line_end"],
            "context_read": "\n".join(lines[context["line_start"] - 1:context["line_end"]]),
            "supports": context["supports"], "does_not_establish": context["does_not_establish"],
        })
    controls = []
    for p in [100688.0, 101333.0, 97963.2, 104203.9, 80092.3, 88539.9, 83774.3, 95700.1, 90025.0, 107432.6, 125849.7, 117896.7, 85211.1]:
        b, a = before[p], after[p]
        controls.append({
            "price": p, "origin_index": b["bsu_index"], "origin_time": b["bsu_time"],
            "before_decision": b["decision"], "historical_trial_decision": a["decision"],
            "before_score": b["strength_score"], "historical_trial_score": a["strength_score"],
            "historical_trial_reasons": a["reasons"], "stronger_price": a.get("stronger_price"),
            "LP_consumer_diagnostic": a.get("full_history_isolated_reaction_strength"),
        })
    old10 = []
    for pref in oldprefs["preferences"]:
        if pref.get("exact_origin_learning_eligible"):
            p, q = pref["preferred"]["reference_price"], pref["disfavored"]["reference_price"]
            old10.append({"id": pref["id"], "active_pass": p in oldkept and q not in oldkept,
                          "historical_trial_pass": p in trialkept and q not in trialkept})
    scores = {"active": parts(target, rawtarget), "historical_LP_only": parts(lp, rawtarget)}
    parent = next(x for x in source_report["historical_parent_author_scope"] if x["identity"]["price"] == 102742.4)
    checks = {
        "both_saved_audits_and_raw_have598": len(audit) == len(trial) == len(raw) == 598,
        "current25_and_historical23": len(oldkept) == 25 and len(trialkept) == 23,
        "score_components_reproduce": all(math.isclose(x["sum"], x["saved"], abs_tol=1e-10) for x in scores.values()),
        "removed_score_exactly_own_episode_count_and_body": math.isclose(sum(removed_parts.values()), target["strength_score"] - lp["strength_score"], abs_tol=1e-10),
        "only_own_May12_endpoint_masked": diagnostic["blocked_ordinary_endpoints"] == [{"index": 202, "kind": "L"}],
        "no_protection_for_matched_own_LP": diagnostic["consumer_protection"] == [],
        "June21_episode_preserved_exactly": lp["reaction_episodes"] == [e for e in target["reaction_episodes"] if e["best"]["index"] == 242],
        "May12_LP_parent_identity_and_clock": len(diagnostic["matching_full_context"]) == 1 and diagnostic["matching_full_context"][0]["source"]["origin_index"] == 58 and diagnostic["matching_full_context"][0]["source"]["origin_kind"] == "H" and diagnostic["matching_full_context"][0]["source"]["origin_known_index"] == 102 < 202,
        "LP_only_reanchors_to101333": lp.get("stronger_price") == 101333.0 and after[101333.0]["decision"] == "kept" and before[101333.0].get("stronger_price") == 100688.0,
        "stated_neighbors_outside_existing_spacing": all(not n["existing_1_5_percent_conflict"] and not n["existing_1_current_ATR_conflict"] for n in neighbors[:2]),
        "replacement_has_no_LP_strength_change": before[101333.0]["strength_score"] == after[101333.0]["strength_score"],
        "old10_and90025_preserved_in_archived_control": len(old10) == 10 and all(x["active_pass"] and x["historical_trial_pass"] for x in old10) and 90025.0 in trialkept,
        "selection_only_answer_and_no_spacing_rule": answer["working_selection"] is False and answer["foundation_existence"] is None and answer["minimum_spacing_percent_assigned"] is None and prefs["author_asset_spacing_rules"] == [],
        "inputs_still_bound": all(hashlib.sha256((ROOT / p).read_bytes()).hexdigest() == h for p, h in BINDINGS.items()),
    }
    report = {
        "schema": "100688_neighbor_and_strength_attribution_diagnosis_v1",
        "all_checks_passed": all(checks.values()), "checks": checks,
        "scope": {
            "active_BASE": BASE.relative_to(ROOT).as_posix(), "labels": "source_preferences_v21",
            "local_offset": offset, "closed_count": len(bars),
            "read_only_saved_record_analysis": True, "new_experiment_or_reselection_run": False,
            "full_discovery_or_PN_recomputed": False, "old_artifact_candidate_runtime_state_labels_modified": False,
            "historical_trial_is_not_promoted_or_reapplied": True,
            "source_scope_is_bounded_not_repository_exhaustive": True,
        },
        "author_answer": answer,
        "finding": "Existing1.5% and1currentATR gates do not compare100688 against either stated author neighbor. The archived LP-only consumer removes ownMay12 positive credit but reanchors this lower area to101333/Low15May, not to either author-named boundary. This cannot yet be presented as the contextual neighbor-selection correction.",
        "scores": scores, "removed_score_components": removed_parts,
        "active_target_record_global": target, "active_raw_profile_local": rawtarget["structure"],
        "event_attribution": geometries, "neighbor_geometry": neighbors,
        "existing_neighbor_ATR": target["neighbor_ATR_postfilter"],
        "historical_LP_only_target": lp,
        "replacement101333": {
            "active": before[101333.0], "historical_trial": after[101333.0],
            "raw_profile_local": pick(raw, 101333.0)["structure"],
            "exact_bars": {str(i): bars[i] for i in [203, 205, 212]},
            "same_May15_bar_opposite_High_is104203_9": True,
            "author_label_not_inferred_from_opposite_wick": True,
            "new_question_context_not_a_new_negative": True,
        },
        "historical_trial_vs_active": {
            "selected_removed": sorted(oldkept - trialkept), "selected_added": sorted(trialkept - oldkept),
            "score_changes_count": sum(before[p]["strength_score"] != after[p]["strength_score"] for p in before),
            "removed_unassessed_other_lines": [80092.3, 88539.9],
            "Apr6_and_J237_failures_remain": all(p in trialkept for p in [83774.3, 95700.1]),
            "not_a_new_run_on_current_BASE": True,
        },
        "controls": controls, "old10_control": old10,
        "primary_contexts": primary, "parent_author_scope_previous_bounded_audit": parent,
        "source_and_causal_limits": [
            "May12 own tail is near1prior-authorATR and its distance from the retained old parent is also near1ATR. Primary sources explicitly allow long LP tails as origins and later same-price confirmation; neither statement guarantees working selection or automatically credits the whole LP move.",
            "The half-ATR and30–40%ATR source versions are preserved as context; neither becomes a new tuned threshold here.",
            "June21 Low100800 is native near_touch to100688 (gap112), not an exact touch. Its foreign chop belongs to102742.4; native same-quote formation-chop was absent in the saved causal report.",
            "The old parent102742.4/H19Dec2024 is a retained technical PN origin, not an author-selected working line. Its known index102 precedes both contacts.",
            "OwnMay12 reaction is known by212; June21 departure is known by250. Raw profile qualification is242. These are evidence clocks, not proof of earliest full-engine candidate availability.",
            "The archived consumer intentionally preserves native admission/origin_evidence while changing an effective strength view. Its retained own_reactions field is provenance, not proof that masked own strength still contributes.",
            "100688's ownLP body and movement attribution is a legitimate engineering question, but the new author reply rejects selection in a neighborhood; it does not declare every LP origin invalid.",
        ],
        "recommendation_before_any_experiment": {
            "new_candidate_proposed": False,
            "LP_only_not_approved_as_neighbor_fix": True,
            "reason": "Existing saved control already demonstrates reanchoring101333 and collateral removal80092.3/88539.9; rerunning the same wide LP consumer adds no resolving evidence.",
            "next_concrete_step": "Resolve whether the already-generated lowerMay15 holding101333 is meaningful independently of the accepted upperMay15 boundary. Then formulate relative movement-boundary/working-room selection from source context; preserve own/later proof and admission separately. No invented numeric spacing or price blacklist.",
            "prior_pending_strength_questions_remain": [83774.3, 95700.1],
        },
        "approved_for_candidate_change": False,
        "source_hashes": BINDINGS,
    }
    assert report["all_checks_passed"], checks
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "100688_diagnosis.json"
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "checks": len(checks), "all_checks_passed": True, "source_count": len(BINDINGS),
        "old_LP_only_reanchor": 101333.0, "new_experiment_run": False,
        "report_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
    }))


if __name__ == "__main__":
    main()
