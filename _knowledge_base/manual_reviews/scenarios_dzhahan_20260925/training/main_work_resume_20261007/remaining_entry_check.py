"""Reproduce selected remaining entry decisions without fitting or fetching data."""
from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import sys

REPO = next(p for p in Path(__file__).resolve().parents if (p / "knowledge_bot").is_dir())
sys.path.insert(0, str(REPO))
sys.dont_write_bytecode = True

from knowledge_bot.align_scenario_market import COLLECTION, digest
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.prepare_market_training import DAY, HOUR
from knowledge_bot.scenario_daily_prerequisite_ledger import predict_daily_majority_candidate
from knowledge_bot.scenario_hourly_atr import closed_hourly_atr
from knowledge_bot.train_market_scenario_models import load_prepared_cases


def utc(at):
    return datetime.fromtimestamp(at / 1000, timezone.utc).isoformat()


def run():
    stage = Path(__file__).resolve().parent
    training = COLLECTION / "training"
    source = {}

    def record(path):
        path = Path(path).resolve()
        key = path.relative_to(REPO).as_posix()
        source[key] = digest(path)
        return path

    def read(path):
        return json.loads(record(path).read_text(encoding="utf-8"))

    # Use the stage's immutable starting checkpoint, not the parent process's
    # current handoff while it is being updated in parallel.
    checkpoint = read(stage / "previous_checkpoint" / "TRAINING_STATE.json")
    expected_artifacts = checkpoint["artifacts_sha256"]

    def read_frozen(relative):
        path = training / relative
        expected = expected_artifacts.get(relative)
        if expected is None or digest(path) != expected:
            raise ValueError("frozen_artifact_changed_or_untracked:" + relative)
        return read(path)

    model = read_frozen("unified_setup_candidate/model.json")
    frozen_model_sha = digest(training / "unified_setup_candidate/model.json")
    if frozen_model_sha != "519fe364caf607d4803540511b3f7afced20e41d925aeeb10cc3e16dc32013bd":
        raise ValueError("unexpected_frozen_model")
    policy_report = read_frozen("confirmation_distance_20261002/report.json")
    policies = {int(k): v for k, v in policy_report["explicit_policies"].items()}
    review_paths = {
        "intraday_accumulation_review": "direction_accumulation_reviews_20261002/review_inputs.json",
        "direction_prerequisite_review": "direction_false_breakout_262_20261005/direction_review_inputs.json",
        "no_reaction_review": "no_reaction_264_20261006/review_inputs.json",
    }
    reviews = {key: read_frozen(value) for key, value in review_paths.items()}
    fitting_captions = read_frozen("entry_family_candidate/fitting_caption_labels.json")
    prior_audit = read_frozen("remaining_entry_audit_20261002/verification.json")
    for filename in ("README.md", "observations.json"):
        expected = prior_audit["artifacts_sha256"][filename]
        path = record(training / "remaining_entry_audit_20261002" / filename)
        if digest(path) != expected:
            raise ValueError("prior_entry_audit_changed:" + filename)
    state_name = "confirmation_distance_20261002/training_states.jsonl"
    state_path = record(training / state_name)
    if digest(state_path) != expected_artifacts[state_name]:
        raise ValueError("frozen_boundary_states_changed")
    states = [json.loads(line) for line in state_path.read_text(encoding="utf-8").splitlines()]
    cases_list, _, preparation = load_prepared_cases(COLLECTION)
    cases = {case["scenario_id"]: case for case in cases_list}
    # The loader validates source, review and per-case history checksums.
    # Record each checked preparation source as a repo-relative path as well.
    for field in ("source_sha256", "review_sources_sha256"):
        for relative, expected in preparation.get(field, {}).items():
            path = record(COLLECTION / relative)
            if digest(path) != expected:
                raise ValueError("prepared_source_changed:" + relative)

    specifications = [
        (143, 0, False),
        (181, 3, False), (181, 10, False), (181, 10, True),
        (181, 11, False), (181, 11, True), (181, 14, False),
        (307, 6, False), (307, 6, True), (307, 7, False),
        (311, 6, False), (312, 1, False), (312, 1, True),
    ]
    histories = {}
    rows = []
    for sid, hour, synthetic in specifications:
        case = cases[sid]
        if sid not in histories:
            histories[sid] = {tf: load_case_history(COLLECTION, case, tf)
                              for tf in ("daily", "hourly")}
            for tf in ("daily", "hourly"):
                path = record(COLLECTION / case[f"source_{tf}_cache"])
                if digest(path) != case[f"source_{tf}_cache_sha256"]:
                    raise ValueError("case_history_changed")
        history = histories[sid]
        at = case["signal_d1_open_time_ms"] + DAY + hour * HOUR
        state = next(s for s in states if s["scenario_id"] == sid)
        bounds = state["snapshot"]["sides"]["long"]["confirmation"]["level_bounds"]
        boundary = next(b for b in history["hourly"] if b["close_time_ms"] == at)
        quote = boundary["close"]
        observed_at = at
        source_hour = None
        frozen_atr = None
        if synthetic:
            frozen_atr = closed_hourly_atr(history["hourly"], at)["value"]
            sign = 1 if sid == 307 else -1
            quote = case["level"] + sign * frozen_atr
            observed_at = at + HOUR - 1
            source_hour = next(b for b in history["hourly"] if b["open_time_ms"] == at)
        result = predict_daily_majority_candidate(
            history["daily"], history["hourly"], case["level"], at,
            case["signal_d1_open_time_ms"], model,
            entry_policy=policies.get(sid, "at_confirmation"),
            level_bounds=bounds,
            price_event={"price": quote, "observed_at_ms": observed_at},
            market_symbol=case["market_symbol"], market_category=case["market_category"],
            **{key: values.get(str(sid)) for key, values in reviews.items()},
        )
        rows.append({
            "scenario_id": sid, "split": case["split"],
            "market_symbol": case["market_symbol"], "market_category": case["market_category"],
            "level": case["level"], "level_bounds": bounds,
            "signal_D1_open_time_ms": case["signal_d1_open_time_ms"],
            "closed_H1_cutoff_ms": at, "closed_H1_cutoff_utc": utc(at),
            "price": quote, "observed_at_ms": observed_at, "observed_at_utc": utc(observed_at),
            "quote_kind": "synthetic_threshold_probe" if synthetic else "historical_closed_H1_close",
            "quote_is_historical_observation": not synthetic,
            "timestamp_is_placeholder_not_actual_hit_time": synthetic,
            "exact_fill_assumed": False, "author_label_created_or_changed": False,
            "source_boundary_bar": boundary,
            "witness_hour": source_hour,
            "price_inside_witness_H1_range": None if source_hour is None else source_hour["low"] <= quote <= source_hour["high"],
            "witness_is_retrospective_only_not_live_input": synthetic,
            "frozen_H1_ATR": frozen_atr,
            "entry_policy": policies.get(sid, "at_confirmation"),
            "review_inputs_present": {key: str(sid) in values for key, values in reviews.items()},
            "action": result["action"], "reason": result["reason"],
            "execution_signal": result["execution_signal"],
            "selected_setup": result["selected_setup"],
            "predicted_direction": result["predicted_direction"],
            "chosen_direction": result.get("chosen_direction"),
            "prerequisite_counts": result["prerequisite_majority"]["counts"],
            "prerequisite_facts": result["daily_prerequisite_ledger"]["facts"],
            "execution_condition": result.get("execution_condition"),
            "daily_false_breakout": result["daily_false_breakout"],
            "daily_breakout_continuation": result["daily_breakout_continuation"],
            "majority_guard": result["prerequisite_majority_guard"],
            "daily_tie_H1_confirmation": result.get("daily_tie_H1_confirmation"),
            "setup_cycle": result["setup_cycle"], "setup_expiry": result["setup_expiry"],
            "automatic_order_execution_allowed": result["automatic_order_execution_allowed"],
        })

    def row(sid, hour, synthetic=False):
        at = cases[sid]["signal_d1_open_time_ms"] + DAY + hour * HOUR
        return next(r for r in rows if r["scenario_id"] == sid
                    and r["closed_H1_cutoff_ms"] == at
                    and r["timestamp_is_placeholder_not_actual_hit_time"] == synthetic)

    checks = {
        "all_13_requested_observations_present": len(rows) == 13,
        "inspected_fitting_caption_source_preserved": len(fitting_captions["records"]) == 18,
        "case143_immediate_D1_reclaim_already_fixed": row(143, 0)["action"] == "long",
        "case181_opposite_LONG_is_blocked": row(181, 3)["action"] == "wait" and row(181, 3)["chosen_direction"] == "short",
        "case181_ATR_10h_route_still_absent": row(181, 10, True)["action"] == "wait" and row(181, 10, True)["daily_breakout_continuation"]["status"] == "D1_breakout_side_lost",
        "case181_ATR_11h_route_still_absent": row(181, 11, True)["action"] == "wait" and row(181, 11, True)["chosen_direction"] == "short",
        "case181_late_full_H1_SHORT_preserved": row(181, 14)["action"] == "short",
        "case307_06h_boundary_is_wait": row(307, 6)["action"] == "wait",
        "case307_ATR_probe_has_no_execution_route": row(307, 6, True)["action"] == "wait" and row(307, 6, True)["execution_condition"] is None,
        "case307_late_full_H1_LONG_preserved": row(307, 7)["action"] == "long",
        "case311_close_time_SHORT_already_fixed": row(311, 6)["action"] == "short" and row(311, 6)["reason"] == "closed_full_H1_ended_chop",
        "case312_01h_boundary_remains_WAIT_before_ATR": row(312, 1)["action"] == "wait",
        "case312_observed_ATR_price_can_execute_SHORT": row(312, 1, True)["action"] == "short" and row(312, 1, True)["execution_condition"]["trigger"] == "observed_one_H1_ATR",
        "all_synthetic_quotes_are_inside_retrospective_H1_ranges": all(r["price_inside_witness_H1_range"] for r in rows if r["timestamp_is_placeholder_not_actual_hit_time"]),
        "no_live_orders_allowed": all(r["automatic_order_execution_allowed"] is False for r in rows),
    }
    code = {}
    for module in list(sys.modules.values()):
        path = getattr(module, "__file__", None)
        if path and Path(path).resolve().is_relative_to(REPO / "knowledge_bot"):
            path = Path(path).resolve()
            if path.suffix == ".py":
                code[path.relative_to(REPO).as_posix()] = digest(path)
    code[Path(__file__).resolve().relative_to(REPO).as_posix()] = digest(Path(__file__))
    checked_code = 0
    for relative, expected in checkpoint.get("latest_continuation_code_sha256", {}).items():
        relative = relative.replace("\\", "/")
        if relative in code:
            if code[relative] != expected:
                raise ValueError("frozen_runtime_changed:" + relative)
            checked_code += 1
    for relative, expected in source.items():
        if digest(REPO / relative) != expected:
            raise ValueError("source_changed_during_check:" + relative)
    checks["all_sources_unchanged_during_check"] = True
    checks["frozen_runtime_hashes_verified"] = checked_code > 0
    if not all(checks.values()):
        raise ValueError("remaining_entry_check_failed:" + repr(checks))
    result = {
        "schema": "remaining_entry_public_predictor_check_v1",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "status": "read_only_diagnostic_main_work_resumed_no_runtime_fix",
        "predictor": "knowledge_bot.scenario_daily_prerequisite_ledger.predict_daily_majority_candidate",
        "row_count": len(rows), "check_count": len(checks), "checks": checks,
        "rows": rows, "source_sha256": dict(sorted(source.items())),
        "code_sha256": dict(sorted(code.items())),
        "frozen_continuation_code_hashes_checked": checked_code,
        "frozen_model_sha256": frozen_model_sha,
        "author_question_181": {
            "status": "pending",
            "topic": "Whether the original scenario remains eligible after an opposite-side H1 close or is cancelled.",
            "universal_cancellation_rule_resolved": False,
        },
        "findings": {
            "143": "Existing pre-D1 reclaim fixes immediate entry; old remaining-audit description is historical.",
            "181": "Majority guard suppresses opposite LONG. Original SHORT ATR route remains cancelled after the first opposite close. Cancellation-versus-chop interpretation remains unresolved.",
            "307": "Failed opposite D1 LP leaves a learned LONG readiness state without an ATR execution route; the later full H1 works. No independent train basis for a general reverse-LP ATR selector was found in the inspected fitting captions.",
            "311": "Closed full H1 ending chop already gives the instructed SHORT at 06:00.",
            "312": "WAIT at 01:00 is appropriate before the ATR quote; the ATR execution route exists. Exact first minute has not been established.",
        },
        "limitations": [
            "Threshold probes use a placeholder timestamp. H1 high/low only witnesses that the price lies inside the later observed range; neither first hit time nor fill is inferred.",
            "No source labels, code, model weights, family selector or profit estimate changed.",
            "307, 311 and 312 are previously observed test examples, used for diagnosis only; no fitting was performed.",
            "The partial prerequisite registry is not the complete author checklist; unknown earlier states are not negative labels.",
            "No universal correction is declared for cancellation, reverse breakouts or the remaining entry families.",
        ],
        "weights_fitted": False, "test_used_to_fit": False,
        "market_data_fetched": False, "automatic_order_execution_allowed": False,
        "overall_goal_complete": False,
    }
    (stage / "remaining_entry_check.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps({"schema": result["schema"], "rows": len(rows), "checks": checks,
                      "source_count": len(source), "code_count": len(code),
                      "frozen_code_count": checked_code}, indent=2))


if __name__ == "__main__":
    run()
