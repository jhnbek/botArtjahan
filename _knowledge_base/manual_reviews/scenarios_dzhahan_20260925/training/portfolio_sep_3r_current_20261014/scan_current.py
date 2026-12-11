"""Offline September M1-open replay of the current research execution API.

No scenario corpus or old trade list supplies entries. Each level is a saved
causal discovery pass, frozen before the signal D1 opens. The complete current
apply chain is evaluated using cached closed features, with public-API parity.
Only repeated negative decisions with identical execution-price predicates are
memoized inside the same H1; no family-name prefilter is used.
"""
from __future__ import annotations

import argparse
from bisect import bisect_right
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import sys
import time

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "knowledge_bot").is_dir())
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True

from knowledge_bot.research_monthly_entries import load_bars
from knowledge_bot.scenario_confirmation_zone_policy import apply_confirmation_zone_policy
from knowledge_bot.scenario_daily_prerequisite_ledger import build_daily_prerequisite_ledger
from knowledge_bot.scenario_daily_tie_confirmation import apply_daily_tie_confirmation
from knowledge_bot.scenario_entry_execution import execution_from_inputs, consume_once
from knowledge_bot.scenario_entry_revision import apply_entry_revision
from knowledge_bot.scenario_hourly_atr import closed_hourly_atr
from knowledge_bot.scenario_no_reaction_breakout import apply_reviewed_no_reaction_breakout
from knowledge_bot.scenario_pre_daily_reclaim import apply_pre_daily_reclaim
from knowledge_bot.scenario_prerequisite_majority import count_prerequisites
from knowledge_bot.scenario_prior_atr_chop import apply_prior_atr_chop
from knowledge_bot.scenario_retained_chop_breakout import (
    apply_retained_chop_breakout, predict_with_retained_chop_breakout)
from knowledge_bot.unified_setup_pipeline import build_inputs as original_build_inputs
from knowledge_bot.active_scenario_model import load_active_model, predict_active_scenario
from knowledge_bot.scenario_intraday_breakout import (
    apply_intraday_breakout, apply_breakout_entry_distance,
    price_within_breakout_limit, quote_beyond_breakout,
)
from knowledge_bot.scenario_full_bar_confirmation import confirmation_price_in_zone
from knowledge_bot.scenario_daily_prerequisite_ledger import AUTHOR_DAILY_SCALE
from knowledge_bot.scenario_reviewed_reverse_lp_atr import apply_reviewed_reverse_lp_atr
from knowledge_bot.scenario_full_h1_zone_tie import apply_full_h1_zone_tie
from knowledge_bot.scenario_reviewed_h1_lp_veto import apply_reviewed_h1_lp_veto
from knowledge_bot.scenario_automatic_confirmation_zone import (AUTO_POLICY,
    select_automatic_confirmation_policy, apply_automatic_confirmation_selection)
from knowledge_bot.scenario_reviewed_confirmation_zone import apply_reviewed_confirmation_zone
from knowledge_bot.scenario_automatic_chop_atr import apply_automatic_chop_atr
from knowledge_bot.scenario_reviewed_chop_atr import apply_reviewed_chop_atr
from knowledge_bot.scenario_reviewed_entry_family import apply_reviewed_entry_family
from knowledge_bot.scenario_hourly_direction_guard import apply_hourly_direction_guard
from knowledge_bot.scenario_daily_direction_guard import apply_daily_direction_guard
from knowledge_bot.scenario_daily_chop import apply_daily_chop_guard

def build_inputs(*args, **kwargs):
    return original_build_inputs(*args, feature_schema='joint_closed_context_author_ATR_LP_prebar_v3', **kwargs)


STAGE = Path(__file__).resolve().parent
TRAINING = STAGE.parent
OLD = TRAINING / "portfolio_aug_sep_2026"
START, END = 1788220800000, 1790812800000
DAY, HOUR, MINUTE = 86400000, 3600000, 60000
SYMBOLS = ("BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT")
# Model selected strictly by current active manifest.


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def utc(at):
    return datetime.fromtimestamp(at / 1000, timezone.utc).isoformat()


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+"\n", encoding="utf-8")


