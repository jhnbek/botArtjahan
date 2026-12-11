"""Compare the same forty paid-off-or-open fixed-price signals with each verified D1 publication."""
from collections import Counter
from decimal import Decimal
from candidate_validation import HERE, read, digest
from december_selection import publish_record

def original_key(s):
    return s["market"],s["level"],s["utc"],s["direction"],Decimal(str(s["entry"]))

def main():
    source_path=HERE.parent/"author_replies_20261208"/"entry_results.json"
    baseline_path=HERE/"known_trade_quality.json"
    comparison_path=HERE/"entry_level_scope_summary.json"
    source,baseline,current=map(read,(source_path,baseline_path,comparison_path))
    assert digest(source_path)==baseline["source_sha256"]
    original={original_key(r["signal"]):r["exits"] for r in source["signals"]}
    assert len(original)==len(source["signals"])==baseline["signals"]
    previous={}
    for s in baseline["positions"]:
        matches=[key for key in original if key[:4]==(s["market"],s["price"],s["entry"],s["direction"])]
        assert len(matches)==1
        previous[matches[0]]={k:s[k] for k in ("raw","selected","public")}
    result={}
    for scope in current["scopes"]:
        observed={}
        for comparison in current["comparisons"]:
            if comparison["scope"]!=scope:continue
            for row in comparison["signals"]:
                key=(comparison["market"],row["price"],row["utc"],row["direction"],Decimal(str(row["entry"])))
                flags={k:any(c["own_"+k] for c in row["states"]) for k in ("raw","selected","public")}
                assert key not in observed or flags==observed[key]
                observed[key]=flags
        assert set(previous)==set(original)<=set(observed)
        rows=[]
        for key in sorted(original):
            m,p,at,side,entry=key
            if previous[key]==observed[key]:continue
            exits={k:dict(result=v["result"],known_utc=v.get("known_utc")) for k,v in original[key].items()}
            rows.append(dict(market=m,level=p,entry_utc=at,direction=side,entry=float(entry),
                             previous=previous[key],current=observed[key],original_recorded_exits=exits))
        def counts(records,keys):
            return {k:sum(records[x][k] for x in keys) for k in ("raw","selected","public")}
        allowed={x for x in original if observed[x]["public"]}
        outcome_counts={}
        for x in allowed:
            for stop,exit in original[x].items():
                outcome_counts.setdefault(stop,Counter())[exit["result"]]+=1
        result[scope]=dict(previous_on_original_40=counts(previous,original),current_on_original_40=counts(observed,original),
            current_on_expanded_fixed_prices=counts(observed,observed),expanded_signal_count=len(observed),
            original_current_public_by_stop=outcome_counts,changed_original_signals=rows,
            added_original_public=sum(not previous[x]["public"] and observed[x]["public"] for x in original),
            lost_original_public=sum(previous[x]["public"] and not observed[x]["public"] for x in original))
    publish_record(HERE/"same_40_signal_publication.json",dict(source=digest(source_path),prior=digest(baseline_path),
        current=digest(comparison_path),study=digest(HERE/"dated_signal_availability_change.py"),
        result=result,scope="The denominator of forty and the candidate entries, directions and stops are held fixed. Only publication at a generating D1 decision is compared. The old run used 365 bars; only the panel-to-panel comparison holds the input convention fixed. The expanded universe additionally includes other exact quotes. These are isolated signals, not a reconstruction of actual trades or portfolio performance."))
    print([(s, x["previous_on_original_40"], x["current_on_original_40"]) for s,x in result.items()])

if __name__=="__main__":
    main()
