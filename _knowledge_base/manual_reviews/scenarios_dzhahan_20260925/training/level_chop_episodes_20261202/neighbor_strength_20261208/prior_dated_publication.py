"""Verify earlier raw discovery and actual publication before later foreign D1 contacts."""
from collections import defaultdict, Counter
from candidate_validation import HERE, market_input, read, digest
from december_selection import algorithm, publish_record
from snapshot_runtime_check import cached_geometry


def plan():
    groups=defaultdict(set)
    refs=defaultdict(set)
    for row in read(HERE/"prior_daily_level_evidence.json")["rows"]:
        market=row["key"].partition("_")[0]
        original,_,_,_=market_input(row["key"])
        for comparison in row["disputed"]:
            if not comparison["setup_known_before_bar"]:
                continue
            day=market+"_"+comparison["disputed_bar"]
            for start in {original[-365:][0]["open_time"][:10],"rolling_365"}:
                groups[day,start].add(row["price"])
                refs[day,start].add(row["key"])
    return groups,refs


def run():
    fn,code,_=algorithm("trial")
    study=digest(HERE/"prior_dated_publication.py")
    groups,parents=plan()
    directory=HERE/"prior_day_publications"
    directory.mkdir(exist_ok=True)
    records=[]
    for (key,start),prices in sorted(groups.items(),key=lambda item:(item[0][1]=="rolling_365",item[0])):
        raw,at,_,sources=market_input(key)
        bars=raw[-365:] if start=="rolling_365" else [b for b in raw if b["open_time"][:10]>=start]
        assert bars and bars[-1]["close_time_ms"]==at
        if start!="rolling_365":assert bars[0]["open_time"][:10]==start
        for parent in parents[key,start]:
            later,_,_,later_sources=market_input(parent)
            assert sources==later_sources and [b for b in later if b["close_time_ms"]<=at]==raw
            if start!="rolling_365":
                assert [b for b in later[-365:] if b["close_time_ms"]<=at]==bars
        config=dict(key=key,start=start,first_D1=bars[0]["open_time"][:10],closed_days=len(bars),at=at,study=study,
            runtime=digest(HERE/"snapshot_runtime_check.py"),code=code,sources=sources,quotes=sorted(prices))
        file=directory/(key+"_"+start+".json")
        # The earlier scheduler checked only the first qualifying disputed bar.
        # Its calculation and exact input window are identical on common jobs.
        if file.is_file():
            observed=read(file)
            existing=observed["configuration"]
            if existing["study"] in (study,"e9fb3d606d119bfe349ed8d90ce76ab5b1f06cf56357a39dfa1e6ff01af67014") and dict(existing,study=study)==config:
                records.append(observed)
                continue
        with cached_geometry(fn):snapshot=fn(bars,at)
        assert snapshot["no_teacher_inputs"] and snapshot["closed_D1_count"]==len(bars) and snapshot["as_of_ms"]==at
        rows={r["price"]:r for r in snapshot["selection_audit"]}
        working={p for p,v in rows.items() if v["decision"]=="kept"}
        public={r["price"] for r in snapshot["levels"]}
        assert public<=working
        verdicts=[]
        for price in sorted(prices):
            row=rows.get(price)
            verdicts.append(dict(price=price,raw=row is not None,working=price in working,published=price in public,
                origin=row["bsu_time"][:10] if row else None,reasons=row["reasons"] if row else [],
                direct_competitor=(row.get("stronger_price") or row.get("representative_price")) if row else None))
        record=dict(configuration=config,source_charts=sorted(parents[key,start]),verdicts=verdicts)
        records.append(record)
        publish_record(file,record)
        print(key,start,len(bars),[(r["price"],r["raw"],r["working"]) for r in verdicts],flush=True)
    counts=defaultdict(Counter)
    for record in records:
        name="rolling_365" if record["configuration"]["start"]=="rolling_365" else "same_historical_prefix"
        counts[name]["dates_and_input_windows"]+=1
        for r in record["verdicts"]:
            counts[name]["price_observations"]+=1
            for key in ("raw","working","published"):counts[name][key]+=r[key]
    publish_record(HERE/"prior_dated_publication.json",dict(counts=counts,records=records,
        prerequisite=digest(HERE/"prior_daily_level_evidence.json"),schedule_source=study,
        scope="Real D1 discovery at the open of the disputed bar, before seeing that bar. Compare the earlier prefix of the later study window and the 365 actual bars preceding that time. The reviewed quote is looked up only after complete discovery. Counts refer to distinct quote/date/windows; several later chart labels can share the same earlier test."))


if __name__=="__main__":
    run()
