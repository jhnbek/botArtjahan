"""Replay the dates where an older local source actually fills the current D1 level window."""
from collections import Counter, defaultdict
from pathlib import Path
from combined_daily_validation import algorithm
from later_wick_availability import older_repository_history
from all_wick_scope import modules
from candidate_validation import HERE, jobs, market_input, read, digest
from december_selection import publish_record
from snapshot_runtime_check import cached_geometry

def replay_plan():
    coverage = HERE / "daily_chart_price_coverage.json"
    original = defaultdict(list)
    for line in read(coverage)["lines"]:
        original[line["key"]].append(line)
    groups = defaultdict(list)
    counts = Counter()
    sources = {}
    for key in sorted(jobs()):
        instrument = key.partition("_")[0]
        normal, clock, _, _ = market_input(key)
        earlier, ref = older_repository_history(instrument, normal[0]["open_time_ms"])
        window, _ = modules()[-1].daily_level_history(earlier+normal, interval="1d", as_of_ms=clock)
        added = [bar for bar in window if bar["open_time_ms"] < normal[0]["open_time_ms"]]
        if not added:
            continue
        counts["dates_with_additional_closed_D1"] += 1
        sources[instrument] = ref
        for line in original[key]:
            counts["bands_on_extended_dates"] += 1
            lo, hi = line["band"]
            extra_wicks = [{"day":b["open_time"][:10],"side":side,"price":b[side]} for b in added
                           for side in ("high","low") if lo <= b[side] <= hi]
            if not extra_wicks:
                continue
            known_prices = {b[s] for b in normal if b["open_time_ms"] >= window[0]["open_time_ms"]
                            for s in ("high","low") if lo <= b[s] <= hi}
            assert len(known_prices) == line["observed_wicks"]["18m"]["price_count"]
            role = "first_available_wick" if not known_prices else "additional_earlier_wicks"
            counts[role] += 1
            groups[key].append(dict(scenario=line["scenario"],split=line["split"],band=line["band"],
                role=role,original_prices=sorted(known_prices),earlier_wicks=extra_wicks))
    expected = {(r["key"],r["scenario"],tuple(r["band"])) for r in read(HERE/"later_wick_availability.json")["missing_lines"]
                if r["all_available_history"]["drawn_band"]=="already_in_active_history"}
    assert expected == {(key,r["scenario"],tuple(r["band"])) for key, rows in groups.items() for r in rows
                        if r["role"]=="first_available_wick"}
    publish_record(HERE/"supplemental_wick_plan.json",dict(chart_source=digest(coverage),closed_D1_sources=sources,
        examined_cutoffs=len(jobs()),counts=counts,dates=groups,method=digest(Path(__file__))))
    return groups


# The previous study serialized the same input contracts and daily measurement.
EARLIER_EQUIVALENT_STUDY = "1002b50b8517c8a6cc9b429ccac6457ea799084c7a862c53372d969b5e430f35"


def main(selected_dates=()):
    by_date = replay_plan()
    unknown = set(selected_dates).difference(by_date)
    if unknown:
        raise ValueError(f"Dates outside the daily archive plan: {sorted(unknown)}")
    fn,code,_=algorithm("confirmed_returns")
    folder=HERE/"supplemental_wick_replay"
    folder.mkdir(exist_ok=True)
    records=[]
    def priority(item):
        key, rows = item
        return (all(r["role"] != "first_available_wick" for r in rows), all(r["split"] != "test" for r in rows), key)
    for key, group in sorted(by_date.items(), key=priority):
        if selected_dates and key not in selected_dates:
            continue
        market=key.partition("_")[0]
        normal,clock,_,refs=market_input(key)
        extra,ref=older_repository_history(market,normal[0]["open_time_ms"])
        assert extra[-1]["close_time_ms"]==normal[0]["open_time_ms"]
        for label, sequence in (("normal",normal),("extended",extra+normal)):
            cache=folder/(key+"_"+label+".json")
            config=dict(key=key,arm=label,clock=clock,days=len(sequence),version=code,
                bands=[[s["scenario"],s["band"]] for s in group],sources=[*([ref] if label=="extended" else []),*refs],
                study=digest(Path(__file__)))
            cached = read(cache) if cache.exists() else None
            if cached and cached["configuration"] in (config, dict(config, study=EARLIER_EQUIVALENT_STUDY)):
                rec=cached
            else:
                window,_=modules()[-1].daily_level_history(sequence,interval="1d",as_of_ms=clock)
                with cached_geometry(fn): snap=fn(sequence,clock)
                assert snap["closed_D1_count"]==len(sequence) and snap["as_of_ms"]==clock and snap["no_teacher_inputs"]
                audit=snap["selection_audit"]
                on_screen={r["price"] for r in snap["levels"]}
                observations=[]
                for line in group:
                    lo,hi=line["band"]
                    physical=[dict(day=b["open_time"][:10],field=s,price=b[s]) for b in window for s in ("low","high") if lo<=b[s]<=hi]
                    assert bool(physical)==(label=="extended" or bool(line["original_prices"]))
                    if label=="normal":
                        assert sorted({r["price"] for r in physical})==line["original_prices"]
                    generated=[dict(price=r["price"],origin=r["bsu_time"],decision=r["decision"],reasons=r["reasons"])
                               for r in audit if lo<=r["price"]<=hi]
                    observations.append(dict(scenario=line["scenario"],band=line["band"],role=line["role"],physical=physical,generated=generated,
                        working=sorted(r["price"] for r in generated if r["decision"]=="kept"),
                        displayed=sorted(q for q in on_screen if lo<=q<=hi)))
                rec=dict(configuration=config,active_first=window[0]["open_time"],active_last=window[-1]["close_time"],
                         observations=observations)
                publish_record(cache,rec)
            records.append(dict(path=cache.relative_to(HERE).as_posix(),sha256=digest(cache)))
            print(key,label,[(r["scenario"],len(r["physical"]),len(r["generated"]),len(r["working"])) for r in rec["observations"]],flush=True)
            if selected_dates:
                continue
            publish_record(HERE/"supplemental_wick_summary.json",dict(version=code, planned_dates=len(by_date),
                target_D1_bands=sum(map(len,by_date.values())), completed_date_arms=len(records),records=records,
                scope="Only the supplied closed daily prehistory changes. Both arms use the same calendar window, algorithm and evaluation clock. Earlier wicks are exchange observations inside screenshot bands; no exact authored price is inferred."))
if __name__=="__main__":
    from argparse import ArgumentParser
    parser = ArgumentParser()
    parser.add_argument("--plan-only", action="store_true")
    parser.add_argument("--date", action="append", default=[], help="Evaluate only this scheduled date; repeatable")
    args = parser.parse_args()
    if args.plan_only:
        replay_plan()
    else:
        main(args.date)
