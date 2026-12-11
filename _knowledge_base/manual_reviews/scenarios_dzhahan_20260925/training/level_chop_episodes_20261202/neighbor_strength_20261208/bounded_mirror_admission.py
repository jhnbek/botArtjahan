"""Compare the admission-only mirror policy against the unmodified December comparison package."""
import argparse
from december_selection import algorithm, ARMS, run as native_run, SENTINELS, publish_record
from candidate_validation import HERE, market_input, read, digest, compact

ARMS['bounded_mirror']='author_mirror_reaction_check_20261208'


def run(key,scope):
    raw,clock,item,refs=market_input(key)
    if scope=='panel':
        raw=raw[-365:]
    fn,code,files=algorithm("bounded_mirror")
    _,parent,original=algorithm("trial")
    changed=sorted(k for k in set(files)|set(original) if files.get(k,{}).get("sha256")!=original.get(k,{}).get("sha256"))
    assert changed==["__init__.py","engine/__init__.py","engine/level_selection.py","engine/repeated_mirror_departures.py"]
    dest=HERE/("bounded_mirror_"+scope)
    dest.mkdir(exist_ok=True)
    file=dest/(key+".json")
    config=dict(algorithm=code,baseline=parent,scope=scope,key=key,clock=clock,sources=refs,study=digest(HERE/"bounded_mirror_admission.py"))
    if file.exists() and read(file)["configuration"]==config:return key,"cached"
    native_run((key,scope,"trial"))
    baseline=read(HERE/("december_"+scope)/"trial"/(key+".json"))
    snap=fn(raw,clock)
    assert snap["no_teacher_inputs"] and snap["as_of_ms"]==clock
    assert len(snap["selection_audit"])==baseline["raw_count"]
    working={r["price"] for r in snap["selection_audit"] if r["decision"]=="kept"}
    public={r["price"] for r in snap["levels"]}
    named=compact(snap["selection_audit"],SENTINELS.get(key.split("_")[0],[]),public)
    evidence=[]
    for row in snap["selection_audit"]:
        proof=row.get("separate_ordinary_mirror_admission")
        if proof:
            end=proof["known_index"]
            assert 0<=end<len(raw) and all(e["best"]["known_index"]>=end for e in row["reaction_episodes"])
            evidence.append(dict(price=row["price"],origin=row["bsu_time"],decision=row["decision"],reasons=row["reasons"],
                                 stronger=row.get("stronger_price"),representative=row.get("representative_price"),
                                 qualified_after_close=raw[end]["close_time"],proof=proof))
    result=dict(configuration=config,working_added=sorted(working-set(baseline["working"])),working_removed=sorted(set(baseline["working"])-working),
                public_added=sorted(public-set(baseline["public"])),public_removed=sorted(set(baseline["public"])-public),evidence=evidence,named=named)
    publish_record(file,result)
    return key,len(evidence),result["working_added"],result["working_removed"],result["public_added"]


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("keys",nargs="*")
    p.add_argument("--scope",choices=["panel","full"],default="panel")
    args=p.parse_args()
    for key in args.keys or ["ADAUSDT_2026-03-17","ADAUSDT_2026-02-19","ADAUSDT_2026-04-19","1000PEPEUSDT_2026-05-14",
                             "VIRTUALUSDT_2026-09-28","BTCUSDT_2025-10-27","WLDUSDT_2024-10-30"]:
        print(run(key,args.scope),flush=True)
