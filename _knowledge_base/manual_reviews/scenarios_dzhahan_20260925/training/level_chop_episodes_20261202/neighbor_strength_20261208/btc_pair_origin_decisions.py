"""Count genuine head-to-head BTC decisions, keeping missing candidates separate from lost comparisons."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from candidate_validation import HERE, read, digest, market_input
from combined_daily_validation import algorithm
from current_BTC_pair_choices import PRICE_PREFS
from december_selection import publish_record
from snapshot_runtime_check import cached_geometry
from final_peer_replay import raw_identity

ORDER=("BTCUSDT_2026-01-14","BTCUSDT_2026-04-19","BTCUSDT_2025-12-04")
PEER=("same_area_qualified_origin","too_close_to_stronger_level","nearby_stronger_level_within_snapshot_author_ATR","same_area_more_independent_departures")


def fetch(key, targets, arm, allow_native):
    fn,version,_=algorithm(arm)
    reference=HERE/"current_BTC_pair_choices.json"
    old=HERE/"december_panel"/"trial"/(key+".json")
    native=HERE/"confirmed_returns_panel"/(key+".json")
    expected=read(native) if native.exists() else None
    raw,at,_,sources=market_input(key)
    bars=raw[-365:]
    folder=HERE/"BTC_pair_origins"
    folder.mkdir(exist_ok=True)
    file=folder/(key+".json")
    cfg=dict(algorithm=version,method=digest(Path(__file__)),scope="panel",key=key,
             target_prices=sorted(targets),at=at,days=len(bars),sources=sources)
    if file.exists() and read(file)["configuration"]==cfg:
        return read(file)
    if not allow_native:
        return None
    with cached_geometry(fn):
        snap=fn(bars,at)
    assert snap["closed_D1_count"]==len(bars) and snap["as_of_ms"]==at and snap["no_teacher_inputs"]
    rows={r["price"]:r for r in snap["selection_audit"]}
    working={q for q,r in rows.items() if r["decision"]=="kept"}
    public={r["price"] for r in snap["levels"]}
    raw_sum=raw_identity(snap["selection_audit"])
    if expected:
        assert expected["configuration"]["algorithm"]==version and expected["configuration"]["sources"]==sources
        assert expected["configuration"]["clock"]==at and expected["configuration"]["days"]==len(bars)
        assert sorted(working)==expected["working"] and sorted(public)==expected["public"] and raw_sum==expected["raw_sha256"]
    else:
        mirror=read(HERE/"mirror_visits_panel"/(key+".json"))
        baseline=read(old)
        assert mirror["configuration"]["clock"]==at and mirror["same_original_raw_identities"]
        for field,out in (("working",working),("public",public)):
            assert out==set(baseline[field]).difference(mirror[field+"_removed"]).union(mirror[field+"_added"])
        assert raw_sum==baseline["complete_raw_identities_sha256"]
    details={}
    stack=list(targets)
    while stack:
        quote=stack.pop()
        if quote in details: continue
        r=rows.get(quote)
        if r is None:
            details[quote]=dict(raw=False)
            continue
        own=r["independent_strength"]
        pointer=r.get("representative_price") or r.get("stronger_price")
        details[quote]=dict(raw=True,origin=r["bsu_time"][:10],decision=r["decision"],reasons=r["reasons"],
            final_public=quote in public,compared_to=pointer,
            own_score=own["score"],ordinary_days=len({e["index"] for e in own["touch_entry_evidence"]["ordinary_contacts"]}),
            confirmed_reactions=len(own["reaction_episodes"]),own_turn=own["confirmed_inflection"])
        if pointer is not None and pointer not in details: stack.append(pointer)
    result=dict(configuration=cfg,raw_sha256=raw_sum,working=sorted(working),public=sorted(public),details=details,
                normal_receipt=digest(native) if expected else None)
    publish_record(file,result)
    return read(file)


def summarize(allow_native,deadline):
    reg=read(HERE/"current_BTC_pair_choices.json")
    source=read(PRICE_PREFS)
    assert reg["source_preferences_sha256"]==digest(PRICE_PREFS)
    prefs={p["id"]:p for p in source["preferences"] if p["strict_pairwise_training_eligible"] and p["status"]=="explicit"}
    by_key=defaultdict(list)
    for r in reg["rows"]:
        if r["scope"]=="panel" and r["calendar"]=="original" and "confirmed_returns" in r["arms"]:
            by_key[r["key"]].append(r)
    totals=Counter()
    categories=defaultdict(Counter)
    samples=[];pending=[]
    for key in sorted(by_key,key=lambda k:(ORDER.index(k) if k in ORDER else len(ORDER),k)):
        rows=by_key[key]
        targets={q for r in rows for q in r["prices"]}
        allowed=allow_native and (deadline is None or datetime.now(timezone.utc).timestamp()<deadline)
        result=fetch(key,targets,"confirmed_returns",allowed)
        if result is None:
            pending.append(key)
            continue
        print(key,"native",len(rows),flush=True)
        for r in rows:
            p,q=r["prices"]
            good,other=(result["details"][str(x)] for x in (p,q))
            pref=prefs[r["pair"]]
            origins=[pref[side]["observed_OHLC_identity"]["bar_open_UTC"][:10] for side in ("preferred","disfavored")]
            raw_stage=("both_raw" if good["raw"] and other["raw"] else "preferred_raw_only" if good["raw"]
                       else "other_raw_only" if other["raw"] else "neither_raw")
            both_identical=all(z.get("origin")==date for z,date in zip((good,other),origins))
            compare=any(z.get("compared_to")==opposite and bool(z.get("reasons")) and all(reas in PEER for reas in z["reasons"])
                        for z,opposite in ((good,q),(other,p)))
            action=r["arms"]["confirmed_returns"]["working"]
            assert (p in result["working"])==(action in ("preferred_only","both")) and (q in result["working"])==(action in ("other_only","both"))
            totals.update(observations=1,both_actual_origin_days=both_identical,direct_comparisons=compare)
            categories[raw_stage][action]+=1
            if both_identical: categories["both_exact_source_days"][action]+=1
            if compare: categories["direct_competitor"][action]+=1
            samples.append(dict(key=key,pair=r["pair"],prices=[p,q],source_days=origins,raw_status=raw_stage,
                            outcome=action,both_source_days=both_identical,direct_competitor=compare,native_details=[good,other]))
        export(totals,categories,samples,[k for k in by_key if k not in {z["key"] for z in samples}],by_key)
    export(totals,categories,samples,pending,by_key)
    print(dict(totals),dict(categories),"pending",len(pending),flush=True)


def export(totals,categories,rows,pending,universe):
    publish_record(HERE/"BTC_pair_origin_decisions.json",dict(study=digest(Path(__file__)),source=digest(PRICE_PREFS),
        eligible_clocks=len(universe),completed_clocks=len({r["key"] for r in rows}),pending=sorted(set(pending)),counts=totals,
        categories=categories,rows=rows,scope="One original 365-D1 selector replay per clock. Exact price, exact author-identified bar date, a direct edge to the reviewed rival and final selection are recorded independently. An edge to a third price is not a direct choice between the two author-labelled prices. Repeated dates are not independent forecasts."))


if __name__=="__main__":
    p=ArgumentParser()
    p.add_argument("--run",action="store_true")
    p.add_argument("--deadline",type=int)
    args=p.parse_args()
    summarize(args.run,args.deadline)
