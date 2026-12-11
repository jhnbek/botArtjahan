"""Aggregate independent labels across the original 404 examples after a real D1 replay of each date."""
import argparse
from collections import Counter,defaultdict
from candidate_validation import HERE,read,jobs
from december_selection import publish_record,algorithm
from mirror_visit_validation import run


def study_keys():
    universe=sorted(jobs())
    candidates=read(HERE/"mirror_admission_transfer.json")["possible"]
    exact=read(HERE/"exact_wick_transfer.json")["matches"]
    by_market=defaultdict(list)
    for k in universe:by_market[k.split("_")[0]].append(k)
    scheduled=set(exact)
    for keys in by_market.values():
        scheduled.add(keys[0])
        scheduled.add(min(keys,key=lambda k:(-len(candidates.get(k,[])),k)))
    scheduled.update(k for k in universe if k.startswith("ADAUSDT_"))
    sequence=sorted(scheduled)+sorted(set(universe)-scheduled)
    return sequence,sorted(scheduled)


def summarize(scope):
    sequence,first=study_keys()
    folder=HERE/("mirror_visits_"+scope)
    latest=algorithm("visits")[1]
    measured=[]
    changed=[]
    differences=[]
    metrics=defaultdict(Counter)
    strength_proofs=Counter()
    for key in sequence:
        path=folder/(key+".json")
        if not path.is_file():continue
        row=read(path)
        assert row["configuration"]["algorithm"]==latest
        measured.append(key)
        market=key.split("_")[0]
        if row["working_added"] or row["working_removed"] or row["public_added"] or row["public_removed"]:
            changed.append(dict(key=key,**{k:row[k] for k in ("working_added","working_removed","public_added","public_removed")}))
        strength_proofs.update(e["feature"] for e in row["evidence"])
        for line in row["chart_lines"]:
            identity=(key,line["scenario"],line["timeframe"],line["case_split"])
            for scope_name in ("all", "development_markets" if market in ("ADAUSDT","WLDUSDT") else "other_markets"):
                for split in (line["case_split"],"all"):
                    for tf in ([line["timeframe"],"entry_reference"] if line["matches_reference_entry_level"] else [line["timeframe"]]):
                        count=metrics[scope_name+"/"+split+"/"+tf]
                        count["lines"]+=1
                        for kind in ("selected","public"):
                            before,after=line[kind],line["trial_"+kind]
                            count[kind+"_baseline"]+=before;count[kind+"_candidate"]+=after
                            count[kind+"_gained"]+=after and not before;count[kind+"_lost"]+=before and not after
            if line["selected"]!=line["trial_selected"] or line["public"]!=line["trial_public"]:
                differences.append(dict(key=key,scenario=line["scenario"],timeframe=line["timeframe"],split=line["case_split"],
                    prices=line["pixel_band"],selected=[line["selected"],line["trial_selected"]],public=[line["public"],line["trial_public"]]))
    result=dict(scope=scope,universe=len(sequence),completed=len(measured),first_pass_keys=first,first_pass_complete=set(first)<=set(measured),
                complete=len(measured)==len(sequence),pending=[k for k in sequence if k not in measured],
                normalized_raw_origin_receipts=strength_proofs,changed_selections=changed,chart_changes=differences,original_chart_measurements=metrics,
                scope_note="The development markets for this increment are WLD and ADA. Earlier LDO/PEPE corrections occur in both arms. Multiple market dates, diagram lines and entry reference tags may share a price and are never counted as independent trades.")
    publish_record(HERE/("mirror_panel_review_"+scope+".json"),result)
    return result


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--scope",choices=["panel","full"],default="panel")
    p.add_argument("--run",choices=["first","all"])
    args=p.parse_args()
    sequence,first=study_keys()
    if args.run:
        for i,k in enumerate(sequence if args.run=="all" else first,1):
            result=run(k,args.scope)
            if i%20==0:print(i,result,flush=True)
    view=summarize(args.scope)
    print(view["completed"],"of",view["universe"],"changed",len(view["changed_selections"]),flush=True)
