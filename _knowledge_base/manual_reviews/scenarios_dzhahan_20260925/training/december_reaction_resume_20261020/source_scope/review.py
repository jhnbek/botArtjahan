"""December LP/held-boundary scope; saved inputs only, no selector or PN run."""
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
BINDINGS = {}


def bind(path):
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    BINDINGS[path.relative_to(ROOT).as_posix()] = digest
    return digest


def read(path):
    bind(path)
    return json.loads(path.read_text(encoding="utf-8-sig"))


def passage(path, start, end, supports, limit):
    full = ROOT / path
    digest = bind(full)
    lines = full.read_text(encoding="utf-8-sig").splitlines()
    return dict(path=path, sha256=digest, line_start=start, line_end=end,
                exact_context="\n".join(lines[start - 1:end]), supports=supports, limit=limit)


def main():
    december = read(T / "confirmed_limit_strength_20261019/author_reply.json")
    september = read(T / "foreign_contact_scope_20261014/author_instruction.json")
    sep_question = read(T / "own_stop_selection_20261014/foreign_LP_question_context.json")
    prior = read(T / "confirmed_limit_strength_20261019/limit_priority_review.json")
    raw = read(T / "full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json")["bars"]
    snapshot = read(T / "contact_density_review_20261020/result/snapshot.json")
    profiles = read(T / "contact_density_review_20261020/result/preselection.json")
    rows = {p: next(r for r in snapshot["selection_audit"] if r["price"] == p)
            for p in [83774.3, 83755.3, 85211.1, 117896.7]}
    native = {p: next(r for r in profiles if r["price"] == p) for p in rows}
    offset = rows[83774.3]["bsu_index"] - native[83774.3]["bsu_index"]
    def event(p, i, kind):
        return next(e for e in native[p]["structure"]["events"]
                    if e["index"] + offset == i and e["kind"] == kind)
    def clock(i):
        return datetime.fromtimestamp((raw[i]["open_time_ms"] + 86_400_000) / 1000, timezone.utc).isoformat()
    held = rows[85211.1]["independent_held_limit_basis"]
    dec_episode = next(e for e in rows[83774.3]["reaction_episodes"] if e["index"] == 405)
    body = next(e for e in rows[83774.3]["origin_evidence"]["body_strength_evidence"] if e["index"] == 405)
    foreign = [r for r in prior["full_historical_roles"] if r["subject_global_index"] in [398, 405, 420, 421]]
    held_observation = {
        "basis": held, "known_after_close_UTC": clock(held["known_index"]),
        "own_same_kind_contacts": [event(85211.1, i, "L") for i in held["indices"]],
        "pair_opens_closes_remain_above_own_line": all(raw[i]["open"] > 85211.1 and raw[i]["close"] > 85211.1 for i in [420, 421]),
        "pair_quote_span": raw[421]["low"] - raw[420]["low"],
        "fast_reaction_episodes": rows[85211.1]["reaction_episodes"],
        "ordinary_departure_known_after_close_UTC": clock(held["ordinary_departure"]["known_index"]),
        "not_known_as_complete_held_proof_on_Dec1": held["known_index"] > 405,
        "current_working_score": rows[85211.1]["strength_score"],
        "exact_author_manual_quote_is_not_newly_reassigned_robot_BSU": True,
    }
    selector = T / "contact_density_review_20261020/candidate/engine/level_selection.py"
    bind(selector)
    text = selector.read_text(encoding="utf-8-sig")
    node = next(n for n in ast.parse(text).body if isinstance(n, ast.FunctionDef) and n.name == "independent_held_limit_basis")
    code = dict(path=selector.relative_to(ROOT).as_posix(), function=node.name,
                line_start=node.lineno, line_end=node.end_lineno,
                exact_code="\n".join(text.splitlines()[node.lineno - 1:node.end_lineno]))
    lecture = "knowledge/catalog/lectures/"
    primary = [
        passage(lecture + "70ed711006c5d8f5a994be9450227b5e47ba37417760d0a24e7be5c841b35777/source_unit-0001.md",
                583, 633, "Drawing a new origin on an LP wick has its own admissibility rules; a later independent same-price contact is one exception.",
                "The existing long-tail size exception is not adopted or changed here and never guarantees working strength. It cannot turn Dec1 into an approved working origin against the direct answer."),
        passage(lecture + "06ca3887841f9e2265955874739ec0eb31b333e5984d93298a019b65f5fba6ce/source_unit-0001.md",
                455, 491, "An origin is established on the left and later evidence is assessed relative to that existing line; origin and later confirmation are different roles.",
                "Older generic LP-positive wording is constrained by later author instructions. It does not authorize indiscriminate LP strength or transfer a foreign-parent role to every other line."),
        passage(lecture + "21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0001.md",
                35, 59, "Precision, additional same-boundary hits and shorter gaps strengthen a limit.",
                "No universal minimum count, maximum age, scoring coefficient or precedence over every other level is supplied."),
        passage(lecture + "21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0001.md",
                591, 609, "Holding/trading at the line, stopping an incoming move there and clear contacts can strengthen an existing level.",
                "An isolated large departure is not proof of independent holding at its earlier starting wick."),
    ]
    checks = {
        "direct_Dec1_answer_present": "1 декабря" in december["exact_user_answer"] and "хвост ложного пробоя" in december["exact_user_answer"],
        "direct_Sep18_ordinary_confirmation_present": "повторно подтвердил уровень" in september["exact_user_answer"],
        "Sep18_exact_identity": september["identity"]["observed_wick"] == 117884.0 and september["identity"]["confirmed_level"] == 117896.7,
        "Sep18_foreign_parent_question_explicit": sep_question["foreign_robot_level"] == 117374.5,
        "Sep18_PN_own_foundation_precedes_contact": rows[117896.7]["origin_evidence"]["confirmed_PN_research_route"]
        and rows[117896.7]["origin_evidence"]["PN_route_known_index"] == 291 < 331,
        "Sep18_own_contact_remains_ordinary": event(117896.7, 331, "H")["confirms_level"],
        "Dec1_line_relative_roles_differ": event(83774.3, 405, "L")["confirms_level"]
        and event(85211.1, 405, "L")["role"] == "false_breakout"
        and not event(85211.1, 405, "L")["confirms_level"],
        "Dec1_full_foreign_parents_preknown": len([r for r in foreign if r["subject_global_index"] == 405]) == 2
        and all(r["event"]["origin_known_index"] < 405 for r in foreign if r["subject_global_index"] == 405),
        "own_held_group_exact": held["indices"] == [398, 420, 421] and held["known_index"] == 421,
        "held_pair_own_side_verified": held_observation["pair_opens_closes_remain_above_own_line"],
        "held_evidence_not_fast_reaction": rows[85211.1]["reaction_episodes"] == [] and held["fabricated_fast_reaction"] is False,
        "Apr6_not_independently_held_or_PN": not rows[83774.3].get("independent_held_limit_basis")
        and not rows[83774.3]["origin_evidence"]["confirmed_PN_research_route"],
        "Apr6_mirror_admission_exists_before_Dec1": rows[83774.3]["origin_evidence"]["own_mirror_witness"]["known_index"] == 180 < 405,
    }
    report = {
        "schema": "December_LP_origin_vs_existing_line_confirmation_scope_v1",
        "scope": "Saved evidence/primary sources only; no PN/discovery/selection recomputation or changes.",
        "direct_answers": {"December": december["exact_user_answer"], "September18": september["exact_user_answer"]},
        "primary_contexts": primary,
        "role_distinction": {
            "new_origin_from_Dec1_LP_tail": "The direct author says this tail and one strong single-bar move are insufficient here. Do not manufacture a strong independent BSU from the same movement.",
            "late_contact_on_Apr6_line": "Apr6/83774.3 is a different, already admitted mirror origin. Dec1 is ordinary by its own current contact geometry but its claimed strength is explicitly insufficient in the author's comparison. Do not silently rewrite raw geometry to get the desired score.",
            "existing_PN_line_Sep18": "The author expressly permits this same-bar underreach as ordinary strengthening of117896.7 despite foreignLP117374.5. Own independent PN proof precedes the contact; this scoped implemented protection is not an author rule that onlyPN lines may be confirmed.",
            "LP_role_key": "bar identity + H/L endpoint + referenced parent + event + known clock; never bar date alone.",
            "origin_admissibility_not_working_strength": True,
        },
        "Apr6_Dec1_credit": {
            "current_working_score": rows[83774.3]["strength_score"],
            "native_contact": event(83774.3, 405, "L"), "episode": dec_episode,
            "episode_quality": dec_episode["best"]["quality"], "body_credit": body,
            "arrival_credit": next(e for e in rows[83774.3]["origin_evidence"]["stopped_movements"] if e["index"] == 405),
            "prior_mirror_known_index": 180, "own_independent_held_basis": None,
            "not_a_claim_of_absent_foundation": True,
        },
        "85211_positive_held_feature": held_observation,
        "same_bar_Dec1_relative_to_85211": event(85211.1, 405, "L"),
        "full_historical_role_ledger_reused": foreign,
        "Sep18_control": {"native_contact": event(117896.7, 331, "H"),
                          "prior_own_PN_known_index": 291, "contact_index": 331,
                          "contact_known_after_close_UTC": clock(331),
                          "direct_answer_is_scoped_not_universal_foreign_LP_exemption": True},
        "transferable_feature": {
            "name": "independently_confirmed_same_boundary_holding",
            "inputs_already_available": ["own same-kind ordinary contacts", "own-side held opens/closes", "independent ordinary departure", "witness known times"],
            "measured_difference": "85211 has the completed held proof;83774 has no such proof and its Dec1 strength rests on an isolated attributed episode.",
            "positive_use": "Retain and compare independently held boundary quality even when fast-reaction episodes are absent. Use existing proof predicates/known clocks; no manual quote, named date, new tolerance or new count is required to observe the feature.",
            "negative_limit": "Absence of this feature alone is not rejection: mirrors/inflections/PN and Sep18 ordinary confirmation remain legitimate. The feature supplies a defensible comparison, not a complete generic deletion rule for Apr6.",
            "timing": "The full November/December held proof is known only after Dec17 close, not beforeDec1; retrospective current-cutoff comparison must not backdate it.",
            "implementation": code,
            "automatic_solution_claimed": False,
        },
        "must_not_transfer": [
            "Do not reinstate the rejected broadforeignLP/chop mask or assume original_foundation_valid is independent of the very episode being scored.",
            "85211 Low witnesses themselves carry foreignchop in the retained ledger. Dec17 High separately carries foreignLP; neither invalidates its own Low held pair.",
            "Do not promote the same December movement again by moving BSU to83755.3 or a nearby raw price.",
            "No global LP-tail origin ban follows from the current insufficient-strength case; primary sources explicitly contain conditional tail-origin exceptions.",
            "No complete selection fix follows from held priority alone: current candidate already keeps85211 and83774 together, and existing spacing scope must not be silently expanded.",
        ],
        "checks": checks, "all_checks_passed": all(checks.values()), "new_questions": [],
        "new_threshold_or_price_rule": False, "candidate_changed": False,
        "research_promotion_allowed": False, "production_promotion_allowed": False,
    }
    bind(Path(__file__))
    report["source_hashes"] = BINDINGS
    out = HERE / "review.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"all_checks_passed": report["all_checks_passed"], "checks": len(checks),
                      "source_hashes": len(BINDINGS), "sha256": hashlib.sha256(out.read_bytes()).hexdigest()}))
    if not report["all_checks_passed"]:
        raise SystemExit(", ".join(k for k, v in checks.items() if not v))


if __name__ == "__main__":
    main()
