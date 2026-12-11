"""Report how the measured vertical chart-reading error changes D1 price coverage."""
from bisect import bisect_left
from collections import Counter, defaultdict
from math import exp
from statistics import median
from candidate_validation import HERE, market_input, jobs, get_frame, read, digest
from december_selection import publish_record, algorithm


def has_price(sorted_prices, band):
    i=bisect_left(sorted_prices,band[0])
    return i<len(sorted_prices) and sorted_prices[i]<=band[1]


def expanded(interval, scale, slope, error):
    lo,hi=interval
    if scale=="log":
        return lo*exp(-slope*error),hi*exp(slope*error)
    assert scale=="linear"
    return lo-slope*error,hi+slope*error


def main():
    source=HERE/"daily_chart_price_coverage.json"
    geom=read(source)
    axes=HERE.parent/"independent_level_checks_20261204"/"axis_check.json"
    calibration=read(axes)
    by_scenario={c["scenario"]:c for c in calibration["calibrations"] if c["tf"]=="1D"}
    scores={c["scenario"]:c["scores"].get("original") for c in calibration["charts"] if c["tf"]=="1D"}
    by_day=defaultdict(list)
    for line in geom["lines"]:by_day[line["key"]].append(line)
    counts=defaultdict(Counter)
    skipped=[]
    physically_possible=set(read(HERE/"physical_panel_summary.json")["possible"])
    differences=defaultdict(Counter)
    changes=[]
    true_pairs=0
    price_reports=defaultdict(list)
    precise=read(HERE/"dated_author_accuracy.json")
    targets={r["scenario"]:r["price"] for r in precise["as_of_by_scope"]["panel"]["controls"]}
    for group in precise["exact_price_reviews"]:
        targets.update({sid:group["confirmed_price"] for sid in group["scenarios"]})
    for key,lines in sorted(by_day.items()):
        raw,_,_,refs=market_input(key)
        phys=read(HERE/"physical_full"/(key+".json"))
        assert phys["configuration"]["sources"]==refs
        job=jobs()[key]
        frame=get_frame(key,[key] if job["shared"] else [])
        def wicks(seq):return sorted({b[s] for b in seq for s in ("low","high")})
        pools=dict(active_18m_wick=wicks(raw[-phys["days"]:]),panel_wick=wicks(raw[-365:]),
            panel_archived_origin=sorted({r["price"] for r in frame["rows"]}),
            panel_archived_working=sorted({r["price"] for r in frame["rows"] if r["decision"]=="kept"}))
        arms={}
        for arm in ("base","trial"):
            path=HERE/"december_panel"/arm/(key+".json")
            if path.is_file():
                receipt=read(path)
                assert receipt["configuration"]["code"]==algorithm(arm)[1] and receipt["configuration"]["sources"]==refs
                arms[arm]=receipt
        paired=set(arms)=={"base","trial"}
        assert paired or key not in physically_possible
        true_pairs+=int(paired)
        for line in lines:
            sid=line["scenario"]; model=by_scenario.get(sid); score=scores.get(sid)
            if not model or not score or score["median_px"] is None or score["p90_px"] is None:
                skipped.append(dict(key=key,scenario=sid,band=line["band"]))
                continue
            assert score["n"]>0
            slope=model["models"]["original"][1]
            assert slope>0
            target=targets.get(sid)
            envelope={}
            for method,error in (("drawn_band",0.),("median_endpoint_error",score["median_px"]),("p90_endpoint_error",score["p90_px"])):
                band=expanded(line["band"],model["scale"],slope,error)
                if method=="drawn_band":
                    assert has_price(pools["active_18m_wick"],band)==bool(line["observed_wicks"]["18m"]["price_count"])
                    assert has_price(pools["panel_archived_origin"],band)==bool(line["archived_origin_count"])
                for group in ("all",line["split"]):
                    c=counts[group+"/"+method];c["lines"]+=1
                    for name,quotes in pools.items():c[name]+=has_price(quotes,band)
                for kind in ("working","public"):
                    before=after=False
                    if paired:
                        before=has_price(arms["base"][kind],band)
                        after=has_price(arms["trial"][kind],band)
                    for group in ("all",line["split"]):
                        delta=differences[group+"/"+method+"/"+kind]
                        delta["eligible_lines"]+=1
                        delta["gained"]+=after and not before
                        delta["lost"]+=before and not after
                    if before!=after:
                        changes.append(dict(key=key,scenario=sid,split=line["split"],kind=kind,method=method,
                             pixel_band=line["band"],compared_band=band,matched=[before,after],
                             actual_prices=[sorted(q for q in arms[arm][kind] if band[0]<=q<=band[1]) for arm in ("base","trial")]))
                if target is not None:envelope[method]=dict(contains=band[0]<=target<=band[1],band=band,error_px=error)
            if target is not None:price_reports[sid].append(dict(price=target,key=key,band_checks=envelope))
    known={}
    for sid,checks in price_reports.items():
        known[sid]=dict(price=targets[sid],contains_any_original_D1_line={method:any(c["band_checks"][method]["contains"] for c in checks) for method in checks[0]["band_checks"]})
    publish_record(HERE/"chart_reading_uncertainty.json",dict(counts=counts,skipped=skipped,author_named_prices=known,
        december_365_delta=differences,changed_365_D1_lines=changes,paired_dates_with_D1_charts=true_pairs,
        delta_method="All original D1 chart ranges with a measured reading error. Native outputs of both arms are compared using the same band. Any remaining day lacks the physical prerequisites for either changed rule, and contributes zero to gains or losses. Absolute December coverage is reported by the separate whole-panel study only.",
        geometry_source=digest(source),endpoint_errors_source=digest(axes),study=digest(HERE/"chart_reading_uncertainty.py"),
        scope="Expand each historical drawn D1 price band by that chart's observed median or p90 vertical wick-endpoint error on the later half of the closed bars. Original chart alignment may have used those endpoints, so the envelopes are diagnostic sensitivity estimates, not coverage guarantees. No model tolerance, level or order is modified."))
    print("uncalibrated",len(skipped),[(k,dict(v)) for k,v in counts.items() if k.startswith("all/")],flush=True)


if __name__=="__main__":
    main()
