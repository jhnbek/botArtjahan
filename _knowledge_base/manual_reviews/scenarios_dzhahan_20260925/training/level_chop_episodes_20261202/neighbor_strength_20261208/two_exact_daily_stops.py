"""Inventory same-price ordinary returns on closed D1, with each visit timed to its own bar."""
from collections import Counter, defaultdict
from pathlib import Path
from all_wick_scope import modules
from archived_line_rejections import current_sets
from candidate_validation import HERE, get_frame, jobs, market_input, read, digest
from combined_daily_validation import algorithm
from confirmed_return_panel import plan
from december_selection import publish_record
from knowledge_bot.scenario_daily_chop import unresolved_daily_chop
from later_wick_availability import older_repository_history


def measured_groups(raw):
    d,g,m,*_=modules()
    bars=[d.Bar(b["open_time_ms"],b["open"],b["high"],b["low"],b["close"],0) for b in raw]
    atrs=g.atr_series(bars,d.DiscoveryParams().atr_period)
    policy=m.own_geometry_params(d.structure_params(d.DiscoveryParams()))
    wicks=defaultdict(list)
    for i,b in enumerate(bars):
        if atrs[i]:
            wicks[b.low,"L"].append(i)
            wicks[b.high,"H"].append(i)
    reports=[]
    for (q,side),idx in wicks.items():
        if len(idx)<2 or max(idx)-min(idx)<2:continue
        physical=[]
        for i in idx:
            move=g.ordinary_held_departure(bars,i,q,side,policy,atrs)
            if not move:continue
            end=move["known_index"]
            if any(b.low<=q<=b.high for b in bars[i+1:end+1]):
                continue
            physical.append((i,end,move["ordinary_reaction_atr"]))
        if len(physical)<2:continue
        ordinary,_=m._ordinary(dict(events=g.level_events(bars,q,policy,atrs)))
        ordinary_now={(e["index"],e["kind"]) for e in ordinary}
        visits=[]
        for i,end,atr in physical:
            if (i,side) not in ordinary_now:continue
            prefix=bars[:i+1]
            then,_=m._ordinary(dict(events=g.level_events(prefix,q,policy,atrs[:i+1])))
            if not any((e["index"],e["kind"])==(i,side) for e in then): continue
            assert g.ordinary_held_departure(bars[:end+1],i,q,side,policy,atrs[:end+1])["known_index"]==end
            known=raw[i]["close_time_ms"]
            ch=unresolved_daily_chop(raw[:i+1],q,known)
            visits.append(dict(index=i,kind=side,day=raw[i]["open_time"][:10],through=end,confirmed_after=raw[end]["close_time"],
                               departure_ATR=atr,in_daily_chop=ch is not None,episode_known_at_ms=ch["pair_known_at_ms"] if ch else None))
        pairs=[]
        for j,a in enumerate(visits):
            for b in visits[j+1:]:
                if b["index"]<=a["through"]+1:continue
                if any((z.low>q if side=="L" else z.high<q) for z in bars[a["through"]+1:b["index"]]):
                    pairs.append((a,b))
        if not pairs:continue
        first=min(pairs,key=lambda ab:(ab[1]["through"],ab[0]["through"]))
        clear=next((ab for ab in pairs if not ab[0]["in_daily_chop"] and not ab[1]["in_daily_chop"]),None)
        reports.append(dict(price=q,kind=side,first_known_utc=first[1]["confirmed_after"],
            separate_exact_visits=visits,any_pair_both_outside_own_chop=clear is not None,
            first_clean_pair=[x["day"] for x in clear] if clear else None))
    return reports


