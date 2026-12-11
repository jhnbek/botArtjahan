"""Source-bound neighboring-boundary observations; no selector or new radius."""
import ast
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / "knowledge_bot").is_dir())
T = HERE.parent.parent
BASE = T / "weak_68839_continuation_20261020"
DAY = 86_400_000
HASHES = {}


def bind(path):
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    HASHES[path.relative_to(ROOT).as_posix()] = digest
    return digest


def read(path):
    bind(path)
    return json.loads(path.read_text(encoding="utf-8-sig"))


def stamp(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc).isoformat()


def passage(relative, first, last, supports, limit):
    path = ROOT / relative
    digest = bind(path)
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    return dict(path=relative, sha256=digest, line_start=first, line_end=last,
                exact_context="\n".join(lines[first - 1:last]),
                supports=supports, does_not_establish=limit)


def code(path, name):
    bind(path)
    text = path.read_text(encoding="utf-8-sig")
    node = next(n for n in ast.parse(text).body if isinstance(n, ast.FunctionDef) and n.name == name)
    return dict(path=path.relative_to(ROOT).as_posix(), function=name,
                line_start=node.lineno, line_end=node.end_lineno,
                exact_code="\n".join(text.splitlines()[node.lineno - 1:node.end_lineno]))


def shared_range_observations(bars, first, second, profiles, offset):
    """Pure descriptive OHLC overlap; no distance threshold or ranking output."""
    lower, upper = sorted((first, second))
    results = []
    for index, bar in enumerate(bars):
        if bar["low"] <= lower and bar["high"] >= upper:
            roles = {}
            for price in (first, second):
                roles[str(price)] = [{
                    "kind": e["kind"], "role": e["role"], "price": e["price"],
                    "confirms_level": e["confirms_level"],
                    "known_index": e["known_index"] + offset,
                    "known_after_close_UTC": stamp(bars[e["known_index"] + offset]["open_time_ms"] + DAY),
                } for e in profiles[price]["structure"].get("events", [])
                    if e["index"] + offset == index]
            results.append(dict(index=index, date_UTC=bar["open_time"][:10],
                                OHLC={k: bar[k] for k in ("open", "high", "low", "close")},
                                known_after_close_UTC=stamp(bar["open_time_ms"] + DAY),
                                native_quote_relative_roles=roles,
                                intraday_visit_order_known=False))
    return results


