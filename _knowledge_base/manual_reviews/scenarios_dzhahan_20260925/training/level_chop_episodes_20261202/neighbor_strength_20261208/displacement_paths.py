"""Screen dated BTC and non-BTC price chains before considering any repeat of the selection process."""
from collections import Counter, defaultdict
from candidate_validation import HERE, get_frame, jobs, market_input, chart_bands, read, digest
from all_wick_scope import modules
from december_selection import publish_record
from later_neighbor_trial import PROXIMITY, too_close

def trace(price, rows, kept):
    chain=[]
    while price in rows and price not in kept and price not in chain:
        row=rows[price]
        if not row["reasons"] or not set(row["reasons"])<=PROXIMITY:
            return None
        chain.append(price)
        price=row["representative"] or row["stronger"]
    return chain+[price] if price in kept and len(chain)>=2 else None

def main():
    discovery,_,_,selection,_,_ = modules()
    fraction=discovery.DiscoveryParams().min_level_distance_fraction
    case_counts=Counter()
    evidence=defaultdict(list)
    bands=defaultdict(list)
    already_checked=set()
    for key,item in sorted(jobs().items()):
        market=key.split("_")[0]
        frame=get_frame(key,[key] if item["shared"] else [])
        raw,at,_,refs=market_input(key);raw=raw[-365:]
        assert raw[-1]["close_time_ms"]==at and len(raw)==frame["closed_days"]
        assert refs[0]["sha256"]==frame["job"]["source_sha256"]
        prior=[discovery.Bar(b["open_time_ms"],b["open"],b["high"],b["low"],b["close"],0) for b in raw[-10:]]
        atr=selection.last_closed_daily_atr(prior)
        assert atr>0
        kept=set(frame["variants"]["native"])
        rows={r["price"]:r for r in frame["rows"]}
        assert len(rows)==len(frame["rows"]) and kept=={p for p,r in rows.items() if r["decision"]=="kept"}
        case_counts.update(dates=1,raw_origins=len(rows))
        candidates=[]
        for price,row in rows.items():
            path=trace(price,rows,kept)
            if path is None:continue
            case_counts["chains_across_rejected_intermediate"]+=1
            if any(too_close(price,other,atr,fraction) for other in kept):
                case_counts["remaining_final_conflict"]+=1
                continue
            candidates.append(price)
            origin,other=row["origin"],path[-1]
            evidence[key].append(dict(price=price,origin=origin,path=path,
                ordinary_contact_days=len({e[0] for e in row["touches"]}),
                exact_ordinary_contact_days=len({e[0] for e in row["exact"]}),
                active_ATR=atr,gap_to_final_quote_ATR=abs(price-other)/atr))
            already_checked.add((market,price,origin))
        if not candidates:continue
        for line in chart_bands(frame,item["labels"]):
            low,high=line["pixel_band"]
            matched=[p for p in candidates if low<=p<=high]
            if matched and not any(low<=p<=high for p in kept):
                bands[key].append(dict(scenario=line["scenario"],timeframe=line["timeframe"],case_split=line["case_split"],
                    prices=matched,pixel_band=line["pixel_band"]))
    case_counts.update(unblocked_price_dates=sum(map(len,evidence.values())),unblocked_market_dates=len(evidence),
        unblocked_distinct_origins=len(already_checked),missing_band_with_one_or_more_unblocked_prices=sum(map(len,bands.values())))
    result=dict(stats=case_counts,dated_observations=evidence,chart_band_observations=bands,
        source="Original archived 365-bar D1 native selections. Quotes, final selections and recorded reasons are kept intact.",
        current_spacing="Current next-session author D1 ATR and existing fractional spacing, applied as diagnostics to archived final sets.",
        scope="These are upper bounds for further native tests. A price can pass spacing against the final list and still fail another quality gate. This screen does not restore a line or add an entry.",
        study=digest(HERE/"displacement_paths.py"))
    publish_record(HERE/"archived_displacement_paths.json",result)
    print(case_counts,flush=True)

if __name__=="__main__":
    main()
