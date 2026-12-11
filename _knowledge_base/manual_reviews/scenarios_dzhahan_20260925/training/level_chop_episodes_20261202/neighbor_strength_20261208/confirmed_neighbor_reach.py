"""Screen every D1 snapshot for the necessary preselection evidence of the returning boundary."""
from argparse import ArgumentParser
from collections import Counter
from importlib import import_module
from unittest.mock import patch
from candidate_validation import HERE, market_input, jobs, get_frame, read, digest
from confirmed_neighbor_validation import validate, algorithm
from december_selection import publish_record, NAMED
from snapshot_runtime_check import cached_geometry


class EndOfPolicyReview(Exception):
    pass


def screen(key, scope):
    fn,code,_=algorithm("remaining")
    raw,at,job,src=market_input(key)
    if scope=="panel":raw=raw[-365:]
    folder=HERE/("confirmed_reach_"+scope)
    folder.mkdir(exist_ok=True)
    file=folder/(key+".json")
    cfg=dict(key=key,scope=scope,code=code,clock=at,days=len(raw),sources=src,study=digest(HERE/"confirmed_neighbor_reach.py"))
    if file.exists() and read(file)["configuration"]==cfg:return read(file)
    prefix=fn.__module__.partition(".")[0]+".engine."
    d=import_module(prefix+"level_discovery")
    geometry=import_module(prefix+"level_structure")
    returning=import_module(prefix+"returning_chop_retests")
    outputs=[]
    observed={"called":False}
    def capture(bars,preferred,policy):
        assert bars[-1].open_time + 86_400_000 == at
        observed.update(called=True,active_days=len(bars),first=bars[0].open_time)
        atrs=geometry.atr_series(bars,policy.atr_period)
        proofs=returning.additions(bars,policy,atrs,())
        for profile,proof in proofs:
            index=proof["index"]
            price=proof["price"]
            assert price==profile["price"] and bars[index].open_time<proof["known_at_ms"]<=at
            later=proof.get("later_ordinary_contacts",[])
            assert all(bars[x["index"]].open_time< x["known_at_ms"]<=at for x in later)
            outputs.append(dict(price=price,kind=proof["kind"],origin_open=bars[index].open_time,
                known_at_ms=proof["known_at_ms"],later_contacts=len(later),last_confirmation_ms=max(
                    [proof["known_at_ms"],*[x["known_at_ms"] for x in later]]),other_prices=proof["other_prices"]))
        raise EndOfPolicyReview
    try:
        with cached_geometry(fn),patch.object(d,"discover_strong_levels",capture):snap=fn(raw,at)
    except EndOfPolicyReview:
        pass
    if not observed["called"]:assert not snap["selection_audit"] and not snap["levels"]
    original_prices=None
    if scope=="panel" and job and outputs:
        f=get_frame(key,[key] if job["shared"] else [])
        original_prices={r["price"] for r in f["rows"]}
    for row in outputs:row["in_frozen_raw"]=(row["price"] in original_prices) if original_prices is not None else None
    r=dict(configuration=cfg,active=observed,possible=outputs)
    publish_record(file,r)
    return r


def summarize(scope,universe):
    folder=HERE/("confirmed_reach_"+scope)
    expected=algorithm("remaining")[1]
    measured=[];possible={};summary=Counter()
    for key in universe:
        path=folder/(key+".json")
        if not path.is_file():continue
        row=read(path)
        assert row["configuration"]["code"]==expected and row["configuration"]["key"]==key
        measured.append(key)
        if row["possible"]:possible[key]=row["possible"]
        summary["possible_origins"]+=len(row["possible"])
        summary["with_subsequent_ordinary_confirmation"]+=sum(x["later_contacts"]>0 for x in row["possible"])
        summary["absent_in_frozen_raw"]+=sum(x["in_frozen_raw"] is False for x in row["possible"])
    result=dict(scope=scope,universe=len(universe),completed=len(measured),counts=summary,possible=possible,
        pending=sorted(set(universe)-set(measured)),code=expected,study=digest(HERE/"confirmed_neighbor_reach.py"),
        interpretation="At actual native preselection use the complete date-specific D1 exclusion policy. An empty set of reserved prices deliberately includes every possible new origin. If this superset is empty, the extension cannot alter the current selector at that date. A positive is only scheduled for native replay, not accepted as a level.")
    publish_record(HERE/("confirmed_neighbor_reach_"+scope+".json"),result)
    return result


if __name__=="__main__":
    p=ArgumentParser()
    p.add_argument("--scope",choices=("panel","full"),default="panel")
    p.add_argument("--all",action="store_true")
    p.add_argument("--replay",action="store_true")
    p.add_argument("keys",nargs="*")
    a=p.parse_args()
    universe=sorted(set(jobs())|set(NAMED)|{"BTCUSDT_2025-12-17","BTCUSDT_2025-12-19","BTCUSDT_2026-01-14"})
    for key in (universe if a.all else a.keys):screen(key,a.scope)
    report=summarize(a.scope,universe)
    print(report["completed"],len(report["possible"]),report["counts"],flush=True)
    if a.replay:
        for key in sorted(report["possible"]):validate(key,a.scope,True)
