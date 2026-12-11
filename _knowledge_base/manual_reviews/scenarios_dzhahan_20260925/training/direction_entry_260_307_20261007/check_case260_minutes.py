"""Replay fetched M1 open/close observations with the unchanged public policy."""
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

REPO = next(p for p in Path(__file__).resolve().parents if (p / "knowledge_bot").is_dir())
sys.path.insert(0, str(REPO))
sys.dont_write_bytecode = True

from knowledge_bot.align_scenario_market import COLLECTION, digest
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.evaluate_observed_entry_candidate import verify_minutes
from knowledge_bot.prepare_market_training import DAY, HOUR
from knowledge_bot.scenario_confirmation_zone_policy import apply_confirmation_zone_policy
from knowledge_bot.scenario_daily_prerequisite_ledger import build_daily_prerequisite_ledger
from knowledge_bot.scenario_daily_tie_confirmation import apply_daily_tie_confirmation
from knowledge_bot.scenario_entry_execution import execution_from_inputs, consume_once
from knowledge_bot.scenario_entry_revision import apply_entry_revision
from knowledge_bot.scenario_no_reaction_breakout import apply_reviewed_no_reaction_breakout
from knowledge_bot.scenario_pre_daily_reclaim import apply_pre_daily_reclaim
from knowledge_bot.scenario_prior_atr_chop import apply_prior_atr_chop
from knowledge_bot.scenario_prerequisite_majority import count_prerequisites
from knowledge_bot.scenario_retained_chop_breakout import apply_retained_chop_breakout, predict_with_retained_chop_breakout
from knowledge_bot.train_market_scenario_models import load_prepared_cases
from knowledge_bot.unified_setup_pipeline import build_inputs


def utc(at):
    return datetime.fromtimestamp(at / 1000, timezone.utc).isoformat()