def code_hashes():
    paths = {Path(__file__).resolve()}
    for module in list(sys.modules.values()):
        filename = getattr(module, "__file__", None)
        if filename:
            path = Path(filename).resolve()
            if path.suffix == ".py" and path.is_relative_to(ROOT / "knowledge_bot"):
                paths.add(path)
    return {p.relative_to(ROOT).as_posix(): digest(p) for p in sorted(paths)}


def quote_predicates(level, atr, cutoff, event, bounds=None):
    """Exact boolean inputs to every quote-dependent branch in this version.

    Cache scope also contains the symbol, original D1, level and H1 snapshot.
    Prices themselves are not used by the frozen classifier. Its execution
    branches use these predicates. Keep strict ATR separate from tolerant ATR,
    and direct-price zones separate from fractional zones. Matching a previous
    WAIT signature authorizes only skipping another WAIT, never an entry.
    """
    price, previous = event["price"], event["previous_price"]
    bounds = (level, level) if bounds is None else bounds
    values = [event["observed_at_ms"] == cutoff,
              previous < level, previous == level, previous > level,
              price < level, price == level, price > level]
    for sign in (1, -1):
        side, boundary = ('long', bounds[1]) if sign == 1 else ('short', bounds[0])
        distance = sign * (price - level)
        fractional = sign * (price / level - 1)
        lo, hi = sorted(level * (1 + sign*f) for f in (.002, .003))
        values.extend((
            distance >= atr,
            distance >= atr or math.isclose(distance, atr, rel_tol=1e-12),
            lo <= price <= hi,
            confirmation_price_in_zone(price, level, sign),
            (fractional >= .002 or math.isclose(fractional, .002, abs_tol=1e-12))
            and (fractional <= .003 or math.isclose(fractional, .003, abs_tol=1e-12)),
            sign * (price - (bounds[1] if sign == 1 else bounds[0])) > 0,
            quote_beyond_breakout(previous, level, boundary, side),
            quote_beyond_breakout(price, level, boundary, side),
        ))
    values.append(price_within_breakout_limit(price, level))
    return tuple(values)


def execute_cached(daily, hourly, level, cutoff, signal_open, model, features, snapshot,
                   frozen_ledger, assessment, event, *, intrahour_minutes=(), conditional_local_level=False,
                   entry_family_review=None, market_symbol=None, market_category=None):
    """Current public author-ATR chain, caching closed features and D1 ledger only."""
    ledger = {**frozen_ledger, "cutoff_ms": cutoff}
    common = (hourly, level, cutoff, signal_open)
    args = (daily, hourly, level, cutoff, signal_open)
    def base_policy(policy):
        base = execution_from_inputs(*args, model, features, snapshot,
            price_event=event, daily_scale_method=AUTHOR_DAILY_SCALE)
        base = apply_prior_atr_chop(base, *common, price_event=event)
        base = apply_entry_revision(base, *common, price_event=event)
        base = apply_confirmation_zone_policy(base, *common, entry_policy=policy, price_event=event)
        base = apply_pre_daily_reclaim(base, *common, price_event=event)
        base = apply_daily_tie_confirmation(base, ledger, assessment, *common)
        base = apply_reviewed_no_reaction_breakout(base, ledger, assessment, *common, price_event=event)
        base = {**base, "daily_prerequisite_ledger": ledger,
            "majority_registry_complete": False, "candidate_promoted": False}
        base = apply_retained_chop_breakout(base, *args, entry_policy=policy, price_event=event)
        base = apply_reviewed_reverse_lp_atr(base, *args, entry_policy=policy,
            price_event=event, daily_scale_method=AUTHOR_DAILY_SCALE)
        base = apply_full_h1_zone_tie(base, *args, price_event=event)
        return apply_reviewed_h1_lp_veto(base, *args, price_event=event)
    raw = base_policy('at_confirmation')
    selection = select_automatic_confirmation_policy(raw, *common, price_event=event)
    result = base_policy('after_full_H1_zone') if selection['selected_policy']=='after_full_H1_zone' else raw
    result = apply_automatic_confirmation_selection(raw, result, selection, *common, price_event=event)
    result = apply_reviewed_confirmation_zone(result, *args, price_event=event)
    result = apply_automatic_chop_atr(result, *args, entry_policy=AUTO_POLICY, price_event=event)
    result = apply_reviewed_chop_atr(result, *args, entry_policy=AUTO_POLICY, price_event=event)
    result = apply_reviewed_entry_family(result, *args, entry_policy=AUTO_POLICY, price_event=event,
        entry_family_review=entry_family_review, market_symbol=market_symbol, market_category=market_category)
    if entry_family_review is None:
        result = apply_intraday_breakout(result, hourly, level, cutoff, signal_open, price_event=event)
    result = apply_hourly_direction_guard(result, *args, price_event=event)
    result = apply_daily_direction_guard(result, daily, level, cutoff, signal_open, price_event=event)
    result = apply_daily_chop_guard(result, daily, level, cutoff, hourly=hourly,
                                 minutes=intrahour_minutes, price_event=event,
                                 conditional_local_level=conditional_local_level)
    return apply_breakout_entry_distance(result, hourly, level, cutoff, price_event=event)


