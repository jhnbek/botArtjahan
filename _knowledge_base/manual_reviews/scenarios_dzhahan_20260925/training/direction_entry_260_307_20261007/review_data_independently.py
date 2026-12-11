"""Independent source, replay-output and causal-prefix audit; no fitting or fetches."""
from __future__ import annotations

from collections import Counter
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import sys

OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p / "knowledge_bot").is_dir())
T = OUT.parent
sys.path.insert(0, str(ROOT))
from knowledge_bot.align_scenario_market import COLLECTION
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.prepare_market_training import DAY, HOUR
from knowledge_bot.scenario_hourly_atr import closed_hourly_atr
from knowledge_bot.scenario_retained_chop_breakout import predict_with_retained_chop_breakout
from knowledge_bot.scenario_reviewed_reverse_lp_atr import apply_reviewed_reverse_lp_atr, predict_with_reviewed_reverse_lp_atr
from knowledge_bot.train_market_scenario_models import load_prepared_cases

CHECKS = []
SOURCES = {}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    SOURCES[path.relative_to(ROOT).as_posix()] = sha(path)
    return json.loads(path.read_text(encoding="utf-8"))


def check(name, passed, details=None):
    CHECKS.append(dict(check=name, passed=bool(passed), details=details))


def core(decision):
    return {k: decision.get(k) for k in (
        "action", "predicted_direction", "chosen_direction", "selected_setup", "reason",
        "execution_signal", "setup_cycle", "setup_expiry")}


def poison_future(bars, at):
    result = deepcopy(bars)
    for bar in result:
        if bar["close_time_ms"] > at:
            bar.update(open=700.0, high=900.0, low=500.0, close=800.0)
    return result


