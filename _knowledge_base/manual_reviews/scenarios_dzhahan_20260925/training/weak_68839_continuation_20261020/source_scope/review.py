"""Bounded source interpretation of the new 68839 reply; no model execution."""
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / "knowledge_bot").is_dir())
T = HERE.parent.parent
HASHES = {}


def bind(path):
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    HASHES[path.relative_to(ROOT).as_posix()] = digest
    return digest


def read(path):
    bind(path)
    return json.loads(path.read_text(encoding="utf-8-sig"))


def passage(relative, first, last, supports, limits):
    path = ROOT / relative
    digest = bind(path)
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    return dict(path=relative, sha256=digest, line_start=first, line_end=last,
                exact_context="\n".join(lines[first - 1:last]),
                supports=supports, does_not_establish=limits)


def verbatim(value):
    for key in ("verbatim", "exact_user_answer", "exact_text", "answer", "user_reply"):
        if isinstance(value.get(key), str):
            return value[key]
    raise ValueError("missing direct author verbatim")


def main():
    answer = read(HERE.parent / "author_reply.json")
    quote = verbatim(answer)
    index = read(T / "author_correction_kb_alignment_20261007/context_index.json")
    navigation = read(T / "author_correction_kb_alignment_20261007/levels/primary_contexts.json")
    previous = read(T / "collateral_level_review_20261019/source_review.json")
    previous_mechanism = read(T / "collateral_level_review_20261019/mechanism_review.json")
    july = read(T / "post_PN_continuation_20261020/author_reply.json")
    july_review = read(T / "post_PN_continuation_20261020/source_review.json")
    accepted = read(T / "btc_historical_confirmations_20261013/author_instruction.json")
    rows = read(T / "contact_density_review_20261020/result/preselection.json")
    snapshot = read(T / "contact_density_review_20261020/result/snapshot.json")
    raw = next(r for r in rows if r["price"] == 68839.0)
    audit = next(r for r in snapshot["selection_audit"] if r["price"] == 68839.0)
    mirror = audit["origin_evidence"]["own_mirror_witness"]
    journal_path = ROOT / "_knowledge_base/user_level_feedback.jsonl"
    bind(journal_path)
    journal = journal_path.read_text(encoding="utf-8-sig").splitlines()
    neighbors = [{"physical_line": number, "record": json.loads(journal[number - 1]),
                  "not_the_exact_68839_origin": True, "label_transfer_allowed": False}
                 for number in (227, 228)]
    # Retain the source author's wording, but avoid large nested auto evidence.
    for entry in neighbors:
        entry["record"] = {k: v for k, v in entry["record"].items()
                           if k in ("price", "symbol", "action", "note", "reason_labels",
                                    "reason_codes", "bsu", "recorded_at")}
    lecture = "knowledge/catalog/lectures/"
    primary = [
        passage(lecture + "44e0b8805b580f9c7690c0397623355cddbcf4bab9a964e030f03bc4846592a8/source_unit-0002.md",
                609, 645,
                "An inflection requires that incoming movement actually stops at the point and meaningful movement develops in the opposite direction. A small pause or one turned bar is distinguished from that role.",
                "This defines an inflection, not a mandatory prerequisite for every mirror or later confirmation. No fixed horizon, minimum departure, close-count or arrival-sign threshold is supplied."),
        passage(lecture + "21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0001.md",
                591, 609,
                "A movement actually stopping at an already drawn line can strengthen that line; clear strikes into its price are distinguished from merely having nearby bars.",
                "A later displacement measured from an arbitrary nearby wick does not by itself demonstrate such a stop. Older positive LP wording does not override later direct author exclusions."),
        passage(lecture + "21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0001.md",
                633, 661,
                "Clear boundaries that hold repeated precise contacts are contrasted with broad swings, deep repeated penetrations and an accumulation lacking clear edges.",
                "No universal crossing-count cutoff, contact-count score or ban on every internal line is given; crossing and ordinary confirmation are not interchangeable counts."),
        passage(lecture + "21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0001.md",
                35, 95,
                "Mirror precision and limit-contact density are distinct strengthening factors. Repeated same-price contacts can add support, and an older PN occurrence may remain relevant years later.",
                "Contact count and shorter gaps are not universal working-selection guarantees, expiry rules, or a reason to delete every sparse historical mirror."),
        passage(lecture + "44e0b8805b580f9c7690c0397623355cddbcf4bab9a964e030f03bc4846592a8/source_unit-0003.md",
                75, 107,
                "An earlier plain wick plus a later opposite-side contact can form a mirror; the earlier wick need not have been an independent strong stop.",
                "Existence of a mirror does not compel keeping it in the current working set after a direct author weakness decision."),
        passage(lecture + "d2af887d151ae7ce0efdca090f3c9c1cdc71200e6afa760f64582f1b57e3fcdf/source_unit-0001.md",
                205, 227,
                "The lecturer explicitly says chop does not erase a previously existing level, describes a struggle around it, and separates that existence from being able to trade it until a new clean confirmation.",
                "This is not a universal positive strength vote for chop and cannot overrule the present author rejection. Conversely, a total-crossings veto would erase the source's existence/tradability distinction."),
        passage(lecture + "13e08c14172fffa52f4a71dbbf49c1aee059a4b7a69a754834ded7958ee646ec/source_unit-0002.md",
                85, 95,
                "Absence of pullback after a strong/PN move is a continuation or breakout premise in its wider context.",
                "That directional premise is not an automatic stop, reversal, strength bonus for a nearby old wick, or entry permission. Do not infer that the August episode has the July PN setup."),
    ]
    manifests = [index["source_sha256"], previous["source_hashes"], july_review["source_hashes"]]
    reused_bindings = [{
        "path": p["path"],
        "previous_hashes": sorted({m[p["path"]] for m in manifests if p["path"] in m}),
        "current_sha256": p["sha256"],
    } for p in primary]
    checks = {
        "exact_new_reply_weak_chopped_continuation": all(s in quote for s in
            ("слабый", "пилится", "20 августа", "не показатель", "двжиение")),
        "exact_origin_is_Feb8_Low68839": raw["bsu_time"] == "2026-02-08T00:00:00+00:00"
            and raw["structure"]["kind"] == "L" and raw["price"] == 68839.0,
        "old_mirror_pair_is_still_saved": mirror["indices"] == [474, 492]
            and [c["kind"] for c in mirror["contacts"]] == ["L", "H"]
            and [c["price"] for c in mirror["contacts"]] == [68839.0, 68841.7],
        "saved_mirror_proof_does_not_fabricate_own_reaction": mirror["own_reaction_fabricated"] is False
            and mirror["research_admission_evidence_only"] is True,
        "August20_is_saved_later_episode_not_origin": any(e["index"] == 667 for e in audit["reaction_episodes"])
            and audit["bsu_index"] == 474 < 667,
        "earlier_68839_unknown_not_retroactively_rewritten": previous["findings"]["68839"]["author_working_label"] is None,
        "prior_neighbor_rejections_are_different_prices": all(e["record"]["price"] != 68839.0 for e in neighbors),
        "July7_stopping_explanation_corrected": july["interpretation"]["July"]["July7_separate_stopped_pullback_explanation_rejected"] is True,
        "July7_historical_confirmation_not_revoked": july["interpretation"]["July"]["July7_historical_level_confirmation_revoked"] is False
            and "7 июля 2025" in accepted["exact_text"],
        "July_accumulation_after_not_inside_PN": july["interpretation"]["July"]["accumulation_temporal_relation"] == "after_PN_not_inside_PN",
        "primary_bindings_match_existing_navigation_or_reviews": all(
            p["previous_hashes"] and all(h == p["current_sha256"] for h in p["previous_hashes"])
            for p in reused_bindings),
        "navigation_has_separate_mirror_chop_density_and_reaction_scopes": all(
            k in navigation for k in ("mirror", "chop", "limit_density", "weak_reaction")),
    }
    report = {
        "schema": "68839_continuation_vs_level_strength_primary_scope_v1",
        "author_verbatim": quote,
        "exact_case_interpretation": {
            "symbol": "BTCUSDT", "interval": "1d", "price": 68839.0,
            "origin_date_UTC": "2026-02-08", "kind": "L",
            "working_selection": False,
            "author_reasons": ["weak", "frequent_chop", "August20_growth_not_sufficient_strength_because_movement_continued_without_stop"],
            "raw_level_existence_author_label": None,
            "native_mirror_geometry_rejected_by_author": False,
            "August20_growth_attributed_as_sufficient_level_reaction": False,
            "August20_PN_or_no_pullback_after_PN_author_label": None,
            "exact_uninterrupted_interval_or_universal_monotone_closes_defined": False,
            "new_numeric_threshold": None,
        },
        "native_saved_evidence_not_recomputed": {
            "origin": {"price": raw["price"], "local_index": raw["bsu_index"],
                       "global_index": audit["bsu_index"], "time": raw["bsu_time"]},
            "own_ordinary_mirror_witness": mirror,
            "current_decision": audit["decision"], "current_score": audit["strength_score"],
            "reaction_episodes": audit["reaction_episodes"],
            "interpretation": "The saved ordinary mirror and the later August displacement are separate facts. The new answer rejects working sufficiency; this source report neither removes the raw mirror nor runs a score correction.",
        },
        "comparison_with_v26": {
            "July7_stop_explanation_author_confirmed": False,
            "July7_independent_stop_absence_as_universal_fact": None,
            "July2_PN_and_after_PN_accumulation": july["interpretation"]["July"],
            "accepted_historical_107432_confirmation_verbatim": accepted["exact_text"],
            "accepted107432_or_historicalJuly7_revoked": False,
            "contrast": "68839 now has an explicit working refusal. The author corrected the July7 stop explanation while preserving the accepted historical support for107432. Thus lack of an independently stopped pullback cannot be a universal veto for a mirror or confirmation.",
        },
        "primary_contexts": primary,
        "source_navigation": {
            "context_index_used": (T / "author_correction_kb_alignment_20261007/context_index.json").relative_to(ROOT).as_posix(),
            "level_scopes_used": ["weak_reaction", "mirror", "chop", "limit_density"],
            "prior_collateral_review_used_without_rerunning_source_sweep": True,
            "previous_unknown_label_is_historical": True,
            "reused_primary_bindings": reused_bindings,
        },
        "related_historical_author_context_not_new_labels": neighbors,
        "rule_scope": {
            "supported_general_distinction": "Separate direction/continuation context, ordinary contact or mirror existence, and independently evidenced stopping/holding strength. A subsequent price displacement alone does not prove which earlier line caused it.",
            "contact_count_scope": "Count clean contacts separately from penetrations/chop, and evaluate their role and boundary quality. More arbitrary intersections are not more clean confirmations.",
            "chop_source_tension_explicit": "Some primary passages call trading around an existing line evidence of struggle and even strengthening while disallowing immediate trade; others prefer clearly held boundaries. The direct68839 weakness reply governs this exact working choice. No single universal chop multiplier or veto is resolved by these texts.",
            "not_supported": [
                "Deleting every mirror whose origin or later witness lacks its own stopped movement.",
                "Rejecting all Low-to-long rebounds, green bars, negative short arrival, or after-PN continuation.",
                "Treating any foreign-parent chop/LP as a veto on the inspected quote.",
                "Converting frequent chop into an invented count, ATR, age, duration or mandatory monotonicity threshold.",
                "Treating a clean geometric contact, a large subsequent displacement, or many nearby bars as sufficient current working strength.",
            ],
            "actionable_next_contract_without_new_formula": "Keep raw origin/contact roles and known clocks intact. Record the August episode's author interpretation as continuation, not established strength of68839; require a separately justified movement-role attribution before mechanically using similar departure magnitudes. Test that consumer against the preserved107432/July context and other accepted roles, rather than transferring this negative by price or feature alone.",
            "generic_automatic_discriminator_established": False,
            "new_question_needed": False,
        },
        "old_broad_mask_remains_rejected": previous_mechanism["promotion_allowed"] is False,
        "checks": checks, "all_checks_passed": all(checks.values()),
        "algorithm_or_runtime_changed": False, "labels_or_old_reports_modified": False,
        "new_questions": [], "research_promotion_allowed": False, "production_promotion_allowed": False,
    }
    bind(Path(__file__))
    report["source_hashes"] = HASHES
    out = HERE / "review.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"all_checks_passed": report["all_checks_passed"], "checks": len(checks),
                      "source_hashes": len(HASHES), "sha256": hashlib.sha256(out.read_bytes()).hexdigest()}))
    if not report["all_checks_passed"]:
        raise SystemExit(", ".join(k for k, v in checks.items() if not v))


if __name__ == "__main__":
    main()
