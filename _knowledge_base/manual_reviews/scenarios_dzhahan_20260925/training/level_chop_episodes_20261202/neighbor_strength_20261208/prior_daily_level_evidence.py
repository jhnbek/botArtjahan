"""Check whether an omitted D1 quote had its own completed structure before a disputed later day."""
from collections import Counter
from all_wick_scope import modules
from candidate_validation import HERE, market_input, read, digest
from december_selection import publish_record, algorithm


def earlier(bars,raw,price,count,atrs,own,g):
    closed=bars[:count]
    scale=atrs[:count]
    exact=next(((i,k) for i,b in enumerate(closed) if scale[i]
                for k,v in (("H",b.high),("L",b.low)) if v==price),None)
    if exact is None:
        return None
    i,k=exact
    pf=g.level_profile(closed,price,i,k,own,scale)
    held=[e for e in pf["events"] if e.get("confirms_level") and e["role"] in ("touch","near_touch")]
    native_exact=[e for e in held if g.exact_price(price,e["price"])]
    if not native_exact:
        return None
    seed=native_exact[0]
    if (i,k)!=(seed["index"],seed["kind"]):
        i,k=seed["index"],seed["kind"]
        pf=g.level_profile(closed,price,i,k,own,scale)
    if not pf["strong"]:
        return None
    reactions={}
    for e in held:
        r=g.ordinary_held_departure(closed,e["index"],price,e["kind"],own,scale)
        if r:
            assert r["known_index"]<count
            reactions[(e["index"],e["kind"])]=dict(day=raw[e["index"]]["open_time"][:10],
                side=e["kind"],known_at=raw[r["known_index"]]["close_time"],ATR=r["ordinary_reaction_atr"])
    if not reactions:
        return None
    assert pf["qualified_index"]<count
    return dict(first_exact_confirmed_wick=raw[i]["open_time"][:10],side=k,
                formation_known=raw[pf["qualified_index"]]["close_time"],basis=pf["basis_tags"],
                closed_ordinary_departures=list(reactions.values()),verified_prefix_days=count)


def main():
    d,g,m,*_=modules()
    params=d.DiscoveryParams()
    own=m.own_geometry_params(d.structure_params(params))
    reports=[]
    possible=[]
    for file in sorted((HERE/"daily_wick_trace").glob("*.json")):
        trace=read(file);key=trace["key"]
        raw,_,_,_=market_input(key);raw=raw[-365:]
        days={b["open_time"][:10]:i for i,b in enumerate(raw)}
        bars=[d.Bar(b["open_time_ms"],b["open"],b["high"],b["low"],b["close"],0) for b in raw]
        atrs=g.atr_series(bars,params.atr_period)
        for text,quote in trace["quotes"].items():
            price=float(text)
            contested=sorted({s["day"] for o in quote["origins"] for s in o["lost_ordinary_days"] if s["overlapping_foreign_constraints"]})
            outcomes=[]
            for date in contested:
                idx=days[date]
                proof=earlier(bars,raw,price,idx,atrs,own,g)
                outcomes.append(dict(disputed_bar=date,setup_known_before_bar=proof))
            observed=[r for r in outcomes if r["setup_known_before_bar"]]
            result=dict(key=key,price=price,declared_source_trace=digest(file),disputed=outcomes)
            reports.append(result)
            if observed:
                possible.append(dict(key=key,price=price,first_qualifying_disputed_bar=observed[0]["disputed_bar"],
                    prior_to_first_disputed_bar=bool(outcomes[0]["setup_known_before_bar"])))
    count=Counter(dated_quotes=len(reports),qualifies_before_some_disputed_bar=len(possible),
                  qualifies_before_first_disputed_bar=sum(r["prior_to_first_disputed_bar"] for r in possible))
    publish_record(HERE/"prior_daily_level_evidence.json",dict(counts=count,possible=possible,rows=reports,
        candidate=algorithm("trial")[1],source=digest(HERE/"daily_wick_discovery_trace.json"),study=digest(HERE/"prior_daily_level_evidence.py"),
        scope="For every separately strong price missed in the frozen 365-day origin set, test only data that closed before the subsequent contested daily contact. A genuine exact wick, a qualified own profile and a completed ordinary departure must already be present. The screen omits automatic foreign constraints, so a positive requires its own normal dated raw or working snapshot before use."))
    print(dict(count),possible[:7],flush=True)


if __name__=="__main__":
    main()
