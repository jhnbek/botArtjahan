"""Trace the author's confirmed price through closed historical AVAX daily bars."""
from argparse import ArgumentParser
from datetime import datetime, timezone
from candidate_validation import HERE, TRAIN, market_input, read, digest
from all_wick_scope import modules
from own_contact_cycles import describe
from combined_daily_validation import algorithm
from december_selection import publish_record
from snapshot_runtime_check import cached_geometry

def main(native):
    fact=read(HERE/"AVAX_17335_author.json")
    target=fact["price"]
    assert not fact["author_origin_confirmed"]
    plan=HERE.parent/"level_completion_20261207"/"earlier_universe/AVAXUSDT_plan.json"
    provenance=read(plan)["source"]
    old=TRAIN.parent/provenance["source"]
    assert digest(old)==provenance["source_sha256"]
    older=read(old)["bars"]
    recent,_,_,inputs=market_input("AVAXUSDT_2025-06-27")
    bars=older+recent
    assert all(a["close_time_ms"]==b["open_time_ms"] for a,b in zip(bars,bars[1:]))
    fn,code,_=algorithm("confirmed_returns")
    save_dir=HERE/"AVAX_17335_native"
    save_dir.mkdir(exist_ok=True)
    records=[]
    for date in ("2023-04-11","2023-04-14","2023-04-23","2025-06-20","2025-06-27"):
        clock=int(datetime.fromisoformat(date).replace(tzinfo=timezone.utc).timestamp()*1000)
        prefix=[b for b in bars if b["close_time_ms"]<=clock]
        assert prefix[-1]["close_time_ms"]==clock
        window, metadata=modules()[-1].daily_level_history(prefix,interval="1d",as_of_ms=clock)
        evidence=describe(window,target)
        stored=save_dir/(date+".json")
        config=dict(algorithm=code,clock=clock,days=len(prefix),sources=[provenance,*inputs],price=target)
        if native and not stored.is_file():
            with cached_geometry(fn): snap=fn(prefix,clock)
            assert snap["closed_D1_count"]==len(prefix) and snap["as_of_ms"]==clock and snap["no_teacher_inputs"]
            working={r["price"] for r in snap["selection_audit"] if r["decision"]=="kept"}
            displayed={r["price"] for r in snap["levels"]}
            direct=[r for r in snap["selection_audit"] if r["price"]==target]
            assert len(direct)<=1 and displayed<=working
            publish_record(stored,dict(configuration=config,raw=bool(direct),working=target in working,
                visible=target in displayed,raw_origin=direct[0]["bsu_time"] if direct else None,
                reasons=direct[0]["reasons"] if direct else [],nearest_working=min(working,key=lambda q: abs(q-target)) if working else None))
        selected=None
        if stored.exists():
            selected=read(stored)
            assert config==selected["configuration"]
        records.append(dict(decision=date,active_start=window[0]["open_time"],active_count=len(window),
            ordinary_contacts=evidence["dates"],ordinary_departures=evidence["ordinary_movements"],
            native=selected))
        print(date,len(evidence["dates"]),len(evidence["ordinary_movements"]),
              (selected["raw"],selected["working"],selected["visible"]) if selected else None,flush=True)
        publish_record(HERE/"AVAX_17335_history.json",dict(author_source=digest(HERE/"AVAX_17335_author.json"),
            earlier_source=provenance,current_sources=inputs,records=records,price=target,
            method="Exact price confirmed by author. The April 2023 wick is a probable source only. All dates in decision are UTC midnight after the preceding D1 closed. Each prefix undergoes its usual 18-month limit internally and uses no hourly input."))
if __name__=="__main__":
    p=ArgumentParser()
    p.add_argument("--native",action="store_true")
    main(p.parse_args().native)