def main():
    prepared_cases, preparation, prepared_provenance = load_prepared_cases(COLLECTION)
    cases = {c["scenario_id"]: c for c in prepared_cases}
    for name in ("cases.jsonl", "preparation_report.json"):
        path = T / "market_v2" / name
        SOURCES[path.relative_to(ROOT).as_posix()] = sha(path)
    check("prepared_loader_validated_frozen_manifest_images_markets_and_feature_code", True)
    source_verification = read(OUT / "review_inputs_verification.json")
    reviews = read(OUT / "review_inputs.json")
    states_path = T / "confirmation_distance_20261002/training_states.jsonl"
    SOURCES[states_path.relative_to(ROOT).as_posix()] = sha(states_path)
    states = [json.loads(line) for line in states_path.read_bytes().splitlines()]
    check("frozen_latest17_states_hash", sha(states_path) == "e2ea44f84370b5e0d61de99bcef6ade8b79c9e9370afbc27547067a5d5e7b3d8")
    check("state_and_case_counts", len(states) == 2433 and len(cases) == 404)
    check("only185_and307_receive_reviews", set(reviews) == {"185", "307"})
    for rel, expected in source_verification["source_sha256"].items():
        path = ROOT / rel
        check("bound_input_source:" + rel, sha(path) == expected)
        SOURCES[rel] = sha(path)
    check("review_builder_hash", sha(OUT / "build_review_inputs.py") == source_verification["script_sha256"])
    check("review_inputs_hash", sha(OUT / "review_inputs.json") == source_verification["review_inputs_sha256"])
    author = {r["scenario_id"]: r for r in read(T / "author_h1_atr_corrections_20260928.json")["instructions"]}
    fields = ("open_time_ms", "close_time_ms", "open", "high", "low", "close")
    histories, input_details = {}, []
    for sid, hours in ((185, 3), (307, 6)):
        case, review = cases[sid], reviews[str(sid)]
        source = read(ROOT / review["source_ref"])
        for rel, digest in source["source_sha256"].items():
            check(f"review{sid}_bound_source:" + rel, sha(ROOT / rel) == digest)
        check(f"review{sid}_source_record_hash", sha(ROOT / review["source_ref"]) == review["source_sha256"])
        check(f"review{sid}_source_record_index", sha(ROOT / review["source_ref"]) == source_verification["bound_source_reviews_sha256"][f"source_review_{sid}.json"])
        check(f"review{sid}_author_text", source["direct_author_text"] == author[sid]["author_text"])
        check(f"review{sid}_research_scope", source["automatic_detector_claimed"] is False and source["test_used_for_parameter_fitting"] is False and source["test_is_author_reviewed_not_blind"] is True)
        check(f"review{sid}_split", source["split"] == case["split"] == ("train" if sid == 185 else "test"))
        histories[sid] = {tf: load_case_history(COLLECTION, case, tf) for tf in ("daily", "hourly")}
        formation = case["signal_d1_open_time_ms"] + DAY
        known = formation + hours * HOUR
        expected = [{key: b[key] for key in fields} for b in histories[sid]["hourly"] if formation <= b["open_time_ms"] < known]
        signal = next(b for b in histories[sid]["daily"] if b["open_time_ms"] == case["signal_d1_open_time_ms"])
        check(f"review{sid}_market_identity", review["market_symbol"] == case["market_symbol"] and review["market_category"] == case["market_category"])
        check(f"review{sid}_known_time", review["known_at_ms"] == source["reviewed_context_known_at_ms"] == known)
        check(f"review{sid}_daily_permission", review["daily_known_at_ms"] == formation)
        check(f"review{sid}_exact_D1", review["signal_daily_bar"] == {key: signal[key] for key in fields})
        check(f"review{sid}_complete_exact_closed_prefix", review["hourly_bars"] == expected and len(expected) == hours)
        check(f"review{sid}_target_hour_excluded", all(b["close_time_ms"] <= known and b["open_time_ms"] < known for b in review["hourly_bars"]))
        check(f"review{sid}_level_and_bounds_unchanged", review["level"] == case["level"] and all(s["snapshot"]["sides"]["long"]["confirmation"]["level_bounds"] == review["level_bounds"] for s in states if s["scenario_id"] == sid))
        data = read(OUT / f"minutes/{sid}.json")
        bars = data["bars"]
        check(f"M1{sid}_source_and_identity", data["source"] == "bybit_public_kline" and data["read_only"] is True and data["symbol"] == case["market_symbol"] and data["category"] == case["market_category"] and data["interval"] == "1m")
        check(f"M1{sid}_complete_window", data["coverage_complete"] is True and not data["missing_ranges"] and len(bars) == data["expected_closed_bar_count"] == (data["end_ms_exclusive"] - data["start_ms"]) // 60000)
        cache = read(Path(data["cache_path"]))
        declared_cache_hash = cache.pop("cache_sha256")
        canonical_cache_hash = hashlib.sha256(json.dumps(cache, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")).hexdigest()
        check(f"M1{sid}_canonical_cache_hash", canonical_cache_hash == declared_cache_hash == data["source_cache_sha256"])
        check(f"M1{sid}_cache_identity_and_observations", all(data[k] == v for k, v in cache["identity"].items()) and data["bars"] == [dict(b, closed=True) for b in cache["bars"]] and data["pages"] == cache["pages"])
        check(f"M1{sid}_continuous_closed_minutes", all(b["open_time_ms"] == data["start_ms"] + i * 60000 and b["close_time_ms"] == b["open_time_ms"] + 60000 and b["closed"] is True for i, b in enumerate(bars)))
        check(f"M1{sid}_valid_OHLC", all(0 < b["low"] <= min(b["open"], b["close"]) <= max(b["open"], b["close"]) <= b["high"] for b in bars))
        hourly = {b["open_time_ms"]: b for b in histories[sid]["hourly"]}
        for start in range(data["start_ms"], data["end_ms_exclusive"], HOUR):
            group = [b for b in bars if start <= b["open_time_ms"] < start + HOUR]
            aggregate = dict(open=group[0]["open"], high=max(b["high"] for b in group), low=min(b["low"] for b in group), close=group[-1]["close"])
            check(f"M1{sid}_H1_aggregate:{start}", len(group) == 60 and all(math.isclose(aggregate[k], hourly[start][k], rel_tol=1e-12, abs_tol=1e-12) for k in aggregate))
        input_details.append(dict(scenario_id=sid, split=case["split"], known_at_ms=known,
            known_at_utc=datetime.fromtimestamp(known / 1000, timezone.utc).isoformat(),
            reviewed_closed_H1_count=len(expected), first_excluded_H1_open_ms=known,
            source_images_independently_viewed=True, source_captions_support_qualitative_review=True,
            manual_supervision_not_automatically_inferred=True, minute_count=len(bars)))

    # Every scored outcome remains tied to the pre-existing frozen labels.
    rows = read(OUT / "boundary_predictions.json")
    report = read(OUT / "boundary_report.json")
    index = {(s["scenario_id"], s["cutoff_ms"]): s for s in states}
    frozen = {(r["scenario_id"], r["cutoff_ms"]): r["candidate"] for r in read(T / "retained_chop_181_20261007/boundary_predictions.json")}
    check("all_boundaries_unique_and_present", len(rows) == len(index) and {(r["scenario_id"], r["cutoff_ms"]) for r in rows} == set(index))
    check("boundary_labels_and_splits_frozen", all((r["label"], r["split"]) == (index[r["scenario_id"], r["cutoff_ms"]]["label"], index[r["scenario_id"], r["cutoff_ms"]]["split"]) for r in rows))
    check("boundary_previous_exact_frozen_executor", all(r["previous"] == frozen[r["scenario_id"], r["cutoff_ms"]] for r in rows))
    check("all_unreviewed_cases_execution_unchanged", all(r["previous"] == r["candidate"] for r in rows if r["scenario_id"] not in (185, 307)))
    check("all_before_review_execution_unchanged", all(r["previous"] == r["candidate"] for r in rows if str(r["scenario_id"]) in reviews and r["cutoff_ms"] < reviews[str(r["scenario_id"])] ["known_at_ms"]))
    check("all_original_D1_expiries_preserved", all(r["previous"]["setup_expiry"] == r["candidate"]["setup_expiry"] for r in rows))
    changes = [r for r in rows if r["previous"]["action"] != r["candidate"]["action"]]
    recovered = [r for r in rows if r["label"] in ("long", "short") and r["previous"]["action"] != r["label"] == r["candidate"]["action"]]
    failures = [r for r in rows if (r["label"] in ("long", "short") and (r["candidate"]["action"] not in ("wait", r["label"]) or (r["previous"]["action"] == r["label"] and r["candidate"]["action"] != r["label"]))) or (r["label"] == "wait" and r["candidate"]["execution_signal"])]
    check("boundary_action_changes_reported_exactly", report["changes"] == changes)
    check("boundary_recoveries_reported_exactly", report["recovered"] == recovered)
    check("boundary_no_lost_wrong_direction_verified_wait", not failures and report["lost_or_wrong_or_premature"] == failures)
    expected_summary = {s: Counter() for s in ("train", "validation", "test")}
    for row in rows:
        cnt, label = expected_summary[row["split"]], row["label"]
        cnt["states"] += 1
        if label in ("long", "short"):
            cnt["positive_labels"] += 1
            cnt["previous_correct"] += row["previous"]["action"] == label
            cnt["candidate_correct"] += row["candidate"]["action"] == label
        elif label == "wait":
            cnt["verified_waits"] += 1
        else:
            cnt["unlabelled_states_not_scored"] += 1
    check("boundary_split_summary", report["summary"] == expected_summary)

    other_reviews = {k: read(T / p) for k, p in {
        "intraday_accumulation_review": "direction_accumulation_reviews_20261002/review_inputs.json",
        "direction_prerequisite_review": "direction_false_breakout_262_20261005/direction_review_inputs.json",
        "no_reaction_review": "no_reaction_264_20261006/review_inputs.json"}.items()}
    policies = read(T / "confirmation_distance_20261002/report.json")["explicit_policies"]
    model_path = T / "unified_setup_candidate/model.json"
    model = read(model_path)
    check("frozen_model_hash", sha(model_path) == "519fe364caf607d4803540511b3f7afced20e41d925aeeb10cc3e16dc32013bd")

    def public(predictor, sid, cutoff, event, *, review=True, history=None):
        c, h = cases[sid], history or histories[sid]
        extra = {"reverse_lp_atr_review": reviews[str(sid)] if review else None} if predictor is predict_with_reviewed_reverse_lp_atr else {}
        return predictor(h["daily"], h["hourly"], c["level"], cutoff, c["signal_d1_open_time_ms"], model,
            entry_policy=policies.get(str(sid), "at_confirmation"), level_bounds=reviews[str(sid)]["level_bounds"],
            price_event=event, market_symbol=c["market_symbol"], market_category=c["market_category"],
            **{k: v.get(str(sid)) for k, v in other_reviews.items()}, **extra)

    minute = read(OUT / "minute_replay.json")
    causal_checks, minute_details = [], []
    for output in minute["cases"]:
        sid, review = output["scenario_id"], reviews[str(output["scenario_id"])]
        data = read(OUT / f"minutes/{sid}.json")
        quoted = [(at, price) for b in data["bars"] for at, price in ((b["open_time_ms"], b["open"]), (b["close_time_ms"], b["close"])) if at < data["end_ms_exclusive"]]
        check(f"M1{sid}_observation_count", output["observations"] == len(quoted))
        check(f"M1{sid}_bound_source", output["source_sha256"] == sha(OUT / f"minutes/{sid}.json"))
        for which, events in output["events"].items():
            check(f"M1{sid}_{which}_once_per_cycle", len({e["setup_cycle"] for e in events}) == len(events))
            for event in events:
                at, price = event["observed_at_ms"], event["price"]
                check(f"M1{sid}_{which}_actual_open_or_close_quote:{at}", (at, price) in quoted)
                check(f"M1{sid}_{which}_active30h:{at}", cases[sid]["signal_d1_open_time_ms"] + DAY <= at < cases[sid]["signal_d1_open_time_ms"] + DAY + 30 * HOUR)
                if event["setup"] == "reviewed_reverse_LP_ATR":
                    atr = closed_hourly_atr(histories[sid]["hourly"], at // HOUR * HOUR)["value"]
                    check(f"M1{sid}_entry_only_after_review_known:{at}", at >= review["known_at_ms"])
                    check(f"M1{sid}_observed_price_reached_closed_ATR:{at}", price - cases[sid]["level"] >= atr and math.isclose(atr, event["ATR"]))
        candidate = output["events"]["candidate"]
        reviewed_events = [event for event in candidate if event["setup"] == "reviewed_reverse_LP_ATR"]
        check(f"M1{sid}_reviewed_route_event_found", bool(reviewed_events))
        first = reviewed_events[0]
        preknown = review["known_at_ms"] - 60000
        known = review["known_at_ms"]
        focus_times = [preknown, known, first["observed_at_ms"]]
        for at in sorted(set(focus_times)):
            price = next(p for t, p in quoted if t == at)
            cutoff = at // HOUR * HOUR
            event = dict(observed_at_ms=at, price=price)
            base = public(predict_with_retained_chop_breakout, sid, cutoff, event)
            result = public(predict_with_reviewed_reverse_lp_atr, sid, cutoff, event)
            helper = apply_reviewed_reverse_lp_atr(base, histories[sid]["daily"], histories[sid]["hourly"], cases[sid]["level"], cutoff, cases[sid]["signal_d1_open_time_ms"],
                reverse_lp_atr_review=review, entry_policy=policies.get(str(sid), "at_confirmation"), level_bounds=review["level_bounds"], price_event=event,
                market_symbol=cases[sid]["market_symbol"], market_category=cases[sid]["market_category"])
            check(f"causal{sid}_public_helper_parity:{at}", result == helper)
            no_review = public(predict_with_reviewed_reverse_lp_atr, sid, cutoff, event, review=False)
            check(f"causal{sid}_no_review_exactly_unchanged:{at}", no_review == base)
            cropped = {tf: [b for b in histories[sid][tf] if b["close_time_ms"] <= cutoff] for tf in histories[sid]}
            short = public(predict_with_reviewed_reverse_lp_atr, sid, cutoff, event, history=cropped)
            check(f"causal{sid}_future_removed:{at}", short == result)
            poisoned = {tf: poison_future(histories[sid][tf], cutoff) for tf in histories[sid]}
            changed = public(predict_with_reviewed_reverse_lp_atr, sid, cutoff, event, history=poisoned)
            check(f"causal{sid}_future_OHLC_poisoned:{at}", changed == result)
            if at < review["known_at_ms"]:
                check(f"causal{sid}_review_before_close_keeps_execution:{at}", core(result) == core(base))
            if at == first["observed_at_ms"]:
                check(f"causal{sid}_actual_first_minute_signal:{at}", result["action"] == first["action"] and result["selected_setup"] == first["setup"] and result["execution_signal"])
            causal_checks.append(dict(scenario_id=sid, observed_at_ms=at, cutoff_ms=cutoff,
                previous=core(base), candidate=core(result), future_prefix_tests_executed=True))
        earlier_opposite = [event for event in candidate if event["observed_at_ms"] < first["observed_at_ms"] and event["action"] != first["action"]]
        minute_details.append(dict(scenario_id=sid, events=output["events"], observations=len(quoted),
            earlier_opposite_events=earlier_opposite,
            new_LONG_is_first_scenario_signal=not earlier_opposite,
            first_scenario_trade_correction_proven=False if earlier_opposite else None))

    verification = read(OUT / "verification.json")
    for section in ("source_sha256", "code_sha256"):
        for rel, expected in verification[section].items():
            check("runner_" + section + ":" + rel, sha(ROOT / rel) == expected)
    for name, expected in verification["artifacts_sha256"].items():
        check("runner_artifact:" + name, sha(OUT / name) == expected)
    check("every_read_source_stable", all(sha(ROOT / rel) == expected for rel, expected in SOURCES.items()))
    code = {Path(__file__).relative_to(ROOT).as_posix(): sha(Path(__file__))}
    for module in list(sys.modules.values()):
        value = getattr(module, "__file__", None)
        if value:
            path = Path(value).resolve()
            if path.is_relative_to(ROOT / "knowledge_bot") and path.suffix == ".py":
                code[path.relative_to(ROOT).as_posix()] = sha(path)
    result = dict(schema="independent_direction_entry_data_review_v1",
        created_at_utc=datetime.now(timezone.utc).isoformat(),
        blocking_findings=[c for c in CHECKS if not c["passed"]], checks=CHECKS,
        check_count=len(CHECKS), inputs=input_details, prepared_provenance=prepared_provenance, boundary_summary=expected_summary,
        changed_boundary_count=len(changes), recovered_boundary_count=len(recovered),
        minute_events=minute_details, causal_public_probes=causal_checks,
        limitations=[
            "185 and307 no-reaction reviews are explicit supervised inputs. Their known_at times bind closed context; this does not independently discover no reaction or prove blind test performance.",
            "307 remains test with an existing author-reviewed exception. No fit/normalization/hyperparameter search was executed by this audit.",
            "M1 open/close observations establish sampled causal signals, not exact tick crossing times or exchange fills. M1 high/low is used only to validate H1 aggregates.",
            "The 5-bar filtered closed-H1 ATR is the existing project convention; this audit does not redefine it.",
            "307 has an earlier existing SHORT at03:30 before the new reviewed LONG at06:01. Per-side consume_once can emit both cycles. The new route does not repair the first scenario entry or prove a correct first trade; the earlier tiny H1 false-breakout remains a separate unresolved author review.",
        ], source_sha256=SOURCES, code_sha256=code,
        audit_mutations="Only this audit script and independent_data_review.json; source/runtime/model/states unchanged.")
    target = OUT / "independent_data_review.json"
    target.write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps(dict(checks=len(CHECKS), blocking_findings=result["blocking_findings"], report_sha256=sha(target)), ensure_ascii=False))


if __name__ == "__main__":
    main()
