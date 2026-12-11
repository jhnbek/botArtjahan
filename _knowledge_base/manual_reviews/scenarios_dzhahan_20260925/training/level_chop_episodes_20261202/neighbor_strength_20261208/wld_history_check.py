"""Compare both reviewed WLD daily lines with the available continuous history from listing."""
from argparse import ArgumentParser
from candidate_validation import HERE, market_input, read, digest
from combined_daily_validation import algorithm
from later_wick_availability import older_repository_history
from all_wick_scope import modules
from own_contact_cycles import describe
from snapshot_runtime_check import cached_geometry
from december_selection import publish_record


def check(run_extended):
    key = "WLDUSDT_2024-10-30"
    original, clock, _, refs = market_input(key)
    extra, ref = older_repository_history("WLDUSDT", original[0]["open_time_ms"])
    assert extra and extra[-1]["close_time_ms"] == original[0]["open_time_ms"]
    fn, version, _ = algorithm("confirmed_returns")
    baseline_path = HERE/"confirmed_returns_full"/(key+".json")
    base = read(baseline_path)
    assert base["configuration"]["algorithm"] == version and base["configuration"]["sources"] == refs
    assert base["configuration"]["clock"] == clock and base["configuration"]["days"] == len(original)
    registry = read(HERE.parent/"questions.json")
    level_answer = next(r for r in registry if r["id"]=="WLD_20241030_2145_vs_2148")
    alias_answer = next(r for r in registry if r["id"]=="WLD_20241030_2460_vs_2457")
    assert level_answer["status"] == alias_answer["status"] == "answered"
    targets = (2.145,2.148,2.46,2.457)
    config = dict(key=key,clock=clock,algorithm=version,sources=[ref,*refs],days=len(original)+len(extra))
    receipt = HERE/"WLD_from_listing_native.json"
    extended = read(receipt) if receipt.is_file() else None
    if extended is not None:
        assert extended["configuration"] == config
    elif run_extended:
        with cached_geometry(fn):
            snap = fn(extra+original,clock)
        assert snap["no_teacher_inputs"] and snap["as_of_ms"] == clock and snap["closed_D1_count"] == config["days"]
        raw = {r["price"]:r for r in snap["selection_audit"]}
        working = sorted(p for p,r in raw.items() if r["decision"]=="kept")
        public = sorted(r["price"] for r in snap["levels"])
        assert set(public) <= set(working)
        named = {p:dict(origin=raw[p]["bsu_time"],decision=raw[p]["decision"],reasons=raw[p]["reasons"])
                 for p in targets if p in raw}
        extended = dict(configuration=config,working=working,public=public,named=named)
        publish_record(receipt,extended)
    rows = []
    for label, series, selection in (("original",original,base),("from_listing",extra+original,extended)):
        active,_ = modules()[-1].daily_level_history(series,interval="1d",as_of_ms=clock)
        for q in targets:
            independent = describe(active,q)
            exact = [dict(date=b["open_time"][:10], side=side) for b in active for side in ("high","low") if b[side]==q]
            rows.append(dict(input=label,active_first=active[0]["open_time"],active_D1=len(active),price=q,
                exact_wicks=exact,ordinary_contact_days=independent["distinct_contact_days"],
                independent_departures=len(independent["ordinary_movements"]),
                working=q in selection["working"] if selection else None,public=q in selection["public"] if selection else None))
    result=dict(configuration=config,normal_receipt_sha256=digest(baseline_path),native_completed=extended is not None,
        extended_receipt_sha256=digest(receipt) if extended else None, observations=rows,
        author_decisions=[dict(id=r["id"],answer=r.get("answer"),date=r.get("cutoff_utc")) for r in (level_answer,alias_answer)],
        equal_boundary_prices=alias_answer["same_working_level_prices"],preferred_quote=alias_answer["author_working_price"],
        interpretation="Original and extended clocks are identical. Each line is measured independently on closed D1 bars. The three historical decisions about 2.145, 2.46 and its allowed alternative are checked separately.")
    publish_record(HERE/"WLD_from_listing_comparison.json",result)
    print([(r["input"],r["price"],r["ordinary_contact_days"],r["independent_departures"],r["working"]) for r in rows],flush=True)


if __name__=="__main__":
    parser=ArgumentParser()
    parser.add_argument("--native",action="store_true")
    check(parser.parse_args().native)
