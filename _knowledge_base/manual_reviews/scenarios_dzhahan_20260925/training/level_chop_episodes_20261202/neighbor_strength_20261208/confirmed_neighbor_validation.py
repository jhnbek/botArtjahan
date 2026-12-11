"""Validate the portable D1 neighbor recheck against native working lists and independently saved replays."""
from argparse import ArgumentParser
from hashlib import sha256
from candidate_validation import HERE, market_input, jobs, get_frame, chart_bands, compact, read, digest
from december_selection import algorithm, ARMS, SENTINELS, run, publish_record
from snapshot_runtime_check import cached_geometry
from contextlib import nullcontext

ARMS["remaining"]="author_confirmed_neighbor_recheck_20261209"
GOLDEN={"BTCUSDT_2025-12-25","BTCUSDT_2025-12-19","BTCUSDT_2025-12-17","BTCUSDT_2025-10-27"}


def validate(key,scope,accelerate=False):
    raw,at,job,sources=market_input(key)
    if scope=="panel":raw=raw[-365:]
    fn,code,dependencies=algorithm("remaining")
    basecode=algorithm("trial")[1]
    folder=HERE/("confirmed_neighbors_"+scope)
    folder.mkdir(exist_ok=True)
    file=folder/(key+".json")
    config=dict(key=key,scope=scope,code=code,baseline=basecode,sources=sources,
                clock=at,days=len(raw),study=digest(HERE/"confirmed_neighbor_validation.py"))
    if file.exists() and read(file)["configuration"]==config:return key,"cached"
    run((key,scope,"trial"))
    baseline=read(HERE/("december_"+scope)/"trial"/(key+".json"))
    with cached_geometry(fn) if accelerate else nullcontext():
        snap=fn(raw,at)
    assert snap["closed_D1_count"]==len(raw) and snap["as_of_ms"]==at and snap["no_teacher_inputs"]
    rows=snap["selection_audit"]
    working={r["price"] for r in rows if r["decision"]=="kept"}
    public={v["price"] for v in snap["levels"]}
    assert public<=working
    ids=sha256("".join(f"{r['bsu_index']},{r['bsu_time']},{float(r['price']).hex()}\n" for r in rows).encode()).hexdigest()
    proof=[]
    for row in rows:
        rec=row.get("remaining_neighbor_review")
        if not rec:continue
        assert row["price"] in working and rec["previous_working_prices_preserved"] and rec["known_at_ms"]==at
        assert rec["origin_departure_known_at_ms"]<=rec["latest_ordinary_confirmation_ms"]<=at
        assert all(path[-1] in working for path in rec["retired_paths"])
        proof.append(dict(price=row["price"],origin=row["bsu_time"],review=rec))
    expected=None
    if scope=="full" and key in GOLDEN:
        older=read(HERE/"later_neighbor_full"/(key+"_base.json"))
        assert older["configuration"]["code"]==basecode
        old_working=set(older["working"]);old_public=set(older["public"])
        diagnostic=HERE/"final_neighbor_restored_full"/(key+".json")
        if diagnostic.is_file():
            spec=read(diagnostic)
            seed=read(diagnostic.parent/spec["baseline"])
            assert ids==seed["raw_sha256"]
            outcomes=[r for r in spec["comparisons"] if r["passed_in_isolation"]]
            assert len(outcomes)==1
            old_working.update(outcomes[0]["working_added"])
            old_public.update(outcomes[0]["public_added"])
        assert working==old_working and public==old_public,(key,sorted(working^old_working),sorted(public^old_public))
        expected="matched_saved_native_replay"
    changed={}
    for name,before,after in [("working",set(baseline["working"]),working),("public",set(baseline["public"]),public)]:
        changed[name+"_added"]=sorted(after-before)
        changed[name+"_removed"]=sorted(before-after)
    observed=[]
    for line in baseline["chart_lines"]:
        lo,hi=line["pixel_band"]
        for name,old,prices in (("working",line["selected"],working),("public",line["public"],public)):
            hit=any(lo<=p<=hi for p in prices)
            if hit!=old:
                observed.append(dict(scenario=line["scenario"],split=line["case_split"],tf=line["timeframe"],kind=name,band=[lo,hi],before=old,after=hit))
    if job is not None:assert job["job"]["at"]==at
    record=dict(configuration=config,source_dependencies=len(dependencies),raw_count=len(rows),raw_sha256=ids,
        prior_raw_count=baseline["raw_count"],raw_prices_and_origins_identical=ids==baseline["complete_raw_identities_sha256"],
        working=sorted(working),public=sorted(public),evidence=proof,golden=expected,chart_changes=observed,**changed,
        named=compact(rows,SENTINELS.get(key.partition("_")[0],[]),public),
        scope_note="Fully closed D1 inputs only; no model weights, entry rules or orders connected.")
    publish_record(file,record)
    print(key,len(rows),[(r["price"],r["origin"][:10]) for r in proof],changed,expected,flush=True)
    return key,len(rows)


if __name__=="__main__":
    p=ArgumentParser()
    p.add_argument("--scope",choices=("panel","full"),default="panel")
    p.add_argument("--fast",action="store_true")
    p.add_argument("keys",nargs="+")
    a=p.parse_args()
    for k in a.keys:validate(k,a.scope,a.fast)
