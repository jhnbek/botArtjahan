"""Check missing D1 price bands against later bars that already existed when the screenshots were archived."""
from bisect import bisect_left
from collections import Counter, defaultdict
from datetime import datetime
from functools import lru_cache

from candidate_validation import HERE, TRAIN, history, market_input, market_source, read, stamp, digest
from december_selection import publish_record
from chart_reading_uncertainty import expanded, has_price

DAY = 86_400_000


@lru_cache(maxsize=32)
def market(market_name, source, source_hash):
    if market_name in ("BTCUSDT", "LDOUSDT", "VIRTUALUSDT"):
        return history(market_name)[0]
    return market_source(source, source_hash)


@lru_cache(maxsize=32)
def older_repository_history(instrument, start):
    root = HERE.parent / "level_completion_20261207"
    index = read(root / "earlier_universe.json")["markets"]
    if instrument not in index:
        return [], None
    plan = root / "earlier_universe" / (instrument+"_plan.json")
    assert digest(plan) == index[instrument]["plan"]
    source = read(plan)["source"]
    path = TRAIN.parent / source["source"]
    assert digest(path) == source["source_sha256"]
    bars = [b for b in read(path)["bars"] if b["close_time_ms"] <= start]
    assert not bars or bars[-1]["close_time_ms"] == start
    assert all(a["close_time_ms"] == b["open_time_ms"] for a,b in zip(bars,bars[1:]))
    return bars, source


