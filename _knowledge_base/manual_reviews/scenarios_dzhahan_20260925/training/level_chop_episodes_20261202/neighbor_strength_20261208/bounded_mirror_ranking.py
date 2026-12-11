"""Credit independently reproduced D1 visits only to levels actually admitted by those visits."""
import argparse
from unittest.mock import patch
from importlib import import_module
from bounded_mirror_admission import run as produce_admission
from december_selection import algorithm,SENTINELS,publish_record
from candidate_validation import HERE,market_input,read,digest,compact


def run(key,scope):
    raw,clock,item,refs=market_input(key)
    if scope=="panel":raw=raw[-365:]
    produce_admission(key,scope)
    material=HERE/("bounded_mirror_"+scope)/(key+".json")
    first=read(material)
    fn,code,_=algorithm("bounded_mirror")
    assert first["configuration"]["algorithm"]==code and first["configuration"]["clock"]==clock
    source_indices={r["open_time_ms"]:i for i,r in enumerate(raw)}
    observed={(e["price"],e["origin"][:10]):e["proof"] for e in first["evidence"]}
    package=fn.__module__.partition(".")[0]+".engine."
    row_builder=import_module(package+"independent_strength").IndependentStrengthComparator
    minimum=import_module(package+"reaction_minimum_clock")
    module=import_module(package+"repeated_mirror_departures")
    original=row_builder.calculate
    native=minimum.reaction_minimum
    matched={}
    def calculate(self,bars,level,params,**kwargs):
        proof=observed.get((level.price,level.bsu_time[:10]))
        if proof is None or bars[-1].open_time + 86_400_000 != clock:
            return original(self,bars,level,params,**kwargs)
        def from_own_only(b,profile,settings):
            threshold,old=native(b,profile,settings)
            if old is not None or profile['price']!=level.price:
                return threshold,old
            now=module.repeated_mirror_proof(b,profile,settings)
            if not now:return threshold,old
            # The first-pass receipt is rebased to the supplied history. This computation
            # is on the selector's active window, which can be shorter than the source.
            offset=source_indices[b[0].open_time]
            if offset+len(b)!=len(raw):return threshold,old
            if (now["kind"]!=proof["kind"] or [i+offset for i in now["indices"]]!=proof["indices"]
                    or now["known_index"]+offset!=proof["known_index"]):
                return threshold,old
            matched[str(level.price)]=dict(source_clock=clock,independent=now)
            return module.geometry.StructureParams().strong_reaction_atr,now
        with patch.object(minimum,"reaction_minimum",from_own_only):
            return original(self,bars,level,params,**kwargs)
    with patch.object(row_builder,"calculate",calculate):
        snap=fn(raw,clock)
    assert snap["no_teacher_inputs"] and snap["as_of_ms"]==clock
    audit=snap["selection_audit"]
    working={r["price"] for r in audit if r["decision"]=="kept"}
    public={r["price"] for r in snap["levels"]}
    baseline=read(HERE/("december_"+scope)/"trial"/(key+".json"))
    result=dict(key=key,scope=scope,version=code,study=digest(HERE/"bounded_mirror_ranking.py"),admission_input_sha256=digest(material),sources=refs,
                matched=matched,named=compact(audit,SENTINELS.get(key.split("_")[0],[]),public),
                working_added=sorted(working-set(baseline["working"])),working_removed=sorted(set(baseline["working"])-working),
                public_added=sorted(public-set(baseline["public"])),public_removed=sorted(set(baseline["public"])-public))
    folder=HERE/("bounded_ranking_"+scope);folder.mkdir(exist_ok=True)
    publish_record(folder/(key+".json"),result)
    print(key,len(matched),result["working_added"],result["working_removed"],flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("keys",nargs="*")
    p.add_argument("--scope",choices=["panel","full"],default="panel")
    args=p.parse_args()
    for key in args.keys or ["ADAUSDT_2026-03-17","ADAUSDT_2026-04-19","ADAUSDT_2026-02-19"]:
        run(key,args.scope)
