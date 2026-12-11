"""Source-bound diagnosis of case 260; no fitting or runtime modifications.

Closed H1 boundary observations are historical. Intrabar threshold probes
are explicitly synthetic: an H1 range is only a retrospective witness, never
the missing quote sequence or proof of the exact first entry time.
"""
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
from knowledge_bot.prepare_market_training import DAY, HOUR, closed_prefix
from knowledge_bot.scenario_entry_execution import consume_once
from knowledge_bot.scenario_pre_daily_reclaim import predict_with_pre_daily_reclaim
from knowledge_bot.scenario_retained_chop_breakout import predict_with_retained_chop_breakout
from knowledge_bot.train_market_scenario_models import load_prepared_cases
from knowledge_bot.unified_setup_pipeline import build_inputs


def utc(at):
    return datetime.fromtimestamp(at / 1000, timezone.utc).isoformat()


def describe(result):
    keys = ("action", "execution_signal", "predicted_direction", "chosen_direction",
        "selected_setup", "reason", "decision_time_ms", "observed_at_ms", "setup_cycle",
        "setup_expiry", "execution_condition", "daily_false_breakout",
        "daily_breakout_continuation", "prerequisite_majority",
        "prerequisite_majority_guard", "daily_tie_H1_confirmation", "retained_chop_breakout")
    return {**{key: result.get(key) for key in keys},
            "model_probabilities": result["model_readiness"]["probabilities"]}


