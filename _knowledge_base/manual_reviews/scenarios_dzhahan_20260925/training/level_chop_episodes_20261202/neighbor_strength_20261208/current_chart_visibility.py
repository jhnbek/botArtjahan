"""Count distinct drawn lines and distinct published quotes inside each aligned original D1 chart."""
from bisect import bisect_left
from collections import Counter, defaultdict
from pathlib import Path
import json
from archived_line_rejections import current_sets
from candidate_validation import HERE, TRAIN, read, digest, jobs
from chart_reading_uncertainty import expanded
from combined_daily_validation import algorithm
from confirmed_return_panel import plan
from december_selection import publish_record
from knowledge_bot.scenario_market_match import price_at_y


def covered(bands, selected):
    # For interval-point matching, replace any later choice for the earliest
    # closing interval with its lowest available point; later intervals retain their choices.
    available=sorted(set(selected))
    matched=[]
    for lo,hi in sorted(bands,key=lambda pair:(pair[1],pair[0])):
        at=bisect_left(available,lo)
        if at<len(available) and available[at]<=hi:
            matched.append(available.pop(at))
    return sorted(matched)


def main():
    ver={k:algorithm(k)[1] for k in ("base","trial","remaining","visits","confirmed_returns")}
    quiet=plan("panel",ver)[2]
    physically_possible=set(read(HERE/"physical_panel_summary.json")["possible"])
    exact=read(HERE/"current_working_reference.json")
    axis_file=TRAIN/"market_daily_alignment.jsonl"
    calibration_file=HERE.parent/"independent_level_checks_20261204"/"axis_check.json"
    with axis_file.open(encoding="utf-8-sig") as file:
        axes={r["scenario_id"]:r for r in map(json.loads,file) if r["accepted"]}
    calibration=read(calibration_file)
    scores={r["scenario"]:r["scores"]["original"] for r in calibration["charts"] if r["tf"]=="1D"}
    models={r["scenario"]:r for r in calibration["calibrations"] if r["tf"]=="1D"}
    bands=defaultdict(list)
    for row in exact["lines"]:
        if row["tf"]=="1D" and row.get("pixel_band"):
            bands[row["scenario"]].append(row)
    summary=defaultdict(Counter)
    changes=[]
    for key,j in sorted(jobs().items()):
        path=HERE/"december_panel"/"trial"/(key+".json")
        mid=read(path)
        assert mid["configuration"]["code"]==ver["trial"]
        base_path=HERE/"december_panel"/"base"/(key+".json")
        if base_path.exists():
            earlier=read(base_path)
            assert earlier["configuration"]["code"]==ver["base"]
        else:
            assert key not in physically_possible
            earlier=mid
        mir=read(HERE/"mirror_visits_panel"/(key+".json"))
        assert mir["configuration"]["algorithm"]==ver["visits"] and mir["configuration"]["sources"]==mid["configuration"]["sources"]
        variants={label:{q:set(data[q]) for q in ("working","public")} for label,data in (("base",earlier),("trial",mid))}
        variants["visits"]={q:variants["trial"][q].difference(mir[q+"_removed"]).union(mir[q+"_added"]) for q in ("working","public")}
        variants["confirmed_returns"]=current_sets(key,quiet,ver)
        for subject in j["labels"]:
            sid,split=subject["scenario"],subject["split"]
            if sid not in axes:
                assert not bands[sid]
                continue
            axis=axes[sid]
            height=axis["fingerprint"]["height"]
            extent=sorted((price_at_y(axis,0),price_at_y(axis,height-1)))
            assert all(b["chart_sha256"]==axis["fingerprint"]["source_sha256"] for b in bands[sid])
            origin=[b["pixel_band"] for b in bands[sid]]
            model=models[sid];score=scores[sid]
            views={arm:{} for arm in variants}
            for arm,outputs in variants.items():
                for field,quotes in outputs.items():
                    visible=sorted(q for q in quotes if extent[0]<=q<=extent[1])
                    views[arm][field]=visible
                    for method,n in (("drawn",0.),("median_error",score["median_px"]),("p90_error",score["p90_px"])):
                        intervals=[expanded(b,model["scale"],model["models"]["original"][1],n) for b in origin]
                        hit=covered(intervals,visible)
                        for group in ("all",split):
                            c=summary["/".join((group,arm,field,method))]
                            c.update(charts=1,bands=len(intervals),all_quotes=len(quotes),in_chart=len(visible),
                                     matched=len(hit),unmarked_in_chart=len(visible)-len(hit),unmatched_bands=len(intervals)-len(hit),
                                     charts_with_match=bool(hit))
            for field in ("working","public"):
                before=set(views["visits"][field])
                after=set(views["confirmed_returns"][field])
                if before!=after:
                    changes.append(dict(key=key,scenario=sid,split=split,field=field,axis_price_range=extent,original_bands=origin,
                                    added_in_chart=sorted(after-before),removed_in_chart=sorted(before-after)))
    numeric=read(HERE/"confirmed_return_panel_summary_panel.json")
    for group in ("all","train","validation","test"):
        for field in ("working","public"):
            original=numeric["original_chart_comparisons"][group+"/1D/"+field]
            c=summary["/".join((group,"confirmed_returns",field,"drawn"))]
            assert c["bands"]==original["lines"] and c["matched"]<=original["new_matches"]
    publish_record(HERE/"current_chart_visibility.json",dict(method=digest(Path(__file__)),versions=ver,axis=digest(axis_file),
            calibration=digest(calibration_file),counts=summary,visible_changes_last_step=changes,
            scope="All original D1 charts with recoverable axes, including empty views if any. Pair each visible native quote with at most one drawn band, and each band with at most one quote. A visible unmarked quote is not automatically a rejected or losing author level. Expanded tolerances are measured chart-reading sensitivity only."))
    print([(a,dict(summary["all/"+a+"/public/drawn"])) for a in variants],changes,flush=True)


if __name__=="__main__":
    main()
