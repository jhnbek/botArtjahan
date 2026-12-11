"""Count genuine changes and independently verified inactive D1 dates for the portable neighbor selector."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from hashlib import sha256
from candidate_validation import HERE, jobs, read, digest, get_frame, market_input
from confirmed_neighbor_validation import algorithm, validate
from december_selection import publish_record, NAMED

REFERENCE={"BTCUSDT_2025-12-25","BTCUSDT_2025-12-19","BTCUSDT_2026-01-14",
           "1000PEPEUSDT_2026-05-14","LDOUSDT_2026-06-04","ADAUSDT_2026-02-19","WLDUSDT_2024-10-30",
           "LINKUSDT_2026-05-11","VIRTUALUSDT_2026-09-28"}


def reserved_quotes(key, scope, possible, original, baseline_version):
    """Prove that every potential extension price was already reserved by baseline discovery."""
    path = HERE / ("december_" + scope) / "trial" / (key + ".json")
    if not path.is_file() or not possible:
        return None
    prior = read(path)
    config = prior["configuration"]
    assert config["code"] == baseline_version and config["key"] == key and config["scope"] == scope
    needed = {x["price"] for x in possible}
    known = set(prior["working"]) | {float(q) for q, r in prior["named"].items() if r["decision"] != "absent"}
    method = "exact_prices_in_normal_selection_audit"
    if not needed <= known:
        if original is None:
            return None
        raw, at, _, sources = market_input(key)
        if scope == "panel":
            raw = raw[-365:]
        if len(raw) > 365:
            return None
        assert config["sources"] == sources and config["days"] == len(raw) and raw[-1]["close_time_ms"] == at
        days = {b["open_time"][:10]: i for i, b in enumerate(raw)}
        frame = get_frame(key, [key] if original["shared"] else [])
        if frame["history_start"] != config["first"] or frame["closed_days"] != len(raw):
            return None
        rows = frame["rows"]
        if any(r["origin"] not in days for r in rows):
            return None
        trace = "".join(f"{days[r['origin']]},{r['origin']}T00:00:00+00:00,{float(r['price']).hex()}\n"
                        for r in rows)
        if sha256(trace.encode()).hexdigest() != prior["complete_raw_identities_sha256"]:
            return None
        known = {r["price"] for r in rows}
        method = "every_archived_price_and_origin_matches_native_raw_sha256"
    if needed <= known:
        return dict(prices=sorted(needed), method=method, native_sha256=digest(path),
                    raw_sha256=prior["complete_raw_identities_sha256"])
    return None


def summarize(scope, verify_controls=False):
    cases = jobs()
    originals=set(cases)
    baseline_version=algorithm("trial")[1]
    reserved_controls={}
    universe=sorted(originals|set(NAMED)|REFERENCE|{"BTCUSDT_2025-12-17"})
    code=algorithm("remaining")[1]
    strength=Counter()
    changes=[]
    measured=set();negative=set();unfinished=[]
    labels=defaultdict(Counter)
    examples={}
    for key in universe:
        market=key.partition("_")[0]
        path=HERE/("confirmed_reach_"+scope)/(key+".json")
        inactive=False
        if path.is_file():
            screened=read(path)
            assert screened["configuration"]["code"]==code
            inactive=not screened["possible"]
            if not inactive:
                proof = reserved_quotes(key, scope, screened["possible"], cases.get(key), baseline_version)
                if proof:
                    reserved_controls[key] = proof
                    inactive = True
            strength["screened_market_dates"]+=1
            if inactive:
                negative.add(key)
                examples.setdefault(market,key)
        result=HERE/("confirmed_neighbors_"+scope)/(key+".json")
        if not result.is_file():
            if not inactive:
                unfinished.append(key)
            continue
        r=read(result)
        assert r["configuration"]["code"]==code and r["configuration"]["key"]==key
        measured.add(key)
        changed=any(r[s] for s in ("working_added","working_removed","public_added","public_removed"))
        if inactive:
            assert r["raw_prices_and_origins_identical"] and not changed and not r["evidence"]
        strength["native_dates_with_raw_origin_changes"]+=not r["raw_prices_and_origins_identical"]
        strength["native_dates_with_selection_changes"]+=changed
        strength["working_added_on_native_dates"] += len(r["working_added"])
        strength["working_removed_on_native_dates"] += len(r["working_removed"])
        strength["public_added_on_native_dates"] += len(r["public_added"])
        strength["public_removed_on_native_dates"] += len(r["public_removed"])
        strength["working_prices_restored_by_final_peer_recheck"] += len(r["evidence"])
        if changed:
            changes.append(dict(key=key,evidence=[e["price"] for e in r["evidence"]],
              **{name:r[name] for name in ("working_added","working_removed","public_added","public_removed","chart_changes")}))
        if key in originals:
            for delta in r["chart_changes"]:
                for group in ("all",delta["split"]):
                    counts=labels[group+"/"+delta["tf"]+"/"+delta["kind"]]
                    counts["gained" if delta["after"] else "lost"]+=1
    if verify_controls:
        for key in sorted(REFERENCE|set(examples.values())):
            validate(key,scope,accelerate=True)
        return summarize(scope)
    result=dict(scope=scope,version=code,plan_dates=len(universe),original_dates=len(originals),
        measured_native=len(measured),scope_delta_known=len(negative|measured),
        original_delta_known=len(originals & (negative|measured)),native_negative_controls=len(measured & negative),
        negative_dates_with_necessary_gate_proof_only=len(negative-measured),
        empty_preselection_dates=len(negative)-len(reserved_controls), already_reserved=reserved_controls,
        counts=strength,changed=changes,
        measured_original_chart_differences=labels,pending=unfinished,
        completeness="Each counted negative is proved by an empty preselection superset or by exact baseline raw prices for every member. The mirror extension reserves all original level prices, earlier profiles and ordinary mirror profiles before adding candidates. Normal checks are reported separately. Original chart matches are historical price-band observations. Repeated dates at the same price are not independent trades.")
    publish_record(HERE/("confirmed_neighbor_report_"+scope+".json"),result)
    print(scope,result["scope_delta_known"],result["measured_native"],strength,flush=True)
    return result


if __name__=="__main__":
    p=ArgumentParser()
    p.add_argument("--scope",choices=("panel","full"),default="panel")
    p.add_argument("--controls",action="store_true")
    args=p.parse_args()
    summarize(args.scope,args.controls)
