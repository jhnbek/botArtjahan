"""Locate the first native mirror-admission difference after extending the WLD daily archive."""
from importlib import import_module
from pathlib import Path
from unittest.mock import patch
from candidate_validation import HERE, digest, market_input, read
from combined_daily_validation import algorithm
from december_selection import publish_record
from later_wick_availability import older_repository_history
from snapshot_runtime_check import cached_geometry


class Captured(Exception):
    pass


def compact_formation(pf,bars,g):
    day=lambda i:g.geometry.time_of(bars[i])[:10]
    return dict(origin=day(pf["bsu_index"]),scope=pf["mirror_pair_current_ordinary_scope"],
                allowed_ordinary_dates=[(day(e["index"]),e["kind"]) for e in pf["events"] if e.get("confirms_level")],
                later_refusals=pf["later_ordinary_scoping_refusals"],latest_proofs=len(pf["later_ordinary_contact_certificates"]))


def check(rows, clock, fn, label):
    prefix=fn.__module__.partition(".")[0]+".engine."
    group=import_module(prefix+"mirror_group_admission")
    proof=import_module(group.discover_independent_mirrors.__module__)
    delayed=import_module(prefix+"delayed_mirror_lp2")
    out=[]
    def capture(bars, params, atrs, *, existing_prices):
        # Also evaluate the exact second foundation when the price slot was already occupied.
        # Other prices remain reserved. No resulting candidate is supplied to selection here.
        target_prices={2.457,2.46}
        exclusions={getattr(bars[c["index"]],"high" if c["kind"]=="H" else "low") for event in params.automatic_origin_events
                    for c in event.get("suppressed_contacts",[])}
        prospective=group._ordinary_mirror_groups(bars,params,atrs,existing_prices=exclusions-target_prices)
        formations={u["price"]:u for u in prospective if u["price"] in target_prices}
        seeds={(stamp,side) for stamp,side,_ in params.automatic_origin_exclusions}
        for i,b in enumerate(bars):
            for side,q in (("H",b.high),("L",b.low)):
                if q not in (2.457,2.46):
                    continue
                own=group.geometry.level_profile(bars,q,i,side,group.own_geometry_params(params),atrs)
                cert,why=proof.certificate_for_seed(bars,i,side,params,atrs,geometry=group.geometry,profile=own)
                alt,detail=(delayed.delayed_certificate_for_seed(bars,i,side,params,atrs,geometry=group.geometry,profile=own)
                           if not cert else (None,None))
                accepted=cert or alt
                overlaps=[dict(other_price=e.get("origin_price"),role=e["role"],known_index=e.get("known_index"),
                               date=group.geometry.time_of(bars[e["known_index"]])[:10]) for e in params.automatic_origin_events
                          if any(c["index"]==i and c["kind"]==side for c in e.get("suppressed_contacts",[]))]
                out.append(dict(price=q,date=group.geometry.time_of(b)[:10],side=side,native_seed=(b.open_time,side) in seeds,
                                quote_reserved=any(group.geometry.exact_price(q,k) for k in existing_prices),
                                eligible_ordinary_proof=bool(cert),ordinary_refusal=why,eligible_delayed_proof=bool(alt),
                                delayed_refusal=detail,participating_foreign_roles=overlaps,
                                certified_formation=accepted.get("formation_group") if accepted else None,
                                profile_if_seed_used=compact_formation(formations[q],bars,group) if q in formations and formations[q]["bsu_index"]==i else None))
        raise Captured
    try:
        with cached_geometry(fn),patch.object(group,"discover_mirror_groups",capture):
            fn(rows,clock)
    except Captured:
        pass
    assert out and any(a["price"]==2.457 and a["date"]=="2024-07-26" for a in out)
    expectations=read(HERE/"WLD_origin_selection"/(label+".json"))
    return dict(observed=out,stock_result={q:expectations["levels"][q]["decision"] for q in ("2.457","2.46")})


def main():
    key="WLDUSDT_2024-10-30"
    original,clock,_,refs=market_input(key)
    extra,ref=older_repository_history("WLDUSDT",original[0]["open_time_ms"])
    assert extra[-1]["close_time_ms"]==original[0]["open_time_ms"]
    fn,version,_=algorithm("confirmed_returns")
    both={label:check(bars,clock,fn,label) for label,bars in (("since_2024",original),("from_listing",extra+original))}
    publish_record(HERE/"WLD_mirror_availability.json",dict(key=key,clock=clock,algorithm=version,sources=[ref,*refs],
        study=digest(Path(__file__)),observations=both,scope="All exact daily endpoints for the two reviewed WLD quotes, from native inputs before mirror admission. Diagnostic prices are not added to discovery."))
    for label,history in both.items():
        print(label,[(x["date"],x["price"],x["quote_reserved"],x["native_seed"],x["eligible_ordinary_proof"],x["ordinary_refusal"]) for x in history["observed"]],flush=True)


if __name__=="__main__":
    main()
