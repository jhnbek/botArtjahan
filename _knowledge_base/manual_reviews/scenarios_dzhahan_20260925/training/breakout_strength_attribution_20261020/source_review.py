"""Read-only primary-source review of breakout versus rebound attribution.

Writes only source_review.json beside this script; no detector or selector run.
"""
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


def excerpt(relative, start, end, supports, limits):
    path = ROOT / relative
    digest = bind(path)
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    return {
        "path": relative, "sha256": digest, "line_start": start, "line_end": end,
        "exact_context": "\n".join(lines[start - 1:end]),
        "supports": supports, "does_not_establish": limits,
    }


def code_function(path, name):
    bind(path)
    source = path.read_text(encoding="utf-8-sig")
    node = next(n for n in ast.parse(source).body if isinstance(n, ast.FunctionDef) and n.name == name)
    return {
        "path": path.relative_to(ROOT).as_posix(), "function": name,
        "line_start": node.lineno, "line_end": node.end_lineno,
        "exact_code": "\n".join(source.splitlines()[node.lineno - 1:node.end_lineno]),
    }


def main():
    answer = read(HERE / "author_reply.json")
    raw = read(T / "full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json")
    prior = read(T / "causal_strength_resume_20261020/j237_review.json")
    snapshot = read(T / "contact_density_review_20261020/result/snapshot.json")
    engine = T / "contact_density_review_20261020/candidate/engine"
    detector = engine / "detector_prototype.py"
    selector = engine / "level_selection.py"
    detector_source = detector.read_text(encoding="utf-8-sig")
    selector_source = selector.read_text(encoding="utf-8-sig")
    constants = {}
    for node in ast.parse(detector_source).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            if node.targets[0].id in {
                "BREAKOUT_CLOSE_NEAR_LEVEL_ATR", "BREAKOUT_CLOSE_VERY_NEAR_LEVEL_ATR",
                "CLOSE_AT_EXTREME_FRACTION", "CONSOLIDATION_LOOKBACK",
            }:
                constants[node.targets[0].id] = ast.literal_eval(node.value)
    code = [
        code_function(detector, "detect_breakout_preconditions"),
        code_function(detector, "closes_consolidate_near_level"),
        code_function(detector, "range_compression"),
        code_function(detector, "directional_pressure"),
        code_function(selector, "stopping_contexts"),
        code_function(selector, "ordinary_departures"),
    ]
    approach = ROOT / "knowledge_bot/approach_context.py"
    code.append(code_function(approach, "infer_breakout_direction"))
    root_detector = ROOT / "knowledge_bot/detector_prototype.py"
    code.append(code_function(root_detector, "detect_breakout_preconditions"))

    lecture_root = "knowledge/catalog/lectures/"
    primary = [
        excerpt(
            lecture_root + "20dee445cff73c0b6e9820009610618d3d45d6cab70e1e16a40916275c37d52c/source_unit-0001.md",
            23, 39,
            "Close near the level, close near the high, and a nearby retest are breakout premises. The later depth and continuation are unknown; subsequent closes and surrounding accumulation matter.",
            "A premise is not a guaranteed breakout, guaranteed entry, or unlimited future move."),
        excerpt(
            lecture_root + "20dee445cff73c0b6e9820009610618d3d45d6cab70e1e16a40916275c37d52c/source_unit-0003.md",
            231, 255,
            "A buying-back candle and close near a level belong to a contextual combination of breakout premises; retest and lack of response to a false breakout add context.",
            "No mechanical reassignment of every subsequent rise to the nearest high or close is prescribed. These passages do not define a new close-distance threshold."),
        excerpt(
            lecture_root + "114fc79677d63c0b4e97de4585ee5ea061bf9b98c723c968d6e9f784c0d21794/source_unit-0003.md",
            451, 471,
            "The author distinguishes breakout, false-breakout reversal, and rebound. A limit that does not allow price below a level is an explicit rebound example.",
            "A universal ban on a low-touch followed by upward movement would contradict this distinction. This passage does not validate either rejected line."),
        excerpt(
            lecture_root + "21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0001.md",
            591, 609,
            "Holding/trading at a level, a strong movement actually stopped there, and clear price contacts can strengthen an existing line.",
            "Large later displacement from a nearby wick is not by itself proof that this exact line stopped the movement."),
        excerpt(
            lecture_root + "44e0b8805b580f9c7690c0397623355cddbcf4bab9a964e030f03bc4846592a8/source_unit-0003.md",
            75, 99,
            "A previous plain wick can participate in a later opposite-side mirror. Its existence need not rely on an initial strong own-bar reaction.",
            "Mirror existence does not guarantee that every later movement strengthens that line or makes it a required working level."),
    ]
    dates = {"2025-04-20", "2025-04-21", "2025-04-22", "2025-05-07", "2025-05-08"}
    bars = [
        {"global_index": i, "open_UTC": b["open_time"],
         "open_time_ms": b["open_time_ms"], "actual_close_time_ms": b["open_time_ms"] + 86_400_000,
         **{k: b[k] for k in ["open", "high", "low", "close"]}}
        for i, b in enumerate(raw["bars"]) if b["open_time"][:10] in dates
    ]
    april = next(b for b in bars if b["open_UTC"].startswith("2025-04-20"))
    may = next(b for b in bars if b["open_UTC"].startswith("2025-05-07"))
    observed = {
        "April20_close": april["close"],
        "April20_close_gap_to_author_rounded85211": abs(april["close"] - 85211.0),
        "April20_low_gap_to_robot83774_3": april["low"] - 83774.3,
        "April20_close_gap_to_robot83774_3": april["close"] - 83774.3,
        "May7_close": may["close"],
        "May7_low_gap_to_robot95700_1": may["low"] - 95700.1,
        "May7_close_gap_to_robot95700_1": may["close"] - 95700.1,
        "distance_observations_only_no_new_acceptance_cutoff": True,
    }
    rows = {str(price): next(r for r in snapshot["selection_audit"] if r["price"] == price)
            for price in [83774.3, 95700.1]}
    checks = {
        "direct_answer_binding": answer["source_kind"] == "direct_user_message" and len(answer["verbatim"]) > 300,
        "author_april_upper_price_is_named": answer["interpretation"]["April20"]["author_named_upper_price"] == 85211.0,
        "author_may_upper_price_not_invented": answer["interpretation"]["May7"]["alternate_upper_level_price_named_by_author"] is None,
        "actual_Apr20_OHLC": april["low"] == 83882.7 and april["close"] == 85145.5,
        "actual_May7_OHLC": may["low"] == 95724.2 and may["close"] == 96988.1,
        "no_fake_open_time_availability": all(b["actual_close_time_ms"] > b["open_time_ms"] for b in bars),
        "candidate_existing_constants_observed": constants["BREAKOUT_CLOSE_NEAR_LEVEL_ATR"] == 0.5
        and constants["BREAKOUT_CLOSE_VERY_NEAR_LEVEL_ATR"] == 0.1,
        "scenario_helper_uses_supplied_boundary": 'raw_config.get("level_price")' in code[0]["exact_code"]
        and 'raw_config.get("direction"' in code[0]["exact_code"],
        "working_selector_has_no_breakout_helper_call": "detect_breakout_preconditions" not in selector_source,
        "ordinary_low_long_arithmetic_is_present": "direction=1 if event['kind']=='L' else -1" in code[5]["exact_code"],
        "prior_report_was_unresolved_before_new_answer": prior["author_explanation_fully_resolved"] is False,
        "both_exact_known_selection_failures_remain_without_code_edits": all(r["decision"] == "kept" for r in rows.values()),
    }
    report = {
        "schema": "primary_breakout_vs_rebound_attribution_review_v1",
        "scope": {
            "source_review_only": True, "candidate": "contact_density_review_20261020/candidate",
            "no_PN_discovery_selection_or_strategy_run": True,
            "no_algorithm_label_state_or_old_report_edits": True,
            "direct_user_reply_supersedes_prior_unanswered_status": True,
        },
        "author_answer_path": (HERE / "author_reply.json").relative_to(ROOT).as_posix(),
        "verbatim": answer["verbatim"],
        "author_confirmed": [
            "For Apr20 the close near85211, followed by upward movement, is the relevant breakout premise; crediting that move to the low near83774 was the wrong attribution.",
            "The same directional-attribution objection applies to the discussed May7/May8 movement against95700; the two previously posed late-contact questions are now answered.",
            "The existing weak working-selection conclusions for83774.3 and95700.1 remain; this answer does not make either a nonexistent price origin.",
        ],
        "author_did_not_assert": [
            "No universal ban on low-touch followed by long rebound, or high-touch followed by short rebound.",
            "No new numerical definition of near-close, duration, contact tolerance, reaction size or spacing.",
            "No exact alternative upper boundary or BSU for the May case.",
            "No change of the Apr6 or May3 BSU identity; no automatic raw-candidate deletion.",
            "No April availability of the November-origin85211.1 proof.",
            "No guarantee of breakout completion, entry availability, outcome or profits.",
        ],
        "primary_contexts": primary,
        "actual_bar_observations": {"bars": bars, "distances": observed},
        "existing_code": {
            "ready_breakout_premise_detector_exists": True,
            "candidate_function": "engine.detector_prototype.detect_breakout_preconditions",
            "code_evidence": code,
            "existing_constants_not_new_author_rules_or_adopted_thresholds": constants,
            "role": "Scenario classification around an explicitly supplied line/direction. Consolidation/pressure helpers are engineering proxies, not historical causal attribution.",
            "missing_for_working_strength_attribution": [
                "It does not discover or independently verify a competing boundary known before the disputed movement.",
                "Absolute close-distance does not by itself encode the required side or determine whether the line was resistance versus support at that time.",
                "It does not distinguish how much of an episode is an own rebound/hold and how much is subsequent breakthrough of another boundary.",
                "Some premises can be supplied as config booleans; these are not proof of autonomous detection on an earlier closed prefix.",
                "The working selector does not call this detector. Merely existing in candidate code is not an integrated correction.",
            ],
            "legacy_pressure_caveat": "directional_pressure also compares physical wick extremes. Any future use of an author's named updates-lows feature must obey the already recorded close-to-previous-close definition; this source review does not transplant the legacy helper.",
        },
        "actionable_distinction": [
            "This is a demonstrated attribution error on two labeled cases, not a demonstrated arithmetic sign bug: L-to-positive-close displacement is also the correct sign for a possible legitimate rebound.",
            "Keep contact existence, independent own hold/stop, close-near-boundary breakout premise, and subsequent ordinary movement as separate evidence.",
            "If testing attribution to an opposing boundary, require its own causal witnesses and known time before the episode. The author's rounded85211 is supervision, not a runtime price input or a backdated November proof.",
            "Keep a legitimate own held/turn/rebound path available. Do not implement the reply as an unconditional low-to-long or mirror-origin veto.",
            "The two questions are answered at the interpretation level. The generic discriminator and May alternative-boundary identity remain unestablished; do not infer them from an optimized threshold or the next nearest price.",
        ],
        "limitations": [
            "The primary passages explain scenario distinctions. They do not supply a complete threshold-free mechanical classifier of this attribution.",
            "No selected-output improvement is claimed; both current saved selections still conflict with their exact negative labels.",
            "Raw D1 OHLC does not reveal intraday visit order. Closed-bar premises must be timestamped after the named bar closes.",
            "Existing historical reports remain frozen; their then-unanswered status is historical, now resolved by this new source.",
        ],
        "checks": checks, "all_checks_passed": all(checks.values()),
        "new_numeric_rule_added": False, "new_candidate_created": False,
        "research_candidate_change_approved": False, "production_promotion_allowed": False,
    }
    bind(Path(__file__))
    report["source_hashes"] = BINDINGS
    output = HERE / "source_review.json"
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"all_checks_passed": report["all_checks_passed"], "checks": len(checks),
                      "source_hashes": len(BINDINGS), "sha256": hashlib.sha256(output.read_bytes()).hexdigest()}))
    if not report["all_checks_passed"]:
        raise SystemExit(", ".join(k for k, v in checks.items() if not v))


if __name__ == "__main__":
    main()
