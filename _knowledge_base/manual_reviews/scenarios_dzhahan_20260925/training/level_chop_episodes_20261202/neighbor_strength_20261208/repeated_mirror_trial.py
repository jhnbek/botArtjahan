"""Paired, dated December D1 snapshots for the ordinary-reaction minimum study."""
import argparse
from unittest.mock import patch
from december_selection import algorithm, run as native_run, SENTINELS
from candidate_validation import HERE, market_input, read, save, digest, compact
from repeated_mirror_departures import proposed_minimum


def check(key,scope):
    raw, clock, item, refs = market_input(key)
    if scope == "panel":
        raw=raw[-365:]
    fn, version, _ = algorithm("base")
    package = fn.__module__.partition(".")[0]+".engine."
    module, proposal = proposed_minimum(package)
    native_run((key, scope, "base"))
    baseline = read(HERE/("december_"+scope)/"base"/(key+".json"))
    research = HERE/("repeated_mirror_"+scope)
    research.mkdir(exist_ok=True)
    file = research/(key+".json")
    config = dict(key=key,scope=scope,code=version,proof=digest(HERE/"repeated_mirror_departures.py"),
                  study=digest(HERE/"repeated_mirror_trial.py"),references=refs,clock=clock)
    if file.exists() and read(file)["configuration"] == config:
        return key,"cached"
    with patch.object(module, "reaction_minimum", proposal):
        snap = fn(raw,clock)
    assert snap["no_teacher_inputs"] and snap["as_of_ms"] == clock
    public = sorted(x["price"] for x in snap["levels"])
    rows = snap["selection_audit"]
    working = sorted(x["price"] for x in rows if x["decision"] == "kept")
    evidence = []
    for row in rows:
        native = row["reaction_episodes"]
        own = row["independent_strength"]["reaction_episodes"]
        proofs = []
        for view,episodes in (("native",native),("independent",own)):
            for event in episodes:
                fact = event["best"]
                bound = fact.get("minimum_evidence") or {}
                if bound.get("basis") == "separate_ordinary_returns_at_an_established_mirror":
                    assert fact["known_index"] >= bound["known_index"]
                    proofs.append(dict(view=view,episode=fact["index"],end=fact["reaction_end_index"],
                                       known=fact["known_index"],proof=bound))
        if proofs:
            evidence.append(dict(price=row["price"],origin=row["bsu_time"],decision=row["decision"],
                                 reasons=row["reasons"],stronger=row.get("stronger_price"),
                                 representative=row.get("representative_price"),proofs=proofs))
    original_working=set(baseline["working"])
    original_public=set(baseline["public"])
    report = dict(configuration=config,working_added=sorted(set(working)-original_working),
                  working_removed=sorted(original_working-set(working)), public_added=sorted(set(public)-original_public),
                  public_removed=sorted(original_public-set(public)), evidence=evidence,
                  named=compact(rows,SENTINELS.get(key.split("_")[0],[]),public),
                  named_before=baseline["named"])
    save(file,report)
    return key,len(evidence),report["working_added"],report["working_removed"]


if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("keys",nargs="*")
    p.add_argument("--scope",choices=["panel","full"],default="panel")
    args=p.parse_args()
    for key in args.keys or ["ADAUSDT_2026-03-17","ADAUSDT_2026-02-19","ADAUSDT_2026-04-19",
                             "VIRTUALUSDT_2026-09-28","BTCUSDT_2025-10-27","WLDUSDT_2024-10-30"]:
        print(check(key,args.scope),flush=True)
