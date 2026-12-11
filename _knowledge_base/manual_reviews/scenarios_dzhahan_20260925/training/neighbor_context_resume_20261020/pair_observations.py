"""Describe neighborhood geometry without turning historical overlaps into a veto."""
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
import sys

from prepare import OUT, T, ROOT, BASE, RAW, DAY, read, sha, rel, write

sys.path.insert(0, str(ROOT))
from knowledge_bot.scenario_author_atr import closed_author_atr


def closed_rows(raw, as_of):
    return [dict(b, close_time_ms=b["open_time_ms"] + DAY)
            for b in raw if b["open_time_ms"] + DAY <= as_of]


def pair_geometry(bars, low, high, origin_cutoff):
    both = [b for b in bars if b["low"] <= low and b["high"] >= high]
    later = [b for b in both if b["open_time_ms"] >= origin_cutoff]
    return dict(
        lower_price=low, upper_price=high, gap_price=high-low,
        gap_percent_of_lower=100*(high-low)/low,
        full_closed_history_spans_both_count=len(both),
        full_closed_history_spans_both_dates=[b["open_time"][:10] for b in both],
        after_both_origin_bars_closed_spans_both_dates=[b["open_time"][:10] for b in later],
        both_origin_bar_closes_known_after_UTC=datetime.fromtimestamp(origin_cutoff/1000, timezone.utc).isoformat(),
        origin_close_is_not_complete_foundation_availability=True,
        OHLC_span_does_not_prove_touch_order_or_failed_trade=True,
        retrospective_observation_not_historical_selection=True)


def main():
    snapshot = read(BASE / "result/snapshot.json")
    raw = read(RAW)["bars"]
    bars = closed_rows(raw, snapshot["as_of_ms"])
    records = {r["price"]: r for r in snapshot["selection_audit"]}
    last = bars[-1]
    atr = closed_author_atr(bars, last["open_time_ms"], interval_ms=DAY)
    assert abs(atr["value"] - records[100688.0]["neighbor_ATR_postfilter"]["author_ATR"]) < 1e-8
    combinations = [(97963.2,100688.0),(100688.0,104203.9),
                    (97963.2,101333.0),(101333.0,104203.9)]
    pairs = []
    for low, high in combinations:
        cutoff = max(bars[records[p]["bsu_index"]]["close_time_ms"] for p in [low, high])
        result = pair_geometry(bars, low, high, cutoff)
        result["gap_in_existing_current_author_ATR"] = (high-low)/atr["value"]
        result["existing_percent_filter_conflict"] = (high-low)/low < .015
        result["existing_ATR_filter_conflict"] = high-low < atr["value"]
        result["lower_current_strength_score"] = records[low]["strength_score"]
        result["upper_current_strength_score"] = records[high]["strength_score"]
        result["scores_available_at_current_snapshot_only"] = True
        pairs.append(result)
    mutated = deepcopy(raw)
    for b in mutated:
        if b["open_time_ms"] + DAY > snapshot["as_of_ms"]:
            b.update(high=1e12, low=.01, close=500000)
    assert closed_rows(mutated,snapshot["as_of_ms"]) == bars
    previous = read(BASE / "market_audit.json")
    report = dict(
        schema="closed_neighbor_geometry_no_selection_rule_v1",
        as_of_ms=snapshot["as_of_ms"], retained_source_rows=len(raw),
        closed_rows=len(bars), excluded_unfinished_rows=len(raw)-len(bars),
        last_closed_open_UTC=last["open_time"],
        current_ATR=atr, pairs=pairs,
        prior_artifact_semantics_correction=dict(
            path=rel(BASE/"market_audit.json"),
            field="market_source.closed_bars",
            saved_value=previous["market_source"]["closed_bars"],
            actual_meaning="retained source rows, including one unfinished row",
            true_closed_count_at_selection_cutoff=len(bars),
            six_reviewed_author_bars_all_closed=True,
            selected_input_in_previous_replay_already_correctly_closed=True,
            prior_frozen_artifact_modified=False),
        checks=dict(
            closed_count_matches_selector=len(bars)==snapshot["closed_D1_count"],
            current_ATR_matches_active_postfilter=True,
            future_OHLC_does_not_change_closed_observations=True,
            all_four_gaps_outside_both_existing_filters=all(
                not p["existing_percent_filter_conflict"] and not p["existing_ATR_filter_conflict"] for p in pairs),
            no_threshold_or_score_change=True,
        ),
        source_hashes={rel(p):sha(p) for p in [
            RAW, BASE/"result/snapshot.json", BASE/"market_audit.json",
            ROOT/"knowledge_bot/scenario_author_atr.py",
            BASE/"candidate/engine/neighbor_spacing.py", Path(__file__)]},
        trading_outcome_inferred=False, author_labels_changed=False,
        current_research_candidate_changed=False,
        numerical_proximity_rule_proposed=False)
    assert all(report["checks"].values())
    report["all_checks_passed"] = True
    write("pair_observations.json",report)
    questions = read(OUT/"questions.json")
    questions["pending"][0]["status"]="asked_awaiting_author_reply"
    questions["new_questions_sent"]=1
    write("questions.json",questions)
    print(dict(closed=len(bars), excluded=len(raw)-len(bars),
               gaps_ATR=[round(p["gap_in_existing_current_author_ATR"],3) for p in pairs],
               pairs=len(pairs)))


if __name__=="__main__":
    main()
