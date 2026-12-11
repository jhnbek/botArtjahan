"""Source-bound Apr20 attribution acceptance gate; never runs discovery or edits inputs.

Default invocation writes report.json here and exits 1 for the CURRENT known failure.
--snapshot/--raw may point to a future experiment. The strict observable contract
removes the unproved post-contact credit, while preserving the ordinary contact.
A future partial-credit decomposition needs separate causal validation before this
gate can accept it; inventing an April parent from November is not a supported fix.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import math
from pathlib import Path
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / "AGENTS.md").is_file())
TRAINING = ROOT / "_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training"
DEFAULT_RESULT = TRAINING / "formation_catalog_20261029/result"
PREFERENCES = TRAINING / "author_88560_choice_20261029/source_preferences_v38.json"
REPLY = TRAINING / "breakout_strength_attribution_20261020/author_reply.json"
DECEMBER_REPLY = TRAINING / "confirmed_limit_strength_20261019/author_reply.json"
CASE_ID = "A20261020_BREAKOUT_NOT_LOWER_WICK_STRENGTH_2025-04-20"
SELECTION_ID = "A20261019_APR6_EXISTS_WEAK_LOCAL"
REPLY_SHA = "245ff11a0b78e0385f36fe959463cc58accdb010f23d10023fd5bfb84a1ffcc3"
DAY = 86_400_000


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def one(items, predicate):
    matches = [x for x in items if predicate(x)]
    return matches[0] if len(matches) == 1 else None


def positive(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value > 0


def target_records(snapshot, raw, case):
    price = case["reviewed_level"]["price"]
    return (one(snapshot.get("selection_audit", []), lambda x: x.get("price") == price),
            one(raw, lambda x: x.get("price") == price))


def evaluate(snapshot, raw, preferences, market):
    checks = []

    def check(name, ok, detail=None, category="input_identity"):
        checks.append({"name": name, "passed": bool(ok), "category": category, "detail": detail})

    case = one(preferences.get("author_directional_reaction_attribution_reviews", []), lambda x: x.get("id") == CASE_ID)
    selection = one(preferences.get("author_working_selection_reviews", []), lambda x: x.get("id") == SELECTION_ID)
    check("exact_source_reviews_available", case is not None and selection is not None)
    if case is None or selection is None:
        return {"all_checks_passed": False, "checks": checks}
    contact_index = case["contact_index_global"]
    origin_observation = selection["observed_origin_identity"]
    origin_index = int(origin_observation["json_pointer"].split("/")[-1])
    check("source_semantics_are_scoped_not_a_global_low_to_long_veto", (
        case["author_assessment"].get("later_growth_is_not_sufficient_strength_at_reviewed_low") is True
        and case["author_assessment"].get("close_near_upper_breakout_explicitly_named") is True
        and case["author_assessment"].get("exact_alternate_BSU_assigned") is False
        and case["author_assessment"].get("blanket_low_to_long_veto") is False
        and selection.get("existence") is True and selection.get("working_selection") is False))
    audit, profile = target_records(snapshot, raw, case)
    check("exact_reviewed_profile_and_audit_exist_once", audit is not None and profile is not None)
    if audit is None or profile is None:
        return {"all_checks_passed": False, "checks": checks}
    offset = snapshot.get("breakout_attribution", {}).get("working_offset")
    offset_ok = type(offset) is int and offset >= 0
    check("explicit_local_to_global_offset", offset_ok)
    if not offset_ok:
        return {"all_checks_passed": False, "checks": checks}
    bars = market.get("bars", [])
    bar = bars[contact_index] if len(bars) > contact_index else {}
    origin_bar = bars[origin_index] if len(bars) > origin_index else {}
    check("source_OHLC_and_contact_date_exact", (
        all(bar.get(k) == v for k, v in case["observation"]["OHLC"].items())
        and str(bar.get("open_time", ""))[:10] == case["contact_date_UTC"]
        and bar.get("open_time_ms", -DAY) + DAY == case["observation"]["actual_close_time_ms"]))
    check("origin_identity_and_coordinate_rebase_exact", (
        profile.get("bsu_index", -1) + offset == origin_index == audit.get("bsu_index")
        and str(profile.get("bsu_time", ""))[:10] == case["reviewed_level"]["origin_date_UTC"]
        and str(audit.get("bsu_time", ""))[:10] == selection["bsu_date"]
        and all(origin_bar.get(k) == v for k, v in origin_observation["OHLC"].items())
        and origin_bar.get(origin_observation["wick"]) == profile["price"] == selection["price"]))
    contact = one(profile.get("structure", {}).get("events", []),
                  lambda e: e.get("index", -1) + offset == contact_index and e.get("kind") == case["contact_kind"])
    contact_ok = bool(contact and contact.get("price") == case["observation"]["OHLC"]["low"]
                      and str(contact.get("time", ""))[:10] == case["contact_date_UTC"]
                      and contact.get("role") in ("touch", "near_touch")
                      and contact.get("confirms_level") is True
                      and contact.get("entry_context_only") is False)
    check("ordinary_contact_preserved_with_exact_wick_identity", contact_ok,
          "A price/date observation, not a new touch tolerance or a deletion label.")
    check("contact_available_on_its_closed_bar", bool(contact_ok and
          type(contact.get("known_index")) is int and contact["known_index"] + offset == contact_index))
    asof = snapshot.get("as_of_ms")
    closed_count = snapshot.get("closed_D1_count")
    check("closed_snapshot_clock_covers_reviewed_growth", (
        type(asof) is int and type(closed_count) is int
        and closed_count > case["observation"]["baseline_episode"]["end_index"]
        and closed_count <= len(bars)
        and bars[closed_count - 1]["open_time_ms"] == snapshot.get("last_closed_D1_open")
        and bars[closed_count - 1]["open_time_ms"] + DAY <= asof))
    check("working_selection_rejection_is_correct", audit.get("decision") == "rejected",
          audit.get("reasons"), "selection")
    episodes = [e for e in audit.get("reaction_episodes", [])
                if e.get("best", {}).get("index") == contact_index]
    positive_episodes = [e for e in episodes if positive(e.get("best", {}).get("quality"))]
    # No timestamp arithmetic turns delayed evidence availability into a physical
    # reaction endpoint. This gate matches the source contact, not known_index.
    check("unproved_Apr21_22_growth_not_positive_contact_reaction", not positive_episodes,
          {"retained_episodes": episodes, "contract": "Remove the unproved positive reaction component; a separately validated partial decomposition is outside this first gate."},
          "causal_credit")
    evidence = audit.get("origin_evidence", {})
    own_reactions = [e for e in evidence.get("own_reactions", []) if e.get("index") == contact_index and positive(e.get("quality"))]
    check("same_unproved_growth_not_credited_as_own_origin_reaction", not own_reactions,
          own_reactions, "causal_credit")
    body = [e for e in evidence.get("body_strength_evidence", [])
            if e.get("index") == contact_index and e.get("contributes_to_score") is True
            and positive(e.get("weight")) and "ordinary_reaction" in e.get("sources", [])]
    check("no_body_bonus_dependent_on_removed_ordinary_reaction", not body, body, "causal_credit")
    return {
        "all_checks_passed": all(c["passed"] for c in checks), "checks": checks,
        "selection_passed": all(c["passed"] for c in checks if c["category"] == "selection"),
        "identity_and_closed_clock_passed": all(c["passed"] for c in checks if c["category"] == "input_identity"),
        "causal_credit_passed": all(c["passed"] for c in checks if c["category"] == "causal_credit"),
        "observations": {"price": profile["price"], "global_contact_index": contact_index,
                         "local_contact_index": contact_index - offset, "raw_contact": contact,
                         "working_score": audit.get("strength_score"), "episodes": episodes,
                         "dependent_body_credit": body,
                         "December_diagnostic_only": [e for e in audit.get("reaction_episodes", [])
                                                       if e not in episodes],
                         "raw_contact_reaction_geometry_not_used_as_working_credit": True},
    }


def controls(snapshot, raw, preferences, market):
    case = one(preferences["author_directional_reaction_attribution_reviews"], lambda x: x["id"] == CASE_ID)
    index = case["contact_index_global"]
    fixed = copy.deepcopy(snapshot)
    audit, _ = target_records(fixed, raw, case)
    audit["reaction_episodes"] = [e for e in audit["reaction_episodes"] if e["best"]["index"] != index]
    audit["origin_evidence"]["own_reactions"] = [e for e in audit["origin_evidence"]["own_reactions"] if e["index"] != index]
    audit["origin_evidence"]["body_strength_evidence"] = [e for e in audit["origin_evidence"]["body_strength_evidence"] if not (e["index"] == index and "ordinary_reaction" in e["sources"])]
    # Sensitivity fixture only: deliberately no score recomputation or detector.
    result = [{"name": "synthetic_credit_removal_passes_observable_gate", "passed": evaluate(fixed, raw, preferences, market)["all_checks_passed"]}]
    for name, mutate in (
        ("wrong_contact_wick_price_fails", lambda p: p["structure"]["events"][event_pos].update(price=0)),
        ("wrong_contact_kind_fails", lambda p: p["structure"]["events"][event_pos].update(kind="H")),
        ("wrong_contact_ordinal_fails", lambda p: p["structure"]["events"][event_pos].update(index=-1)),
        ("ordinary_contact_deletion_fails", lambda p: p["structure"]["events"].pop(event_pos)),
        ("future_contact_availability_fails", lambda p: p["structure"]["events"][event_pos].update(known_index=10**6)),
        ("wrong_reviewed_price_fails", lambda p: p.update(price=0)),
    ):
        altered = copy.deepcopy(raw)
        _, profile = target_records(fixed, altered, case)
        event_pos = next(i for i, e in enumerate(profile["structure"]["events"]) if e.get("index", -1) + fixed["breakout_attribution"]["working_offset"] == index and e.get("kind") == case["contact_kind"])
        mutate(profile)
        result.append({"name": name, "passed": not evaluate(fixed, altered, preferences, market)["all_checks_passed"]})
    orphaned = copy.deepcopy(fixed)
    old_audit, _ = target_records(snapshot, raw, case)
    bad_audit, _ = target_records(orphaned, raw, case)
    bad_audit["origin_evidence"]["body_strength_evidence"] = copy.deepcopy(old_audit["origin_evidence"]["body_strength_evidence"])
    result.append({"name": "removing_episode_but_retaining_derived_body_credit_fails", "passed": not evaluate(orphaned, raw, preferences, market)["all_checks_passed"]})
    bad_clock = copy.deepcopy(fixed)
    bad_clock.pop("as_of_ms")
    result.append({"name": "missing_snapshot_clock_fails", "passed": not evaluate(bad_clock, raw, preferences, market)["all_checks_passed"]})
    kept = copy.deepcopy(fixed)
    target_records(kept, raw, case)[0]["decision"] = "kept"
    result.append({"name": "credit_removal_does_not_erase_selection_constraint", "passed": not evaluate(kept, raw, preferences, market)["all_checks_passed"]})
    result.append({"name": "December_positive_credit_unchanged_in_passing_sensitivity", "passed":
                   evaluate(fixed, raw, preferences, market)["observations"]["December_diagnostic_only"]
                   == evaluate(snapshot, raw, preferences, market)["observations"]["December_diagnostic_only"]})
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path, default=DEFAULT_RESULT / "snapshot.json")
    parser.add_argument("--raw", type=Path, default=DEFAULT_RESULT / "preselection.json")
    args = parser.parse_args()
    preferences = read(PREFERENCES)
    case = one(preferences["author_directional_reaction_attribution_reviews"], lambda x: x["id"] == CASE_ID)
    market_path = ROOT / case["observation"]["source_path"]
    inputs = [args.snapshot, args.raw, PREFERENCES, REPLY, DECEMBER_REPLY, market_path, Path(__file__).resolve()]
    before = {str(p.relative_to(ROOT)).replace("\\", "/"): sha(p) for p in inputs}
    assert sha(REPLY) == REPLY_SHA, "Direct author source changed: review required"
    assert sha(market_path) == case["observation"]["source_sha256"], "Source OHLC hash mismatch"
    snapshot, raw, market = read(args.snapshot), read(args.raw), read(market_path)
    assessment = evaluate(snapshot, raw, preferences, market)
    sensitivity = controls(snapshot, raw, preferences, market)
    unchanged = all(sha(p) == before[str(p.relative_to(ROOT)).replace("\\", "/")] for p in inputs)
    report = {
        "schema": "source_bound_Apr20_causal_credit_regression_gate_v1",
        "status": "PASS" if assessment["all_checks_passed"] else "FAIL_current_semantic_gap",
        **assessment, "evaluator_controls": sensitivity,
        "evaluator_controls_passed": all(c["passed"] for c in sensitivity) and unchanged,
        "source_hashes": before, "inputs_unchanged": unchanged,
        "source_case_id": CASE_ID, "direct_author_quote": read(REPLY)["verbatim"],
        "contract_limits": [
            "This is an executable acceptance test for one exact reviewed observation, not a runtime price/date condition or a new author label.",
            "Correct final selection and correct reaction attribution are separate gates.",
            "No ordinary-contact deletion, new touch precision, ATR threshold, weight, or blanket low-to-long veto.",
            "Strict first contract excludes the unproved Apr21-22 reaction and its dependent body credit. This is not a universal zero-credit claim about this contact's independent stopping properties.",
            "Partial local reaction credit requires an independently validated causal decomposition; the current schema does not establish one.",
            "No April boundary proof currently exists here. The later Nov24 85211.1 endpoint is never substituted as an April-known parent.",
            "Raw reaction geometry is preserved and is not itself treated as an admitted working-strength contribution.",
            "The synthetic passing mutation changes only audited components. It neither implements a fix nor recomputes a score nor proves causal parent geometry.",
            "December is diagnostic only: no source-backed universal zero-credit assertion was supplied for that episode.",
            "Passing this narrow gate is necessary for this chosen exclusion contract, not sufficient for full algorithm promotion, causal proof or all-author coverage.",
        ],
        "execution": {"default_expected_exit_code_currently": 1,
                      "no_discovery_or_selector_run": True, "runtime_changed": False,
                      "command": "python -X utf8 -B " + str(Path(__file__).relative_to(ROOT)).replace("\\", "/")},
    }
    (HERE / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": report["status"], "selection_passed": assessment.get("selection_passed"),
                      "causal_credit_passed": assessment.get("causal_credit_passed"),
                      "evaluator_controls_passed": report["evaluator_controls_passed"],
                      "failed_checks": [c["name"] for c in assessment["checks"] if not c["passed"]]}, ensure_ascii=False))
    return 0 if report["all_checks_passed"] and report["evaluator_controls_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
