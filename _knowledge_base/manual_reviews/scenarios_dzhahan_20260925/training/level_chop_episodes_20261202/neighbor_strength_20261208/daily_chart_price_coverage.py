"""Locate where historical D1 chart prices disappear between physical wicks, origins and selection."""
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
from datetime import datetime, timezone
from candidate_validation import HERE, market_input, jobs, get_frame, chart_bands, read, digest
from december_selection import publish_record, algorithm


def span(prices, lower, upper):
    return prices[bisect_left(prices, lower):bisect_right(prices, upper)]


def level_hits(prices, lower, upper):
    return [p for p in prices if lower <= p <= upper]


def main():
    all_rows = []
    counts = defaultdict(Counter)
    charts = set()
    signatures = set()
    input_versions = Counter()
    baseline = algorithm("base")[1]
    proposal = algorithm("trial")[1]
    for key, job in sorted(jobs().items()):
        market, day = key.split("_")
        bars, clock, _, refs = market_input(key)
        assert bars[-1]["close_time_ms"] == clock
        screen = read(HERE / "physical_full" / (key+".json"))
        assert screen["configuration"]["sources"] == refs
        panel = bars[-365:]
        full = bars[-screen["days"]:]
        assert full[0]["open_time"][:10] == screen["start"] and len(full) >= len(panel)
        frame = get_frame(key, [key] if job["shared"] else [])
        assert frame["closed_days"] == len(panel) and frame["history_start"] == panel[0]["open_time"][:10]
        raw = sorted({r["price"] for r in frame["rows"]})
        selected = sorted({r["price"] for r in frame["rows"] if r["decision"] == "kept"})
        date_wicks = {}
        for name, sequence in (("365",panel),("18m",full),("earlier",bars[:len(bars)-len(full)])):
            wicks = defaultdict(list)
            for b in sequence:
                for side in ("high","low"):
                    wicks[b[side]].append((b["open_time"][:10], side))
            date_wicks[name] = (sorted(wicks),wicks)
        native = {}
        for arm,version in (("base",baseline),("trial",proposal)):
            path = HERE/"december_panel"/arm/(key+".json")
            if path.is_file():
                run = read(path)
                assert run["configuration"]["code"]==version and run["configuration"]["sources"]==refs
                native[arm]=run
        signatures.add((refs[0]["file"],refs[0]["sha256"]))
        input_versions[frame["version"]] += 1
        for line in chart_bands(frame,job["labels"]):
            if line["timeframe"]!="1D":
                continue
            lo,hi=line["pixel_band"]
            charts.add(line["scenario"])
            events={}
            for name,(prices,dates) in date_wicks.items():
                quotes=span(prices,lo,hi)
                observed=sorted({d for p in quotes for d,_ in dates[p]})
                events[name]=dict(price_count=len(quotes),day_count=len(observed),
                    first=observed[0] if observed else None,last=observed[-1] if observed else None)
            active_prices = date_wicks["18m"][0]
            cut = bisect_left(active_prices, lo)
            nearest = min(active_prices[max(0,cut-1):cut+1],
                          key=lambda quote:max(lo-quote, quote-hi, 0))
            gap_percent = 100*max(lo-nearest,nearest-hi,0)/((lo+hi)/2)
            outside = hi < active_prices[0] or lo > active_prices[-1]
            old_raw=span(raw,lo,hi)
            old_kept=span(selected,lo,hi)
            stage=("no_wick_in_active_18m" if not events["18m"]["price_count"] else
                   "only_before_365" if not events["365"]["price_count"] else
                   "wick_not_archived_origin" if not old_raw else
                   "archived_origin_not_kept" if not old_kept else "archived_working")
            # A candidate or a retained quote outside its physical input is separately visible.
            exceptions = [q for q in old_raw if q not in date_wicks["365"][1]]
            exact = {arm:dict(working=level_hits(result["working"],lo,hi),public=level_hits(result["public"],lo,hi))
                     for arm,result in native.items()}
            row=dict(key=key,scenario=line["scenario"],split=line["case_split"],band=[lo,hi],
                observed_wicks=events,nearest_active_wick=nearest,nearest_active_gap_pct=gap_percent,
                outside_active_market_range=outside,archived_origin_count=len(old_raw),archived_working=old_kept,
                archived_nonwick_prices=exceptions,stage=stage,current_365=exact)
            all_rows.append(row)
            for group in ("all",line["case_split"],market):
                c=counts[group];c["lines"]+=1;c[stage]+=1
                c["physical_in_365"]+=bool(events["365"]["price_count"])
                c["physical_in_active_18m"]+=bool(events["18m"]["price_count"])
                if not events["18m"]["price_count"]:
                    c["older_supplied_wick_only"] += bool(events["earlier"]["price_count"])
                    c["outside_active_market_range"] += outside
                    c["inside_range_without_exact_active_wick"] += not outside
                c["archived_raw_365"]+=bool(old_raw)
                c["archived_working_365"]+=bool(old_kept)
                c["with_nonwick_archived_origin"]+=bool(exceptions)
    assert len(all_rows)==833 and sum(v for k,v in counts["all"].items() if k in
        ("no_wick_in_active_18m","only_before_365","wick_not_archived_origin","archived_origin_not_kept","archived_working"))==833
    report=dict(counts=counts,scenario_dates=len(jobs()),distinct_D1_charts_with_bands=len(charts),
        input_frame_versions=input_versions,price_input_sources=sorted(signatures),current_versions=[baseline,proposal],
        evaluated_utc=datetime.now(timezone.utc).isoformat(),study=digest(HERE/"daily_chart_price_coverage.py"),lines=all_rows,
        scope="Geometric coverage of visually recoverable historical D1 bands by closed daily OHLC highs/lows. Several dated charts can show the same price. An observed wick is a necessary source only for wick-priced candidates; it does not identify an author anchor or permission to trade. No later bars are searched. Frozen 365-day origin and selected counts are separate from partial current December working outputs.")
    publish_record(HERE/"daily_chart_price_coverage.json",report)
    print(len(charts),dict(counts["all"]),flush=True)


if __name__=="__main__":
    main()
