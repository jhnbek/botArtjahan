"""Screen the historical panel for the same exact, separately tested D1 wick using archived native origins."""
from bisect import bisect_left,bisect_right
from collections import Counter
from pathlib import Path
from all_wick_scope import modules
from candidate_validation import HERE,market_input,jobs,get_frame,read,save,digest
from repeated_exact_wicks import corroboration


def screen(key,item):
    raw,clock,_,refs=market_input(key)
    raw=raw[-365:]
    frame=get_frame(key,[key] if item["shared"] else [])
    assert frame["closed_days"]==len(raw) and frame["job"]["source_sha256"]==refs[0]["sha256"]
    discovery,g,mirror,*rest=modules()
    bars=[discovery.Bar(b["open_time_ms"],b["open"],b["high"],b["low"],b["close"],0) for b in raw]
    atrs=g.atr_series(bars,discovery.DiscoveryParams().atr_period)
    policy=mirror.own_geometry_params(discovery.structure_params(discovery.DiscoveryParams()))
    wicks={side:sorted((b[key],i) for i,b in enumerate(raw)) for side,key in (("H","high"),("L","low"))}
    dates={b["open_time"][:10]:i for i,b in enumerate(raw)}
    possible=[]
    rows=frame["rows"]
    for row in rows:
        native_salience="mirror_alignment_without_salient_own_foundation" in row["reasons"]
        # This cohort measures decisions with that documented final reason in the original archived snapshot.
        # A tentative salience query inside an earlier representative comparison need not appear there.
        if not native_salience:
            continue
        p=row["price"]
        origin=dates[row["origin"]]
        for side,keyfield in (("H","high"),("L","low")):
            if not g.exact_price(raw[origin][keyfield],p):continue
            tol=2*max(abs(p)*1e-12,1e-12)
            section=wicks[side]
            start=bisect_left(section,(p-tol,-1))
            end=bisect_right(section,(p+tol,len(raw)))
            exact=[i for v,i in section[start:end] if g.exact_price(v,p)]
            if not any(abs(i-origin)>1 for i in exact):continue
            profile=g.level_profile(bars,p,origin,side,policy,atrs)
            proof=corroboration(bars,profile,policy,g,atrs)
            if proof:
                possible.append(dict(price=p,side=side,origin=row["origin"],other_wicks=[raw[v["index"]]["open_time"][:10] for v in proof["exact_separate_stops"]],
                                     known=raw[proof["known_index"]]["close_time"],old_representative=row["representative"],proof=proof))
    return dict(raw=len(rows),native_reason=sum("mirror_alignment_without_salient_own_foundation" in r["reasons"] for r in rows),probes=possible)


def main():
    report={}
    for i,(key,item) in enumerate(sorted(jobs().items()),1):
        report[key]=screen(key,item)
        if i%100==0:print(i,flush=True)
    stats=dict(dates=len(report),raw_origin_dates=sum(r["raw"] for r in report.values()),
               archived_salience_rejections=sum(r["native_reason"] for r in report.values()),
               matched_origin_dates=sum(len(r["probes"]) for r in report.values()),
               matched_cutoffs=sum(bool(r["probes"]) for r in report.values()))
    save(HERE/"exact_wick_transfer.json",dict(stats=stats,code=digest(Path(__file__)),
        proof=digest(HERE/"repeated_exact_wicks.py"),matches={k:r["probes"] for k,r in report.items() if r["probes"]},
        scope="Final archived salience rejections under isolated own geometry. This is a transfer screen; other earlier comparisons or native masks can affect final selections."))
    print(stats,flush=True)

if __name__=="__main__":
    main()
