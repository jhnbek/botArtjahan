"""Trace independent D1 formations through the native date-specific exclusion policy."""
from collections import Counter, defaultdict
from unittest.mock import patch
from all_wick_scope import modules
from candidate_validation import HERE, market_input, read, digest
from december_selection import algorithm, publish_record
from returning_chop_foundation import observe


class DatedPolicyCaptured(Exception):
    pass


def stages(key, candidates):
    raw, clock, _, refs=market_input(key)
    raw=raw[-365:]
    fn, version, _=algorithm("trial")
    d,g,m,*_=modules()
    result={}
    def capture(bars, preferred, p):
        assert len(bars)==len(raw) and bars[-1].open_time+86_400_000==clock
        atrs=g.atr_series(bars,p.atr_period)
        own=m.own_geometry_params(p)
        days={b["open_time"][:10]:i for i,b in enumerate(raw)}
        def event_map(profile):
            return {(e["index"],e["kind"]):e for e in profile["events"]
                    if e.get("confirms_level") and e["role"] in ("touch","near_touch")}
        for price,origins in candidates.items():
            first_real=next((i,k) for i,b in enumerate(bars) if atrs[i]
                            for k,wick in (("H",b.high),("L",b.low)) if wick==price)
            f,k=first_real
            start=g.level_profile(bars,price,f,k,p,atrs)
            exact=[e for e in start["events"] if e.get("confirms_level") and g.exact_price(price,e["price"])]
            native=None
            if exact:
                e=exact[0]
                native=start if first_real==(e["index"],e["kind"]) else g.level_profile(bars,price,e["index"],e["kind"],p,atrs)
            traced=[]
            for row in origins:
                i=days[row["origin"]];side=row["side"]
                isolated=g.level_profile(bars,price,i,side,own,atrs)
                same=g.level_profile(bars,price,i,side,p,atrs)
                independent=event_map(isolated);qualified=event_map(same)
                assert isolated["strong"] and (i,side) in independent
                lost=[]
                for j,k in sorted(independent.keys()-qualified.keys()):
                    when=bars[j].open_time
                    owned=[]
                    for event in p.automatic_origin_events:
                        if any(c["timestamp"]==when and c["kind"]==k and abs(price-c["price"])<=p.merge_atr*atrs[j]
                               for c in event.get("suppressed_contacts",[])):
                            owned.append(dict(protected_price=event["origin_price"],role=event["role"],
                                identified_at=raw[event["known_index"]]["close_time"]))
                    lost.append(dict(day=raw[j]["open_time"][:10],side=k,overlapping_foreign_constraints=owned))
                restored=observe(bars,i,side,p,atrs) if atrs[i] else None
                cert=restored[1] if restored else None
                if cert:
                    assert cert["price"]==price and cert["known_at_ms"]<=clock
                traced.append(dict(origin=row["origin"],side=side,native_ordinary_origin=(i,side) in qualified,
                    native_strong_at_this_origin=same["strong"],lost_ordinary_days=lost,
                    restored_by_existing_foreign_return_rule=cert))
            result[price]=dict(native_exact_contacts=len(exact),native_first_confirmed_origin=(
                raw[exact[0]["index"]]["open_time"][:10] if exact else None),
                native_strong_before_candidate_clustering=bool(native and native["strong"]),origins=traced)
        raise DatedPolicyCaptured
    try:
        with patch.object(d,"discover_strong_levels",capture):
            fn(raw,clock)
    except DatedPolicyCaptured:
        pass
    assert set(result)==set(candidates)
    return dict(key=key,clock=clock,algorithm=version,sources=refs,quotes={str(p):r for p,r in result.items()})


def main():
    source=HERE/"unselected_daily_wicks.json"
    lines=[x for x in read(source)["rows"] if x["strong_independent_structure_at_ordinary_origin"]]
    groups=defaultdict(dict)
    for line in lines:
        for option in line["alternatives"]:
            origins=[x for x in option["origins"] if x["own_strong"] and x["origin_ordinary"]]
            if origins:groups[line["key"]][option["price"]]=origins
    result=[]
    dest=HERE/"daily_wick_trace"
    dest.mkdir(exist_ok=True)
    for key,options in sorted(groups.items()):
        path=dest/(key+".json")
        config=dict(source=digest(source),trace=digest(HERE/"daily_wick_discovery_trace.py"),
                    returning_rule=digest(HERE/"returning_chop_foundation.py"),algorithm=algorithm("trial")[1])
        if path.is_file() and read(path)["configuration"]==config:
            result.append(read(path))
        else:
            report=stages(key,options)
            report["configuration"]=config
            result.append(report)
            publish_record(path,report)
    reports={r["key"]:r for r in result}
    counts=defaultdict(Counter)
    classifications=[]
    for line in lines:
        options=[(c["price"],reports[line["key"]]["quotes"][str(c["price"])])
                 for c in line["alternatives"] if any(r["own_strong"] and r["origin_ordinary"] for r in c["origins"])]
        flags=dict(native_strong_before_clustering=any(r["native_strong_before_candidate_clustering"] for _,r in options),
            absent_native_exact_contact=all(not r["native_exact_contacts"] for _,r in options),
            lost_some_ordinary_contacts=any(o["lost_ordinary_days"] for _,r in options for o in r["origins"]),
            existing_return_rule_reconstitutes_an_origin=any(o["restored_by_existing_foreign_return_rule"] for _,r in options for o in r["origins"]))
        for split in ("all",line["split"]):
            c=counts[split];c["lines"]+=1
            for name,flag in flags.items():c[name]+=int(flag)
        classifications.append(dict(key=line["key"],scenario=line["scenario"],split=line["split"],band=line["band"],
            quotes=[p for p,_ in options],**flags))
    publish_record(HERE/"daily_wick_discovery_trace.json",dict(counts=counts,lines=classifications,distinct_market_dates=len(result),
        method="Freeze the genuine closed-D1 policy immediately before strong-level discovery. Recompute ordinary contacts at the same origin independently and with all native constraints, then apply the native first-qualified-seed rule. A traced foreign constraint is an overlap, not proof that its wholesale removal would improve the working set."))
    print(len(result),dict(counts["all"]),flush=True)


if __name__=="__main__":
    main()