def main():
    ver={k:algorithm(k)[1] for k in ("trial","remaining","visits","confirmed_returns")}
    quiet=plan("panel",ver)[2]
    all_jobs=jobs()
    labels=defaultdict(list)
    for r in read(HERE/"daily_chart_price_coverage.json")["lines"]:
        labels[r["key"]].append(r)
    refs=defaultdict(set);stats=Counter();band_flags=defaultdict(set);data=[]
    folder=HERE/"two_exact_stops"
    folder.mkdir(exist_ok=True)
    caches={}
    for key,j in sorted(all_jobs.items()):
        raw,at,_,sources=market_input(key);raw=raw[-365:]
        assert raw[-1]["close_time_ms"]==at
        market=key.partition("_")[0]
        file=folder/(market+".json")
        if market not in caches:
            caches[market]=read(file) if file.exists() else {}
        entries=caches[market]
        cfg=dict(method=digest(Path(__file__)),key=key,clock=at,days=len(raw),sources=sources)
        if key in entries and entries[key]["configuration"]==cfg:
            evidence=entries[key]["groups"]
        else:
            evidence=measured_groups(raw)
            entries[key]=dict(configuration=cfg,groups=evidence)
            publish_record(file,entries)
        frame=get_frame(key,[key] if j["shared"] else [])
        assert len(raw)==frame["closed_days"]
        rows={r["price"]:r for r in frame["rows"]}
        sets=current_sets(key,quiet,ver)
        for group in evidence:
            q=group["price"];old=rows.get(q,{})
            working=q in sets["working"]
            matches=[dict(scenario=b["scenario"],split=b["split"],band=b["band"]) for b in labels[key] if b["band"][0]<=q<=b["band"][1]]
            unique=(key.partition("_")[0],q,group["kind"],tuple(v["day"] for v in group["separate_exact_visits"]))
            refs["all"].add(unique)
            if group["any_pair_both_outside_own_chop"]:refs["both_clean"].add(unique)
            stats.update(price_dates=1,already_working=working,public=q in sets["public"],original_raw=old.get("decision") is not None,
                         both_outside_chop=group["any_pair_both_outside_own_chop"],matches_any_blue=bool(matches))
            for b in matches:
                if any(b["band"][0]<=x<=b["band"][1] for x in sets["working"]):continue
                flag=(key,b["scenario"],tuple(b["band"]))
                for split in ("all",b["split"]):
                    band_flags[split+"/any"].add(flag)
                    if group["any_pair_both_outside_own_chop"]:band_flags[split+"/both_outside_chop"].add(flag)
            data.append(dict(key=key,price=q,kind=group["kind"],current_working=working,public=q in sets["public"],
                both_clear=group["any_pair_both_outside_own_chop"],archived_reasons=old.get("reasons"),original_lines=matches))
    wld,at,_,sources=market_input("WLDUSDT_2024-10-30");extra,ref=older_repository_history("WLDUSDT",wld[0]["open_time_ms"])
    observed={}
    for name,bars in (("canonical",wld),("extended",extra+wld)):
        all_groups=measured_groups(bars)
        observed[name]=dict(observed_groups=len(all_groups),author_prices=[g for g in all_groups if g["price"] in (2.145,2.457,2.46)])
    publish_record(HERE/"two_exact_daily_stops.json",dict(study=digest(Path(__file__)),knowledge=digest(HERE.parent/"daily_timeframe/author_rule.json"),
        versions=ver,dates=len(all_jobs),counts=stats,distinct_episodes={k:len(v) for k,v in refs.items()},
        missing_D1_bands={k:len(v) for k,v in band_flags.items()},observations=data,WLD=observed,
        WLD_sources=[ref,*sources],scope="All D1 prices, independent of teacher labels, on the same 403 clocks. Both exact same-side visits have closed, individually qualified at their own cutoffs and reached the existing ordinary ATR threshold before a new intersection. Own daily chop uses the project's closed-D1 detector. This inventory does not make a price eligible by itself or impose a fixed count on author levels."))
    print(stats,{k:len(v) for k,v in band_flags.items()},[(k,[g["price"] for g in z["author_prices"]]) for k,z in observed.items()])


if __name__=="__main__":
    main()