def run():
    stage = Path(__file__).resolve().parent
    training = COLLECTION / "training"
    sources = {}

    def record(path):
        path = Path(path).resolve()
        sources[path.relative_to(REPO).as_posix()] = digest(path)
        return path

    def read(path):
        return json.loads(record(path).read_text(encoding="utf-8"))

    checkpoint = read(stage / "source_checkpoint/TRAINING_STATE.json")
    for relative, expected in checkpoint["artifacts_sha256"].items():
        path = (stage / "source_checkpoint" / relative if relative == "NEXT_MODEL_TASKS.json"
                else training / relative)
        if digest(path) != expected:
            raise ValueError("frozen_artifact_changed:" + relative)
    for relative, expected in checkpoint["latest_continuation_code_sha256"].items():
        if digest(REPO / relative) != expected:
            raise ValueError("frozen_code_changed:" + relative)

    model_paths = {"current_frozen": "unified_setup_candidate/model.json",
                   "rejected_refit_comparison_only": "main_action_refit_20261007/model.json"}
    models = {name: read(training / path) for name, path in model_paths.items()}
    expected_models = {
        "current_frozen": "519fe364caf607d4803540511b3f7afced20e41d925aeeb10cc3e16dc32013bd",
        "rejected_refit_comparison_only": "77d3f7425e014bd7e48377820935b44a3b5f342e8cadf5167fa26577e55cedfd"}
    assert all(digest(training / model_paths[name]) == sha for name, sha in expected_models.items())
    cases, _, preparation = load_prepared_cases(COLLECTION)
    case = next(c for c in cases if c["scenario_id"] == 260)
    for field in ("source_sha256", "review_sources_sha256"):
        for relative, expected in preparation.get(field, {}).items():
            path = record(COLLECTION / relative)
            if digest(path) != expected:
                raise ValueError("prepared_source_changed:" + relative)
    histories = {tf: load_case_history(COLLECTION, case, tf) for tf in ("daily", "hourly")}
    for tf in histories:
        path = record(COLLECTION / case[f"source_{tf}_cache"])
        assert digest(path) == case[f"source_{tf}_cache_sha256"]
    daily, hourly = histories["daily"], histories["hourly"]
    state_path = record(training / "confirmation_distance_20261002/training_states.jsonl")
    states = [json.loads(line) for line in state_path.read_text(encoding="utf-8").splitlines()]
    state = next(s for s in states if s["scenario_id"] == 260)
    bounds = state["snapshot"]["sides"]["long"]["confirmation"]["level_bounds"]
    policies = read(training / "confirmation_distance_20261002/report.json")["explicit_policies"]
    policy = policies.get("260", "at_confirmation")
    review_paths = {
        "intraday_accumulation_review": "direction_accumulation_reviews_20261002/review_inputs.json",
        "direction_prerequisite_review": "direction_false_breakout_262_20261005/direction_review_inputs.json",
        "no_reaction_review": "no_reaction_264_20261006/review_inputs.json"}
    reviews = {key: read(training / relative).get("260") for key, relative in review_paths.items()}
    author_compression = read(training / "author_prerequisite_majority_compression_20261002.json")
    previous_ledger = read(training / "direction_majority_20261002/case260.json")
    record(training / "direction_false_breakout_262_20261005/README.md")
    record(training / "direction_false_breakout_262_20261005/case260.json")
    record(training / "main_action_refit_20261007/README.md")
    permission = case["signal_d1_open_time_ms"] + DAY
    level = case["level"]

    def predict(model_name, hour, event):
        args = (daily, hourly, level, permission + hour * HOUR,
                case["signal_d1_open_time_ms"], models[model_name])
        common = dict(entry_policy=policy, level_bounds=bounds, price_event=event)
        base = predict_with_pre_daily_reclaim(*args, **common)
        current = predict_with_retained_chop_breakout(*args, **common, **reviews,
            market_symbol=case["market_symbol"], market_category=case["market_category"])
        return base, current

    boundaries = []
    memories = {name: None for name in models}
    first_signals = {name: None for name in models}
    ledger = None
    for hour in range(31):
        at = permission + hour * HOUR
        bar = next(b for b in hourly if b["close_time_ms"] == at)
        event = dict(price=bar["close"], observed_at_ms=at)
        values = {}
        for name in models:
            base, current = predict(name, hour, event)
            consumed, memories[name] = consume_once(current, memories[name])
            if consumed["execution_signal"] and first_signals[name] is None:
                first_signals[name] = dict(hour=hour, utc=utc(at), action=consumed["action"],
                    price=event["price"], setup_cycle=consumed["setup_cycle"])
            values[name] = dict(base_before_direction_guard=describe(base),
                current=describe(current), after_consume_once={k: consumed[k] for k in
                    ("action", "execution_signal", "reason", "duplicate_signal_suppressed")})
            if hour == 14 and name == "current_frozen":
                ledger = current["daily_prerequisite_ledger"]
        boundaries.append(dict(hour=hour, cutoff_ms=at, cutoff_utc=utc(at), event=event,
            observation_kind="historical_closed_H1_close", exact_fill_assumed=False,
            source_closed_bar=bar, models=values))

    # These prices are diagnostic function inputs, never fabricated market
    # observations or an invented exact execution timestamp.
    specifications = [(6, "after_full_H1_long_zone", level * 1.0025),
        (8, "earlier_retouch_long_at_level", level),
        (10, "later_short_cross_at_level", level),
        (14, "marked_hour_long_at_level", level),
        (14, "marked_hour_long_0_1_percent_above", level * 1.001)]
    probes = []
    snapshots = {}
    for hour, kind, price in specifications:
        at = permission + hour * HOUR
        prior = next(b for b in hourly if b["close_time_ms"] == at)
        witness = next(b for b in hourly if b["open_time_ms"] == at)
        event = dict(price=price, previous_price=prior["close"], observed_at_ms=at + 1)
        _, snapshot = build_inputs(daily, hourly, level, at,
            case["signal_d1_open_time_ms"], level_bounds=bounds)
        snapshots[str(hour)] = snapshot
        values = {}
        for name in models:
            base, current = predict(name, hour, event)
            # Confirm that current/open/future H1 bars are not entry inputs.
            prefix = [b for b in hourly if b["close_time_ms"] <= at]
            d_prefix = [b for b in daily if b["close_time_ms"] <= (at // DAY) * DAY]
            bounded = predict_with_retained_chop_breakout(d_prefix, prefix, level,
                at, case["signal_d1_open_time_ms"], models[name], entry_policy=policy,
                level_bounds=bounds, price_event=event, **reviews,
                market_symbol=case["market_symbol"], market_category=case["market_category"])
            assert current == bounded, "future_prefix_dependence"
            values[name] = dict(base_before_direction_guard=describe(base), current=describe(current),
                                closed_prefix_exact_parity=True)
        probes.append(dict(hour=hour, kind=kind, event=event,
            quote_kind="synthetic_threshold_probe", timestamp_is_placeholder_not_actual_hit_time=True,
            price_inside_witness_H1_range=witness["low"] <= price <= witness["high"],
            witness_H1_bar=witness, witness_is_retrospective_only_not_live_input=True,
            exact_fill_assumed=False, models=values))

    def current(hour, name="current_frozen"):
        return boundaries[hour]["models"][name]["current"]

    def probe(kind):
        return next(p for p in probes if p["kind"] == kind)["models"]["current_frozen"]

    context = closed_prefix(daily, permission, DAY)[-4:]
    compression = next(f for f in ledger["facts"] if f["prerequisite_id"] == "D1.compression")
    confirmed_votes = [dict(prerequisite_id=f["prerequisite_id"], direction=f["direction"])
                       for f in ledger["facts"] if f["confirmed"] is True]
    entry_day = next(b for b in daily if b["open_time_ms"] == permission)
    checks = {
        "frozen_checkpoint_631_artifacts": len(checkpoint["artifacts_sha256"]) == 631,
        "frozen_checkpoint_210_code_files": len(checkpoint["latest_continuation_code_sha256"]) == 210,
        "four_closed_D1_lows_rise": all(a["low"] < b["low"] for a, b in zip(context, context[1:])),
        "last_context_D1_is_signal_D1": context[-1]["open_time_ms"] == case["signal_d1_open_time_ms"],
        "entry_D1_not_in_context": entry_day["open_time_ms"] not in ledger["context_bar_open_times"],
        "compression_counted_once_LONG": compression["confirmed"] is True and compression["direction"] == "long",
        "current_D1_votes_one_each": current(14)["prerequisite_majority"]["counts"] == {"long": 1, "short": 1},
        "frozen_14_boundary_wait_long_retouch": current(14)["action"] == "wait" and current(14)["predicted_direction"] == "long" and current(14)["selected_setup"] == "post_chop_retouch",
        "rejected_14_boundary_short_full_H1": current(14, "rejected_refit_comparison_only")["action"] == "short" and current(14, "rejected_refit_comparison_only")["selected_setup"] == "post_chop_full_bar_confirmation",
        "marked_hour_cross_base_long_blocked_by_tie": probe("marked_hour_long_at_level")["base_before_direction_guard"]["action"] == "long" and probe("marked_hour_long_at_level")["current"]["action"] == "wait",
        "earlier_06_zone_base_long_blocked_by_tie": probe("after_full_H1_long_zone")["base_before_direction_guard"]["action"] == "long" and probe("after_full_H1_long_zone")["current"]["action"] == "wait",
        "earlier_08_full_short_base_blocked_by_tie": boundaries[8]["models"]["current_frozen"]["base_before_direction_guard"]["action"] == "short" and current(8)["action"] == "wait",
        "frozen_first_boundary_signal_long_16": first_signals["current_frozen"]["hour"] == 16 and first_signals["current_frozen"]["action"] == "long",
        "rejected_first_boundary_signal_short_14": first_signals["rejected_refit_comparison_only"]["hour"] == 14 and first_signals["rejected_refit_comparison_only"]["action"] == "short",
        "both_models_expire_at_30h": all(current(30, name)["reason"] == "scenario_expired_after_30h" for name in models),
        "all_intrabar_thresholds_in_retrospective_ranges": all(p["price_inside_witness_H1_range"] for p in probes),
        "no_per_scenario_reviews_for_260": all(v is None for v in reviews.values()),
        "no_code_or_model_change": True,
    }
    if not all(checks.values()):
        raise AssertionError([k for k, v in checks.items() if not v])
    codes = {}
    for module in list(sys.modules.values()):
        path = getattr(module, "__file__", None)
        if path and Path(path).resolve().is_relative_to(REPO / "knowledge_bot"):
            path = Path(path).resolve()
            codes[path.relative_to(REPO).as_posix()] = digest(path)
    codes[Path(__file__).resolve().relative_to(REPO).as_posix()] = digest(Path(__file__))
    compact_timeline = []
    for hour, side, implication in (
            (6, "long", "Full LONG H1 is closed. Close is 0.3092% above the level; a later zone quote is needed. The following H1 range contains the zone but does not timestamp entry."),
            (8, "short", "Full SHORT H1 is closed within 0.3% of the level. Current tie handler blocks this generic confirmation. The following H1 also recrosses upward; live order is not reconstructed from its range."),
            (14, "short", "Full SHORT H1 is closed, while LONG retouch is armed from below. Refit admits SHORT at this boundary; the marked upward recross is a later event inside the next hour."),
            (15, "long", "The marked 14:00-15:00 upward bar has now closed, retrospectively confirming an upward crossing, but is not a full LONG bar and cannot be used in 14:00 inputs.")):
        row = boundaries[hour]
        bar = row["source_closed_bar"]
        witness = next(b for b in hourly if b["open_time_ms"] == row["cutoff_ms"])
        compact_timeline.append(dict(known_at_utc=row["cutoff_utc"],
            closed_bar_utc=f"{utc(bar['open_time_ms'])} / {utc(bar['close_time_ms'])}",
            closed_OHLC={k: bar[k] for k in ("open", "high", "low", "close")},
            close_distance_percent=100 * abs(bar["close"] / level - 1),
            full_above_level_band=bar["low"] > bounds[1],
            full_below_level_band=bar["high"] < bounds[0],
            interpretation=implication,
            following_hour_OHLC_retrospective_only={k: witness[k] for k in ("open", "high", "low", "close")},
            actual_boundary_actions={name: row["models"][name]["current"]["action"] for name in models}))
    output = dict(schema="case260_direction_and_entry_causal_diagnostic_v1",
        case={k: case.get(k) for k in ("scenario_id", "split", "market_symbol", "market_category", "level",
            "signal_d1_open_time_ms", "decision_time_ms", "entry_resolution", "entry_label_source",
            "authored_entry_time_window_ms")}, permission_ms=permission, permission_utc=utc(permission),
        level_bounds=bounds, entry_policy=policy, model_sha256=expected_models,
        compression_author_text=author_compression["author_text_verbatim"],
        original_four_closed_D1_bars=context, entry_D1_retrospective_not_input=entry_day,
        current_daily_ledger=ledger, current_confirmed_votes=confirmed_votes,
        historical_majority_before_LP_near_close_exclusion=previous_ledger,
        hourly_bars_in_first_30h=[b for b in hourly if permission <= b["open_time_ms"] < permission + 30 * HOUR],
        compact_chronology=compact_timeline,
        long_zone_prices=dict(lower=level * 1.002, upper=level * 1.003),
        boundary_observations=boundaries, synthetic_threshold_probes=probes,
        selected_closed_snapshots=snapshots, boundary_only_first_signal=first_signals,
        boundary_only_consumption_memory=memories,
        conclusions={
            "compression_bug_found": False,
            "majority_change": "The general author exclusion of near-level close during D1 false breakout removed the old second LONG vote. Compression remains one confirmed LONG vote; false breakout supplies one SHORT vote.",
            "rejected_refit_cause": "Changed model side selection exposes a fresh opposite full-H1 confirmation at 14:00; the generic positive-D1-tie handler admits SHORT. This is not missing compression or an adopted model change.",
            "frozen_intrabar_long_route": "At a diagnostic upward level crossing in 14:00-15:00, the frozen base emits LONG post_chop_retouch, then the partial D1 majority guard blocks it. The current tie resolver has no retouch family.",
            "earlier_candidate_events": "06:00 has a full LONG H1 and a later possible zone return; 08:00 has a full SHORT H1 and a later possible upward retouch. The generic confirmation condition lacks the trigger field expected by the tie resolver, so these are blocked. Extending that handler changes earlier chronology as well as the marked entry.",
            "safe_next_step": "Ask which closed/observed H1 evidence resolves the 1:1 tie in this case and whether the earlier 06:00 zone entry or 08:00 confirmation is valid. Do not add a duplicate D1 vote, override by scenario ID, or assume the eventual upward bar was known at 14:00.",
            "bounded_technical_followup_after_rule_resolution": "Normalize confirmed-H1 event provenance for the tie handler and/or add only the author-confirmed retouch tie family in a versioned wrapper, preserving quote observation, source D1 lifetime and consume-once chronology; replay the whole frozen corpus before promotion.",
            "exact_entry_time_limitation": "No LINK M1 quote cache was used; diagnostic prices lie within later H1 ranges, which establishes compatibility only, not an actual quote sequence, exact hit time or fill. First live signal/fill is not established by boundary-only consumption.",
        }, checks=checks, source_sha256=sources, loaded_code_sha256=codes,
        data_fetched=False, labels_created_or_changed=False, rejected_refit_promoted=False,
        runtime_changed=False, automatic_order_execution_allowed=False)
    path = stage / "case260_diagnostic.json"
    path.write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(dict(output=path.relative_to(REPO).as_posix(), checks=len(checks),
        all_checks_passed=True, boundary_observations=len(boundaries), synthetic_probes=len(probes),
        first_boundary_signals=first_signals, sha256=digest(path)), ensure_ascii=False))


if __name__ == "__main__":
    run()
