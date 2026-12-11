"""Check whether one scoped contact completes a native D1 mirror and confirms its own departure."""
from collections import Counter, defaultdict
from importlib import import_module
from unittest.mock import patch
from candidate_validation import HERE, market_input, read, stamp, digest
from combined_daily_validation import algorithm
from later_wick_availability import older_repository_history
from snapshot_runtime_check import cached_geometry
from december_selection import publish_record


class Observed(Exception):
    pass


def evidence(bars, i, side, price, policy, atrs, foundation):
    g, m = foundation.geometry, foundation.mirror
    actual = bars[i].high if side == "H" else bars[i].low
    assert g.exact_price(actual,price)
    prefix = bars[:i+1]
    closed = m.closed_params(policy,i+1)
    own = m.own_geometry_params(closed)
    pf = g.level_profile(prefix,price,i,side,own,atrs[:i+1])
    pair = pf.get("mirror_pair") or []
    if len(pair)!=2 or max(pair)!=i:
        return dict(status="no_opposite_mirror_pair_at_origin")
    parents = foundation.returning_neighbors(bars,i,price,side,policy,atrs)
    then = foundation.returning_neighbors(prefix,i,price,side,closed,atrs[:i+1])
    if not parents or then != parents:
        return dict(status="separate_return_at_neighbor_unverified")
    seed = next((e for e in m._ordinary(pf)[0] if e["index"]==i and e["kind"]==side and g.exact_price(e["price"],price)),None)
    if not seed:
        return dict(status="no_own_ordinary_wick_at_origin")
    local = foundation.scoped_contacts_params(closed,[seed],parents,price,prefix)
    native = g.level_profile(prefix,price,i,side,local,atrs[:i+1])
    if native.get("mirror_pair")!=pair:
        local_ordinary, excluded = m._ordinary(native)
        earlier = min(pair)
        observed_ends = [e for e in local_ordinary if e["index"] in (earlier,i)]
        local_pairs = native.get("mirror_pair") or []
        changed_roles = [dict(day_open=bars[j].open_time,side=k) for j,k in sorted(excluded) if j in (earlier,i)]
        return dict(status="one_contact_does_not_restore_mirror",independent_dates=[bars[j].open_time for j in pair],
            normal_dates_after_release=[bars[j].open_time for j in local_pairs],native_strong_after_release=native["strong"],
            surviving_ends=[(bars[e["index"]].open_time,e["kind"],e["role"]) for e in observed_ends],
            overlapping_roles_after_release=changed_roles,
            endpoint_events=[(bars[e["index"]].open_time,e["kind"],e["role"],e.get("confirms_level"))
                             for e in native["events"] if e["index"] in (earlier,i)])
    first = min(pair)
    previous = g.level_events(prefix[:i],price,m.closed_params(policy,i),atrs[:i])
    first_event = next((e for e in m._ordinary(dict(events=previous))[0]
                        if e["index"]==first and e["kind"]!=side),None)
    if first_event is None:
        return dict(status="earlier_opposite_contact_unverified")
    own,blocked = m._ordinary(native)
    second = next(e for e in own if e["index"]==i and e["kind"]==side)
    cross = m._crossing(prefix,price,first_event,second,blocked,g)
    if cross is None:
        return dict(status="no_verified_crossing_between_contacts")
    scoped = foundation.scoped_contacts_params(policy,[seed],parents,price,bars)
    departure = g.ordinary_held_departure(bars,i,price,side,scoped,atrs)
    if not departure:
        return dict(status="no_completed_own_departure")
    ready = max(departure["known_index"],second["known_index"])
    view=bars[:ready+1]
    dated=foundation.scoped_contacts_params(m.closed_params(policy,ready+1),[seed],parents,price,view)
    repeated=g.ordinary_held_departure(view,i,price,side,dated,atrs[:ready+1])
    last_profile=g.level_profile(view,price,i,side,dated,atrs[:ready+1])
    if not repeated or repeated["known_index"] != departure["known_index"]:
        return dict(status="departure_not_reproduced_at_first_closed_clock")
    if not last_profile["strong"] or not last_profile.get("precise_mirror") or last_profile.get("mirror_pair")!=pair:
        return dict(status="mirror_not_yet_strong_at_departure",basis=last_profile.get("basis_tags"),
                    endpoints=[bars[j].open_time for j in last_profile.get("mirror_pair") or []])
    return dict(status="mirror_and_departure_observed",first_open=bars[first].open_time,origin_open=bars[i].open_time,
        crossing_open=bars[cross].open_time,confirmed_at=bars[ready].open_time+86_400_000,
        other_prices=sorted({p["origin_price"] for p in parents}),departure_ATR=repeated["ordinary_reaction_atr"])


