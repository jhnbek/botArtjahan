"""Compare real D1 price sets with the observed band of each blue D1 line, without adding a tolerance."""
from collections import Counter, defaultdict
from functools import lru_cache
from statistics import median
from candidate_validation import HERE, jobs, read, digest
from december_selection import algorithm, publish_record
import mirror_visit_validation

def ordered_distance(bands, selected):
    bands,prices=sorted(bands),sorted(set(selected))
    def distance(band,price):
        lo,hi=band
        assert 0<lo<=hi and price>0
        return 100*max(lo-price,price-hi,0)/((lo+hi)/2)
    if not bands or not prices:
        return dict(matches=0,unmatched=len(bands),mean_gap_pct=None,pairs=[])
    if len(bands)<=len(prices):
        short,long=bands,prices
        def pair(i,j):return i,j
    else:
        short,long=prices,bands
        def pair(i,j):return j,i
    @lru_cache(maxsize=None)
    def best(i,j):
        if i==len(short):return 0.,()
        if len(long)-j<len(short)-i:return float("inf"),()
        a,b=pair(i,j)
        next_cost,rest=best(i+1,j+1)
        use=distance(bands[a],prices[b])+next_cost,((a,b),)+rest
        skip=best(i,j+1)
        return min(use,skip)
    total,assignments=best(0,0)
    assert len(assignments)==len(short) and len({b for _,b in assignments})==len(assignments)
    return dict(matches=len(assignments),unmatched=len(bands)-len(assignments),mean_gap_pct=total/len(assignments),
                pairs=[dict(band=bands[i],price=prices[j],gap_pct=distance(bands[i],prices[j])) for i,j in assignments])

def study(scope):
    versions={k:algorithm(k)[1] for k in ("base","trial","visits")}
    grouped=defaultdict(list)
    differences=[]
    seen=Counter()
    for key in sorted(jobs()):
        folder=HERE/("december_"+scope)
        arms={}
        lines=None
        for arm in ("base","trial"):
            path=folder/arm/(key+".json")
            if not path.is_file():continue
            row=read(path);assert row["configuration"]["code"]==versions[arm]
            arms[arm]={a:set(row[a]) for a in ("working","public")}
            labels=[(x["scenario"],x["case_split"],tuple(x["pixel_band"])) for x in row["chart_lines"] if x["timeframe"]=="1D"]
            assert lines is None or labels==lines
            lines=labels
        path=HERE/("mirror_visits_"+scope)/(key+".json")
        if path.is_file():
            row=read(path)
            assert row["configuration"]["algorithm"]==versions["visits"] and row["configuration"]["baseline"]==versions["trial"]
            arms["visits"]={area:(arms["trial"][area]-set(row[area+"_removed"]))|set(row[area+"_added"]) for area in ("working","public")}
        charts=defaultdict(list)
        for scenario,split,band in lines or []:charts[scenario,split].append(band)
        for a,b in (("base","trial"),("trial","visits")):
            if a not in arms or b not in arms:continue
            pair=a+"_to_"+b
            seen[pair]+=1
            for (scenario,split),band_list in charts.items():
                for area in ("working","public"):
                    before=ordered_distance(band_list,arms[a][area])
                    after=ordered_distance(band_list,arms[b][area])
                    rec=dict(key=key,scenario=scenario,split=split,area=area,arm_pair=pair,
                             num_bands=len(band_list),matches=[before["matches"],after["matches"]],
                             mean_gap_pct=[before["mean_gap_pct"],after["mean_gap_pct"]])
                    for view in (split,"all"):
                        grouped[pair+"/"+area+"/"+view].append(rec)
                    if before!=after:
                        differences.append(dict(**rec,before=before["pairs"],after=after["pairs"]))
    summary={}
    for group,entries in grouped.items():
        comparable=[r for r in entries if r["matches"][0]==r["matches"][1] and r["matches"][0]>0]
        all_covered=[r for r in comparable if r["matches"][0]==r["num_bands"]]
        bucket=dict(charts=len(entries),blue_lines=sum(r["num_bands"] for r in entries),same_nonzero_cardinality=len(comparable),
                    cardinality_increased=sum(r["matches"][1]>r["matches"][0] for r in entries),
                    cardinality_decreased=sum(r["matches"][1]<r["matches"][0] for r in entries),
                    no_prices_both=sum(r["matches"]==[0,0] for r in entries))
        for name,subset in (("paired_cardinality",comparable),("all_visible_targets_paired",all_covered)):
            scores=[r["mean_gap_pct"] for r in subset];eps=1e-12
            bucket[name]=dict(charts=len(scores),closer=sum(y<x-eps for x,y in scores),further=sum(y>x+eps for x,y in scores),
                unchanged=sum(abs(y-x)<=eps for x,y in scores),
                median_per_chart_gap_pct=[median(s[i] for s in scores) for i in (0,1)] if scores else [],
                mean_per_chart_gap_pct=[sum(s[i] for s in scores)/len(scores) for i in (0,1)] if scores else [])
        summary[group]=bucket
    result=dict(scope=scope,paired_dates=seen,candidate_versions=versions,metrics=summary,changed_assignments=differences,
        definition="Each observed D1 chart line is an interval. Match separate selected prices to distinct intervals in vertical price order, maximizing the number of assignments and then minimizing total distance to the band. Each distance is the price gap to the nearest band edge divided by its center, in percent. Report one mean per chart; compare changes on the same number of matched lines. The labels come from historical charts and can include retrospectively drawn prices.",
        study=digest(HERE/"chart_distance_review.py"))
    publish_record(HERE/("chart_distance_"+scope+".json"),result)
    print(scope,dict(seen),len(differences),"changed chart assignments",flush=True)

if __name__=="__main__":
    for scope in ("panel","full"):study(scope)
