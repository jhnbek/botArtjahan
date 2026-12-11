"""Preserve the latest exact author reply and bounded primary-source interpretation.

Creates new evidence files only. Does not modify runtime, supervision or old reports.
"""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[5]
STAGE = Path(__file__).resolve().parent
T = "_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training/"


def digest(path):
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


def ref(path):
    return {"path": path, "sha256": digest(path)}


def excerpt(path, first, last, meaning, context_read):
    lines = (ROOT / path).read_text(encoding="utf-8").splitlines()
    return {**ref(path), "source_kind": "primary_lecture_transcript",
            "lines": [first, last], "context_read_lines": context_read,
            "quote": "\n".join(lines[first - 1:last]), "limited_meaning": meaning}


def save(name, value):
    with (STAGE / name).open("x", encoding="utf-8", newline="\n") as f:
        json.dump(value, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(name, digest((STAGE / name).relative_to(ROOT).as_posix()))


author_quote = ('посмотри в базе данных, когда бар считается пн?\n\n'
                'другой момент: я посмотрел часовик, на часовике есть накопление внутри этой дневки. '
                'А по правилу из баы данных ,если бар даже и был пн на дневке, но внутри этого бара '
                'на часовике было накопление, то в данном случае у нас не работает правило '
                '"после пн бара будет откат"')
rounding_rel = T + "general_chop_minute_audit_20261008/author_rounding38_context.json"
rounding = json.loads((ROOT / rounding_rel).read_text(encoding="utf-8"))
binding = rounding["proposed_review_binding"]
definition_path = "knowledge/catalog/lectures/1627fea7259a92d6d338819aa97614453c9225eaab35c1762e19db2d34472b69/transcript_segment-0001.md"
exception_path = "knowledge/catalog/lectures/a596b3431b6f215ca6d00b62f7cc1c54fa2cca6621538e28e787fbb578eca455/transcript_segment-0001.md"
confirmation_path = "knowledge/catalog/lectures/9365be85e0b90fca870479aa3d9f0faf0c9183a9e5c8858a517ba35c7e4a0383/transcript_segment-0002.md"
qualified_path = "knowledge/catalog/lectures/20dee445cff73c0b6e9820009610618d3d45d6cab70e1e16a40916275c37d52c/transcript_segment-0001.md"
primary = [
    excerpt(definition_path, 71, 91,
            "The ATR discussion measures low-to-high, explicitly not open-to-close; its 0.5/1.5 filter concerns bars used to estimate ATR, not a fresh PN classification threshold.", [31, 191]),
    excerpt(definition_path, 125, 143,
            "The lecture calls an unusually large bar approximately 1.8 ATR or larger relative to normal bars. Together with the preceding range discussion this is a full-range context, not the later project real-body 1.6 rule. Inclusive wording varies; no new boundary is installed here.", [31, 191]),
    excerpt(exception_path, 199, 219,
            "PN is ordinarily a reversal premise, but the lecture immediately requires examining how the movement occurred inside the bar and recognizes exceptions. Its spoken 90% is not a measured backtest statistic.", [105, 305]),
    excerpt(exception_path, 233, 275,
            "Sharp vertical intrabar movement is contrasted with gradual movement and accumulation bases. Accumulation inside the PN bar supports continuation and removes the simple expected-pullback interpretation; the bar remains called PN. The illustrative 15 minutes/3 hours are not universal thresholds.", [105, 305]),
    excerpt(confirmation_path, 479, 487,
            "A daily PN-looking bar can continue when its intraday progress was smooth and gradual; the class is retained rather than renamed ordinary.", [465, 507]),
    excerpt(qualified_path, 197, 219,
            "Another discussion gives a more specific close-at-high plus intrabar-accumulation example and a personal trading reservation. This narrower example does not add a ten-percent-wick prerequisite to the broader accumulation/pullback exception.", [181, 225]),
]
answer = {
    "schema": "author_intraday_accumulation_PN_pullback_exception_source_v1",
    "scenario_id": 38,
    "authority": "latest_direct_author_chat_answer",
    "recorded_date": "2026-10-08",
    "author_answer_exact": author_quote,
    "quote_preservation": "Verbatim wording, paragraph break, spelling and punctuation supplied by root from the current user message; no normalization.",
    "previous_question_context": "The prior question contrasted removing or retaining the old PN approach premise. The author instead confirms the accumulation exception and asks to inspect the primary PN definition; the reply is not a binary confirmation of either numeric classifier.",
    "case_binding": {k: binding[k] for k in ("market_symbol", "market_category", "level", "signal_daily_bar", "known_at_ms")},
    "causal_scope": {
        "intraday_interval_start_ms": binding["signal_daily_bar"]["open_time_ms"],
        "intraday_interval_end_ms_exclusive": binding["known_at_ms"],
        "source_observation": "H1 accumulation inside the original closed D1, not H1 on the entry day.",
        "exact_accumulation_H1_subsequence_supplied_by_author": False,
        "manual_author_annotation": True,
        "automatic_accumulation_detector_claimed": False,
        "known_at_ms_is_causal_binding_not_new_author_timestamp": True,
    },
    "interpretation_separate_from_quote": {
        "intraday_accumulation_confirmed": True,
        "PN_expected_pullback_SHORT_premise_applicable": False,
        "PN_class_retracted": False,
        "numeric_PN_threshold_confirmed_by_this_answer": False,
        "numeric_PN_threshold_changed": False,
        "automatic_LONG_vote_added_for_accumulation": False,
        "automatic_entry_permission_from_accumulation_alone": False,
        "original_rounding_LONG_premise_preserved": True,
        "compression_LONG_premise_preserved": True,
        "D1_false_breakout_SHORT_premise_preserved": True,
        "close_at_extreme_LONG_premise": False,
        "close_at_extreme_reason": "The upper wick is 17.6976168771974% of the real body, exceeding the independent author limit of 10%; accumulation does not waive this size condition.",
        "resolved_corrected_caption_counts": {"long": 2, "short": 1},
        "resolved_corrected_caption_LONG": ["поджатие снизу", "закругление"],
        "resolved_corrected_caption_SHORT": ["ложный пробой"],
        "count_scope": "This original five-item caption as corrected by the later wick rule and current accumulation exception; not a claim that the generic ledger can detect every author premise.",
        "runtime_implementation_scope": "Source-bound context only. The current ledger has no generic PN-approach vote; this review prevents restoring an inapplicable historical PN SHORT premise and supports accurate case context, not removal of an existing automatic PN vote.",
    },
    "supersession": {
        "supersedes_pending_choice_for_PN_pullback_SHORT_applicability": True,
        "does_not_choose_new_PN_classifier": True,
        "old_PN_and_source_context_reports_preserved": True,
        "prior_report": ref(T + "general_chop_minute_audit_20261008/pn38_source_check.json"),
    },
    "original_rounding_source": ref(rounding_rel),
    "strict_wick_rule_source": rounding["strict_close_at_high"]["source"],
    "primary_KB_exception": [{**ref(exception_path), "lines": [233, 275]}, {**ref(confirmation_path), "lines": [479, 487]}],
    "runtime_changed_by_this_file": False,
    "labels_changed": False,
    "automatic_order_execution_allowed": False,
}
save("author_accumulation38_resolution.json", answer)
pn_rel = T + "general_chop_minute_audit_20261008/pn38_source_check.json"
scope = {
    "schema": "bounded_primary_PN_accumulation_scope_review_v1",
    "scenario_id": 38,
    "author_source": ref(T + "general_chop_minute_audit_20261008/author_accumulation38_resolution.json"),
    "primary_KB": primary,
    "definition_distinctions": {
        "lecture": "Relative unusually large movement: the lesson uses roughly 1.8 ATR in a preceding full high-low range discussion.",
        "ATR_estimation_filter": "The lecture's 0.5–1.5 inclusion band is distinct from PN classification; the current supplied Pine ATR formula remains unchanged.",
        "later_project_revision": "The saved Sept25 amendment uses real-body >=1.6 prior ATR; its documentation is not the same as a verbatim fresh user confirmation. The old bar_rules review itself still says2.5.",
        "latest_reply": "Confirms accumulation and cancels the PN-pullback premise for this bar regardless of the unresolved naming comparison; does not confirm1.6, restore1.8, or revokePN.",
        "numbers_case38": {"open": 2614.43, "high": 2795.19, "low": 2588.66, "close": 2768.01,
                           "body": 153.58, "range": 206.53, "prior_author_ATR": 99.994,
                           "body_prior_ATR": 153.58 / 99.994, "range_prior_ATR": 206.53 / 99.994,
                           "upper_wick_body_fraction": 27.18 / 153.58},
        "different_measurements_not_rounding_noise": True,
    },
    "scope_limits": [
        "Apply the explicit accumulation exception to the described closed D1; no invented H1 bar-count, duration, range-ratio or accumulation detector.",
        "Preserve PN classification separately from whether PN supports an opposite-direction pullback premise.",
        "Do not infer a new LONG vote or immediate H1 entry merely from suppressing the PN SHORT premise.",
        "Keep the original independently numbered rounding and compression, the D1 false breakout, and the strict wick/body rule.",
        "Do not reinterpret the source as permission to change active ATR or historical labels.",
    ],
    "source_chain": [ref(pn_rel), ref(rounding_rel),
                     ref("_knowledge_base/manual_reviews/paranormal_body_1_6_20260925/README.md"),
                     ref("_knowledge_base/manual_reviews/paranormal_body_1_6_20260925/active_methodology.json"),
                     ref("_knowledge_base/manual_reviews/bar_rules_20260925/review.json"),
                     ref("_knowledge_base/manual_reviews/anchor_size_review_20260925/review.json")],
    "new_threshold_or_detector": False,
    "runtime_or_historical_files_modified": False,
    "all_evidence_hashes_verified": True,
    "source_sha256": {row["path"]: row["sha256"] for row in primary},
}
scope["source_sha256"].update({row["path"]: row["sha256"] for row in scope["source_chain"]})
scope["source_sha256"][scope["author_source"]["path"]] = scope["author_source"]["sha256"]
save("accumulation38_source_scope.json", scope)