def run():
    stage = Path(__file__).resolve().parent
    training = COLLECTION / "training"
    sources = {}
    def read(path):
        path = Path(path).resolve()
        sources[path.relative_to(REPO).as_posix()] = digest(path)
        return json.loads(path.read_text(encoding="utf-8"))
    diagnostic = read(stage / "case260_diagnostic.json")
    minutes = read(stage / "minutes/260.json")
    verified = read(stage / "minutes_verification.json")
    verified_case = next(r for r in verified["results"] if r["scenario_id"] == 260)
    assert verified_case["verified"] and digest(stage / "minutes/260.json") == verified_case["sha256"]
    cache = Path(minutes["cache_path"])
    sources[cache.relative_to(REPO).as_posix()] = digest(cache)
    case = next(c for c in load_prepared_cases(COLLECTION)[0] if c["scenario_id"] == 260)
    daily, hourly = (load_case_history(COLLECTION, case, tf) for tf in ("daily", "hourly"))
    assert verify_minutes(stage / "minutes/260.json", case, hourly) == minutes
    for tf in ("daily", "hourly"):
        path = COLLECTION / case[f"source_{tf}_cache"]
        assert digest(path) == case[f"source_{tf}_cache_sha256"]
        sources[path.relative_to(REPO).as_posix()] = digest(path)
    models = {"current_frozen": read(training / "unified_setup_candidate/model.json"),
              "rejected_refit_comparison_only": read(training / "main_action_refit_20261007/model.json")}
    assert digest(training / "unified_setup_candidate/model.json") == diagnostic["model_sha256"]["current_frozen"]
    assert digest(training / "main_action_refit_20261007/model.json") == diagnostic["model_sha256"]["rejected_refit_comparison_only"]
    level, bounds, signal_open = case["level"], diagnostic["level_bounds"], case["signal_d1_open_time_ms"]
    permission = signal_open + DAY
    bars = minutes["bars"]
    assert len(bars) == 600 and minutes["coverage_complete"]
    for at in range(minutes["start_ms"], minutes["end_ms_exclusive"], HOUR):
        group = [b for b in bars if at <= b["open_time_ms"] < at + HOUR]
        h = next(b for b in hourly if b["open_time_ms"] == at)
        assert len(group) == 60 and all(group[i]["close_time_ms"] == group[i+1]["open_time_ms"] for i in range(59))
        aggregate = dict(open=group[0]["open"], close=group[-1]["close"], high=max(b["high"] for b in group), low=min(b["low"] for b in group))
        assert all(aggregate[k] == h[k] for k in aggregate)
    ledger = build_daily_prerequisite_ledger(daily, level, permission, signal_open,
        market_symbol=case["market_symbol"], market_category=case["market_category"])
    assessment = count_prerequisites(ledger["facts"], ledger["context_known_at_ms"])
    raw_events = []
    for b in bars:
        raw_events.extend([(b["open_time_ms"], 1, "historical_M1_open", b["open"]),
                           (b["close_time_ms"], 0, "historical_M1_close", b["close"])])
    raw_events.sort()
    features_by_time, rows, parity = {}, [], []
    memories = {name: None for name in models}
    previous = next(h["close"] for h in hourly if h["close_time_ms"] == minutes["start_ms"])
    lower, upper = diagnostic["long_zone_prices"]["lower"], diagnostic["long_zone_prices"]["upper"]
    first_zone, first_cross = {}, {}
    for at, _, kind, price in raw_events:
        cutoff = at // HOUR * HOUR
        offset = int((cutoff - permission) // HOUR)
        event = dict(price=price, previous_price=previous, observed_at_ms=at)
        first_zone_now = lower <= price <= upper and offset not in first_zone
        up_cross = previous < level <= price
        down_cross = previous > level >= price
        if first_zone_now:
            first_zone[offset] = dict(utc=utc(at), price=price, source=kind, offset_hour=offset,
                distance_percent=100*(price/level-1))
        if up_cross and offset not in first_cross:
            first_cross[offset] = dict(utc=utc(at), price=price, previous_price=previous, source=kind, offset_hour=offset)
        if cutoff not in features_by_time:
            features_by_time[cutoff] = build_inputs(daily, hourly, level, cutoff, signal_open, level_bounds=bounds)
        features, snapshot = features_by_time[cutoff]
        values = {}
        for name, model in models.items():
            common = (hourly, level, cutoff, signal_open)
            kwargs = dict(level_bounds=bounds, price_event=event)
            base = execution_from_inputs(daily, hourly, level, cutoff, signal_open, model, features, snapshot, **kwargs)
            base = apply_prior_atr_chop(base, *common, **kwargs)
            base = apply_entry_revision(base, *common, **kwargs)
            base = apply_confirmation_zone_policy(base, *common, entry_policy="at_confirmation", **kwargs)
            base = apply_pre_daily_reclaim(base, *common, **kwargs)
            local_ledger = {**ledger, "cutoff_ms": cutoff}
            current = apply_daily_tie_confirmation(base, local_ledger, assessment, *common, level_bounds=bounds)
            current = apply_reviewed_no_reaction_breakout(current, local_ledger, assessment, *common, **kwargs)
            current = {**current, "daily_prerequisite_ledger": local_ledger,
                       "majority_registry_complete": False, "candidate_promoted": False}
            current = apply_retained_chop_breakout(current, daily, hourly, level, cutoff, signal_open,
                entry_policy="at_confirmation", **kwargs)
            consumed, memories[name] = consume_once(current, memories[name])
            # Every hour boundary, transition crossing, first-zone event and
            # consumed signal is independently compared with the public API.
            if at == cutoff or up_cross or down_cross or first_zone_now or consumed["execution_signal"]:
                public = predict_with_retained_chop_breakout(daily, hourly, level, cutoff, signal_open,
                    model, entry_policy="at_confirmation", **kwargs,
                    market_symbol=case["market_symbol"], market_category=case["market_category"])
                assert current == public, (name, at, "cached_public_mismatch")
                parity.append(dict(model=name, at_ms=at, quote_kind=kind, exact_parity=True))
            values[name] = dict(action=current["action"], execution_signal=current["execution_signal"],
                selected_setup=current["selected_setup"], reason=current["reason"],
                base_action=base["action"], base_signal=base["execution_signal"],
                consumed_action=consumed["action"], duplicate_signal_suppressed=consumed["duplicate_signal_suppressed"])
        rows.append(dict(observed_at_ms=at, observed_at_utc=utc(at), quote_kind=kind, price=price,
            previous_price=previous, closed_H1_cutoff_ms=cutoff, long_zone=lower <= price <= upper,
            upward_level_cross=up_cross, downward_level_cross=down_cross, models=values))
        previous = price
    first_emitted = {name: next((r for r in rows if r["models"][name]["consumed_action"] in ("long", "short")), None) for name in models}
    output = dict(schema="case260_actual_M1_open_close_chronology_v1", source_sha256=sources,
        script_sha256=digest(Path(__file__)), symbol=case["market_symbol"], level=level, level_bounds=bounds,
        data_window_start_utc=utc(minutes["start_ms"]), data_window_end_utc=utc(minutes["end_ms_exclusive"]),
        bars=600, observations=len(rows), evaluated_models=list(models),
        original_D1_counts=assessment["counts"], first_LONG_zone_observation_by_H1=first_zone,
        first_observed_upward_level_cross_by_H1=first_cross, first_signal_in_observed_window=first_emitted,
        public_parity_checks=parity, H1_aggregate_checks=10, closed_feature_snapshots=len(features_by_time),
        observations_replay=rows, consume_memory=memories,
        limitation="M1 opens and closes are sampled observations. The first tick inside a minute, intra-minute sequence and actual fill are not inferred. Earlier 00:00-05:00 M1 is absent from this replay.",
        runtime_changed=False, model_changed=False, labels_changed=False, exact_fill_assumed=False,
        automatic_order_execution_allowed=False)
    out = stage / "case260_actual_minutes.json"
    out.write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(dict(output=out.name, sha256=digest(out), observations=len(rows), parity=len(parity),
        first_zone_06=first_zone[6], first_up_cross_14=first_cross[14],
        first_signals={name: None if row is None else {"at": row["observed_at_utc"], "action": row["models"][name]["consumed_action"]} for name, row in first_emitted.items()}), ensure_ascii=False))


if __name__ == "__main__":
    run()
