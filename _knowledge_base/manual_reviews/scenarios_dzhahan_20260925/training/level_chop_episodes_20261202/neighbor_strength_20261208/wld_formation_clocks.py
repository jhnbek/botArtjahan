"""Observe the two WLD boundaries as the July D1 bars and subsequent departure actually close."""
from pathlib import Path
from candidate_validation import HERE, market_input, read, digest, stamp
from combined_daily_validation import algorithm
from december_selection import publish_record
from later_wick_availability import older_repository_history
from snapshot_runtime_check import cached_geometry

QUOTES=(2.145,2.148,2.457,2.46)


def check(date,label,selector,version,rows,sources):
    clock=stamp(date)
    bars=[b for b in rows if b["close_time_ms"]<=clock]
    assert bars[-1]["close_time_ms"]==clock
    out=HERE/"WLD_formation_clocks"
    out.mkdir(exist_ok=True)
    file=out/(label+"_"+date+".json")
    cfg=dict(algorithm=version,method=digest(Path(__file__)),sources=sources,label=label,clock=clock,days=len(bars))
    if file.exists() and read(file)["configuration"]==cfg:
        return read(file)
    with cached_geometry(selector):
        snap=selector(bars,clock)
    assert snap["closed_D1_count"]==len(bars) and snap["as_of_ms"]==clock and snap["no_teacher_inputs"]
    rows={r["price"]:r for r in snap["selection_audit"]}
    levels={r["price"] for r in snap["levels"]}
    selected={p for p,r in rows.items() if r["decision"]=="kept"}
    assert levels<=selected
    report={}
    for q in QUOTES:
        if q not in rows:
            report[q]=dict(raw=False)
            continue
        r=rows[q]
        cert=r.get("independent_mirror_formation") or {}
        own=r["independent_strength"]
        report[q]=dict(raw=True,origin=r["bsu_time"][:10],working=q in selected,public=q in levels,
            reasons=r["reasons"],own_ordinary_days=len({e["index"] for e in own["touch_entry_evidence"]["ordinary_contacts"]}),
            own_completed_reactions=len(own["reaction_episodes"]),stock_completed_reactions=len(r["reaction_episodes"]),
            valid_price_basis=r["origin_evidence"]["valid"],mirror_price_basis_available=r["origin_evidence"].get("mirror_group_current_pair_available"),
            discovered_mirror=cert.get("schema"),formation_closed_utc_ms=cert.get("formation_group",{}).get("known_at_ms"),
            direct_rival=r.get("representative_price") or r.get("stronger_price"))
    result=dict(configuration=cfg,quotes=report,public=sorted(levels),working=sorted(selected))
    publish_record(file,result)
    return read(file)


def main():
    key="WLDUSDT_2024-10-30"
    original,_,_,refs=market_input(key)
    extra,ref=older_repository_history("WLDUSDT",original[0]["open_time_ms"])
    assert extra[-1]["close_time_ms"]==original[0]["open_time_ms"]
    fn,version,_=algorithm("confirmed_returns")
    dates=("2024-07-27","2024-07-28","2024-07-29","2024-08-03","2024-08-06")
    for date in dates:
        for label,rows,sources in (("from_listing",extra+original,[ref,*refs]),("since_2024",original,refs)):
            record=check(date,label,fn,version,rows,sources)
            print(label,date,[(q,r.get("working"),r.get("reasons")) for q,r in record["quotes"].items() if q in ("2.457","2.46")],flush=True)


if __name__=="__main__":
    main()