def load_sources(symbol):
    source = {}

    def record(path):
        source[path.relative_to(ROOT).as_posix()] = digest(path)

    manifest_path = OLD / "data_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    record(manifest_path)
    old_verification = json.loads((OLD / "verification.json").read_text(encoding="utf-8"))
    if digest(manifest_path) != old_verification["artifacts_sha256"]["data_manifest.json"]:
        raise ValueError("verified_history_manifest_changed")
    record(OLD / "verification.json")
    data = {}
    for interval in ("1d", "1h", "1m"):
        row = next(a for a in manifest["artifacts"]
                   if a.get("symbol") == symbol and a.get("interval") == interval
                   and a.get("kind") == "trade_ohlc")
        path = OLD / row["file"]
        if digest(path) != row["sha256"]:
            raise ValueError("verified_OHLC_source_changed")
        record(path)
        cache = OLD / row["cache_file"]
        if digest(cache) != row["cache_file_sha256"]:
            raise ValueError("verified_OHLC_cache_changed")
        record(cache)
        data[interval] = load_bars(symbol, interval)
    manifest_path = TRAINING / 'ACTIVE_SCENARIO_MODEL.json'
    manifest = json.loads(manifest_path.read_text('utf8'))
    model_path = ROOT / manifest['model_path']
    model = load_active_model()
    record(manifest_path)
    record(model_path)
    return data, model, source


