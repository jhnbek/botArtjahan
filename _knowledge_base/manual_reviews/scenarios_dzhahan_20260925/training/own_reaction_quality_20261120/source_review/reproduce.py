"""Read-only, source-bound reaction-quality audit. No engine or selector execution.

Writes only report.json alongside this script. All market coordinates below are
original supplied global ordinals, not the native local window coordinates.
Prices select requested diagnostic cases; they are not detector conditions.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "knowledge/catalog").is_dir())
T = ROOT / "_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training"
OUT = Path(__file__).resolve().parent
SOURCES: dict[str, str] = {}


def read(path: Path):
    blob = path.read_bytes()
    SOURCES[path.relative_to(ROOT).as_posix()] = hashlib.sha256(blob).hexdigest()
    return json.loads(blob.decode("utf-8-sig"))


def text(path: Path) -> list[str]:
    blob = path.read_bytes()
    SOURCES[path.relative_to(ROOT).as_posix()] = hashlib.sha256(blob).hexdigest()
    return blob.decode("utf-8-sig").splitlines()


def close(a: float, b: float) -> bool:
    return math.isclose(a, b, abs_tol=1e-10, rel_tol=1e-10)


def main() -> int:
    snapshot_path = T / "own_strength_selection_20261120/result/snapshot.json"
    snapshot = read(snapshot_path)
    raw_path = T / "held_PN_catalog_20261030/result/preselection.json"
    raw = read(raw_path)
    market_path = T / "full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json"
    supplied_bars = read(market_path)["bars"]
    bars = [b for b in supplied_bars if b["open_time_ms"] + 86400000 <= snapshot["as_of_ms"]]
    prefs_path = T / "author_116123_rejection_20261120/source_preferences_v40.json"
    prefs = read(prefs_path)
    rows = {p: next(r for r in snapshot["selection_audit"] if r["price"] == p)
            for p in (116123.0, 114710.0)}

    author_specs = [
        ("current_rejection", "author_116123_rejection_20261120/author_instruction.json", "verbatim",
         "116123 is excluded for weak reaction relative to 114710. The withdrawn wrong-year explanation is not evidence. No October contact receives a separate author label."),
        ("local_role", "author_116123_rejection_20261120/local_status_reply.json", "verbatim",
         "114710 is a weaker local reference, usable only with an excellent entry. This is neither mandatory major selection nor automatic entry permission."),
        ("independent_strength", "author_74900_quality_20261120/author_independent_strength.json", "verbatim",
         "Compare existing levels as if the other line did not exist. Own LP/chop and explicit manual constraints remain; foreign attribution cannot be reintroduced to force this comparison."),
        ("april_and_may", "breakout_strength_attribution_20261020/author_reply.json", "verbatim",
         "A later long move does not by itself prove the lower wick caused it. The April close/breakout context is specific; no universal low-to-long ban follows."),
        ("july_and_may_continuation", "post_PN_continuation_20261020/author_reply.json", "verbatim",
         "July 7 is not an independent pullback stop; July 4 LP and accumulation after July 2 PN explain the context. May 7 is inside an existing rise. No literal zero-adverse-price condition or mandatory PN requirement follows."),
        ("september_chain", "sept20_breakout_attribution_20261021/author_reply.json", "verbatim",
         "September 20 low is not a standalone working level: preceding PN, lack of response after LP, near retest and subsequent breakout matter. No arbitrary numerical no-pullback threshold or blanket LP veto is supplied."),
        ("august_continuation", "weak_68839_continuation_20261020/author_reply.json", "verbatim",
         "Uninterrupted growth on August 20 does not prove the February 8 line is strong. This is not a prohibition of all distant confirmations."),
        ("july28_distance", "local_chop_neighbor_20261015/author_followup.json", "exact_text",
         "Three ATR alone says little when decline follows the already discussed chop. The literal quote says 118 844; the preserved source explicitly links the ongoing discussion to 119844.9. No new price label is inferred."),
        ("july28_role", "origin_channel_role_20261015/author_instruction.json", "exact_text",
         "The PN foundation and local boundary of subsequent chop have different quality. This historical causal explanation is not permission to restore foreign penalties in the later independent-strength layer."),
        ("group_quality", "author_74900_quality_20261120/author_instruction.json", "verbatim",
         "Both lines are good, but reversals on March 16 / April 29 and September holding favor 74900. More contacts alone do not imply higher quality. No exact-price or ordinary-role relabelling follows from named dates."),
    ]
    author = []
    author_objects = {}
    for name, relative, field, limit in author_specs:
        path = T / relative
        obj = read(path)
        author_objects[name] = obj
        author.append({"id": name, "path": path.relative_to(ROOT).as_posix(),
                       "json_pointer": "/" + field, "quote": obj[field], "scope": limit})

    primary_specs = [
        ("44e0b8805b580f9c7690c0397623355cddbcf4bab9a964e030f03bc4846592a8/source_unit-0002.md", [631, 637, 645, 661],
         "Inflection quality involves stopping and reversing a move, with subsequent close confirmation. The two-week illustration is not a universal duration threshold; the passage does not require every valid group to have a single strong origin."),
        ("21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0001.md", [593, 603, 609],
         "Trading/holding at a level, a strong move stopped there, and clear strikes strengthen an existing level. These are distinct evidence types, not a scalar count formula."),
        ("59bd9099ece6a803e2f1460c815f6c98c1efb10611fa54e0dbfb7dd89a368ed4/source_unit-0002.md", [275, 281, 287],
         "Repeated approaches, rejection, a short LP and renewed exact holding can confirm a level even after earlier chop. Neither continuous holding nor a blanket LP exclusion follows."),
        ("20dee445cff73c0b6e9820009610618d3d45d6cab70e1e16a40916275c37d52c/source_unit-0001.md", [25, 33, 39],
         "Near retest, close near the boundary and absent LP response are breakout premises. Future closure and available room still matter; the passage supplies no numerical close-near limit or exclusive attribution of all later movement."),
    ]
    primary = []
    for relative, line_numbers, limitation in primary_specs:
        path = ROOT / "knowledge/catalog/lectures" / relative
        lines = text(path)
        primary.append({"path": path.relative_to(ROOT).as_posix(), "scope": limitation,
                        "passages": [{"line": n, "quote": lines[n - 1]} for n in line_numbers]})

    code_path = T / "own_strength_selection_20261120/candidate/engine/level_selection.py"
    code = text(code_path)
    params_path = T / "own_strength_selection_20261120/candidate/engine/level_discovery.py"
    params_lines = text(params_path)
    own_code_path = T / "own_strength_selection_20261120/candidate/engine/independent_strength.py"
    own_code = text(own_code_path)
    code_markers = ["def stopping_contexts", "reason =", "def ordinary_departures", "previous = price",
                    "distance = ordinary_displacement / atr", "quality = min(distance, 4.0)"]
    code_refs = [{"path": code_path.relative_to(ROOT).as_posix(), "line": i + 1, "text": line}
                 for i, line in enumerate(code) if any(marker in line for marker in code_markers)]
    parameter_refs = [{"path": params_path.relative_to(ROOT).as_posix(), "line": i + 1, "text": line.strip()}
                      for i, line in enumerate(params_lines)
                      if any(name in line for name in ["working_reaction_bars:", "working_min_reaction_efficiency:",
                                                       "working_rejection_tail_atr:", "working_reaction_start_bars:",
                                                       "working_reaction_start_atr:"])]

    def bar_row(i):
        b = bars[i]
        return {"index": i, "date": b["open_time"][:10],
                "bar_open_ms": b["open_time_ms"],
                "actual_closed_at_ms": b["open_time_ms"] + 86400000,
                **{k: b[k] for k in ("open", "high", "low", "close")}}

    cases = []
    arithmetic_checks = []
    identity_checks = []
    native_changes = []
    for price, row in rows.items():
        own = row["independent_strength"]
        prof = own["profile"]
        native = next(r for r in raw if r["price"] == price)["structure"]
        offset = row["bsu_index"] - native["bsu_index"]
        own_events = {(e["index"], e["kind"]): e for e in prof["events"]}
        native_events = {(e["index"] + offset, e["kind"]): e for e in native["events"]}
        ordinary = []
        for e in prof["events"]:
            if not e.get("confirms_level"):
                continue
            i = e["index"]
            n = native_events.get((i, e["kind"]))
            identity_checks.append(close(e["price"], bars[i]["high" if e["kind"] == "H" else "low"]))
            ordinary.append({**bar_row(i), "kind": e["kind"], "actual_wick_price": e["price"],
                             "signed_wick_minus_quote": e["price"] - price, "gap_ATR": e.get("gap_atr"),
                             "own_role": e["role"], "own_known_index": e["known_index"],
                             "native_role": n.get("role") if n else None,
                             "native_context_source": n.get("context_source") if n else None,
                             "native_confirms_level": n.get("confirms_level") if n else None})
            if not n or not n.get("confirms_level"):
                native_changes.append({"price": price, "index": i, "kind": e["kind"],
                                       "native_role": n.get("role") if n else None, "own_role": e["role"]})
        episodes = []
        for episode in own["reaction_episodes"]:
            start, end = episode["index"], episode["end_index"]
            best = episode["best"]
            event = own_events[(start, best["kind"])]
            atr = event["atr"]
            sign = 1 if best["kind"] == "L" else -1
            sequence = [price] + [bars[i]["close"] for i in range(start, end + 1)]
            path = sum(abs(b - a) for a, b in zip(sequence, sequence[1:]))
            displacement = sign * (sequence[-1] - price)
            distance = displacement / atr
            efficiency = displacement / path
            quality = min(distance, 4.0) * efficiency
            okay = (best["entry_gain_excluded_atr"] == 0 and close(distance, best["distance_atr"])
                    and close(efficiency, best["efficiency"]) and close(quality, best["quality"]))
            arithmetic_checks.append(okay)
            b = bars[start]
            wick = b["low"] if sign == 1 else b["high"]
            underreach = sign * (wick - price)
            tail = min(b["open"], b["close"]) - wick if sign == 1 else wick - max(b["open"], b["close"])
            directional_body = max(0.0, sign * (b["close"] - b["open"]))
            same_bar_displacement = sign * (b["close"] - price)
            later_displacement = sign * (bars[end]["close"] - b["close"])
            arithmetic_checks.append(close(underreach + tail + directional_body, same_bar_displacement))
            prior = [e for e in prof["events"] if e["index"] == start - 1]
            episode_bars = [bar_row(i) for i in range(max(0, start - 2), min(len(bars), end + 2))]
            episodes.append({"native_saved_episode": episode, "ATR_at_contact": atr,
                             "elapsed_daily_intervals": end - start, "number_of_close_samples": end - start + 1,
                             "known_after_close_ms": bars[best["known_index"]]["open_time_ms"] + 86400000,
                             "OHLC_context": episode_bars, "prior_own_events": prior,
                             "direct_arithmetic": {"path_price_units": path, "distance_ATR": distance,
                                                   "efficiency": efficiency, "quality": quality,
                                                   "arithmetic_matches_saved": okay},
                             "descriptive_displacement_partition_ATR": {
                                 "underreach_quote_to_wick": underreach / atr,
                                 "same_bar_tail": tail / atr,
                                 "same_bar_directional_body": directional_body / atr,
                                 "same_bar_quote_to_close": same_bar_displacement / atr,
                                 "after_contact_close_to_best_close": later_displacement / atr},
                             "partition_is_not_causal_credit_or_new_threshold": True})
        cases.append({"price": price, "technical_origin": bar_row(row["bsu_index"]),
                      "origin_kind": prof["kind"], "current_decision": row["decision"],
                      "current_reasons": row["reasons"], "own_score": row["strength_score"],
                      "native_admission_score": row["native_admission_strength_score"],
                      "raw_local_offset": offset, "ordinary_contacts": ordinary,
                      "raw_geometry_strong_reaction_count": prof["strong_reaction_count"],
                      "credited_episode_count": len(episodes), "episodes": episodes,
                      "own_origin_evidence": own["origin_strength_evidence"],
                      "clean_limit_group": prof["clean_limit_group"],
                      "independent_held_limit_basis": own["independent_held_limit_basis"],
                      "own_PN_evidence": own["own_PN_lineage_evidence"],
                      "own_chopping": own["interaction_chopping"],
                      "foreign_context_used": own["foreign_automatic_context_used"],
                      "foreign_attribution_used": own["foreign_reaction_attribution_used"]})

    own116 = rows[116123.0]["independent_strength"]
    own114 = rows[114710.0]["independent_strength"]
    veto = next(r for r in prefs["selection_overrides"] if r["price"] == 116123.0)
    local = next(r for r in prefs["author_optional_working_level_reviews"] if r["price"] == 114710.0)
    events116 = {(e["index"], e["kind"]): e for e in own116["profile"]["events"]}
    checks = {
        "saved_market_has_701_bars": len(bars) == 701,
        "unfinished_source_bar_excluded_by_actual_close": len(supplied_bars) == 702 and len(bars) == 701 and supplied_bars[-1]["open_time_ms"] + 86400000 > snapshot["as_of_ms"],
        "saved_audit_has_687_candidates": len(snapshot["selection_audit"]) == len(raw) == 687,
        "corrected_author_rejection_not_wrong_year_explanation": author_objects["current_rejection"]["superseded_answer_used_for_training"] is False,
        "v40_116123_selection_only_negative": veto["selection_label"] == 0 and veto["foundation_existence_label"] is None,
        "v40_114710_local_optional_not_automatic_entry": local["working_selection_permitted"] is True and local["working_selection_required"] is False and local["automatic_entry_authorized"] is False,
        "actual_score_order_disagrees_with_direct_relative_quality": rows[116123.0]["strength_score"] > rows[114710.0]["strength_score"],
        "all_ordinary_wick_identities_match_source_OHLC": all(identity_checks),
        "all_saved_episode_arithmetic_and_partitions_reproduce": all(arithmetic_checks),
        "116123_origin_has_no_credited_reaction": not own116["origin_strength_evidence"]["own_reactions"] and all(e["index"] != rows[116123.0]["bsu_index"] for e in own116["reaction_episodes"]),
        "116123_has_real_mirror_existence_but_no_own_PN_or_group": own116["origin_strength_evidence"]["own_mirror_research_route"] is True and not own116["own_PN_lineage_evidence"] and own116["origin_strength_evidence"]["dense_group"] is None and own116["profile"]["clean_limit_group"] is None,
        "116123_exact_two_credited_October_episodes": [(e["index"], e["end_index"]) for e in own116["reaction_episodes"]] == [(356, 360), (371, 378)],
        "116123_both_contexts_tail_only_positive_arrival_without_hold": all(e["best"]["stopping_context"]["basis"] == "rejection_tail" and e["best"]["stopping_context"]["arrival_atr"] > 0 and not e["best"]["stopping_context"]["hold_indices"] for e in own116["reaction_episodes"]),
        "October27_own_LP_preserved_October28_ordinary_distinct": events116[(370, "H")]["role"] == "false_breakout" and events116[(370, "H")]["entry_context_only"] is True and not events116[(370, "H")]["confirms_level"] and events116[(371, "H")]["role"] == "near_touch" and events116[(371, "H")]["confirms_level"] is True,
        "October13_green_body_and_following_four_falling_closes_are_real": bars[356]["close"] > bars[356]["open"] and all(bars[i]["close"] < bars[i - 1]["close"] for i in range(357, 361)),
        "114710_independent_September_holding_is_preserved": own114["origin_strength_evidence"]["dense_group"]["indices"] == [329, 330] and own114["independent_held_limit_basis"]["known_index"] == 330,
        "own_strength_uses_no_foreign_mask_or_attribution": all(not rows[p]["independent_strength"]["foreign_automatic_context_used"] and not rows[p]["independent_strength"]["foreign_reaction_attribution_used"] for p in rows),
        "independent_comparison_rule_explicitly_preserves_own_roles": author_objects["independent_strength"]["native_own_LP_chop_geometry_preserved"] is True and author_objects["independent_strength"]["foreign_line_roles_must_not_suppress_own_confirmations"] is True,
        "source_excerpts_not_generated_cards": all("knowledge/catalog/lectures/" in p["path"] and p["passages"] for p in primary),
    }
    report = {
        "schema": "source_bound_own_reaction_quality_audit_v1",
        "scope": "Two requested existing levels plus bounded primary-source contrasts. Saved closed data only; no PN/discovery/selector rerun and no detector edits.",
        "index_coordinates": "original_supplied_701_bar_sequence",
        "market_counts": {"supplied": len(supplied_bars), "closed_at_snapshot": len(bars),
                          "unfinished_excluded": len(supplied_bars) - len(bars)},
        "bar_clock_note": "The old market JSON close_time_ms aliases open time. Actual D1 close availability here is open_time_ms + 86400000, matching native after-close semantics.",
        "all_checks_passed": all(checks.values()), "checks": checks,
        "quality_fix_implemented": False, "automatic_filter_authorized_by_this_report": False,
        "sources": {"direct_author": author, "primary_lectures": primary},
        "code_evidence": {"selection": code_refs, "unchanged_current_engine_parameters": parameter_refs,
                          "reading": "A rejection tail is sufficient for a stopping basis. The next-close path starts at the level quote; distance and path efficiency choose a best endpoint within the existing window. Quality equals min(distance_ATR, 4) times efficiency. This measures geometry and follow-through, not a separate causal proof that this particular touch stopped the incoming movement."},
        "cases": cases, "native_to_own_ordinary_differences": native_changes,
        "findings": [
            "No OHLC or own-role contradiction explains the author's negative 116123 judgement. Its mirror exists, and both October contacts are ordinary in the independent own-level geometry.",
            "The independent layer correctly recovers October 28 from a foreign PN chop mask. Reinstating that mask would contradict the latest author instruction.",
            "October 13 has a green contact body followed by four falling closes. Efficiency 1.0 is mathematically correct because the path begins at the quoted level. It does not establish an immediate bearish body reversal or exclusive causal origin.",
            "October 28 follows an own false breakout on October 27. Its ordinary near retest is real; possible attribution to the earlier own LP response is a diagnostic hypothesis, not a proven veto or permission to remove this contact.",
            "114710 has independently known September 16-17 holding plus a separated ordinary group, despite only one qualifying fast episode and lower total own score. The author explicitly ranks it above 116123 but permits it only as a weaker conditional local line.",
            "Historical examples show that large total ATR, uninterrupted growth or a later breakout are insufficient by themselves. Later repeated holding can nevertheless strengthen an existing line after earlier chop. These statements do not supply a universal duration, count, efficiency or held-first rule."
        ],
        "minimal_next_step": {
            "type": "diagnostic_quality_contract_before_new_weight_or_filter",
            "proposal": "Expose the existing same-bar rejection, subsequent close-path, prior own LP/ordinary movement state, and independent group-holding evidence separately for each credited episode. Evaluate any proposed stop-versus-continuation rule against the accepted 74900 group and existing LP confirmations before altering scores.",
            "source_confirmed": "Distinguish a move stopping at the line from movement merely occurring after a nearby bar; respect repeated holding and independent own-line strength.",
            "not_yet_source_operationalized": "No author statement identifies which October 13/28 micro-pattern makes 116123 weak, its exact physical reaction end, or a numerical rule that reverses this score order.",
            "do_not_infer": ["a PN or single strong origin is mandatory", "all ordinary mirror contacts are weak", "all long reactions or late confirmations are invalid", "prior own LP forbids the next ordinary contact", "arrival <= 0 is a general veto", "foreign-line context can suppress the independent strength layer", "all held groups always outrank all other evidence", "114710 is now a mandatory major line or automatic entry"],
        },
        "question_status": {
            "ask_now": False, "reason": "The exclusion and local-role questions are answered. A general algorithmic formula cannot be inferred from the current source set.",
            "parent_reported_followup_already_sent": True,
            "status_provenance": "Parent coordination message in this task: a new OHLC chart and specific October 13/28 follow-up were sent; no author reply supplied to this audit yet. This metadata is not a source label.",
            "operational_boundary_under_followup": "Which observed own-line feature distinguishes an independent stop at the October 13/28 contacts from continuation of the preceding movement or the October 27 false-breakout response? The existence of those contacts and the overall working exclusion are not being asked again.",
            "not_a_user_blocker": True,
        },
        "limitations": ["This is a bounded source/geometry audit, not an exhaustive author-corpus review or a newly tested generic selector.",
                        "The current source gives a relative quality decision but no numerical reaction-quality formula.",
                        "Own profiles are saved current-as-of geometry. No earliest full-engine availability or historical entry authorization is claimed.",
                        "Descriptive movement partitions do not establish exclusive causal ownership and are not score changes."],
    }
    SOURCES[Path(__file__).relative_to(ROOT).as_posix()] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    checks["all_input_source_hashes_unchanged_during_audit"] = all(hashlib.sha256((ROOT / p).read_bytes()).hexdigest() == h for p, h in SOURCES.items())
    report["all_checks_passed"] = all(checks.values())
    report["source_hashes"] = dict(sorted(SOURCES.items()))
    OUT.mkdir(parents=True, exist_ok=True)
    target = OUT / "report.json"
    target.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"all_checks_passed": report["all_checks_passed"], "checks": len(checks),
                      "failed": [k for k, v in checks.items() if not v],
                      "source_count": len(SOURCES), "report_sha256": hashlib.sha256(target.read_bytes()).hexdigest()}))
    return 0 if report["all_checks_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
