"""Recheck a previously confirmed D1 group displaced only by intermediate, ultimately rejected quotes."""
import argparse
from importlib import import_module
from math import isclose
from pathlib import Path
from unittest.mock import patch
from candidate_validation import HERE,market_input,read,digest
from december_selection import algorithm,publish_record
from restored_mirror_frame import observations

PROXIMITY={"same_area_qualified_origin","too_close_to_stronger_level","nearby_stronger_level_within_snapshot_author_ATR"}


def strict_gap(gap,limit):
    return gap<limit and not isclose(gap,limit,rel_tol=1e-12,abs_tol=1e-15)


def too_close(a,b,atr,fraction):
    return a==b or strict_gap(abs(a-b),atr) or strict_gap(abs(a-b)/min(a,b),fraction)


def next_probes(snapshot,receipts,raw,atr,fraction):
    rows={r["price"]:r for r in snapshot["selection_audit"]}
    kept={p for p,r in rows.items() if r["decision"]=="kept"}
    probes=[]
    for price,row in rows.items():
        key=price,raw[row["bsu_index"]]["open_time_ms"]
        proof=receipts.get(key)
        if not proof or not proof.get("later_ordinary_contacts") or not row.get("independent_held_limit_basis"):
            continue
        if not row["reasons"] or not set(row["reasons"])<=PROXIMITY or price in kept:
            continue
        chain=[]
        pointer=price
        while pointer not in chain and pointer in rows and pointer not in kept:
            node=rows[pointer]
            if not node["reasons"] or not set(node["reasons"])<=PROXIMITY:break
            chain.append(pointer)
            pointer=node.get("representative_price") or node.get("stronger_price")
        # A chain must end at a genuinely kept line, with at least one vanished direct competitor.
        if len(chain)<2 or pointer not in kept:continue
        others=[p for p in kept if too_close(price,p,atr,fraction)]
        probes.append(dict(price=price,origin=row["bsu_time"],path=chain+[pointer],final_neighbors=sorted(others),
            source_group=row["independent_held_limit_basis"],own_contact_days=row["independent_strength"]["touch_entry_evidence"]["ordinary_contact_count"]))
    return kept,probes


def replay_one(raw,clock,fn,pkg,kept,probe):
    geometry=import_module(pkg+"level_structure")
    sel=import_module(pkg+"level_selection")
    holding=import_module(pkg+"held_boundary_priority")
    routine=sel.select_working_levels
    native_area=geometry.same_price_zone
    native_spacing=holding.native_holding_spacing
    subject=probe["price"]
    obsolete=set(probe["path"][1:-1])
    preliminary={}
    def wrapper(bars,levels,config,*args,**kwargs):
        def in_area(a,b,policy):
            ap,bp=a["price"],b["price"]
            if subject in (ap,bp) and ap!=bp and (bp if ap==subject else ap) in obsolete:
                return False
            return native_area(a,b,policy)
        def spacing(eligible,records,profiles,p,series,scores):
            prior=[level for level in eligible if level.price!=subject]
            result,audit=native_spacing(prior,records,profiles,p,series,scores)
            own=next((lv for lv in eligible if lv.price==subject),None)
            if own is None:
                preliminary["failed_before_percentage_spacing"]=True
                return result,audit
            actual=[lv for lv in eligible if lv.price not in obsolete]
            compared,own_audit=native_spacing(actual,records,profiles,p,series,scores)
            own_row=next(row for row in own_audit if row["price"]==subject)
            if own not in compared:
                preliminary["percentage_spacing_rejection"]=own_row
                return result,[*audit,own_row]
            preliminary["excluded_intermediate_comparisons"]=sorted(obsolete)
            preliminary["retained_working_comparisons"]=sorted(lv.price for lv in actual if lv.price in kept)
            return [*result,own],[*audit,own_row]
        with patch.object(geometry,"same_price_zone",in_area),patch.object(holding,"native_holding_spacing",spacing):
            return routine(bars,levels,config,*args,**kwargs)
    with observations(pkg,{}),patch.object(sel,"select_working_levels",wrapper):
        snap=fn(raw,clock)
    rows={r["price"]:r for r in snap["selection_audit"]}
    final={p for p,r in rows.items() if r["decision"]=="kept"}
    kept_new=sorted(final-kept)
    return dict(preliminary=preliminary,final_working_added=kept_new,final_working_removed=sorted(kept-final),
                other_working_prices_identical=kept==(final-{subject}),proposed_working=subject in final,
                final_decision=rows[subject]["decision"],final_reasons=rows[subject]["reasons"],
                final_public=[r["price"] for r in snap["levels"]])


def run(key,scope):
    raw,clock,item,refs=market_input(key)
    if scope=="panel":raw=raw[-365:]
    fn,code,_=algorithm("trial")
    pkg=fn.__module__.partition(".")[0]+".engine."
    d=import_module(pkg+"level_discovery")
    sel=import_module(pkg+"level_selection")
    atr=sel.last_closed_daily_atr([d.Bar(b["open_time_ms"],b["open"],b["high"],b["low"],b["close"],0) for b in raw[-10:]])
    fraction=d.DiscoveryParams().min_level_distance_fraction
    root=HERE/("later_neighbor_"+scope)
    root.mkdir(exist_ok=True)
    file=root/(key+".json")
    config=dict(key=key,scope=scope,code=code,study=digest(HERE/"later_neighbor_trial.py"),receipts=digest(HERE/"restored_mirror_frame.py"),
                origin=digest(HERE/"returning_chop_foundation.py"),retests=digest(HERE/"returning_chop_retests.py"),sources=refs)
    if file.exists() and read(file)["configuration"]==config:return key,"cached"
    seed=root/(key+"_base.json")
    if seed.exists() and read(seed)["configuration"]==config:
        base=read(seed)
        kept=set(base["working"])
        probes=base["probes"]
    else:
        receipts={}
        with observations(pkg,receipts):
            snap=fn(raw,clock)
        assert snap["no_teacher_inputs"] and snap["as_of_ms"]==clock
        kept,probes=next_probes(snap,receipts,raw,atr,fraction)
        base=dict(configuration=config,working=sorted(kept),public=[r["price"] for r in snap["levels"]],probes=probes,atr=atr,fraction=fraction)
        publish_record(seed,base)
        del snap
    outputs=[]
    for probe in probes:
        if probe["final_neighbors"]:
            outputs.append(dict(**probe,replay="actual_working_neighbor_within_existing_spacing"))
            continue
        outputs.append(dict(**probe,replay=replay_one(raw,clock,fn,pkg,kept,probe)))
    publish_record(file,dict(configuration=config,initial_working=sorted(kept),initial_public=base["public"],
                   comparisons=outputs,last_closed_D1_ATR=atr,minimum_fraction=fraction))
    return key,[(r["price"],r["final_neighbors"],r["replay"] if isinstance(r["replay"],str) else r["replay"]["final_working_added"]) for r in outputs]


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--scope",choices=["panel","full"],default="panel")
    p.add_argument("keys",nargs="*")
    args=p.parse_args()
    for key in args.keys or ["BTCUSDT_2025-12-25","BTCUSDT_2025-12-19","BTCUSDT_2025-12-17","BTCUSDT_2025-10-27"]:
        print(run(key,args.scope),flush=True)
