"""Bounded J237 source/causal trace. Writes only adjacent j237_review.json.

Uses saved records, literal OHLC and source text; no discovery, PN or selection.
Run: python -X utf8 -B <this file>
"""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / "knowledge_bot").is_dir())
T = HERE.parent
DAY = 86_400_000
BINDINGS = {}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def bind(path):
    BINDINGS[path.relative_to(ROOT).as_posix()] = sha(path)


def read(path):
    bind(path)
    return json.loads(path.read_text(encoding="utf-8-sig"))


def utc(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc).isoformat()


def passage(relative, start, end, supports, limit):
    path = ROOT / relative
    bind(path)
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    return {
        "path": relative, "line_start": start, "line_end": end,
        "sha256": sha(path), "exact_context": "\n".join(lines[start - 1:end]),
        "supports": supports, "does_not_establish": limit,
    }


def main():
    journal_path = ROOT / "_knowledge_base/user_level_feedback.jsonl"
    bind(journal_path)
    journal_lines = journal_path.read_text(encoding="utf-8-sig").splitlines()
    journal = json.loads(journal_lines[236])
    snapshot = read(T / "contact_density_review_20261020/result/snapshot.json")
    preselection = read(T / "contact_density_review_20261020/result/preselection.json")
    raw = read(T / "full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json")["bars"]
    bars = [b for b in raw if b["open_time_ms"] + DAY <= snapshot["as_of_ms"]]
    row = next(r for r in snapshot["selection_audit"] if r["price"] == 95700.1)
    native = next(r for r in preselection if r["price"] == 95700.1)
    prior = read(T / "strength_resume_20261020/Apr6_diagnosis.json")
    removals = read(T / "confirmed_limit_strength_20261019/additional_removals.json")
    prior_removal = next(r for r in removals["records"] if r["identity"]["price"] == 95700.1)
    collateral = read(T / "collateral_level_review_20261019/mechanism_review.json")
    prior_questions = read(T / "strength_resume_20261020/questions.json")
    apr6_alignment = read(T / "author_local_strength_20261019/author_alignment.json")
    read(T / "local_level_revision_20261020/source_preferences_v22.json")
    code_path = T / "contact_density_review_20261020/candidate/engine/level_selection.py"
    params_path = T / "contact_density_review_20261020/candidate/engine/level_discovery.py"
    bind(code_path)
    bind(params_path)
    code = code_path.read_text(encoding="utf-8-sig").splitlines()
    params = params_path.read_text(encoding="utf-8-sig")

    price = row["price"]
    offset = row["bsu_index"] - native["bsu_index"]
    profile = native["structure"]
    episode, = row["reaction_episodes"]
    best = episode["best"]
    context = best["stopping_context"]
    mirror = row["origin_evidence"]["own_mirror_witness"]
    contact = next(e for e in profile["events"] if e["index"] + offset == best["index"] and e["confirms_level"])
    contact_bar = bars[best["index"]]
    known_bar = bars[best["known_index"]]
    atr = contact["atr"]
    gap = contact_bar["low"] - price
    arrival = (bars[best["index"] - 3]["close"] - bars[best["index"] - 1]["close"]) / atr
    tail = (min(contact_bar["open"], contact_bar["close"]) - contact_bar["low"]) / atr
    distance = (known_bar["close"] - price) / atr
    decomposition = {
        "episode_quality": best["quality"], "episode_count_bonus": 0.4,
        "precise_contact_bonus": 0.35 * min(profile["precise_contact_count"], 4),
        "mirror_bonus": 1.0, "clean_limit_bonus": 0.0,
        "round_and_inflection_and_higher_timeframe_bonus": 0.0,
        "origin_evidence_bonus": row["origin_evidence"]["strength_bonus"],
        "type_confluence_bonus": row["type_confluence"]["strength_bonus"],
        "interaction_chop_penalty": -4.0 * row["interaction_chopping"]["fraction"],
    }
    historical_contacts = [
        e for e in journal["structure"]["events"] if e.get("confirms_level")
    ]
    historic_may7 = next(e for e in historical_contacts if e["time"].startswith("2025-05-07"))
    prior_case = next(r for r in prior["active_BASE_same_sign_scan"]["records"] if r["price"] == price)
    selected_bars = []
    for i in [185, 188, *range(191, 200), 452]:
        b = bars[i]
        selected_bars.append({
            "global_index": i, "local_index": i - offset, "open_UTC": b["open_time"],
            "actual_close_UTC": utc(b["open_time_ms"] + DAY),
            "OHLC": {k: b[k] for k in ["open", "high", "low", "close"]},
            "close_minus_reviewed_line": b["close"] - price,
        })

    primary = [
        passage(
            "knowledge/catalog/lectures/44e0b8805b580f9c7690c0397623355cddbcf4bab9a964e030f03bc4846592a8/source_unit-0002.md",
            611, 645,
            "A meaningful turn stops incoming movement and produces an opposite move; a brief pause or one opposite bar is not automatically a trend inflection.",
            "This does not define a three-close arrival threshold, prohibit mirrors, or adjudicate May7/95724.2."),
        passage(
            "knowledge/catalog/lectures/44e0b8805b580f9c7690c0397623355cddbcf4bab9a964e030f03bc4846592a8/source_unit-0003.md",
            35, 99,
            "Opposite-side near contacts can establish a mirror; the earlier endpoint can be a plain wick. Existence and later strengthening factors remain distinguishable.",
            "No universal own-origin-reaction requirement or guarantee of working selection follows from a mirror label."),
        passage(
            "knowledge/catalog/lectures/21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0001.md",
            603, 661,
            "A later strong move actually stopped at the existing line can strengthen it; clear holding and precise contacts differ from ragged repeated sweeps.",
            "Neither nearby departure magnitude alone nor foreign-parent chop proves the author's exact attribution of this case. No automatic numerical veto is specified."),
    ]
    checks = {
        "journal237_exact_origin_price_kind": journal["price"] == price
        and journal["structure"]["kind"] == "L"
        and journal["bsu"]["time"].startswith("2025-05-03"),
        "journal_reason_verified": journal["note"] == "нету сильной реакции от уровня"
        and journal["reason_labels"] == ["Внутри канала или рыночного шума", "Нет сильной реакции от уровня"],
        "closed_input_and_offset": len(bars) == 701 and len(preselection) == 598 and offset == 152,
        "origin_is_actual_low": bars[row["bsu_index"]]["low"] == price,
        "historic_journal_already_contains_may7_and_may8_confirmation": historic_may7["price"] == 95724.2
        and historic_may7["reaction_confirmed_time"].startswith("2025-05-08"),
        "mirror_is_known_before_reaction": mirror["known_index"] == 193 < best["index"] == 197,
        "mirror_closed_clock": mirror["known_at_ms"] == bars[193]["open_time_ms"] + DAY,
        "working_episode_only_may7_to_may8": episode["index"] == 197 and episode["end_index"] == 198
        and best["known_index"] == 198,
        "tail_recomputed": abs(tail - context["tail_atr"]) < 1e-12,
        "arrival_recomputed": abs(arrival - context["arrival_atr"]) < 1e-12,
        "ordinary_distance_recomputed": abs(distance - best["distance_atr"]) < 1e-12,
        "prior_diagnosis_same_episode": prior_case["episode"] == episode,
        "no_own_turn_or_held_proof": not row["confirmed_inflection"]
        and not row["origin_evidence"]["confirmed_PN_research_route"]
        and not row["origin_evidence"]["own_reactions"]
        and row["origin_evidence"]["dense_group"] is None
        and not row.get("independent_held_limit_basis"),
        "no_continuous_support_hold_between_may3_and_may7": bars[194]["close"] < price
        and bars[195]["close"] < price and bars[196]["close"] > price
        and context["hold_indices"] == [],
        "known_params_for_arithmetic": "working_stop_lookback: int = 3" in params
        and "working_interaction_chop_penalty: float = 4.0" in params,
        "score_sum_exact": abs(sum(decomposition.values()) - row["strength_score"]) < 1e-12,
        "current_selection_still_conflicts_with_exact_rejection": row["decision"] == "kept",
        "previous_foreign_chop_not_reintroduced": "not a complete corrected selector" in collateral["ablation_conclusion"],
    }
    question = (
        "Ваш отказ от уровня BTC 95 700,1 — минимума 3 мая 2025 — уже сохранён. "
        "Уточню только позднее касание: 7 мая минимум был 95 724,2, а 8 мая цена закрылась на 103 240; "
        "перед этим 4–5 мая закрытия были ниже 95 700,1. "
        "Почему движение 7–8 мая здесь не является достаточным сильным подтверждением именно этой линии?"
    )
    report = {
        "schema": "J237_exact_author_reason_and_causal_reaction_review_v1",
        "scope": {
            "active_candidate": "contact_density_review_20261020/candidate",
            "supervision": "local_level_revision_20261020/source_preferences_v22.json",
            "saved_record_analysis_only": True, "full_corpus_search": False,
            "PN_discovery_selection_rerun": False, "no_runtime_labels_state_edits": True,
            "binding_live_AGENTS_or_state": False,
        },
        "author_fact": {
            "journal_path": journal_path.relative_to(ROOT).as_posix(), "physical_line": 237,
            "record_line_sha256": hashlib.sha256(journal_lines[236].encode("utf-8")).hexdigest(),
            "recorded_at": journal["recorded_at"], "action": journal["action"],
            "price": price, "kind": "L", "BSU": journal["bsu"],
            "note": journal["note"], "reason_labels": journal["reason_labels"],
            "scope": "Exact reviewed working-level rejection. This review does not create an existence-negative label or a permanent price blacklist.",
            "known_answer_not_to_repeat": "Why the author rejected the May3 line in general: weak reaction, channel/noise.",
            "historic_may7_contact": historic_may7,
            "historic_presence_limit": "The May7 contact and May8 confirmation were in the saved feedback structure. This does not prove which individual marker the author consciously assessed.",
        },
        "current_facts": {
            "global_origin_index": row["bsu_index"], "local_origin_index": native["bsu_index"],
            "local_offset": offset, "decision": row["decision"], "strength_score": row["strength_score"],
            "score_components_from_existing_formula": decomposition,
            "native_structure_qualified_index": profile["qualified_index"],
            "native_structure_qualified_bar": profile["qualified_time"],
            "native_structure_qualification_actual_close_UTC": utc(bars[profile["qualified_index"] + offset]["open_time_ms"] + DAY),
            "origin_evidence": row["origin_evidence"], "reaction_episode": episode,
            "reaction_contact": contact,
            "reaction_contact_actual_close_UTC": utc(contact_bar["open_time_ms"] + DAY),
            "reaction_evidence_actual_close_UTC": utc(known_bar["open_time_ms"] + DAY),
            "contact_gap_dollars": gap, "contact_gap_percent_of_line": 100 * gap / price,
            "contact_prior_author_ATR": atr, "recomputed_tail_ATR": tail,
            "recomputed_three_close_arrival_ATR": arrival,
            "recomputed_close_departure_ATR": distance,
            "bars": selected_bars,
            "own_origin_stopping_context": next(c for c in row["stopping_contacts"] if c["index"] == 193),
            "Jan17_native_contact_vs_working_role": {
                "native_reaction_confirmed_bar": "2026-01-20",
                "current_stopping_context": next(c for c in row["stopping_contacts"] if c["index"] == 452),
                "included_in_current_working_episodes": False,
                "historical_and_current_reaction_ATRs_not_interchangeable": True,
            },
            "availability_limit": "known_index names a bar, not its opening-time availability. These are saved witness times, not a full-discovery earliest-availability claim.",
        },
        "primary_contexts": primary,
        "established_interpretation": [
            "Current attribution follows the implemented tail-then-departure path; the final working choice still conflicts with exact J237 supervision.",
            "Mirror admission already exists before May7. Absent own May3 reaction does not prove absent foundation or justify a blanket mirror ban.",
            "May4/May5 below-line closes and May6 recovery rule out an uninterrupted May3-to-May7 support hold. They do not alone prove May7 cannot be a fresh retest.",
            "The negative three-close arrival is a net-close feature, not proof about intrabar stopping. Prior bounded controls already show that a universal sign veto affects accepted examples.",
            "Prior foreign chop for May7 refers to parent96113.4/Jan7 and95954.8/Jan13. The rejected broad mask cannot be restored just because its deletion matches J237.",
        ],
        "unestablished_hypotheses": [
            "Whether May7-to-May8 growth is insufficiently independent, belongs to a different boundary, or is outweighed by the earlier unstable holding.",
            "Which exact historical segment or channel boundary the author meant by the generic J237 channel/noise category.",
            "A reusable causal strength discriminator that explains this case while preserving allowed independent mirrors, PN, inflections and held retests.",
        ],
        "next_question": {
            "needed_for": "Specific late-contact attribution; not re-approval of the already rejected May3 line.",
            "proposed_not_sent": question,
            "requested_numeric_threshold": False,
            "existing_specific_answer_found_in_reviewed_sources": False,
            "search_scope": "Exact journal237, existing additional-removals/Apr6 diagnostics, and resolved question register; not a claim of exhaustive author-corpus absence.",
        },
        "Apr20_repeat_question_check": {
            "reviewed_resolved_question_ids": [q["id"] for q in prior_questions.get("resolved", [])],
            "existing_explicit_event_typing_gap": apr6_alignment["interpretation"]["unanswered_event_typing"],
            "finding": "No specific author explanation of Apr20 Low83882.7 against Apr6 High83774.3 was found in these addressed sources. Apr5 and Dec1 replies concern different identities; do not transfer them.",
            "scope": "Addressed-source check, not exhaustive corpus search; J237's separate unclear contact is May7.",
        },
        "prior_diagnostic_evidence": {
            "exact_J237_and_foreign_parents": prior_removal,
            "arrival_shortcut_limit": prior["interpretation"],
            "foreign_chop_ablation_conclusion": collateral["ablation_conclusion"],
        },
        "code_evidence": [
            {"path": code_path.relative_to(ROOT).as_posix(), "lines": [105, 174],
             "scope": "Tail can supply stopping basis without positive short-lookback arrival; held path separately requires own-side opens/closes."},
            {"path": code_path.relative_to(ROOT).as_posix(), "lines": [200, 257],
             "scope": "Ordinary departure uses closed-bar displacement/efficiency and event/context known indices."},
            {"path": code_path.relative_to(ROOT).as_posix(), "lines": [364, 374],
             "scope": "A genuine independently detected inflection is not replaced by a three-close shortcut."},
            {"path": code_path.relative_to(ROOT).as_posix(), "lines": [413, 423],
             "scope": "Existing strength arithmetic; no new coefficient or threshold."},
        ],
        "checks": checks, "all_checks_passed": all(checks.values()),
        "author_explanation_fully_resolved": False,
        "new_algorithm_rule_proposed": False,
        "research_candidate_change_allowed": False, "production_promotion_allowed": False,
    }
    bind(Path(__file__))
    report["source_hashes"] = BINDINGS
    path = HERE / "j237_review.json"
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"path": path.relative_to(ROOT).as_posix(),
                      "all_checks_passed": report["all_checks_passed"],
                      "checks": len(checks), "source_hashes": len(BINDINGS),
                      "sha256": sha(path)}, ensure_ascii=False))
    if not report["all_checks_passed"]:
        raise SystemExit("Failed: " + ", ".join(k for k, v in checks.items() if not v))


if __name__ == "__main__":
    main()