def scan_symbol(symbol):
    started = time.monotonic()
    code = code_hashes()
    data, model, source = load_sources(symbol)
    daily, hourly, minutes = (data[i] for i in ("1d", "1h", "1m"))
    daily_closes = [b["close_time_ms"] for b in daily]
    hourly_closes = [b["close_time_ms"] for b in hourly]
    minute_map = {b["open_time_ms"]: b for b in minutes}
    emissions, warmup_emissions, days, parity = [], [], [], []
    counts = Counter()
    setup_counts = Counter()
    negative_reason_counts = Counter()
    seen_ids = set()

    def verify_public(expected, d, h, level, cutoff, permission, event, kind):
        actual = predict_active_scenario(d, h, level, cutoff, permission-DAY,
            price_event=event, market_symbol=symbol, market_category="linear")
        actual.pop('active_model')
        if actual != expected:
            differing = [k for k in set(actual) | set(expected) if actual.get(k) != expected.get(k)]
            raise ValueError("public_predictor_parity_failed:"+repr((symbol, cutoff, level, differing)))
        parity.append(dict(permission_ms=permission, cutoff_ms=cutoff,
            observed_at_ms=event["observed_at_ms"], level=level, price=event["price"],
            previous_price=event["previous_price"], kind=kind,
            action=actual["action"], reason=actual["reason"], identical=True))

    for permission in range(START-DAY, END, DAY):
        level_path = STAGE / "levels" / f"{symbol}_{permission}.json"
        discovered = json.loads(level_path.read_text(encoding="utf-8"))
        if (discovered["symbol"] != symbol or discovered["permission_ms"] != permission
                or discovered["level_information_cutoff_ms"] != permission-DAY
                or discovered["daily_history_sha256"] != digest(OLD/"data"/f"{symbol}_1d.json")):
            raise ValueError("noncausal_or_changed_level_source")
        source[level_path.relative_to(ROOT).as_posix()] = digest(level_path)
        levels = [lv for lv in discovered["levels"] if lv["kb_status"] == "pass"]
        if len({lv["price"] for lv in levels}) != len(levels):
            raise ValueError("duplicate_daily_working_level")
        day = dict(permission_ms=permission, permission_utc=utc(permission),
                   working_levels=len(levels), all_levels=len(discovered["levels"]),
                   warmup_scenario=permission < START, scenarios=[])
        for lv in levels:
            level = lv["price"]
            ledger = build_daily_prerequisite_ledger(daily, level, permission, permission-DAY,
                market_symbol=symbol, market_category="linear", daily_scale_method=AUTHOR_DAILY_SCALE)
            assessment = count_prerequisites(ledger["facts"], permission)
            counts["D1_level_scenarios"] += 1
            scenario = dict(level=level, prerequisite_counts=assessment["counts"],
                            first_signal_ms=None, first_signal_in_warmup=False,
                            observed_until_ms=None, scanned_hour_states=0)
            memory = None
            emitted = False
            for cutoff in range(permission, min(permission+30*HOUR, END), HOUR):
                # Features can inspect the next closed D1 after 24h, while the
                # source signal, D1 ledger and expiry remain the original D1.
                d = daily[:bisect_right(daily_closes, cutoff//DAY*DAY)]
                h = hourly[:bisect_right(hourly_closes, cutoff)]
                features, snapshot = build_inputs(d, h, level, cutoff, permission-DAY)
                atr = closed_hourly_atr(h, cutoff)["value"]
                previous = minute_map[cutoff-MINUTE]["open"]
                negatives = set()
                counts["hourly_states"] += 1
                if cutoff >= permission+DAY:
                    counts["hourly_states_after_24h"] += 1
                scenario["scanned_hour_states"] += 1
                for at in range(cutoff, min(cutoff+HOUR, END, permission+30*HOUR), MINUTE):
                    price = minute_map[at]["open"]
                    event = dict(price=price, previous_price=previous, observed_at_ms=at)
                    key = quote_predicates(level, atr, cutoff, event)
                    counts["minute_open_observations"] += 1
                    if at < START:
                        counts["warmup_minute_open_observations"] += 1
                    scenario["observed_until_ms"] = at
                    repeated = key in negatives
                    # One repeated negative at the end of every 6th hour is
                    # independently checked, including carryover hours 24-29.
                    audit_repeat = repeated and at == cutoff+59*MINUTE and (cutoff-permission)//HOUR % 6 == 5
                    if repeated and not audit_repeat:
                        counts["memoized_negative_quotes"] += 1
                        previous = price
                        continue
                    decision = execute_cached(d, h, level, cutoff, permission-DAY,
                        model, features, snapshot, ledger, assessment, event)
                    counts["full_execution_evaluations"] += 1
                    if repeated and decision["execution_signal"]:
                        raise ValueError("negative_predicate_cache_omitted_signal")
                    if decision["execution_signal"] or audit_repeat or (cutoff == permission and at == cutoff):
                        verify_public(decision, d, h, level, cutoff, permission, event,
                            "first_signal" if decision["execution_signal"] else "memoized_negative_audit" if audit_repeat else "scenario_start")
                    final, memory = consume_once(decision, memory)
                    if final["execution_signal"]:
                        signal_id = f'{symbol}:{final["setup_cycle"]}'
                        if signal_id in seen_ids:
                            raise ValueError("duplicate_first_scenario_signal")
                        seen_ids.add(signal_id)
                        signal = dict(symbol=symbol, observed_at_ms=at, observed_at_utc=utc(at),
                            entry=price, direction=final["action"], level=level,
                            setup=final["selected_setup"], permission_ms=permission,
                            signal_id=signal_id, condition=final["execution_condition"],
                            source_refs=[level_path.relative_to(ROOT).as_posix(),
                                Path(__file__).resolve().relative_to(ROOT).as_posix(),
                                "knowledge_bot/scenario_retained_chop_breakout.py"],
                            level_information_cutoff_ms=discovered["level_information_cutoff_ms"],
                            entry_policy=AUTO_POLICY, manual_review_inputs_supplied=False,
                            prerequisite_counts=assessment["counts"],
                            majority_registry_complete=False, reason=final["reason"],
                            probabilities=(final.get("model_readiness") or {}).get("probabilities"),
                            chosen_direction=final.get("chosen_direction"),
                            retained_chop_breakout=final.get("retained_chop_breakout"),
                            setup_expiry=final["setup_expiry"],
                            observed_price_source="historical_M1_open",
                            exact_exchange_fill_confirmed=False)
                        (warmup_emissions if at < START else emissions).append(signal)
                        scenario.update(first_signal_ms=at, first_signal_in_warmup=at < START)
                        setup_counts[final["selected_setup"]] += 1
                        emitted = True
                        break
                    negatives.add(key)
                    negative_reason_counts[decision["reason"]] += 1
                    previous = price
                if emitted:
                    break
            day["scenarios"].append(scenario)
        days.append(day)
        print(json.dumps(dict(symbol=symbol, permission_utc=utc(permission),
            signals=len(emissions), warmup_signals=len(warmup_emissions),
            hourly_states=counts["hourly_states"], evaluated_quotes=counts["full_execution_evaluations"],
            seconds=round(time.monotonic()-started, 2))), flush=True)
    for relative, expected in {**source, **code}.items():
        if digest(ROOT/relative) != expected:
            raise ValueError("scan_dependency_changed:"+relative)
    checks = dict(all_signals_inside_September=all(START <= x["observed_at_ms"] < END for x in emissions),
        all_signals_before_original_30h_expiry=all(x["observed_at_ms"] < x["permission_ms"]+30*HOUR
                                                  for x in emissions+warmup_emissions),
        signal_ids_unique=len(seen_ids) == len(emissions)+len(warmup_emissions),
        Aug31_warmup_observed=True, old_signal_lists_used=False,
        no_review_inputs_fabricated=True, all_public_parity_checks_equal=all(x["identical"] for x in parity),
        future_M1_extremes_not_used_for_entries=True, dependencies_unchanged=True)
    result = dict(schema="latest_continuous_September_entries_v1", symbol=symbol,
        status="completed_offline_research_scan", start_ms=START, end_ms_exclusive=END,
        signals=emissions, warmup_signals_consumed=warmup_emissions,
        day_audit=days, counts=dict(counts), setup_counts=dict(setup_counts),
        evaluated_negative_reason_counts=dict(negative_reason_counts),
        public_predictor_parity=parity, checks=checks,
        source_sha256=source, code_sha256=code,
        duration_seconds=time.monotonic()-started,
        minute_open_sampling=True, minute_extremes_used_for_entry=False,
        one_first_signal_per_level_D1_independent_of_direction=True,
        warmup_signals_become_September_positions=False, portfolio_initial_positions=[],
        entry_policy=AUTO_POLICY, automatic_entry_policy_selector_trained=False,
        explicit_author_review_inputs=None, complete_strategy_claimed=False,
        weights_fitted=False, corpus404_used_as_trade_signals=False,
        automatic_order_execution_allowed=False,
        limitations=["Partial prerequisite registry and incomplete general family selection remain research limitations.",
            "Active automatic prior-ATR chop zone policy is used; source-bound qualitative reviews remain unavailable for new dates.",
            "Only minute opens are observed. Short intraminute touches may be missed; no exchange fill is asserted.",
            "August 31 warms scenario consumption only; the September portfolio begins without open positions.",
            "Negative predicate caching is version-bound to the recorded execution sources and checked against the public predictor."])
    write(STAGE/"signals"/f"{symbol}.json", result)
    return dict(symbol=symbol, signals=len(emissions), warmup_signals=len(warmup_emissions),
                counts=dict(counts), parity_checks=len(parity), seconds=result["duration_seconds"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--symbol", choices=SYMBOLS)
    parser.add_argument("--workers", type=int, default=2)
    args = parser.parse_args()
    if args.symbol:
        result = [scan_symbol(args.symbol)]
    else:
        with ProcessPoolExecutor(max_workers=args.workers) as pool:
            futures = [pool.submit(scan_symbol, symbol) for symbol in SYMBOLS]
            result = [future.result() for future in as_completed(futures)]
    write(STAGE/"scan_summary.json", dict(schema="latest_continuous_September_scan_summary_v1",
        results=result, all_requested_symbols_complete={r["symbol"] for r in result} == set(SYMBOLS)))
    print(json.dumps(result, indent=2), flush=True)


if __name__ == "__main__":
    main()
