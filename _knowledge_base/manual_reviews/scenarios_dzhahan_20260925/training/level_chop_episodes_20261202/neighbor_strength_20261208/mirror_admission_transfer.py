"""Trace pre-existing single-cause failures in the original 404 examples before scheduling normal replays."""
from collections import Counter
from pathlib import Path
from candidate_validation import HERE,jobs,market_input,get_frame,read,digest
from all_wick_scope import modules
from repeated_mirror_departures import repeated_mirror_proof
from december_selection import publish_record


def main():
    d,g,m,*_=modules()
    ds=d.DiscoveryParams()
    policy=m.own_geometry_params(d.structure_params(ds))
    counts=Counter()
    possible={}
    for key,item in sorted(jobs().items()):
        raw,clock,_,refs=market_input(key);raw=raw[-365:]
        frame=get_frame(key,[key] if item["shared"] else [])
        assert frame["closed_days"]==len(raw) and frame["job"]["source_sha256"]==refs[0]["sha256"]
        rows=frame["rows"]
        counts.update(dates=1,raw_origins=len(rows))
        rows=[r for r in rows if r["reasons"]==["no_fast_strong_reaction"]]
        counts["isolated_fast_reaction_failure"]+=len(rows)
        if not rows:continue
        dates={r["open_time"][:10]:i for i,r in enumerate(raw)}
        bars=[d.Bar(b["open_time_ms"],b["open"],b["high"],b["low"],b["close"],0) for b in raw]
        atrs=g.atr_series(bars,ds.atr_period)
        for row in rows:
            i=dates[row["origin"]];price=row["price"]
            for side,field in (("H","high"),("L","low")):
                if not g.exact_price(price,raw[i][field]):continue
                profile=g.level_profile(bars,price,i,side,policy,atrs)
                proof=repeated_mirror_proof(bars,profile,ds,g,d)
                if proof:
                    possible.setdefault(key,[]).append(dict(price=price,origin=row["origin"],side=side,
                        close=raw[proof["known_index"]]["close_time"],
                        visits=[(raw[j["index"]]["open_time"][:10],round(j["distance_atr"],6)) for j in proof["ordinary_visits"]]))
    counts["physically_confirmed_origin_dates"]=sum(map(len,possible.values()))
    counts["physical_market_dates"]=len(possible)
    counts["distinct_origins"]=len({(k.split("_")[0],v["price"],v["origin"]) for k,rs in possible.items() for v in rs})
    publish_record(HERE/"mirror_admission_transfer.json",dict(stats=counts,possible=possible,study=digest(Path(__file__)),
        proof=digest(HERE/"repeated_mirror_departures.py"),
        scope="Original archived final fast-reaction-only refusals on the 365-day panel; own D1 geometry. Some December LP labels and selection phases differ. A positive row is a prospective replay input, not a change in a working level."))
    print(counts,flush=True)

if __name__=="__main__":
    main()
