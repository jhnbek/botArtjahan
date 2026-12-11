"""Paired D1 screen: a previously eligible price and its still-working direct neighbor."""
from collections import Counter, defaultdict
from pathlib import Path
from archived_line_rejections import current_sets
from candidate_validation import HERE, get_frame, jobs, read, digest, public_filter
from combined_daily_validation import algorithm
from confirmed_return_panel import plan
from current_BTC_pair_choices import state
from december_selection import publish_record
from independent_contact_density import market_frame
from later_neighbor_trial import PROXIMITY, too_close
from all_wick_scope import modules
from own_contact_cycles import describe


def own_metrics(bars,price):
    measured=describe(bars,price)
    return dict(days=measured["distinct_contact_days"],departures=len(measured["ordinary_movements"]),
        early=len(measured["early_movements"]),LP1=measured["roles"].get("false_breakout",0),
        LP2=measured["roles"].get("false_breakout_two_bar",0),
        early_intervals=measured["early_movements"])


def better(a,b):
    # The test requires more completed movements before another intersection.
    # It never exchanges fewer contact days or fewer total departures for that advantage.
    return a["early"]>=2 and a["early"]>b["early"] and a["days"]>=b["days"] and a["departures"]>=b["departures"]


def on_date(key,j,sets,folder,versions):
    raw,_,_,_,_,refs=market_frame(key,"panel")
    inputs=get_frame(key,[key] if j["shared"] else [])
    at=raw[-1]["close_time_ms"]
    cfg=dict(method=digest(Path(__file__)),key=key,clock=at,days=len(raw),source=refs,
             native=versions["confirmed_returns"],frame=inputs["version"],working=sorted(sets["working"]))
    cache=folder/(key.partition("_")[0]+".json")
    return raw, inputs, cfg, cache


def compare(raw,frame,sets):
    kept=sets["working"]
    d,_,_,selection,_,_=modules()
    bars=[d.Bar(b["open_time_ms"],b["open"],b["high"],b["low"],b["close"],0) for b in raw[-10:]]
    atr=selection.last_closed_daily_atr(bars)
    fraction=d.DiscoveryParams().min_level_distance_fraction
    candidates=defaultdict(list); studied=0; scores={}; joint_skips=0
    def score(p):
        if p not in scores:scores[p]=own_metrics(raw,p)
        return scores[p]
    for row in frame["rows"]:
        price=row["price"];peer=row["representative"] or row["stronger"]
        if (price in kept or peer not in kept or not row["reasons"] or not set(row["reasons"])<=PROXIMITY
            or abs(price-peer)>=atr):
            continue
        if any(too_close(price,other,atr,fraction) for other in kept-{peer}):
            joint_skips+=1
            continue
        studied+=1
        if better(score(price),score(peer)):
            candidates[peer].append(price)
    wanted={}
    ambiguous={}
    for peer,options in candidates.items():
        best=[p for p in options if all(p==q or better(scores[p],scores[q]) for q in options)]
        if len(best)==1:
            wanted[best[0]]=peer
        else:
            ambiguous[peer]=options
    conflict={p for p in wanted if any(p!=q and too_close(p,q,atr,fraction) for q in wanted)}
    swaps=[dict(challenger=p,previous=q,challenger_evidence=scores[p],previous_evidence=scores[q],gap_ATR=abs(p-q)/atr)
           for p,q in sorted(wanted.items()) if p not in conflict]
    after=(kept-{s["previous"] for s in swaps})|{s["challenger"] for s in swaps}
    assert len(kept)==len(after)
    before_visible=set(public_filter(raw,kept))
    assert before_visible==sets["public"]
    after_public=set(public_filter(raw,after))
    return dict(studied=studied,ATR=atr,other_neighbor_conflicts=joint_skips,competing_same_peer=ambiguous,
                concurrent_replacement_conflicts=sorted(conflict),swaps=swaps,
                working_added=sorted(after-kept),working_removed=sorted(kept-after),
                public_added=sorted(after_public-sets["public"]),public_removed=sorted(sets["public"]-after_public))


def main():
    ver={k:algorithm(k)[1] for k in ("trial","remaining","visits","confirmed_returns")}
    quiet=plan("panel",ver)[2]
    all_jobs=jobs(); labels=defaultdict(list)
    for line in read(HERE/"daily_chart_price_coverage.json")["lines"]:
        labels[line["key"]].append(line)
    explicit=defaultdict(list)
    for row in read(HERE/"current_BTC_pair_choices.json")["rows"]:
        if row["scope"]=="panel" and row["calendar"]=="original" and "confirmed_returns" in row["arms"]:
            explicit[row["key"]].append(row)
    dest=HERE/"surviving_spacing_screen";dest.mkdir(exist_ok=True)
    stats=Counter();metrics=defaultdict(Counter);changed=[];pair_changes=[];cache_by_market={}
    for key,j in sorted(all_jobs.items()):
        market=key.partition("_")[0]
        sets=current_sets(key,quiet,ver)
        raw,frame,cfg,cache=on_date(key,j,sets,dest,ver)
        if market not in cache_by_market:cache_by_market[market]=read(cache) if cache.exists() else {}
        entries=cache_by_market[market]
        if key in entries and entries[key]["configuration"]==cfg:
            rec=entries[key]["result"]
        else:
            rec=compare(raw,frame,sets);entries[key]=dict(configuration=cfg,result=rec)
            publish_record(cache,entries)
        stats.update(dates=1,studied_pairs=rec["studied"],changed_dates=bool(rec["swaps"]),swaps=len(rec["swaps"]),
                     multi_neighbor_price_dates=rec["other_neighbor_conflicts"])
        after={k:(sets[k]-set(rec[k+"_removed"]))|set(rec[k+"_added"]) for k in sets}
        for line in labels[key]:
            lo,hi=line["band"]
            for field in sets:
                was=[q for q in sets[field] if lo<=q<=hi]
                now=[q for q in after[field] if lo<=q<=hi]
                for split in ("all",line["split"]):
                    c=metrics[split+"/"+field]
                    c.update(lines=1,before=bool(was),after=bool(now),gained=bool(now and not was),lost=bool(was and not now))
                if bool(now)!=bool(was):
                    changed.append(dict(key=key,scenario=line["scenario"],split=line["split"],band=line["band"],field=field,before=was,after=now))
        for row in explicit[key]:
            p,q=row["prices"]
            before=state(sets["working"],p,q);now=state(after["working"],p,q)
            assert before==row["arms"]["confirmed_returns"]["working"]
            if before!=now:
                pair_changes.append(dict(key=key,prices=[p,q],pair=row["pair"],before=before,after=now))
    assert metrics["all/working"]["lines"]==833 and metrics["all/working"]["before"]==32
    assert metrics["all/public"]["before"]==24
    publish_record(HERE/"surviving_spacing_screen.json",dict(study=digest(Path(__file__)),versions=ver,stats=stats,
        labels=metrics,chart_changes=changed,explicit_BTC_changes=pair_changes,
        source_register=digest(HERE/"daily_chart_price_coverage.json"),reference=digest(HERE/"confirmed_return_panel_summary_panel.json"),
        scope="Screen from archived spacing-only decisions and currently surviving direct competitors within one author D1 ATR. Both prices are measured using isolated D1 evidence. No new line is added alongside its rival; ambiguous alternatives keep their current representative. The archived eligibility and current final set may come from different versions. Native replays are required before applying a change. Unmarked prices are not negative teacher labels."))
    print(stats,dict(metrics["all/working"]),dict(metrics["test/working"]),len(pair_changes),flush=True)


if __name__=="__main__":
    main()
