"""Compare differently quoted D1 boundaries with identical dated, independently completed rebounds."""
from collections import Counter
from functools import lru_cache
from pathlib import Path
from all_wick_scope import modules
from candidate_validation import HERE,jobs,get_frame,market_input,read,digest,public_filter
from december_selection import publish_record,algorithm,ARMS
from repeated_exact_wicks import corroboration


def compare(raw,rows,working):
    d,g,m,*_=modules()
    ds=d.DiscoveryParams();own=m.own_geometry_params(d.structure_params(ds))
    bars=[d.Bar(b["open_time_ms"],b["open"],b["high"],b["low"],b["close"],0) for b in raw]
    atrs=g.atr_series(bars,ds.atr_period)
    days={r["open_time"][:10]:i for i,r in enumerate(raw)}
    wicks={side:Counter(getattr(b,field) for b in bars) for side,field in (("H","high"),("L","low"))}
    from bisect import bisect_left,bisect_right
    quoted={side:sorted(counts) for side,counts in wicks.items()}
    def day(i):return raw[i]["open_time"][:10]
    by_price={r["price"]:r for r in rows}
    @lru_cache(maxsize=None)
    def profile(price):
        row=by_price[price];i=days[row["origin"]]
        side="H" if g.exact_price(bars[i].high,price) else "L"
        assert g.exact_price(price,bars[i].high if side=="H" else bars[i].low)
        return g.level_profile(bars,price,i,side,own,atrs)
    @lru_cache(maxsize=None)
    def reactions(price):
        observations={}
        pf=profile(price)
        for event in pf["events"]:
            if event.get("confirms_level") and event["role"] in ("touch","near_touch"):
                i,side=event["index"],event["kind"]
                proof=g.ordinary_held_departure(bars,i,price,side,own,atrs)
                if proof:
                    observations[(i,side,proof["known_index"])]=g.exact_price(price,event["price"])
        return observations
    proposed=[]
    working_set=set(working)
    for price,row in by_price.items():
        if price in working_set:continue
        origin=days[row["origin"]]
        side="H" if g.exact_price(price,bars[origin].high) else "L"
        tolerance=2*max(abs(price)*1e-12,1e-12)
        tick_quotes=quoted[side][bisect_left(quoted[side],price-tolerance):bisect_right(quoted[side],price+tolerance)]
        if sum(wicks[side][v] for v in tick_quotes if g.exact_price(v,price))<2:continue
        near=[p for p in working_set if p in by_price and g.same_price_zone(row["zone"],by_price[p]["zone"],own)]
        if len(near)!=1:continue
        incumbent=near[0];own_profile=profile(price)
        proof=corroboration(bars,own_profile,own,g,atrs)
        if proof is None:continue
        candidate,replaced=reactions(price),reactions(incumbent)
        if set(candidate)!=set(replaced) or sum(candidate.values())<=sum(replaced.values()):continue
        if corroboration(bars,profile(incumbent),own,g,atrs):continue
        def interaction(price):
            return {(e["index"],e["kind"],e["role"]) for e in profile(price)["events"] if not e.get("confirms_level")}
        old,new=interaction(incumbent),interaction(price)
        # Each common rebound and both originating bars must already be known for this comparison.
        last_rebound = max(end for _, _, end in candidate)
        contact_days = {(i,side) for i,side,_ in candidate}
        last_confirmations = [e["known_index"] for line in (price, incumbent)
                              for e in profile(line)["events"] if e.get("confirms_level")
                              and (e["index"], e["kind"]) in contact_days]
        last_evidence = max(proof["known_index"], origin, days[by_price[incumbent]["origin"]], last_rebound, *last_confirmations)
        proposed.append(dict(preferred_quote=price,native_price=incumbent,quote_origin=row["origin"],
            native_origin=by_price[incumbent]["origin"],native_reasons_for_quote=row["reasons"],
            corroborating_exact_dates=[day(v["index"]) for v in proof["exact_separate_stops"]],
            exact_pair_and_mirror_known=raw[proof["known_index"]]["close_time"],
            all_compared_rebounds_known=raw[last_evidence]["close_time"],
            evaluated_at=raw[-1]["close_time"],
            common_completed_rebounds=[dict(day=day(i),side=k,known=day(end)) for i,k,end in sorted(candidate)],
            exact_completed_visits=[sum(candidate.values()),sum(replaced.values())],
            role_differences=[dict(day=day(i),side=k,role=role,at=("preferred" if (i,k,role) in new else "native"))
                              for i,k,role in sorted(new^old)]))
    # Return independent alternatives as proposals only. A population conflict cannot be decided by iteration order.
    return proposed


def named(key):
    raw,clock,item,refs=market_input(key);raw=raw[-365:]
    ARMS["visits"]="author_mirror_visits_20261209"
    fn,code,_=algorithm("visits")
    snap=fn(raw,clock)
    assert snap["no_teacher_inputs"] and snap["as_of_ms"]==clock
    rows=[dict(price=r["price"],origin=r["bsu_time"][:10],reasons=r["reasons"],zone=r["independent_strength"]["profile"])
          for r in snap["selection_audit"]]
    kept=[r["price"] for r in snap["selection_audit"] if r["decision"]=="kept"]
    options=compare(raw,rows,kept)
    public = {r["price"] for r in snap["levels"]}
    assert public <= set(kept)
    for option in options:
        option["native_was_public"] = option["native_price"] in public
        option["preferred_inside_display_window"] = bool(public_filter(raw, [option["preferred_quote"]]))
    folder=HERE/"equivalent_named"
    folder.mkdir(exist_ok=True)
    publish_record(folder/(key+".json"),dict(key=key,clock=clock,code=code,sources=refs,working=kept,public=sorted(public),
                                             options=options,study=digest(Path(__file__))))
    print(key,[(r["preferred_quote"],r["native_price"]) for r in options],flush=True)


def main():
    report={}
    stats=Counter()
    for key,item in sorted(jobs().items()):
        raw,clock,_,refs=market_input(key);raw=raw[-365:]
        frame=get_frame(key,[key] if item["shared"] else [])
        assert frame["closed_days"]==len(raw) and frame["job"]["source_sha256"]==refs[0]["sha256"]
        proposals=compare(raw,frame["rows"],frame["variants"]["native"])
        if proposals:report[key]=proposals
        stats.update(dates=1,raw_origins=len(frame["rows"]),quote_proposals=len(proposals))
    publish_record(HERE/"equivalent_boundary_prices.json",dict(stats=stats,market_dates=report,study=digest(Path(__file__)),
        interpretation="Original archived D1 snapshot. Identical ordinary rebounds do not imply identical LP or chop dates. These are quote candidates on a previously admitted boundary; all entry calculations belong to the exact quote. No working level or order is modified."))
    print(stats,len(report),flush=True)


if __name__=="__main__":
    import sys
    if len(sys.argv)>1:
        for key in sys.argv[1:]:named(key)
    else:main()
