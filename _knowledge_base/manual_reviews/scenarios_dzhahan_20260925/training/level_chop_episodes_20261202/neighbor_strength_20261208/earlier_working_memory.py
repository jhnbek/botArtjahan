"""Check whether missing drawn D1 levels had actually been found on any strictly earlier archived clock."""
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median
from archived_line_rejections import current_sets
from candidate_validation import HERE, jobs, read, digest
from combined_daily_validation import algorithm
from confirmed_return_panel import plan
from december_selection import publish_record

DAY=86_400_000


def main():
    source=HERE/"daily_chart_price_coverage.json"
    baseline=HERE/"confirmed_return_panel_summary_panel.json"
    direct=read(baseline)
    assert direct["covered"]==direct["original_dates"] and not direct["pending_expected_native"]
    versions={k:algorithm(k)[1] for k in ("trial","remaining","visits","confirmed_returns")}
    quiet=plan("panel",versions)[2]
    all_jobs=jobs()
    by_key=defaultdict(list)
    for line in read(source)["lines"]:
        by_key[line["key"]].append(line)
    scored=read(HERE/"dated_author_accuracy.json")
    targets=defaultdict(list)
    for r in scored["as_of_by_scope"]["panel"]["controls"]:
        targets[r["key"]].append(dict(scenario=r["scenario"],price=r["price"],origin_status=("closed" if r["originating_D1_closed_at_chart"] else "later")))
    reference=read(HERE/"current_working_reference.json")
    for review in scored["exact_price_reviews"]:
        for entry in reference["lines"]:
            if entry["tf"]=="1D" and entry["scenario"] in review["scenarios"]:
                key=entry["market"]+"_"+entry["snapshot"][:10]
                targets[key].append(dict(scenario=entry["scenario"],price=review["confirmed_price"],origin_status=review["origin_certainty"]))
    teacher_clock_audit=[]
    count=defaultdict(Counter)
    changes=[]
    inventories=[]
    for symbol in sorted({k.partition("_")[0] for k in all_jobs}):
        prior={k:defaultdict(list) for k in ("working","public")}
        last_sets=None
        last_at=None
        for key in sorted(k for k in all_jobs if k.startswith(symbol+"_")):
            at=all_jobs[key]["job"]["at"]
            assert last_at is None or last_at<at
            sets=current_sets(key,quiet,versions)
            assert sets["public"]<=sets["working"]
            prev={k:set(prior[k])-s for k,s in sets.items()}
            inventories.append(dict(key=key,available_previous_date=last_at,
                working_added_if_all_earlier=len(prev["working"]),public_added_if_all_earlier=len(prev["public"]),
                working_added_if_previous=len(last_sets["working"]-sets["working"]) if last_sets else 0,
                public_added_if_previous=len(last_sets["public"]-sets["public"]) if last_sets else 0,
                working=len(sets["working"]),public=len(sets["public"])))
            for subject in targets.get(key,[]):
                price=subject["price"]
                teacher_clock_audit.append(dict(key=key,**subject,current={f:price in prices for f,prices in sets.items()},
                    strictly_earlier={f:dict(count=len(prior[f].get(price,[])),clocks_utc_ms=list(prior[f].get(price,[]))) for f in sets}))
            for line in by_key[key]:
                lo,hi=line["band"]
                for field in ("working","public"):
                    current=any(lo<=q<=hi for q in sets[field])
                    earlier=sorted(q for q in prior[field] if lo<=q<=hi)
                    last_visits=last_sets[field] if last_sets is not None else set()
                    one_back=[q for q in earlier if q in last_visits]
                    history={q:dict(first_utc_ms=prior[field][q][0],last_utc_ms=prior[field][q][-1],
                             distinct_cutoffs=len(prior[field][q]),days_since_last=(at-prior[field][q][-1])//DAY)
                             for q in earlier}
                    recent=min((o["days_since_last"] for o in history.values()),default=None)
                    for split in ("all",line["split"],symbol):
                        c=count[split+"/"+field]
                        c["bands"]+=1;c["currently_present"]+=current
                        c["with_earlier_snapshot"]+=last_at is not None
                        c["appeared_earlier"]+=bool(earlier)
                        c["currently_missing_seen_earlier"]+=not current and bool(earlier)
                        c["currently_missing_in_previous_snapshot"]+=not current and bool(one_back)
                        c["earlier_on_multiple_snapshots"]+=not current and any(q["distinct_cutoffs"]>1 for q in history.values())
                    if earlier and not current:
                        changes.append(dict(key=key,scenario=line["scenario"],split=line["split"],field=field,band=[lo,hi],
                            archived_origin_stage=line["stage"],eligible_prior_quotes=history,found_at_preceding_cutoff=one_back,
                            minimum_days_since_last=recent))
            for field,quotes in sets.items():
                for q in quotes:
                    prior[field][q].append(at)
            last_at,last_sets=at,sets
    for split in ("all","train","validation","test"):
        for field in ("working","public"):
            c=count[split+"/"+field];ref=direct["original_chart_comparisons"][split+"/1D/"+field]
            assert c["bands"]==ref["lines"] and c["currently_present"]==ref["new_matches"]
    summary={}
    for col in ("working_added_if_all_earlier","public_added_if_all_earlier","working_added_if_previous","public_added_if_previous"):
        data=[v[col] for v in inventories if v["available_previous_date"]]
        summary[col]=dict(eligible_dates=len(data),total=sum(data),median=median(data),maximum=max(data))
    publish_record(HERE/"earlier_working_memory.json",dict(verified_panel_sha256=digest(baseline),chart_source_sha256=digest(source),
        study=digest(Path(__file__)),clocks=len(all_jobs),markets=len({k.partition("_")[0] for k in all_jobs}),
        counts=count,extra_prices_if_automatically_kept=summary,missing_lines_seen_on_earlier_dates=changes,
        per_date_inventory=inventories,explicit_author_prices=teacher_clock_audit,
        exact_reference_sha256=digest(HERE/"current_working_reference.json"),scope="Only earlier archived dated snapshots of this same market count. Current membership is always computed before appending today's prices. The archive is sparse. This measures a causal upper bound, not a rule to retain every earlier level. Price matching uses original drawings, without selecting proposals from them."))
    print(count["all/working"],count["all/public"],summary,flush=True)


if __name__=="__main__":
    main()
