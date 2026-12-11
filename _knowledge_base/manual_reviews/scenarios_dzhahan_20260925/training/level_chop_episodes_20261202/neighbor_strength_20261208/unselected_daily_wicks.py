"""Explain the physical wick stage of historical D1 chart misses using own closed-bar evidence."""
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
from all_wick_scope import modules
from candidate_validation import HERE, market_input, jobs, get_frame, read, digest
from december_selection import algorithm, publish_record
from repeated_exact_wicks import corroboration


def describe(raw, target_bands):
    d,g,m,*_ = modules()
    ds=d.DiscoveryParams()
    policy=m.own_geometry_params(d.structure_params(ds))
    bars=[d.Bar(b["open_time_ms"],b["open"],b["high"],b["low"],b["close"],0) for b in raw]
    atrs=g.atr_series(bars,ds.atr_period)
    pivots=set(d.swing_pivots(bars,ds.pivot_wing))
    exact=defaultdict(list)
    for i,b in enumerate(bars):
        exact[b.low].append((i,"L"))
        exact[b.high].append((i,"H"))
    prices=sorted(exact)
    output={}
    for lo,hi in target_bands:
        for price in prices[bisect_left(prices,lo):bisect_right(prices,hi)]:
            if price in output:
                continue
            origins=[]
            for i,side in exact[price]:
                pf=g.level_profile(bars,price,i,side,policy,atrs)
                confirmed=[e for e in pf["events"] if e.get("confirms_level") and e.get("role") in ("touch","near_touch")]
                departures=[]
                for e in confirmed:
                    hit=e["index"]
                    r=g.ordinary_held_departure(bars,hit,price,e["kind"],policy,atrs)
                    if r:
                        assert hit<=r["known_index"]<len(bars)
                        departures.append(dict(day=raw[hit]["open_time"][:10],side=e["kind"],
                            known=raw[r["known_index"]]["close_time"][:10],magnitude_ATR=r["ordinary_reaction_atr"]))
                certificate=corroboration(bars,pf,policy,g,atrs)
                origins.append(dict(origin=raw[i]["open_time"][:10],side=side,is_swing=(i,side) in pivots,
                    PN_on_origin=bool(atrs[i] and g.paranormal_bar(bars,i,atrs[i])),
                    origin_ordinary=any(e["index"]==i and e["kind"]==side for e in confirmed),
                    own_strong=bool(pf["strong"]),basis=pf["basis_tags"],failures=pf.get("failures",[]),
                    mirror=bool(pf.get("mirror_pair")),exact_ordinary_days=sum(g.exact_price(price,e["price"]) for e in confirmed),
                    own_ordinary_departures=departures,exact_stops_proof_known=(raw[certificate["known_index"]]["close_time"] if certificate else None)))
            output[price]=origins
    return output


def main():
    source=HERE/"daily_chart_price_coverage.json"
    lines=read(source)["lines"]
    by_key=defaultdict(list)
    for line in lines:
        if line["stage"]=="wick_not_archived_origin":
            by_key[line["key"]].append(line)
    count=defaultdict(Counter)
    results=[]
    for key,subset in sorted(by_key.items()):
        raw,_,_,_=market_input(key)
        info=describe(raw[-365:],[line["band"] for line in subset])
        for line in subset:
            lo,hi=line["band"]
            choices=[dict(price=p,origins=origins) for p,origins in info.items() if lo<=p<=hi]
            assert len(choices)==line["observed_wicks"]["365"]["price_count"]
            all_origins=[r for c in choices for r in c["origins"]]
            flags=dict(ordinary_wick=any(r["origin_ordinary"] for r in all_origins),
                PN_ordinary_origin=any(r["origin_ordinary"] and r["PN_on_origin"] for r in all_origins),
                strong_independent_structure_at_ordinary_origin=any(r["own_strong"] and r["origin_ordinary"] for r in all_origins),
                physically_repeated_same_side=any(
                    len({r["origin"] for r in c["origins"] if r["side"]==side})>1 for c in choices for side in ("H","L")),
                independently_proven_separate_exact_stops_and_mirror=any(r["exact_stops_proof_known"] for r in all_origins))
            for group in ("all",line["split"]):
                count[group]["lines"]+=1
                for flag,present in flags.items():count[group][flag]+=int(present)
            results.append(dict(key=key,scenario=line["scenario"],split=line["split"],band=line["band"],alternatives=choices,**flags))
    publish_record(HERE/"unselected_daily_wicks.json",dict(counts=count,rows=results,source_report=digest(source),
        algorithm=algorithm("trial")[1],study=digest(HERE/"unselected_daily_wicks.py"),
        certificate_method=digest(HERE/"repeated_exact_wicks.py"),scope="All visible D1 bands with a physical wick but no archived raw price on the same 365 days. Bands select retrospective inspection targets only. Each price and wick is evaluated on its own closed D1 geometry. Structure observed by the end of history need not have existed at the wick date. No selection, entry or out-of-sample accuracy is inferred."))
    print(dict(count["all"]),flush=True)


if __name__=="__main__":
    main()
