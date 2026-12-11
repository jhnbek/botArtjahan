"""Bounded saved-profile and closed-OHLC audit of101333; no detector changes.

The full-history wick scan is geometric only, using the existing outer price
envelope. It does not classify prewindow contacts or create new confirmations.
"""
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p / "knowledge_bot").is_dir())
BASE = T / "contact_density_review_20261020"
DAY = 86_400_000
BINDINGS = {}


def bind(path):
    path = path.resolve()
    BINDINGS[path.relative_to(ROOT).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return path


def read(path):
    return json.loads(bind(path).read_text(encoding="utf-8-sig"))


def time(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc).isoformat()


def one(rows, price):
    matches = [row for row in rows if row["price"] == price]
    assert len(matches) == 1
    return matches[0]


def main():
    bind(Path(__file__))
    reply = read(OUT / "author_reply.json")
    raw = read(BASE / "result/preselection.json")
    snapshot = read(BASE / "result/snapshot.json")
    market = read(T / "full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json")
    structure_source = bind(BASE / "candidate/engine/level_structure.py")
    discovery_source = bind(BASE / "candidate/engine/level_discovery.py")
    bind(BASE / "candidate/engine/level_selection.py")
    old_exclusion = read(BASE / "author_100688_exclusion.json")
    level = one(raw, 101333.0)
    selected_record = one(snapshot["selection_audit"], 101333.0)
    retained_record = one(snapshot["selection_audit"], 100688.0)
    profile = level["structure"]
    offset = selected_record["bsu_index"] - level["bsu_index"]
    price = level["price"]
    source_bars = market["bars"]
    bars = [b for b in source_bars if b["open_time_ms"] + DAY <= snapshot["as_of_ms"]]
    excluded = [b for b in source_bars if b["open_time_ms"] + DAY > snapshot["as_of_ms"]]
    assert bars == source_bars[:len(bars)]

    def clock(index):
        return {"global_index": index, "bar_open_UTC": bars[index]["open_time"],
                "known_after_close_UTC": time(bars[index]["open_time_ms"] + DAY)}

    def geometry(index, kind):
        value = bars[index]["high" if kind == "H" else "low"]
        signed = value - price
        penetration = signed if kind == "H" else -signed
        return {
            "global_index": index, "date_UTC": bars[index]["open_time"], "kind": kind,
            "OHLC": {k: bars[index][k] for k in ["open", "high", "low", "close"]},
            "wick_price": value, "signed_wick_minus_level": signed,
            "absolute_gap": abs(signed), "absolute_gap_percent": abs(signed) / price * 100,
            "exact_price": math.isclose(value, price, rel_tol=1e-12, abs_tol=1e-12),
            "directional_geometry": "exact" if signed == 0 else "penetration" if penetration > 0 else "underreach",
            "distance_is_not_automatically_piercing": True,
        }

    events = []
    for event in profile["events"]:
        i = event["index"] + offset
        row = geometry(i, event["kind"])
        row.update({
            "local_index": event["index"], "role": event["role"],
            "confirms_level": event["confirms_level"], "entry_context_only": event.get("entry_context_only", False),
            "saved_event_price": event["price"],
            "contact_rule": event.get("contact_rule"), "gap_ATR": event.get("gap_atr"),
            "contact_known": clock(event.get("known_index", event["index"]) + offset),
            "reaction_confirmed": clock(event["reaction_confirmed_index"] + offset) if event.get("reaction_confirmed_index") is not None else None,
            "context_source": event.get("context_source", "native_same_quote_profile"),
            "foreign_parent_price": event.get("origin_price"),
            "foreign_parent_origin_index": event["origin_index"] + offset if event.get("origin_index") is not None else None,
            "role_count_is_not_a_count_of_independent_contact_bars": True,
        })
        if event.get("confirms_level"):
            row["distance_limits_existing"] = {"ATR": event["distance_limit_atr"], "price_fraction": event["distance_limit_price_fraction"]}
            row["stopping_context"] = next(
                c for c in selected_record["stopping_contacts"] if c["index"] == i and c["kind"] == event["kind"]
            )
            row["working_episodes_starting_here"] = [
                e for e in selected_record["reaction_episodes"] if e["best"]["index"] == i and e["best"]["kind"] == event["kind"]
            ]
        events.append(row)
    ordinary = [e for e in events if e["confirms_level"]]
    # A necessary outer distance condition only, not automatic contact admission.
    scan_envelope = .002
    geometric_wicks = []
    exact_wicks = []
    for i, bar in enumerate(bars):
        for kind, field in [("H", "high"), ("L", "low")]:
            if math.isclose(bar[field], price, rel_tol=1e-12, abs_tol=1e-12):
                exact_wicks.append(geometry(i, kind))
            if abs(bar[field] - price) <= abs(price) * scan_envelope:
                row = geometry(i, kind)
                row["in_configured_native_window"] = i >= offset
                row["saved_profile_roles"] = [
                    {"role": e["role"], "confirms_level": e["confirms_level"], "foreign_parent_price": e["foreign_parent_price"]}
                    for e in events if e["global_index"] == i and e["kind"] == kind
                ]
                row["not_a_new_automatic_contact"] = True
                geometric_wicks.append(row)
    role_counts = dict(Counter(e["role"] for e in events))
    role_distinct = {role: len({(e["global_index"], e["kind"]) for e in events if e["role"] == role})
                     for role in role_counts}
    june9 = next((i, b) for i, b in enumerate(bars) if b["open_time"].startswith("2025-06-09"))
    raw_precision = [e for e in profile["events"] if e.get("confirms_level") and e["gap_atr"] <= .02]
    may13 = next(e for e in ordinary if e["global_index"] == 203)
    nov8 = next(e for e in ordinary if e["global_index"] == 382)
    checks = {
        "702_source_701_closed_1_excluded": len(source_bars) == 702 and len(bars) == 701 and len(excluded) == 1,
        "actual_cutoff_matches_snapshot": len(bars) == snapshot["closed_D1_count"] and bars[-1]["open_time_ms"] == snapshot["last_closed_D1_open"],
        "all_saved_events_and_known_indices_closed": all(0 <= e["global_index"] < len(bars) and e["contact_known"]["global_index"] < len(bars) for e in events),
        "saved_event_prices_match_raw_wicks": all(e["wick_price"] == e["saved_event_price"] for e in events),
        "three_ordinary_contacts_one_exact_two_near": len(ordinary) == profile["contact_count"] == level["touch_count"] == 3 and Counter(e["role"] for e in ordinary) == {"near_touch": 2, "touch": 1},
        "only_one_exact_OHLC_price_across_closed_history": len(exact_wicks) == profile["exact_price_contact_count"] == 1 and exact_wicks[0]["global_index"] == 205,
        "May13_is47_above_underreach_not_penetration": may13["absolute_gap"] == 47 and may13["directional_geometry"] == "underreach",
        "legacy_exact_count_is_precise_count_not_exact_price": level["exact_touch_count"] == profile["precise_contact_count"] == len(raw_precision) == 2 and profile["exact_price_contact_count"] == 1,
        "Nov8_contact_adds_no_working_episode": nov8["role"] == "near_touch" and nov8["stopping_context"]["basis"] is None and nov8["working_episodes_starting_here"] == [],
        "no_LP_or_chop_is_an_ordinary_confirmation": not any(e["confirms_level"] for e in events if e["role"] in ("false_breakout", "false_breakout_two_bar", "chop")),
        "qualification_May18_not_claimed_earliest_discovery": profile["qualified_index"] + offset == 208,
        "baseline_already_rejects101333_by100688": selected_record["decision"] == "rejected" and selected_record.get("stronger_price") == 100688.0 and retained_record["decision"] == "kept",
        "author_restores100688_local_without_new_numeric_rule": reply["local_level"]["author_requested_local_retention"] is True and reply["local_level"]["new_risk_stop_target_or_numeric_spacing_rule"] is None,
        "June9Low_is105252_6": june9[1]["low"] == 105252.6,
        "all_bound_inputs_unchanged": all(hashlib.sha256((ROOT / p).read_bytes()).hexdigest() == h for p, h in BINDINGS.items()),
    }
    report = {
        "schema": "101333_native_contacts_closed_OHLC_audit_v1",
        "all_checks_passed": all(checks.values()), "checks": checks,
        "scope": {
            "active_BASE": BASE.relative_to(ROOT).as_posix(), "local_offset": offset,
            "source_rows": len(source_bars), "closed_rows": len(bars), "excluded_unclosed_rows": len(excluded),
            "snapshot_requested_asof_ms": snapshot["as_of_ms"], "observed_closed_cutoff_UTC": time(bars[-1]["open_time_ms"] + DAY),
            "profile_read_only": True, "full_PN_discovery_or_selector_replay": False,
            "candidate_runtime_old_artifacts_or_labels_modified": False,
        },
        "author_reply": reply,
        "summary": "Native profile has3 ordinary contacts: May13 near-touch, May15 exact Low, Nov8 near-touch. Only May15 exactly equals101333. This does not contradict the author's working-strength rejection; native confirmation geometry and sufficient strength are different judgments.",
        "ordinary_contacts": ordinary,
        "counts_and_field_semantics": {
            "native_ordinary_contact_count": profile["contact_count"],
            "exact_OHLC_price_contact_count": profile["exact_price_contact_count"],
            "exact_OHLC_global_indices": [i + offset for i in profile["exact_price_indices"]],
            "precise_contact_count": profile["precise_contact_count"],
            "precise_global_indices": [e["index"] + offset for e in raw_precision],
            "precise_means_gap_at_most_existing_0_02ATR": True,
            "legacy_top_level_exact_touch_count": level["exact_touch_count"],
            "legacy_assignment": "level_discovery.py:1235 assigns profile.precise_contact_count to Level.exact_touch_count",
            "misleading_legacy_name_is_not_used_as_exact_OHLC_count_here": True,
            "all_saved_event_rows": len(events), "role_row_counts": role_counts,
            "distinct_endpoint_counts_by_role": role_distinct,
            "LP_rows_include_six_foreign_parent_records_for_one_Oct10_endpoint": True,
            "LP_and_chop_rows_not_added_to_contact_count": True,
        },
        "all_saved_profile_events": events,
        "full_closed_history_geometry": {
            "outer_price_envelope_fraction": scan_envelope,
            "source": "Existing StructureParams.confirmed_near_price_fraction; necessary envelope only",
            "all_wicks_inside_outer_envelope": geometric_wicks,
            "all_exact_price_wicks": exact_wicks,
            "bars_whose_HL_range_contains_line": sum(b["low"] <= price <= b["high"] for b in bars),
            "range_crossings_are_not_wick_contacts": True,
            "prewindow_matches_not_silently_added_as_native_contacts": True,
            "additional_geometry_does_not_establish_author_working_strength": True,
        },
        "specific_June9_check": {
            "bar": june9[1], "global_index": june9[0],
            "Low101530_exists_in_any_closed_bar": any(b["low"] == 101530.0 for b in bars),
            "no_claim_of_a_missing_101530_contact": True,
        },
        "evidence_clocks": {
            "origin_quote_known_after_close": clock(selected_record["bsu_index"]),
            "May13_quote_known_after_close": clock(203),
            "May13_May15_clean_hold_known_after_close": clock(205),
            "saved_structural_qualification": clock(profile["qualified_index"] + offset),
            "saved_best_working_episode_known_after_close": clock(selected_record["reaction_episodes"][0]["best"]["known_index"]),
            "later_Nov8_contact_known_after_close": clock(382),
            "first_actual_full_engine_candidate_availability_established": False,
            "earlier_prefix_discovery_replayed": False,
            "qualification_time_is_evidence_lower_bound_not_earliest_selection": True,
        },
        "working_evidence": {
            "record": selected_record,
            "one_shared_May_departure_not_two_independent_reactions": True,
            "Nov8_is_geometric_confirmation_without_a_working_stopping_basis": True,
        },
        "label_revision_effect_without_code_change": {
            "old100688_exclusion_source": old_exclusion,
            "old_label_superseded_by_current_reply": True,
            "100688_current_decision": retained_record["decision"],
            "101333_current_decision": selected_record["decision"],
            "101333_rejected_due_to": selected_record["stronger_price"],
            "selection_membership_already_matches_new_local_retention_and_weak_neighbor_reply": True,
            "local_caution_is_not_an_implemented_execution_rule": True,
            "no_claim_full_algorithm_or_other_pending_strength_targets_solved": True,
        },
        "source_hashes": BINDINGS,
    }
    assert report["all_checks_passed"], checks
    path = OUT / "contact_audit.json"
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "all_checks_passed": True, "checks": len(checks), "source_count": len(BINDINGS),
        "ordinary": len(ordinary), "exact": len(exact_wicks), "report_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
    }))


if __name__ == "__main__":
    main()
