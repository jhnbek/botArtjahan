"""Bounded source/closed-bar comparison; no selection or PN recomputation."""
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
sys.path.insert(0, str(ROOT))
from knowledge_bot.author_bar_progression import updates_lows

BINDINGS = {}


def bind(path):
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    BINDINGS[path.relative_to(ROOT).as_posix()] = digest
    return digest


def read(path):
    bind(path)
    return json.loads(path.read_text(encoding="utf-8-sig"))


def context(relative, first, last, interpretation, limit):
    path = ROOT / relative
    digest = bind(path)
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    return dict(path=relative, sha256=digest, first_line=first, last_line=last,
                exact_context="\n".join(lines[first - 1:last]),
                interpretation=interpretation, limit=limit)


def main():
    raw = read(T / "full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json")
    snapshot = read(T / "contact_density_review_20261020/result/snapshot.json")
    closed = [b for b in raw["bars"] if b["open_time_ms"] + 86_400_000 <= snapshot["as_of_ms"]]
    direct = read(T / "breakout_strength_attribution_20261020/may7_clarification/author_reply.json")
    historical = read(T / "btc_historical_confirmations_20261013/author_instruction.json")
    semantics = read(T / "AUTHOR_BAR_SEMANTICS.json")
    foundation = read(T / "causal_strength_resume_20261020/foundation_audit.json")
    prior = read(T / "causal_strength_resume_20261020/j237_review.json")
    bind(ROOT / "knowledge_bot/author_bar_progression.py")
    journal_path = ROOT / "_knowledge_base/user_level_feedback.jsonl"
    bind(journal_path)
    journal = [json.loads(s) for s in journal_path.read_text(encoding="utf-8-sig").splitlines()]
    engine = T / "contact_density_review_20261020/candidate/engine"
    code = []
    for name, functions in [("level_selection.py", ["stopping_contexts", "ordinary_departures"]),
                            ("current_leg_context.py", ["current_leg_context"])]:
        path = engine / name
        bind(path)
        source = path.read_text(encoding="utf-8-sig")
        for n in ast.parse(source).body:
            if isinstance(n, ast.FunctionDef) and n.name in functions:
                code.append(dict(path=path.relative_to(ROOT).as_posix(), function=n.name,
                                 line_start=n.lineno, line_end=n.end_lineno,
                                 exact_code="\n".join(source.splitlines()[n.lineno - 1:n.end_lineno])))
    rows = {p: next(r for r in snapshot["selection_audit"] if r["price"] == p) for p in [95700.1, 107432.6]}
    cases = []
    for name, index, price in [("May7_late_contact", 197, 95700.1),
                               ("July7_author_accepted_historical_contact", 258, 107432.6),
                               ("August29_author_accepted_origin", 311, 107432.6)]:
        row = rows[price]
        stop = next(s for s in row["stopping_contacts"] if s["index"] == index and s["kind"] == "L")
        b = closed[index]
        cases.append({
            "id": name, "global_index": index, "line_price": price,
            "actual_wick_low": b["low"], "wick_gap": b["low"] - price,
            "prior_close": closed[index - 1]["close"], "contact_close": b["close"],
            "next_close": closed[index + 1]["close"],
            "contact_close_change": b["close"] - closed[index - 1]["close"],
            "next_close_change": closed[index + 1]["close"] - b["close"],
            "contact_updates_lows_by_author_definition": updates_lows(closed[index - 1]["close"], b["close"]),
            "next_bar_updates_lows_by_author_definition": updates_lows(b["close"], closed[index + 1]["close"]),
            "saved_stopping_context": stop,
            "contact_closed_UTC": datetime.fromtimestamp((b["open_time_ms"] + 86_400_000) / 1000, timezone.utc).isoformat(),
            "comparison_known_UTC": datetime.fromtimestamp((closed[index + 1]["open_time_ms"] + 86_400_000) / 1000, timezone.utc).isoformat(),
            "saved_working_episodes_with_this_contact": [e for e in row["reaction_episodes"] if e["best"]["index"] == index],
        })
    may, july, aug = cases
    price_windows = []
    for label, indices, price in [("May4_to_May7", range(194, 198), 95700.1),
                                  ("July4_to_July7", range(255, 259), 107432.6)]:
        price_windows.append({
            "label": label, "line": price, "indices": list(indices),
            "opens_and_closes_all_above_line": all(closed[i]["open"] > price and closed[i]["close"] > price for i in indices),
            "closes_below_line": [i for i in indices if closed[i]["close"] < price],
            "not_an_automatic_clean_hold_or_ordinary_event_label": True,
        })
    bars = []
    for i in sorted(set(range(191, 200)) | set(range(252, 264)) | {295, 300} | set(range(305, 316)) | {324}):
        b = closed[i]
        bars.append({"global_index": i, "open_UTC": b["open_time"],
                     **{k: b[k] for k in ["open", "high", "low", "close"]}})
    common_breakout_geometry = {
        "May8_high_above_May2_to_May7_highs": closed[198]["high"] > max(closed[i]["high"] for i in range(192, 198)),
        "July9_high_above_July2_to_July7_highs": closed[260]["high"] > max(closed[i]["high"] for i in range(253, 259)),
        "fixed_dates_are_comparison_windows_not_proposed_detector_lookbacks": True,
    }
    lecture = "knowledge/catalog/lectures/"
    primary = [
        context(lecture + "44e0b8805b580f9c7690c0397623355cddbcf4bab9a964e030f03bc4846592a8/source_unit-0002.md",
                611, 645, "A meaningful inflection stops incoming movement and reverses it; a pause alone is different.",
                "No universal requirement for every later confirming contact to be a fresh inflection, and no numerical horizon."),
        context(lecture + "21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0002.md",
                49, 57, "A stopped decline followed by accumulation and inability to close below the boundary distinguishes a defended point.",
                "Not a universal colour/one-bar close-direction rule; literal wick low and author's close-based low update remain separate."),
        context(lecture + "21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0002.md",
                83, 167, "Impulse through an existing boundary, movement immediately after the opening, and an own rebound are different ways price may confirm a line.",
                "The passage does not license attaching every later impulse to any nearby earlier wick, nor invent a missing upper price for May7."),
        context(lecture + "21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0002.md",
                339, 405, "A local line between movement-starting/stopping boundaries differs from a line that changes the balance of forces; local trading is also acknowledged.",
                "A geometric range membership test alone is not proof of weak origin; not a blanket local-level rejection."),
        context(lecture + "21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0001.md",
                591, 609, "Later genuine stopping and precise contacts can strengthen a previously existing line.",
                "Absence of a new origin inflection at a later contact does not alone erase its allowed confirming role."),
    ]
    checks = {
        "closed_history701": len(closed) == 701,
        "J237_exact_rejected_origin": journal[236]["price"] == 95700.1
        and journal[236]["bsu"]["time"].startswith("2025-05-03"),
        "July7_direct_author_confirmation_present": "7 июля 2025" in historical["exact_text"],
        "August29_direct_inflection": semantics["case_resolution"]["August29"]["author_confirmed"],
        "latest_May7_close_near_is_false": direct["interpretation"]["close_near_level_premise"] is False,
        "contact_close_direction_differs": not may["contact_updates_lows_by_author_definition"]
        and july["contact_updates_lows_by_author_definition"] and aug["contact_updates_lows_by_author_definition"],
        "none_of_next_closes_extends_decline": all(not c["next_bar_updates_lows_by_author_definition"] for c in cases),
        "three_close_arrival_negative_in_all_three": all(c["saved_stopping_context"]["arrival_atr"] < 0 for c in cases),
        "all_three_saved_contexts_tail_not_hold": all(c["saved_stopping_context"]["basis"] == "rejection_tail"
        and not c["saved_stopping_context"]["hold_indices"] for c in cases),
        "later_range_exit_is_shared": all(common_breakout_geometry.values()),
        "own_august_proof_is_after_july": rows[107432.6]["own_current_leg_evidence"]["confirmation_index"] == 324 > 311 > 258,
        "May7_has_prior_mirror_admission": rows[95700.1]["origin_evidence"]["own_mirror_witness"]["known_index"] == 193 < 197,
        "prior_refusal_scope_preserved": prior["author_fact"]["note"] == journal[236]["note"],
    }
    question = (
        "Сравню два уже разобранных касания, не меняя ваши решения: 7 июля 2025 вы назвали "
        "подтверждением 107 432,6, а рост после 7 мая — не подтверждением 95 700,1. "
        "В июле бар 7-го закрылся ниже 6-го (108 200 против 109 160,5), следующий день — выше; "
        "в мае рост уже шёл 6-го, и 7-е закрылось ещё выше (96 988,1 против 96 799). "
        "Именно самостоятельная остановка отката на июльском баре отличает эти случаи, "
        "или решающий признак виден в других окружающих барах?"
    )
    report = {
        "schema": "bounded_directional_reaction_source_comparison_v1",
        "scope": "Read-only saved evidence and actual closed OHLC; no selector, PN, discovery, threshold search or code change.",
        "exact_author_sources": {
            "J237": {k: journal[236][k] for k in ["price", "bsu", "note", "reason_labels"]},
            "July7_historical_confirmation": historical["exact_text"],
            "August29_and_August30": semantics["clarification_quote"],
            "latest_May7": direct["verbatim"],
        },
        "primary_contexts": primary, "cases": cases, "comparison_bars": bars,
        "held_side_observation_not_role_proof": price_windows,
        "shared_later_range_exit": common_breakout_geometry,
        "current_code": code,
        "causality": {
            "own_August_turn": rows[107432.6]["own_current_leg_evidence"],
            "July_does_not_borrow_later_August_turn": True,
            "prior_foundation_audit_findings": foundation["findings"],
            "candidate_conditioned_price_history_not_earliest_candidate_availability": True,
            "known_stop_vs_known_departure_are_separate": True,
        },
        "facts": [
            "Both May7 and accepted July7 receive rejection_tail context despite negative three-close arrival; arrival sign cannot resolve the author's distinction.",
            "July7 itself has a lower close than July6, followed by a higher July8 close. May7 follows May6 growth and closes still higher. This is a measured comparison, not yet the author's general classifier.",
            "May4/5 close below95700 before May6 recovery. July4-7 opens/closes remain above107432, although physical wicks and LP roles are separate; the selector does not label this a clean-held contact group.",
            "Both later strong moves break above preceding observed highs, so subsequent range exit alone also does not distinguish the cases.",
            "August29 has its own broader closed-leg inflection proof. Its automatic confirmation is September11; its standalone role must not be moved into the July prefix.",
            "The July7 positive source describes historical support for the later August origin. It is not proof that the exact August candidate was automatically discoverable in July.",
        ],
        "bounded_mechanism_status": {
            "safe_existing_distinction": "Preserve separately verified own inflection/held evidence and historical confirmation; record contact-bar and preceding-bar direction before assigning a tail's later departure to a stopping event.",
            "available_existing_helper": "current_leg_context checks a new close extreme after a causally confirmed opposite turn and a non-extending next close. It is explicitly additional context, not a universal reversal signal.",
            "not_a_complete_generic_rejection_rule": "Requiring every confirming low bar to close down or to create a new current-leg extreme is unsupported; a real green rejection/held/mirror contact may be valid. May7 itself already has prior mirror admission.",
            "proposed_automatic_veto": None,
            "new_detector_or_numeric_threshold": None,
            "ready_for_candidate_integration": False,
        },
        "remaining_question": {
            "type": "specific_comparison_of_already_labeled_contacts",
            "proposed_not_sent": question,
            "not_reasking": ["J237 rejection", "close-near on May7", "another upper May price", "July7 approval"],
            "unestablished_hypothesis": "The difference is a newly stopped local pullback at July7 versus an already resumed rise before May7.",
            "why_needed": "Primary texts give qualitative roles and these observations differ, but neither the latest answer nor the accepted examples establish a complete mechanical rule for assigning strength.",
        },
        "checks": checks, "all_checks_passed": all(checks.values()),
        "runtime_or_active_candidate_changed": False, "new_author_labels_created": False,
        "research_promotion_allowed": False, "production_promotion_allowed": False,
    }
    bind(Path(__file__))
    report["source_hashes"] = BINDINGS
    out = HERE / "comparison.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"all_checks_passed": report["all_checks_passed"],
                      "checks": len(checks), "source_hashes": len(BINDINGS),
                      "sha256": hashlib.sha256(out.read_bytes()).hexdigest()}))
    if not report["all_checks_passed"]:
        raise SystemExit(", ".join(k for k, v in checks.items() if not v))


if __name__ == "__main__":
    main()
