"""Testing a native mirror salience decision with distinct, repeated same-price D1 stops."""
from importlib import import_module
from unittest.mock import patch
from candidate_validation import HERE, market_input, read, save, digest, compact
from december_selection import algorithm, run as native_run, SENTINELS


def corroboration(bars,profile,params,geometry,atrs):
    if not profile or not profile.get("strong") or not profile.get("mirror_pair"):
        return None
    price,side,origin=profile["price"],profile["kind"],profile["bsu_index"]
    exact=sorted((e for e in profile["events"] if e.get("confirms_level") and e["kind"]==side
                  and e["role"] in ("touch","near_touch") and geometry.exact_price(price,e["price"])
                  and e["known_index"]<len(bars)),key=lambda e:e["index"])
    origin_event=next((e for e in exact if e["index"]==origin),None)
    if origin_event is None or len(exact)<2:
        return None
    result=[]
    for event in exact:
        i=event["index"]
        dep=geometry.ordinary_held_departure(bars,i,price,side,params,atrs)
        if dep:
            result.append(dict(index=i,kind=side,price=price,known_index=max(event["known_index"],dep["known_index"]),
                               ordinary_end=dep["known_index"],ordinary_ATR=dep["ordinary_reaction_atr"]))
    # The structural profile can qualify on a limit group before its later mirror exists.
    # This route relies on the mirror too; record the latest required close.
    mirror_indices = profile["mirror_pair"]
    mirror_closes = {e["index"]: e["known_index"] for e in profile["events"]
                     if e.get("confirms_level") and e["index"] in mirror_indices}
    if set(mirror_closes) != set(mirror_indices) or type(profile.get("qualified_index")) is not int:
        return None
    own = next((item for item in result if item["index"] == origin), None)
    if own is None:
        return None
    pairs=[]
    for other in result:
        if other["index"] == origin:
            continue
        a,b = sorted((own,other),key=lambda visit:visit["index"])
        if b["index"] <= a["known_index"]+1:
            continue
        middle=bars[a["known_index"]+1:b["index"]]
        if not any((bar.high<price if side=="H" else bar.low>price) for bar in middle):
            continue
        ready=max(b["known_index"], profile["qualified_index"], *mirror_closes.values())
        pairs.append(dict(price=price,side=side,origin=origin,known_index=ready,
                          exact_separate_stops=[a,b],mirror=mirror_indices))
    return min(pairs,key=lambda pair:(pair["known_index"],pair["exact_separate_stops"][0]["index"],
                                      pair["exact_separate_stops"][1]["index"])) if pairs else None


def run(key,scope="panel"):
    raw,clock,item,refs=market_input(key)
    if scope=="panel":raw=raw[-365:]
    fn,code,_=algorithm("trial")
    pkg=fn.__module__.partition(".")[0]+".engine."
    sal=import_module(pkg+"origin_salience")
    selector=import_module(pkg+"level_selection")
    geom=import_module(pkg+"level_structure")
    disc=import_module(pkg+"level_discovery")
    group=import_module(pkg+"mirror_group_admission")
    gates=import_module(pkg+"own_group_representative")
    original_review=sal.review_origin_salience
    native=selector.select_working_levels
    seen={}
    def wrapper(bars,levels,policy,*args,**kwargs):
        params=disc.structure_params(policy)
        atrs=geom.atr_series(bars,policy.atr_period)
        def reviewed(*args,**kwargs):
            refusal=original_review(*args,**kwargs)
            if not refusal or refusal.get("reason")!="mirror_alignment_without_salient_own_foundation":
                return refusal
            profile=kwargs.get("profile")
            if not profile:return refusal
            own=group.params_for_profile(params,profile,bars)
            proof=corroboration(bars,profile,own,geom,atrs)
            if proof:
                seen[str(proof["price"])]=proof
                return None
            return refusal
        with patch.object(sal,"review_origin_salience",reviewed),patch.object(gates,"review_origin_salience",reviewed):
            return native(bars,levels,policy,*args,**kwargs)
    native_run((key,scope,"trial"))
    baseline=read(HERE/("december_"+scope)/"trial"/(key+".json"))
    with patch.object(selector,"select_working_levels",wrapper):
        snap=fn(raw,clock)
    assert snap["no_teacher_inputs"] and snap["as_of_ms"]==clock
    working={r["price"] for r in snap["selection_audit"] if r["decision"]=="kept"}
    public={r["price"] for r in snap["levels"]}
    probes=set(SENTINELS.get(key.split("_")[0],[]))
    if key.startswith("WLD"):probes.update((2.145,2.148,2.46,2.457))
    probes.update(map(float,seen))
    named=compact(snap["selection_audit"],sorted(probes),public)
    result=dict(key=key,clock=clock,scope=scope,code=code,study=digest(HERE/"repeated_exact_wicks.py"),refs=refs,
                changed_salience=seen,named=named,
                working_added=sorted(working-set(baseline["working"])),working_removed=sorted(set(baseline["working"])-working),
                public_added=sorted(public-set(baseline["public"])),public_removed=sorted(set(baseline["public"])-public))
    folder=HERE/("repeated_exact_"+scope)
    folder.mkdir(exist_ok=True)
    save(folder/(key+".json"),result)
    print(key,len(seen),result["public_added"],result["public_removed"],flush=True)

if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("keys",nargs="*")
    parser.add_argument("--scope",choices=["panel","full"],default="panel")
    args=parser.parse_args()
    for key in args.keys or ["WLDUSDT_2024-10-30","WLDUSDT_2024-11-01","ADAUSDT_2026-03-17"]:
        run(key,args.scope)
