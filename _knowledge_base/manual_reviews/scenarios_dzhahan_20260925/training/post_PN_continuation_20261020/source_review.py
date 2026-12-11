"""Primary source and existing-code scope review; no detector/selector execution."""
import ast
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / "knowledge_bot").is_dir())
T = HERE.parent
BINDINGS = {}


def bind(path):
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    BINDINGS[path.relative_to(ROOT).as_posix()] = digest
    return digest


def read(path):
    bind(path)
    return json.loads(path.read_text(encoding="utf-8-sig"))


def passage(relative, start, end, meaning, limit):
    path = ROOT / relative
    digest = bind(path)
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    return dict(path=relative, sha256=digest, start_line=start, end_line=end,
                exact_context="\n".join(lines[start - 1:end]), supports=meaning,
                does_not_establish=limit)


def function(relative, name):
    path = ROOT / relative
    bind(path)
    text = path.read_text(encoding="utf-8-sig")
    node = next(n for n in ast.parse(text).body if isinstance(n, ast.FunctionDef) and n.name == name)
    return dict(path=relative, name=name, start_line=node.lineno, end_line=node.end_lineno,
                exact_code="\n".join(text.splitlines()[node.lineno - 1:node.end_lineno]))


def main():
    answer = read(HERE / "author_reply.json")
    quote = answer.get("verbatim", answer.get("exact_user_answer", answer.get("answer")))
    if not isinstance(quote, str):
        raise ValueError("author_reply requires a verbatim text field")
    raw = read(T / "full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json")
    historical = read(T / "btc_historical_confirmations_20261013/author_instruction.json")
    prior = read(T / "directional_reaction_resume_20261020/source_scope/comparison.json")
    clarification = read(T / "breakout_strength_attribution_20261020/may7_clarification/author_reply.json")
    journal_path = ROOT / "_knowledge_base/user_level_feedback.jsonl"
    bind(journal_path)
    j237 = json.loads(journal_path.read_text(encoding="utf-8-sig").splitlines()[236])
    code = [
        function("knowledge_bot/scenario_no_reaction_review.py", "validate_no_reaction_review"),
        function("knowledge_bot/scenario_no_reaction_breakout.py", "apply_reviewed_no_reaction_breakout"),
    ]
    lecture = "knowledge/catalog/lectures/"
    primary = [
        passage(lecture + "01119c2a773e33bc22201b1b3aa9e35449d3ab56a43f49320281a6b1dd8785f6/source_unit-0001.md",
                141, 163,
                "Failure to sell back a substantial part of an upward PN bar, in the surrounding market context, is described as absence of pullback and a continuation premise.",
                "The example's two days/half-bar are not a newly established universal timer or retracement threshold; absence of pullback does not mean no downward tick or no lower daily close."),
        passage(lecture + "13e08c14172fffa52f4a71dbbf49c1aee059a4b7a69a754834ded7958ee646ec/source_unit-0002.md",
                85, 95,
                "Lack of pullback after a strong/PN move can support continuation/breakout in combination with retest context.",
                "It is not proof of a new stopped move at every later wick, nor automatic strengthening of any nearby older level."),
        passage(lecture + "20dee445cff73c0b6e9820009610618d3d45d6cab70e1e16a40916275c37d52c/source_unit-0002.md",
                285, 301,
                "No pullback after PN is one continuation premise in a larger context, including remaining room and accumulation.",
                "No deterministic continuation or entry is guaranteed. The numerical illustrative discussion does not become a new mechanical rule."),
        passage(lecture + "20dee445cff73c0b6e9820009610618d3d45d6cab70e1e16a40916275c37d52c/source_unit-0001.md",
                187, 207,
                "This separate example discusses lower-timeframe accumulation inside a PN bar near its high and acknowledges possible continuation.",
                "Accumulation INSIDE that PN bar is a separate condition. It cannot be substituted for this reply's accumulation AFTER July2; D1 bars cannot prove intraday accumulation."),
    ]
    dates = {"2025-05-06", "2025-05-07", "2025-07-02", "2025-07-03", "2025-07-04", "2025-07-06", "2025-07-07"}
    bars = {b["open_time"][:10]: {
        "date_UTC": b["open_time"][:10], "global_index": i,
        "known_after_close_ms": b["open_time_ms"] + 86_400_000,
        **{k: b[k] for k in ["open", "high", "low", "close"]}
    } for i, b in enumerate(raw["bars"]) if b["open_time"][:10] in dates}
    vcode, bcode = (c["exact_code"] for c in code)
    checks = {
        "new_reply_mentions_July2_PN": "2 июля 2025" in quote and "пн" in quote.lower(),
        "new_reply_rejects_stop_explanation": "не скажу" in quote.lower() and "7 июля 2025" in quote,
        "historic_July7_support_source_preserved": "7 июля 2025" in historical["exact_text"],
        "J237_negative_still_exact": j237["price"] == 95700.1 and j237["note"] == "нету сильной реакции от уровня",
        "May7_no_close_near_still_explicit": clarification["interpretation"]["close_near_level_premise"] is False,
        "qualitative_no_fall_is_not_literal_monotone_closes": bars["2025-07-04"]["close"] < bars["2025-07-03"]["close"]
        and bars["2025-07-04"]["close"] < bars["2025-07-02"]["close"],
        "validator_requires_author_supervision_and_near_close": "explicit_author_supervision" in vcode
        and "prior_close_near_level_confirmed" in vcode,
        "validator_requires_specific_H1_review": "len(adhesion_bars) != 2" in vcode
        and "known + 2 * HOUR" in vcode,
        "validator_not_automatic_detector": "automatic_detector_implemented=False" in vcode,
        "breakout_execution_has_separate_observed_crossing": "observed_crossing=crossed" in bcode
        and "original_entry_trigger_reused=False" in bcode,
    }
    fields = {
        "July": {
            "prior_PN_bar_date_UTC": "2025-07-02", "prior_PN_author_confirmed": True,
            "numeric_PN_measurement": "Separate observation; not recomputed in this source review.",
            "no_pullback_after_PN_author_confirmed": True,
            "accumulation_author_confirmed": True,
            "accumulation_temporal_relation": "after_PN_bar",
            "exact_accumulation_start_end_supplied": False,
            "intraday_accumulation_inside_July2_PN": None,
            "July4_false_breakout_author_confirmed": True,
            "July4_followed_by_some_upward_movement_author_confirmed": True,
            "July7_independent_stopped_pullback_confirmed": None,
            "July7_stopped_pullback_explanation_rejected": True,
            "historical_July7_support_for_August29_revoked": False,
            "continuation_premise_direction": "long",
            "new_working_origin_or_BSU_assigned": False,
        },
        "May": {
            "preceding_growth_date_UTC": "2025-05-06",
            "good_growth_author_confirmed": True,
            "May7_inside_already_started_growth_author_confirmed": True,
            "no_fall_after_good_growth": True,
            "no_fall_statement_qualification": "Author says at most this can be said; do not convert it to a stronger PN-specific premise.",
            "May6_PN_author_confirmed": None,
            "no_pullback_after_PN_author_confirmed": None,
            "May7_close_near_level": False,
            "J237_working_rejection_retained": True,
        },
        "general": {
            "no_pullback_after_PN_supports_continuation": True,
            "universal_no_pullback_size_or_duration": None,
            "continuation_guaranteed": False, "entry_authorized": False,
            "universal_low_to_long_ban": False,
            "LP_positive_level_strength_authorized": False,
        },
    }
    report = {
        "schema": "primary_post_PN_continuation_source_scope_v1",
        "source_review_only": True, "author_verbatim": quote,
        "recommended_precise_annotations": fields, "primary_contexts": primary,
        "actual_bar_observations": bars,
        "code_evidence": code,
        "existing_mechanism_scope": [
            "scenario_no_reaction_review is a validator of explicitly source-bound manual review, not an autonomous general detector of D1 accumulation/no-pullback.",
            "Its PN version requires a particular two-to-two D1 premise tie, explicit near-close, an observed opposite D1 false breakout and reviewed first two H1 bars. The current reply supplies none of those combined requirements.",
            "Its no-PN version requires explicit false PN/no-pullback-after-PN labels and a one-to-one tie. May6 PN is unknown here, not author-false; this branch must not be fabricated either.",
            "Numeric PN evidence and author PN classification are explicitly separate in the validator. Preserve that separation if a later market calculation disagrees.",
            "scenario_no_reaction_breakout additionally validates the reviewed H1 OHLC after their close and requires an observed directional crossing. Its two-H1 and30-hour lifecycle belong to that reviewed scenario; do not copy them into this D1 annotation.",
            "Neither mechanism is connected here to working-level strength, raw-origin deletion or a new entry. This reply does not make their conditions satisfied.",
        ],
        "prior_hypothesis_resolution": {
            "prior_comparison_source": (T / "directional_reaction_resume_20261020/source_scope/comparison.json").relative_to(ROOT).as_posix(),
            "newly_stopped_July7_pullback_hypothesis": "Not affirmed; author explicitly corrected this explanation.",
            "measured_July7_lower_close_and_May7_higher_close": "Facts remain, but the author did not choose these as the general discriminator.",
            "answered_question": prior["remaining_question"]["proposed_not_sent"],
            "repeat_question_or_upper_level_lookup_needed": False,
            "universal_mechanical_discriminator_established": False,
        },
        "limits": [
            "Accumulation after PN and accumulation inside PN have different temporal scopes; do not infer intrabar structure from D1.",
            "No-fall/no-pullback is the author's qualitative continuation context, not equality/monotonicity of all closes or a zero retracement condition.",
            "Do not backdate a fully observed sequence to the PN bar's open; exact first algorithmic recognition remains unestablished.",
            "The existing July historical support label and J237 refusal are retained. Changed explanation is not a new price-selection rule.",
            "No new timer, retracement fraction, threshold, score weight or runtime override is introduced.",
        ],
        "checks": checks, "all_checks_passed": all(checks.values()),
        "new_questions": [], "algorithm_changed": False, "new_candidate_created": False,
        "research_promotion_allowed": False, "production_promotion_allowed": False,
    }
    bind(Path(__file__))
    report["source_hashes"] = BINDINGS
    out = HERE / "source_review.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"all_checks_passed": report["all_checks_passed"], "checks": len(checks),
                      "source_hashes": len(BINDINGS), "sha256": hashlib.sha256(out.read_bytes()).hexdigest()}))
    if not report["all_checks_passed"]:
        raise SystemExit(", ".join(k for k, v in checks.items() if not v))


if __name__ == "__main__":
    main()