def inputs(key, archive):
    if not archive:
        rows, clock, _, refs = market_input(key)
        return rows[-365:],clock,refs
    raw, _, _, refs = market_input("AVAXUSDT_2025-06-27")
    earlier, ref=older_repository_history("AVAXUSDT",raw[0]["open_time_ms"])
    clock=stamp(key.partition("_")[2])
    return [r for r in earlier+raw if r["close_time_ms"]<=clock],clock,[ref,*refs]


def evaluate(key, probes, historical):
    rows, clock, refs = inputs(key,historical)
    fn, version, _ = algorithm("confirmed_returns")
    prefix = fn.__module__.partition(".")[0]+".engine."
    d = import_module(prefix+"level_discovery")
    foundation = import_module(prefix+"returning_chop_foundation")
    results = []
    def capture(bars,preferred,policy):
        assert bars[-1].open_time+86_400_000 == clock
        dates = {b.open_time:i for i,b in enumerate(bars)}
        atrs = foundation.geometry.atr_series(bars,policy.atr_period)
        for probe in probes:
            origin = dates[stamp(probe["day"])]
            result=evidence(bars,origin,probe["side"],probe["price"],policy,atrs,foundation)
            results.append(dict(**probe,**result))
        raise Observed
    try:
        with cached_geometry(fn),patch.object(d,"discover_strong_levels",capture):
            fn(rows,clock)
    except Observed:
        pass
    assert len(results)==len(probes)
    return dict(key=key,clock=clock,algorithm=version,sources=refs,probes=results)


def main():
    source=HERE/"daily_wick_discovery_trace.json"
    plan=defaultdict(list)
    for line in read(source)["lines"]:
        key=line["key"]
        trace=read(HERE/"daily_wick_trace"/(key+".json"))
        for q in line["quotes"]:
            for o in trace["quotes"][str(q)]["origins"]:
                if any(e["day"]==o["origin"] and e["side"]==o["side"] and
                       {p["role"] for p in e["overlapping_foreign_constraints"]}=={"chop"} for e in o["lost_ordinary_days"]):
                    plan[key].append(dict(price=q,day=o["origin"],side=o["side"],scenario=line["scenario"],split=line["split"]))
    initial = read(HERE/"AVAX_17335_author.json")
    origin = initial["candidate_origin"]
    records = [evaluate("AVAXUSDT_2023-04-14",[dict(price=initial["price"],day=origin["day"],side="L",
                 author_origin_certainty=initial["origin_label"])],True)]
    for key,probes in sorted(plan.items()):
        records.append(evaluate(key,probes,False))
    counts = Counter(p["status"] for r in records[1:] for p in r["probes"])
    publish_record(HERE/"mirror_on_latest_wick.json",dict(chart_screen_sha256=digest(source),records=records,original_probe_counts=counts,
        method="Each previously screened chart price must complete its mirror on the disputed wick. Only that wick is released from its separately identified returning neighbors. The earlier opposite contact must already be visible, and the later closed departure must replay on its own prefix. These chart-conditioned diagnostics do not measure market-wide precision or select a working level."))
    print(records[0]["probes"],counts,flush=True)


if __name__=="__main__":
    main()
