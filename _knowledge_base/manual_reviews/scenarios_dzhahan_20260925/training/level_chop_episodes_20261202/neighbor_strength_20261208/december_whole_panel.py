"""Count every original chart line on the current D1 selector and identify repeated source prices."""
import argparse
from collections import Counter, defaultdict
from candidate_validation import HERE,jobs,read
from december_selection import algorithm,run,publish_record


def changed_lines(key,source,trial):
    result=[]
    assert len(source["chart_lines"])==len(trial["chart_lines"])
    for a,b in zip(source["chart_lines"],trial["chart_lines"]):
        assert (a["scenario"],a["timeframe"],a["pixel_band"])==(b["scenario"],b["timeframe"],b["pixel_band"])
        if a["selected"]!=b["selected"] or a["public"]!=b["public"]:
            lo,hi=a["pixel_band"]
            prices={p for side in ("working","public") for p in (set(source[side])^set(trial[side])) if lo<=p<=hi}
            result.append(dict(key=key,scenario=a["scenario"],tf=a["timeframe"],split=a["case_split"],band=[lo,hi],
                prices=sorted(prices),working=[a["selected"],b["selected"]],visible=[a["public"],b["public"]]))
    return result


def summarize(complete_missing):
    scope="panel"
    universe=sorted(jobs())
    physical=set(read(HERE/"physical_panel_summary.json")["possible"])
    counts=Counter()
    bands=defaultdict(Counter)
    changes=[]
    missing=[]
    desired={arm:algorithm(arm)[1] for arm in ("base","trial")}
    for i,key in enumerate(universe,1):
        inputs={arm:HERE/"december_panel"/arm/(key+".json") for arm in ("base","trial")}
        if key in physical:
            needed=("base","trial")
        else:
            # Either normal selection is exact for this cohort, because both feature predicates are false.
            needed=("base",) if inputs["base"].is_file() else ("trial",)
        if complete_missing:
            for arm in needed:
                if not inputs[arm].is_file():
                    run((key,scope,arm))
        if not all(inputs[arm].is_file() for arm in needed):
            missing.append(key)
            continue
        arms={arm:read(path) for arm,path in inputs.items() if path.is_file()}
        for arm,r in arms.items():
            assert r["configuration"]["code"]==desired[arm] and r["configuration"]["key"]==key
        if key not in physical and len(arms)==2:
            assert arms["base"]["working"]==arms["trial"]["working"] and arms["base"]["public"]==arms["trial"]["public"]
        counts["two_normal_snapshots" if len(arms)==2 else "one_normal_snapshot_plus_inactive_feature_proof"]+=1
        a=arms["base"] if "base" in arms else arms["trial"]
        b=arms.get("trial",a)
        changes.extend(changed_lines(key,a,b))
        counts["working_changed_dates"]+=a["working"]!=b["working"]
        counts["visible_changed_dates"]+=a["public"]!=b["public"]
        for old,new in zip(a["chart_lines"],b["chart_lines"]):
            for split in (old["case_split"],"all"):
                for group in ([old["timeframe"],"entry_reference"] if old["matches_reference_entry_level"] else [old["timeframe"]]):
                    value=bands[split+"/"+group]
                    value["lines"]+=1
                    for selection in ("selected","public"):
                        value[selection+"_original"]+=old[selection]
                        value[selection+"_trial"]+=new[selection]
                        value[selection+"_gains"]+=new[selection] and not old[selection]
                        value[selection+"_losses"]+=old[selection] and not new[selection]
        if complete_missing and i%50==0:print(i,key,flush=True)
    total=len(universe)-len(missing)
    if not missing:
        assert bands["all/1D"]["lines"]==833 and bands["all/1H"]["lines"]==427
    result=dict(
                source_dates=len(universe),completed_dates=total,pending=missing,counts=counts,metrics=bands,
                changed_chart_lines=changes,changed_market_prices=sorted({(c["key"].split("_")[0],p) for c in changes for p in c["prices"]}),
                baseline_and_proposal=desired,scope="Original 404 chart scenarios and 403 dated D1 snapshots. Chart-band gains from the same exact market price count once in the distinct-price list. Where a physical prerequisite is absent, the new branches cannot change the baseline.")
    publish_record(HERE/"december_whole_panel.json",result)
    print(total,"of",len(universe),len(changes),"changed chart lines",flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--complete",action="store_true")
    summarize(p.parse_args().complete)
