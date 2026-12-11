"""Read saved records; diagnose Apr6 and falsify an unqualified arrival-sign veto.

No discovery, PN graph, selector, price policy, or active artifact is executed.
Prices below identify requested review examples only, never detector inputs.
"""
import hashlib
import json
import math
import re
from datetime import datetime, timezone
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p / "AGENTS.md").is_file())
T = OUT.parent
DAY = 86_400_000
BINDINGS = {}


def bind(path):
    path = path.resolve()
    BINDINGS[path.relative_to(ROOT).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return path


def read(path):
    return json.loads(bind(path).read_text(encoding="utf-8"))


def utc(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc).isoformat()


def pick(rows, price):
    matches = [r for r in rows if r["price"] == price]
    assert len(matches) == 1
    return matches[0]


def episode_sign_scan(rows, bars):
    """Observe saved best episodes, not alternate bests or reselection outcomes."""
    found = []
    for record in rows:
        for ep in record.get("reaction_episodes", []):
            best = ep["best"]
            context = best["stopping_context"]
            if context["basis"] != "rejection_tail" or context["arrival_atr"] > 0:
                continue
            i, kind = best["index"], best["kind"]
            earlier = [
                c for c in record.get("stopping_contacts", [])
                if c["kind"] == kind and c["basis"] == "clean_hold"
                and c["known_index"] < i
            ]
            evidence = record["origin_evidence"]
            found.append({
                "price": record["price"], "origin_index": record["bsu_index"],
                "origin_time": record["bsu_time"], "decision": record["decision"],
                "contact_index": i, "contact_time": bars[i]["open_time"],
                "kind": kind, "context": context, "episode": ep,
                "record_episode_count": len(record["reaction_episodes"]),
                "earlier_same_kind_clean_holds": earlier,
                "final_original_foundation_valid": evidence["original_foundation_valid"],
                "final_confirmed_own_PN": evidence.get("confirmed_PN_research_route", False),
                "PN_known_index": evidence.get("PN_route_known_index"),
                "final_dense_group": evidence.get("dense_group"),
                "final_independent_held_limit_basis": record.get("independent_held_limit_basis"),
                "final_own_reactions": evidence.get("own_reactions", []),
                "historical_context_not_an_implemented_protection": True,
                "future_foundation_may_not_protect_earlier_contact": True,
            })
    return {
        "predicate": "saved best basis == rejection_tail and arrival_atr <= 0",
        "episode_count": len(found),
        "record_count": len({(r["origin_index"], r["price"]) for r in found}),
        "kept_record_count": len({(r["origin_index"], r["price"]) for r in found if r["decision"] == "kept"}),
        "kept_prices": [r["price"] for r in found if r["decision"] == "kept"],
        "records": found,
        "selection_replayed": False,
        "new_strength_scores_computed": False,
        "alternate_best_episode_recomputed": False,
        "removal_of_best_is_not_proof_of_final_selection_removal": True,
    }


def main():
    bind(Path(__file__))
    base = T / "author_90025_review_20261019"
    snapshot = read(base / "result/snapshot.json")
    raw = read(base / "result/preselection.json")
    historical = read(base / "result/historical_PN_context.json")
    trial = read(T / "collateral_level_review_20261019/proposal/no_foreign_chop_audit_global.json")
    ablation = read(T / "collateral_level_review_20261019/proposal/no_foreign_chop_ablation.json")
    preferences = read(T / "revoke_btc_spacing_20261020/source_preferences_v19.json")
    apr_reply = read(T / "author_local_strength_20261019/author_reply.json")
    dec_reply = read(T / "confirmed_limit_strength_20261019/author_reply.json")
    may_reply = read(T / "collateral_level_review_20261019/author_reply_104203.json")
    winter_reply = read(base / "author_reply.json")
    historical_features = read(T / "author_local_strength_20261019/history_features.json")
    market = read(T / "full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json")
    bars = market["bars"][:snapshot["closed_D1_count"]]
    audit = snapshot["selection_audit"]
    selection_path = bind(base / "candidate/engine/level_selection.py")
    selection_text = selection_path.read_text(encoding="utf-8")
    params_path = bind(base / "candidate/engine/level_discovery.py")
    params_text = params_path.read_text(encoding="utf-8")
    helper_path = bind(T / "confirmed_limit_strength_20261019/proposal/isolated_reaction_strength.py")
    bind(base / "candidate/engine/fresh_retest_context.py")
    parameters = {}
    for name in ["working_stop_lookback", "working_rejection_tail_atr", "working_interaction_chop_penalty"]:
        parameters[name] = float(re.search(rf"{name}:\s*(?:int|float)\s*=\s*([0-9.]+)", params_text)[1])
    primary = {}
    for name in ["origin_quality", "history"]:
        source = preferences["primary_contexts"][name]
        path = bind(ROOT / source["path"])
        lines = path.read_text(encoding="utf-8").splitlines()
        assert BINDINGS[source["path"]] == source["sha256"]
        primary[name] = {
            "path": source["path"], "line_start": source["line_start"], "line_end": source["line_end"],
            "excerpt": "\n".join(lines[source["line_start"] - 1:source["line_end"]]),
            "scope": source["interpretation"],
        }

    native, lp, original = pick(audit, 83774.3), pick(trial, 83774.3), pick(raw, 83774.3)
    offset = native["bsu_index"] - original["bsu_index"]
    profile = original["structure"]
    diagnostic = lp["full_history_isolated_reaction_strength"]
    score_parts = {}
    for name, record in [("active_BASE", native), ("archived_LP_only_trial", lp)]:
        parts = {
            "top_two_departure_quality": sum(sorted([e["best"]["quality"] for e in record["reaction_episodes"]], reverse=True)[:2]),
            "episode_count": .4 * min(len(record["reaction_episodes"]), 4),
            "precise_contacts_native": .35 * min(profile["precise_contact_count"], 4),
            "native_mirror": 1.0 if profile["mirror_pair"] else 0,
            "clean_limit_group": 1.0 if profile["clean_limit_group"] else 0,
            "reinforced_round_origin": 1.0 if profile["reinforced_round_origin"] else 0,
            "confirmed_inflection": 4.0 if record["confirmed_inflection"] else 0,
            "round_price": .5 if profile["round_price_context"] else 0,
            "higher_timeframe": 1.0 if original["higher_timeframe_confirmed"] else 0,
            "origin_strength_bonus": record["origin_evidence"]["strength_bonus"],
            "type_confluence_bonus": record["type_confluence"]["strength_bonus"],
            "interaction_chop_penalty": -parameters["working_interaction_chop_penalty"] * record["interaction_chopping"]["fraction"],
        }
        score_parts[name] = {"components": parts, "sum": max(0, sum(parts.values())), "saved_score": record["strength_score"]}

    ordinary = []
    for event in profile["events"]:
        if not event.get("confirms_level"):
            continue
        i = event["index"] + offset
        kind = event["kind"]
        context = next(c for c in native["stopping_contacts"] if c["index"] == i and c["kind"] == kind)
        start = max(offset, i - int(parameters["working_stop_lookback"]))
        direction = 1 if kind == "L" else -1
        recomputed = direction * (bars[start]["close"] - bars[i - 1]["close"]) / event["atr"]
        ordinary.append({
            "global_index": i, "local_index": event["index"], "kind": kind,
            "bar": bars[i], "event": event, "working_context": context,
            "event_close_UTC": utc(bars[i]["open_time_ms"] + DAY),
            "existing_arrival_lookback_start_index": start,
            "arrival_recomputed": recomputed,
            "reaction_episodes": [e for e in native["reaction_episodes"] if e["best"]["index"] == i and e["best"]["kind"] == kind],
        })
    full_events = historical["full_history_resolution"]["events"]
    foreign = [
        e for e in full_events if any(
            c.get("index") in (180, 405) and c.get("kind") == "L"
            for c in e.get("suppressed_contacts", [])
        )
    ]
    scan = episode_sign_scan(trial, bars)
    base_scan = episode_sign_scan(audit, bars)
    controls = {}
    for price in [83774.3, 95700.1, 104203.9, 90025.0, 107432.6]:
        record = pick(trial, price)
        controls[str(price)] = {
            "saved_record": record,
            "sign_hit": [r for r in scan["records"] if r["price"] == price],
        }
    may_hit = controls["104203.9"]["sign_hit"][0]
    aug_hit = controls["107432.6"]["sign_hit"][0]
    feature = next(f for f in historical_features["features"] if f["price"] == 83774.3)
    retained_scope = {
        "complete_all_foundation_types": historical["full_history_resolution"]["global_foundation_scope_complete"],
        "parent_retention_is_not_author_working_selection": True,
        "no_universal_foreign_chop_veto": True,
    }
    checks = {
        "598_raw_and_both_saved_audits": len(raw) == len(audit) == len(trial) == 598,
        "active_25_and_archived_trial_23": sum(r["decision"] == "kept" for r in audit) == 25 and sum(r["decision"] == "kept" for r in trial) == 23,
        "offset152": offset == 152,
        "all_Apr6_score_components_reproduce": all(math.isclose(s["sum"], s["saved_score"], abs_tol=1e-10) for s in score_parts.values()),
        "all_three_existing_arrival_values_reproduce": all(math.isclose(e["arrival_recomputed"], e["working_context"]["arrival_atr"], abs_tol=1e-12) for e in ordinary),
        "LP_only_has_no_Apr6_consumer_protection": diagnostic["consumer_protection"] == [],
        "Dec1_endpoint_was_actually_removed": diagnostic["blocked_ordinary_endpoints"] == [{"index": 405, "kind": "L"}],
        "both_Dec1_parent_roles_preserved": {m["source"]["origin_price"] for m in diagnostic["matching_full_context"]} == {85007.7, 86055.5},
        "Apr20_is_only_remaining_Apr6_episode": len(lp["reaction_episodes"]) == 1 and lp["reaction_episodes"][0]["best"]["index"] == 180,
        "raw_Apr6_origin_and_mirror_admission_retained": native["origin_evidence"]["own_mirror_research_route"] and lp["origin_evidence"]["own_mirror_research_route"] and original["bsu_index"] + offset == 166,
        "Apr6_has_no_own_working_reaction": native["origin_evidence"]["own_reactions"] == [] and not native["origin_evidence"]["original_foundation_valid"],
        "negative_control_hits_author_positive_examples": all(controls[str(p)]["sign_hit"] for p in [90025.0, 107432.6, 104203.9]),
        "May15_holding_strictly_before_Nov13": bool(may_hit["earlier_same_kind_clean_holds"]) and all(c["known_index"] < may_hit["contact_index"] for c in may_hit["earlier_same_kind_clean_holds"]),
        "Aug29_final_foundation_is_later_than_July7_reaction": aug_hit["origin_index"] > aug_hit["contact_index"],
        "BTC_spacing_revoked_and_no_active_floor": preferences["author_asset_spacing_rules"] == [] and preferences["revoked_author_rules"][0]["enabled"] is False,
        "inputs_remain_byte_identical": all(hashlib.sha256((ROOT / p).read_bytes()).hexdigest() == h for p, h in BINDINGS.items()),
    }
    result = {
        "schema": "Apr6_saved_evidence_and_arrival_negative_control_v1",
        "scope": {
            "read_only_saved_record_analysis": True, "PN_graph_rerun": False, "discovery_rerun": False,
            "selector_rerun": False, "candidate_or_runtime_or_labels_modified": False,
            "closed_bars": len(bars), "observed_closed_cutoff_UTC": utc(bars[-1]["open_time_ms"] + DAY),
            "requested_snapshot_asof_ms": snapshot["as_of_ms"], "local_offset": offset,
            "active_BASE": str(base.relative_to(ROOT)), "archived_trial_is_not_promoted": True,
            "source_scope_not_repository_exhaustive": True, "source_hashes_exclude_live_AGENTS_state": True,
        },
        "author_evidence": {"Apr6": apr_reply, "Dec1": dec_reply, "May15": may_reply, "90025": winter_reply},
        "primary_contexts": primary,
        "existing_parameters_no_new_threshold": parameters,
        "finding": "Dec1 LP credit is absent in the archived 23-line trial. Apr6 is kept because its Apr20 ordinary near-touch rejection tail still creates a quality-4 departure episode; there is no protective exemption, own stopping reaction, or held-limit proof for Apr6.",
        "Apr6": {
            "raw_origin": {k: original[k] for k in ["price", "bsu_index", "bsu_time", "side", "basis_tags"]},
            "global_origin_index": native["bsu_index"], "score_breakdown": score_parts,
            "removed_score": native["strength_score"] - lp["strength_score"],
            "origin_admission": native["origin_evidence"],
            "ordinary_events": ordinary, "full_foreign_events": foreign,
            "LP_trial_diagnostic": diagnostic, "prior_price_geometry_only": feature,
            "raw_presence_is_distinct_from_working_selection": True,
            "historical_reactions_do_not_establish_earliest_actual_candidate_availability": True,
        },
        "retained_parent_scope": retained_scope,
        "arrival_shortcut_negative_control": scan,
        "active_BASE_same_sign_scan": base_scan,
        "accepted_and_rejected_controls": controls,
        "interpretation": [
            "arrival_atr measures net close displacement over an existing three-bar lookback; its sign cannot establish whether price approached or rejected the line intrabar.",
            "The rejection_tail branch is tested before incoming_stop and has no positive-arrival requirement. This explains the residual Apr20 episode without demonstrating an author-rule violation by itself.",
            "An unqualified sign mask touches the sole saved episode of accepted90025, explicitAug29/107432.6 and permittedMay15/104203.9 as well as weakApr6 and rejected95700.1.",
            "May15 has earlier same-kind clean holding; 90025 has its own earlier dense holding. Aug29's final foundation is later than the touched July7 reaction, so it must not be backdated as prior proof.",
            "Saved best-episode removal is a bounded negative control, not a recomputation of alternate departures, scores, admission, or final neighbor selection.",
            "The historical 18/23 variants are evidence about attribution only. Neither is revived. Foreign chop and price-only historical intersections are not universal vetoes.",
        ],
        "next_bounded_tests": [
            {
                "id": "same_line_strength_attribution",
                "status": "source-grounded evaluation requirement; implementation boundary unresolved",
                "question": "For admitted mirror-only foundations with weak own history, what independently established same-price holding or clear reaction makes later support sufficient for working selection?",
                "implementation_limit": "Separate origin/admission, ordinary later reaction, and historical foreign role. Do not delete raw mirrors or turn a foreign role into a blanket strength veto. Preserve causal known-indices.",
            },
            {
                "id": "arrival_sign_shortcut",
                "status": "rejected_as_standalone_change",
                "reason": "Three-close net displacement is not incoming-path proof and the saved negative control touches accepted levels. Earlier-holding facts are reported, not silently converted into a new protective formula.",
            },
        ],
        "approved_for_candidate_change": False,
        "all_checks_passed": all(checks.values()), "checks": checks,
        "source_hashes": BINDINGS,
    }
    assert result["all_checks_passed"], checks
    target = OUT / "Apr6_diagnosis.json"
    target.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "path": str(target.relative_to(ROOT)), "checks": len(checks),
        "all_checks_passed": True, "source_count": len(BINDINGS),
        "LP_only_sign_episodes": scan["episode_count"], "LP_only_sign_kept": scan["kept_prices"],
        "report_sha256": hashlib.sha256(target.read_bytes()).hexdigest(),
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
