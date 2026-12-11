"""Count distinct, completed own daily departures for all archived eligible and reaction-only origins."""
from collections import Counter, defaultdict
from pathlib import Path
from all_wick_scope import modules
from archived_line_rejections import current_sets
from candidate_validation import HERE, TRAIN, get_frame, jobs, market_input, read, digest
from combined_daily_validation import algorithm
from confirmed_return_panel import plan
from december_selection import publish_record


def distinct_pairs(bars, price, moves):
    pairs=[]
    for earlier in moves:
        for later in moves:
            if later["index"] <= earlier["known"]+1:
                continue
            if not any(b.low > price or b.high < price for b in bars[earlier["known"]+1:later["index"]]):
                continue
            pairs.append((earlier,later))
    return pairs


def reactions(bars, dates, atrs, geometry, params, raw):
    price=raw["price"]
    motions=[]
    for day,kind,_ in raw["touches"]:
        index=dates[day]
        if not atrs[index]:
            continue
        physical=geometry.ordinary_held_departure(bars,index,price,kind,params,atrs)
        if not physical:
            continue
        end=physical["known_index"]
        assert index<=end<len(bars)
        revisit=next((k for k in range(index+1,end+1) if bars[k].low<=price<=bars[k].high),None)
        motions.append(dict(day=day,index=index,kind=kind,known=end,known_day=geometry.time_of(bars[end])[:10],
                            atr=physical["ordinary_reaction_atr"],uninterrupted=revisit is None))
    pairs=distinct_pairs(bars,price,motions)
    early=[p for p in pairs if all(m["uninterrupted"] for m in p)]
    variable=dict(two=bool(pairs),before_next_intersection=bool(early),
                  includes_origin=any(any(m["day"]==raw["origin"] for m in p) for p in pairs),
                  other_days_only=any(all(m["day"]!=raw["origin"] for m in p) for p in pairs),
                  opposite_contacts=any(a["kind"]!=b["kind"] for a,b in pairs),
                  equal_side=any(a["kind"]==b["kind"] for a,b in pairs))
    return variable,motions


def main():
    source=HERE/"archived_line_rejections.json"
    geom=read(HERE/"daily_chart_price_coverage.json")
    versions={k:algorithm(k)[1] for k in ("trial","remaining","visits","confirmed_returns")}
    quiet=plan("panel",versions)[2]
    all_jobs=jobs()
    by_key=defaultdict(list)
    for row in geom["lines"]:
        by_key[row["key"]].append(row)
    stats,line_counts=defaultdict(Counter),defaultdict(Counter)
    identities=defaultdict(set)
    observations=[]
    d,g,m,*_=modules()
    params=m.own_geometry_params(d.structure_params(d.DiscoveryParams()))
    for key,job in sorted(all_jobs.items()):
        raw,clock,_,refs=market_input(key)
        raw=raw[-365:]
        frame=get_frame(key,[key] if job["shared"] else [])
        assert frame["closed_days"]==len(raw) and frame["job"]["source_sha256"]==refs[0]["sha256"]
        assert raw[-1]["close_time_ms"]==clock
        bars=[d.Bar(b["open_time_ms"],b["open"],b["high"],b["low"],b["close"],0) for b in raw]
        dates={b["open_time"][:10]:i for i,b in enumerate(raw)}
        atrs=g.atr_series(bars,params.atr_period)
        current=current_sets(key,quiet,versions)["working"]
        qs={}
        for r in frame["rows"]:
            if r["decision"]=="kept": family="archived_working"
            elif r["reasons"]==["no_fast_strong_reaction"]: family="archived_only_missing_qualifying_reaction"
            else: continue
            q=r["price"]
            flags,visits=reactions(bars,dates,atrs,g,params,r)
            qs[q]=(family,flags)
            c=stats[family];c["price_dates"]+=1
            ident=(key.partition("_")[0],q,r["origin"])
            identities[family+"/all"].add(ident)
            present=q in current
            for name,flag in flags.items():
                c[name]+=flag
                if flag: identities[family+"/"+name].add(ident)
            if flags["two"]:
                matches=[dict(scenario=b["scenario"],split=b["split"],band=b["band"]) for b in by_key[key] if b["band"][0]<=q<=b["band"][1]]
                c["two_current_working"]+=present
                c["two_inside_chart_band"]+=bool(matches)
                if family=="archived_only_missing_qualifying_reaction":
                    observations.append(dict(key=key,price=q,origin=r["origin"],current_working=present,
                        flags=flags,qualified_daily_contacts=r["touches"],measured_departures=visits,matched_labels=matches))
        for band in by_key[key]:
            lo,hi=band["band"]
            choices=[(q,flags) for q,(family,flags) in qs.items() if lo<=q<=hi and family=="archived_only_missing_qualifying_reaction"]
            existing=any(lo<=q<=hi for q in current)
            for split in ("all",band["split"]):
                c=line_counts[split];c["original_lines"]+=1;c["current_working"]+=existing
                if existing or not choices:continue
                c["missing_with_candidate"]+=1
                for field in choices[0][1]:
                    c[field]+=any(flags[field] for _,flags in choices)
    assert line_counts["all"]["original_lines"]==833 and line_counts["all"]["current_working"]==32
    assert line_counts["all"]["missing_with_candidate"]==read(source)["counts"]["all"]["contains_only_missing_qualifying_reaction"]
    root=next(p for p in HERE.parents if (p/"knowledge_bot").is_dir())
    files=[root/"knowledge/catalog/lectures/90ff67dbf55436255b8fbf6f9e5ad1006f6b1690da7e53d296db3ea14ab2a8fd/source_unit-0001.md",
           TRAIN/"mirror_native_integration_20261023/author_independent_foundations.json",
           TRAIN/"author_88560_group_20261124/source_preferences_v46.json"]
    publish_record(HERE/"archived_group_departures.json",dict(clocks=len(all_jobs),algorithm=versions,study=digest(Path(__file__)),
        origin_audit=digest(source),knowledge=[dict(file=f.relative_to(root).as_posix(),sha256=digest(f)) for f in files],
        threshold_ATR=params.strong_reaction_atr,day_window=params.reaction_bars,price_date_counts=stats,
        unique_market_price_origins={k:len(v) for k,v in identities.items()},represented_D1_bands=line_counts,
        rejected_with_two_departures=observations,
        scope="For every archived working price and every raw quote rejected solely by the fast-reaction filter, evaluate each already qualified D1 touch at its own price, with the supplied author ATR. Two non-overlapping intervals include a whole separate daily bar away from the quote. The stricter diagnostic requires the stock ordinary move to complete before any subsequent intersection. These statistics are not a change to the native filter or a new definition of chop. Quotes outside the drawn chart bands are unlabeled."))
    print({k:dict(c) for k,c in stats.items()},dict(line_counts["all"]),dict(line_counts["test"]),flush=True)


if __name__=="__main__":
    main()