def main():
    archive = TRAIN.parent / "manifest.json"
    archived = read(archive)["created_at"]
    upper = int(datetime.fromisoformat(archived).timestamp()*1000)
    coverage = HERE / "daily_chart_price_coverage.json"
    lines = read(coverage)["lines"]
    calibration_path = HERE.parent / "independent_level_checks_20261204" / "axis_check.json"
    calibration = read(calibration_path)
    models = {c["scenario"]: c for c in calibration["calibrations"] if c["tf"] == "1D"}
    scores = {c["scenario"]: c["scores"]["original"] for c in calibration["charts"] if c["tf"] == "1D"}
    sensitivity = defaultdict(Counter)
    archived_sensitivity = defaultdict(Counter)
    historical_sources = {}
    from all_wick_scope import modules
    history_rule = modules()[-1].daily_level_history
    notes = []
    counts = Counter()
    horizon = {n:Counter() for n in (1, 7, 30, 90)}
    for line in lines:
        if line["observed_wicks"]["18m"]["price_count"]:
            continue
        key = line["key"]
        instrument, _, day = key.partition("_")
        before, clock, _, refs = market_input(key)
        bar_data = market(instrument, refs[0]["file"], refs[0]["sha256"])
        assert before[-1]["close_time_ms"] == clock == stamp(day)
        times = [b["open_time_ms"] for b in bar_data]
        start = bisect_left(times, clock)
        assert before == bar_data[:start]
        later = [b for b in bar_data[start:] if b["close_time_ms"] <= upper]
        if later:
            assert later[0]["open_time_ms"] == clock
            assert later[-1]["close_time_ms"] == clock+DAY*len(later)
        lo, hi = line["band"]
        # Wider vertical bands quantify screenshot reading error only. Use the same
        # chart calibration as the independent historical price-coverage check.
        days = read(HERE / "physical_full" / (key+".json"))["days"]
        active, earlier_bars = before[-days:], before[:-days]
        def wicks(seq):
            return sorted({b[side] for b in seq for side in ("low","high")})
        pools = [wicks(seq) for seq in (active, earlier_bars, later)]
        extra, historical_ref = older_repository_history(instrument, before[0]["open_time_ms"])
        if historical_ref:
            historical_sources[instrument] = historical_ref
        old_active, window = history_rule(extra+before, interval="1d", as_of_ms=clock)
        assert not window["excluded_after"] and old_active[-1]["close_time_ms"] == clock
        extended = [wicks(old_active), wicks((extra+before)[:window["start_index"]]), pools[2]]
        earliest_hits = [(b, side) for b in extra for side in ("high","low") if lo <= b[side] <= hi]
        dated_matches = {}

        model = models[line["scenario"]]
        score = scores[line["scenario"]]
        for method, error in (("drawn_band",0.),("median_endpoint_error",score["median_px"]),("p90_endpoint_error",score["p90_px"])):
            band = expanded((lo,hi), model["scale"], model["models"]["original"][1], error)
            current, old, future = [has_price(pool, band) for pool in pools]
            tag = "already_in_active_history" if current else (
                ("earlier_and_later" if old else "later_only") if future else
                ("earlier_only" if old else "no_wick_in_recorded_interval"))
            sensitivity[method][tag] += 1
            active_hit, old_hit, after_hit = [has_price(pool, band) for pool in extended]
            archived_group = "already_in_active_history" if active_hit else (
                ("earlier_and_later" if old_hit else "later_only") if after_hit else
                ("earlier_only" if old_hit else "no_wick_in_recorded_interval"))
            archived_sensitivity[method][archived_group] += 1
            dated_matches[method] = archived_group

        matches = [(b, side) for b in later for side in ("high","low") if lo <= b[side] <= hi]
        earlier = bool(line["observed_wicks"]["earlier"]["price_count"])
        group = ("earlier_and_later" if earlier else "later_only") if matches else (
                 "earlier_only" if earlier else "no_wick_in_recorded_interval")
        counts[group] += 1
        counts["with_later_observation"] += bool(later)
        first = None
        if matches:
            bar, side = matches[0]
            elapsed = (bar["close_time_ms"] - clock)//DAY
            assert isinstance(elapsed,int) and 1 <= elapsed <= len(later)
            first = dict(bar=bar["open_time"][:10], side=side, price=bar[side], first_available=bar["close_time"],
                         days_after_decision=elapsed)
        for days, result in horizon.items():
            if len(later) >= days:
                result["complete_observation"] += 1
                result["price_band_reached"] += bool(first and first["days_after_decision"] <= days)
        notes.append(dict(key=key, scenario=line["scenario"], split=line["split"], band=line["band"],
                          earlier_match=earlier, category=group, all_available_history=dated_matches,
                          extra_repository_matches=[dict(day=b["open_time"][:10], side=side, price=b[side]) for b,side in earliest_hits],
                          later_days=len(later), first_later_wick=first,
                          later_matching_days=len({b["open_time_ms"] for b,_ in matches})))
    assert len(notes) == len(lines) - sum(bool(s["observed_wicks"]["18m"]["price_count"]) for s in lines)
    expected = read(HERE / "chart_reading_uncertainty.json")["counts"]
    for method, categories in sensitivity.items():
        total_unavailable = len(notes)-categories["already_in_active_history"]
        assert total_unavailable == len(lines)-expected["all/"+method]["active_18m_wick"]
    assert all(sensitivity["drawn_band"][group] == counts[group] for group in
               ("later_only","earlier_and_later","earlier_only","no_wick_in_recorded_interval"))
    report = dict(reconstructed_archive_sensitivity=archived_sensitivity, older_daily_sources=historical_sources,
                  measured_chart_error_sensitivity=sensitivity, calibration_sha256=digest(calibration_path),
                  archive_created_at=archived, archive_sha256=digest(archive), source_coverage_sha256=digest(coverage),
                  measured_D1_bands=len(lines), missing_in_active_D1_window=len(notes), counts=counts,
                  complete_observation_by_horizon=horizon, missing_lines=notes,
                  methodology="Use the historical D1 price band as painted, unchanged. Day 1 is the close of the scenario day. A later closed wick shows only a numerical coincidence; it is not proof of the author's origin or an input to any selector. Stop at original archive creation even where newer exchange history exists.")
    publish_record(HERE / "later_wick_availability.json", report)
    print(len(notes),dict(counts),horizon,flush=True)


if __name__ == "__main__":
    main()