def main():
    snap = read(BASE / "result/snapshot.json")
    raw_profiles = read(BASE / "result/preselection.json")
    rows = {r["price"]: r for r in snap["selection_audit"]}
    profiles = {r["price"]: r for r in raw_profiles}
    market = read(T / "full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json")
    bars = [b for b in market["bars"] if b["open_time_ms"] + DAY <= snap["as_of_ms"]]
    own_answer = read(T / "author_local_strength_20261019/author_reply.json")
    held_answer = read(T / "confirmed_limit_strength_20261019/author_reply.json")
    april_answer = read(T / "breakout_strength_attribution_20261020/author_reply.json")
    sep_answer = read(T / "foreign_contact_scope_20261014/author_instruction.json")
    sep_question = read(T / "own_stop_selection_20261014/foreign_LP_question_context.json")
    revocation = read(T / "revoke_btc_spacing_20261020/revocation.json")
    historical = read(T / "december_reaction_resume_20261020/historical_contacts/review.json")
    old_neighbor = read(T / "neighbor_context_resume_20261020/primary_review.json")
    lower, upper = 83774.3, 85211.1  # Explicit subject identities of this report.
    low_record, high_record = rows[lower], rows[upper]
    offset = low_record["bsu_index"] - profiles[lower]["bsu_index"]
    proof = high_record["independent_held_limit_basis"]
    channels = profiles[upper]["structure"]["channels"]
    shared = shared_range_observations(bars, lower, upper, profiles, offset)
    channel_views = []
    for channel in channels:
        start, end = channel["start_index"] + offset, channel["end_index"] + offset
        channel_views.append({
            "native_geometry": channel, "start_index_global": start, "end_index_global": end,
            "channel_observation_known_after_close_UTC": stamp(bars[end]["open_time_ms"] + DAY),
            "lower_quote_inside_this_native_channel": channel["lower"] <= lower <= channel["upper"],
            "shared_range_bars_in_native_channel_window": [b for b in shared if start <= b["index"] <= end],
            "author_period_and_native_detector_window_are_not_identical": True,
            "native_channel_not_new_author_numeric_rule": True,
        })
    comparison_known = max(proof["known_index"], min(c["end_index_global"] for c in channel_views))
    current_atr = low_record["neighbor_ATR_postfilter"]["author_ATR"]
    gap = upper - lower
    helper = BASE / "candidate/engine/held_boundary_priority.py"
    code_evidence = [
        code(helper, "holding_preference_edges"),
        code(BASE / "candidate/engine/neighbor_spacing.py", "prune_nearby_selected_levels"),
        code(BASE / "candidate/engine/level_selection.py", "independent_held_limit_basis"),
    ]
    lecture = "knowledge/catalog/lectures/"
    primary = [
        passage(lecture + "0b41c9393e8bcccdc1a5964229472cab3c40de2c835ed8b41dda402de9d48f7b/source_unit-0001.md",
                473, 503,
                "The source compares neighboring levels by confirmed foundation and usable movement space; a weaker local level may still exist and sometimes be tradable.",
                "No generic radius, mandatory removal of every local mirror, or rule that every held limit dominates every nearby line is supplied."),
        passage(lecture + "012cef9f72cc8aa7b7279d8feafdee46645fda1f0b752fbde79a742651fc0920/source_unit-0001.md",
                377, 415,
                "The next level can obstruct the intended trade direction, so an outer line can provide more room. The passage has its own less-than-one-ATR example.",
                "This does not authorize increasing the current spacing radius, substituting a shared-bar overlap threshold, or choosing a direction-free winner for all scenarios."),
        passage(lecture + "21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0001.md",
                35, 59,
                "Precise repeated contacts and their density can strengthen a limit boundary.",
                "No automatic priority weight or mandatory contact count is specified. Existing held proof is a concrete engineering observation, not a new exact author formula."),
        passage(lecture + "21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0001.md",
                603, 661,
                "Actual stops and clear repeated boundary strikes are distinguished from broad swings and unclear/chopped accumulation edges.",
                "A day whose range covers two levels does not establish a common channel, determine the cause of its movement, or erase an ordinary contact at either quote."),
    ]
    known_clock = {
        "weak_mirror_geometry": {
            "known_index": low_record["origin_evidence"]["own_mirror_witness"]["known_index"],
            "known_after_close_UTC": stamp(low_record["origin_evidence"]["own_mirror_witness"]["known_at_ms"])},
        "upper_native_origin": {"index": high_record["bsu_index"], "date": high_record["bsu_time"]},
        "upper_ordinary_departure": {
            "known_index": proof["ordinary_departure"]["known_index"],
            "known_after_close_UTC": stamp(bars[proof["ordinary_departure"]["known_index"]]["open_time_ms"] + DAY)},
        "complete_held_foundation": {
            "known_index": proof["known_index"],
            "known_after_close_UTC": stamp(bars[proof["known_index"]]["open_time_ms"] + DAY)},
        "held_plus_native_channel_observation": {
            "known_index": comparison_known,
            "known_after_close_UTC": stamp(bars[comparison_known]["open_time_ms"] + DAY),
            "actual_earliest_full_engine_availability_claimed": False},
        "evaluation_cutoff_ms": snap["as_of_ms"],
        "last_closed_bar_close_ms": bars[-1]["open_time_ms"] + DAY,
    }
    dec1 = next(b for b in shared if b["date_UTC"] == "2025-12-01")
    checks = {
        "active_saved_set_has23_working_598_profiles": len(rows) == len(raw_profiles) == 598
        and sum(r["decision"] == "kept" for r in rows.values()) == 23,
        "both_subjects_still_selected": low_record["decision"] == high_record["decision"] == "kept",
        "gap_outside_both_existing_scopes": gap / lower > .015 and gap > current_atr,
        "3_5_percent_rule_remains_revoked": revocation["enabled"] is False,
        "upper_held_group_has_three_ordinary_witnesses": proof["indices"] == [398, 420, 421]
        and proof["fabricated_fast_reaction"] is False,
        "complete_held_proof_not_known_on_Dec1": proof["known_index"] == 421 > 405,
        "native_channel_observation_later_than_complete_hold": comparison_known == 439 > proof["known_index"],
        "lower_line_not_inside_upper_native_channel": not any(c["lower_quote_inside_this_native_channel"] for c in channel_views),
        "lower_has_mirror_not_independent_held_or_PN": low_record["origin_evidence"]["own_mirror_research_route"]
        and not low_record.get("independent_held_limit_basis")
        and not low_record["origin_evidence"]["confirmed_PN_research_route"],
        "Dec1_quote_relative_roles_are_distinct": any(e["confirms_level"] for e in dec1["native_quote_relative_roles"][str(lower)])
        and any(e["role"] == "false_breakout" and not e["confirms_level"] for e in dec1["native_quote_relative_roles"][str(upper)]),
        "Sep18_author_confirmation_despite_foreignLP_preserved": sep_answer["identity"]["confirmed_level"] == 117896.7
        and "повторно подтвердил" in sep_answer["exact_user_answer"] and sep_question["foreign_robot_level"] == 117374.5,
        "four_early_upper_contacts_remain_quote_conditioned": historical["checks"]["all_four_native_quote_contacts_pass_without_widening"]
        and historical["author_witness_comparison"]["native_origin_time_not_replaced"],
        "two_neighbor_primary_bindings_match_previous_review": all(
            old_neighbor["source_hashes"][p["path"]] == p["sha256"] for p in primary[:2]),
    }
    report = {
        "schema": "remaining_83774_85211_neighbor_comparison_source_scope_v1",
        "outcome": "A current-cutoff observational comparison is justified; automatic neighborhood expansion or deletion is not established. Shared D1 bars can connect evidence for review without defining a new spacing rule.",
        "author_answers": {"own_weak_origin_vs_held_boundary": own_answer,
                           "December_LP_and_held_confirmations": held_answer,
                           "April_movement_attribution": april_answer,
                           "September_ordinary_confirmation_control": sep_answer},
        "current_geometry": {
            "prices": [lower, upper], "dollar_gap": gap,
            "gap_percent_lower_quote_denominator": gap / lower * 100,
            "current_snapshot_prior_author_ATR": current_atr,
            "gap_in_current_snapshot_ATR": gap / current_atr,
            "ATR_known_at_ms": low_record["neighbor_ATR_postfilter"]["ATR_known_at_ms"],
            "current_ATR_not_backdated_to_April_or_December": True,
            "native_existing_fraction_scope": .015,
            "existing_held_priority_has_no_edge_for_this_pair": True,
            "upper_native_channels": channel_views,
            "lower_is_below_upper_channel_boundary_not_internal_to_it": True,
        },
        "causal_clocks": known_clock,
        "shared_bar_observations": {
            "full_closed_count": len(bars), "count": len(shared), "bars": shared,
            "Dec1_ordinary_lower_vs_LP_upper": dec1,
            "ordinary_contact_geometry_is_not_automatically_reaction_strength": True,
            "foreign_or_other_quote_role_transferred": False,
            "D1_ranges_do_not_reveal_intraday_visit_order": True,
        },
        "independent_evidence": {
            "upper_held_basis": proof,
            "lower_mirror_basis": low_record["origin_evidence"]["own_mirror_witness"],
            "lower_reaction_episodes": low_record["reaction_episodes"],
            "higher_boundary_fast_reaction_episodes": high_record["reaction_episodes"],
            "early_upper_contacts_are_historical_quote_observation_not_November_origin_backdating": True,
        },
        "source_supported_observation_contract": [
            "Use already observed native identities, ordinary contacts, held-side evidence and their proof clocks; preserve each quote's own event role.",
            "Link two existing lines for inspection when an actually closed bar spans both or both have endpoint observations on that bar. This is a descriptive relation with no score, equivalence, merge radius or exclusion output.",
            "Compare independently held boundary evidence with the other line's independent foundation and later episode attribution at a stated cutoff. Keep candidate availability distinct from historical quote geometry.",
            "If a specific trade direction is supplied, the next known level can be described as an obstruction; the direction cannot be invented to choose one permanent winner.",
        ],
        "why_not_a_ready_veto": [
            "The lower83774.3 is outside the detected85211.1–91902.7 channel; shared bars do not turn it into an internal line of that channel.",
            "The author prefers85211 and rejects83774 in this exact comparison, but has not supplied a universal definition of same trading zone or a replacement for the revoked spacing rule.",
            "Large D1 bars can span several independent levels. Range overlap neither proves common causal ownership nor counts as clean confirmation of both lines.",
            "The Dec1 same endpoint is ordinary at83774.3 and LP at85211.1; a broad role-transfer veto contradicts the explicitly accepted Sep18 confirmation of117896.7.",
            "The full upper held proof is known only after Dec17; its native channel observation ends Jan4. Neither can protect or condemn the lower episode at its Dec1 close or the April contact.",
            "Current source evidence warrants researching reaction attribution or a descriptive comparison relation; it does not justify widening1.5%, replacing it with an overlap count, or removing every mirror lacking a held group.",
        ],
        "primary_contexts": primary, "code_scope": code_evidence,
        "checks": checks, "all_checks_passed": all(checks.values()),
        "source_review_only": True, "score_or_selection_changes": False,
        "candidate_or_runtime_changed": False, "new_numeric_rule": False,
        "new_questions": [], "generic_veto_established": False,
        "research_selection_promotion_allowed": False, "production_promotion_allowed": False,
    }
    bind(Path(__file__))
    report["source_hashes"] = HASHES
    out = HERE / "review.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(dict(all_checks_passed=report["all_checks_passed"], checks=len(checks),
                          source_hashes=len(HASHES), shared_bars=len(shared),
                          gap_percent=gap / lower * 100, gap_ATR=gap / current_atr,
                          sha256=hashlib.sha256(out.read_bytes()).hexdigest())))
    if not report["all_checks_passed"]:
        raise SystemExit([k for k, v in checks.items() if not v])


if __name__ == "__main__":
    main()
