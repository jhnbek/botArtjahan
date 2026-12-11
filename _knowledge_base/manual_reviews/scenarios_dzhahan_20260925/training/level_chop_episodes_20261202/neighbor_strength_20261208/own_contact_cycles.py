"""Describe the ordinary departure available before another interaction at the same D1 price."""
from collections import Counter
from pathlib import Path
from all_wick_scope import modules
from candidate_validation import HERE,TRAIN,market_input,read,save,digest

CASES={
    "BTCUSDT_2025-12-19":(84244,84250,85211.1,82055.6,86148.4),
    "BTCUSDT_2025-12-25":(84244,84250,85211.1,82055.6,86113.6,88560.1),
    "ADAUSDT_2026-02-19":(.2681,), "ADAUSDT_2026-03-17":(.2681,), "ADAUSDT_2026-04-19":(.2681,),
    "VIRTUALUSDT_2026-09-28":(.6374,.6603,.6637,.6642,.6724,.6726,.678),
    "1000PEPEUSDT_2026-05-14":(.003952,.003984), "LDOUSDT_2026-06-04":(.3331,.3349,.3421)}


def describe(raw,price):
    discovery,g,mirror,selection,_,_=modules()
    bars=[discovery.Bar(row["open_time_ms"],row["open"],row["high"],row["low"],row["close"],0) for row in raw]
    params=discovery.DiscoveryParams()
    policy=mirror.own_geometry_params(discovery.structure_params(params))
    atrs=g.atr_series(bars,params.atr_period)
    def name(index):
        return raw[index]["open_time"][:10]
    events=g.level_events(bars,price,policy,atrs)
    contacts=[event for event in events if event.get("confirms_level") and event["role"] in ("touch","near_touch")]
    ranges=[]
    for event in contacts:
        i,side=event["index"],event["kind"]
        if not atrs[i]:
            continue
        physical=g.ordinary_held_departure(bars,i,price,side,policy,atrs)
        following=next((j for j in range(i+1,min(len(bars),i+policy.reaction_bars+1))
                        if bars[j].low<=price<=bars[j].high),None)
        available=physical
        if following is not None:
            available=g.ordinary_held_departure(bars[:following],i,price,side,policy,atrs[:following])
        if available and physical:
            assert available["known_index"]<=physical["known_index"] or following is None
        def detail(result):
            return dict(day=name(result["known_index"]),atr=result["ordinary_reaction_atr"]) if result else None
        ranges.append(dict(day=name(i),side=side,wick=event["price"],role=event["role"],
             geometric_undercut_fraction=abs(event["price"]-price)/price,
             next_bar_containing_line=name(following) if following is not None else None,
             ordinary=detail(physical),ordinary_before_next_bar_containing_line=detail(available)))
    def distinct(field):
        episodes=[]
        for r in ranges:
            evidence=r[field]
            if not evidence:continue
            if episodes and r["day"]<=episodes[-1]["end"]:
                last=episodes[-1]
                last["end"]=max(last["end"],evidence["day"])
                last["contacts"].append([r["day"],r["side"]])
            else:episodes.append(dict(start=r["day"],end=evidence["day"],contacts=[[r["day"],r["side"]]]))
        return episodes
    return dict(price=price,atr_for_next_session=selection.last_closed_daily_atr(bars),
        distinct_contact_days=len({r["day"] for r in ranges}),roles=Counter(e["role"] for e in events),
        dates=ranges,ordinary_movements=distinct("ordinary"),early_movements=distinct("ordinary_before_next_bar_containing_line"))


def main():
    source_file=Path(__file__)
    table={}
    for key,prices in CASES.items():
        raw,clock,item,refs=market_input(key)
        table[key]=dict(clock=clock,prices={str(p):describe(raw[-365:],p) for p in prices},source=refs)
    root=next(p for p in HERE.parents if (p/"knowledge_bot").is_dir())
    files=[root/"knowledge/catalog/lectures/90ff67dbf55436255b8fbf6f9e5ad1006f6b1690da7e53d296db3ea14ab2a8fd/source_unit-0001.md",
           root/"knowledge/catalog/lectures/f84e580cd4fe67790f0f4e1ae0228d9a2629a5aeb7d10f475d8b03736384aadf/source_unit-0003.md",
           TRAIN/"author_81787_same_boundary_20261130/author_reply.json",
           TRAIN/"Dec25_replay_20261127/collateral_91151/primary_KB_context.json",
           HERE.parent/"author_replies_20261208/author_replies.json"]
    sources=[dict(path=f.relative_to(root).as_posix(),sha256=digest(f),lines=lines) for f,lines in zip(files,([513,575],[383],[],[],[]))]
    save(HERE/"own_contact_cycles.json",dict(version=digest(source_file),data=table,knowledge=sources,
        scope="D1 OHLC only. A subsequent bar containing a price ends the diagnostic early interval. This is a conservative attribution check, not an author-defined cutoff or a requirement for drawing a level. Consecutive retests can still support a group."))
    for key,row in table.items():
        print(key,[(p,v["distinct_contact_days"],len(v["ordinary_movements"]),len(v["early_movements"])) for p,v in row["prices"].items()],flush=True)

if __name__=="__main__":
    main()
