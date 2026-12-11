"""Run the portable combined mirror candidate through the normal closed D1 entry point."""
import argparse
from hashlib import sha256
from candidate_validation import HERE,read,digest,compact,market_input,jobs
from december_selection import algorithm,run as baseline_run,ARMS,SENTINELS,publish_record

ARMS["visits"]="author_mirror_visits_20261209"
DEFAULT=["WLDUSDT_2024-10-30","ADAUSDT_2026-03-17","ADAUSDT_2026-04-19","ADAUSDT_2026-02-19",
         "1000PEPEUSDT_2026-05-14","LDOUSDT_2026-06-04","BTCUSDT_2025-10-27","VIRTUALUSDT_2026-09-28"]


def run(key,scope):
    raw,clock,item,refs=market_input(key)
    if scope=="panel":raw=raw[-365:]
    fn,code,src=algorithm("visits")
    prior_code=algorithm("trial")[1]
    out=HERE/("mirror_visits_"+scope)
    out.mkdir(exist_ok=True)
    file=out/(key+".json")
    config=dict(algorithm=code,baseline=prior_code,scope=scope,key=key,clock=clock,sources=refs,study=digest(HERE/"mirror_visit_validation.py"))
    if file.exists() and read(file)["configuration"]==config:return key,"cached"
    baseline_run((key,scope,"trial"))
    baseline=read(HERE/("december_"+scope)/"trial"/(key+".json"))
    snap=fn(raw,clock)
    rows=snap["selection_audit"]
    assert snap["no_teacher_inputs"] and snap["as_of_ms"]==clock and snap["closed_D1_count"]==len(raw)
    ids=sha256("".join(f"{r['bsu_index']},{r['bsu_time']},{float(r['price']).hex()}\n" for r in rows).encode()).hexdigest()
    assert ids==baseline["complete_raw_identities_sha256"]
    working={r["price"] for r in rows if r["decision"]=="kept"}
    public={r["price"] for r in snap["levels"]}
    evidence=[]
    for r in rows:
        native=r.get("separate_ordinary_mirror_admission")
        independent=r["independent_strength"].get("separate_ordinary_mirror_strength")
        exact=r.get("repeated_exact_stops")
        if native or exact or independent:
            for tag,proof in (("native_visit",native),("independent_visit",independent),("exact_stops",exact)):
                if not proof:continue
                idx=proof["known_index"]
                assert 0<=idx<len(raw) and raw[idx]["close_time_ms"]<=clock
                if tag=="exact_stops":
                    assert raw[idx]["close_time_ms"]==proof["known_at_ms"]
                    assert raw[proof["origin_index"]]["open_time"][:10]==r["bsu_time"][:10]
                    assert idx>=max(proof["mirror_indices"])
                else:
                    for visit in proof["ordinary_visits"]:
                        assert raw[visit["known_index"]]["close_time_ms"]==visit["known_at_ms"]
                        assert visit["reaction_end_index"]<=visit["known_index"]<=idx
                evidence.append(dict(price=r["price"],origin=r["bsu_time"],decision=r["decision"],reason=r["reasons"],
                    feature=tag,known=raw[idx]["close_time"],proof=proof))
            if independent:
                assert native is not None and native["indices"]==independent["indices"]
    probes=set(SENTINELS.get(key.split("_")[0],[]))
    if key.startswith("WLD"):probes.update((2.145,2.148,2.457,2.46))
    if key.startswith("ADA"):probes.update((.258,.2767))
    changes={k:sorted(new-old) for k,new,old in (
        ("working_added",working,set(baseline["working"])),("working_removed",set(baseline["working"]),working),
        ("public_added",public,set(baseline["public"])),("public_removed",set(baseline["public"]),public))}
    expected=None
    separate=[HERE/("bounded_ranking_"+scope)/(key+".json"),HERE/("repeated_exact_"+scope)/(key+".json")]
    if all(f.is_file() for f in separate):
        separate_results=[read(f) for f in separate]
        expected={k:sorted(set().union(*(row[k] for row in separate_results))) for k in changes}
    bands=[]
    for line in baseline["chart_lines"]:
        lo,hi=line["pixel_band"]
        bands.append({**line,"trial_selected":any(lo<=p<=hi for p in working),"trial_public":any(lo<=p<=hi for p in public)})
    affected=set().union(*(set(prices) for prices in changes.values()))
    changed_details={}
    for row in rows:
        if row["price"] not in affected:
            continue
        own=row["independent_strength"]
        changed_details[str(row["price"])]=dict(origin=row["bsu_time"],decision=row["decision"],reasons=row["reasons"],
            stronger=row.get("stronger_price"),representative=row.get("representative_price"),own_score=row["strength_score"],
            ordinary_contact_days=own["touch_entry_evidence"]["ordinary_contact_count"],
            ordinary_episode_starts=[raw[episode["best"]["index"]]["open_time"][:10] for episode in own["reaction_episodes"]],
            current_D1_ATR=(row.get("neighbor_ATR_postfilter") or {}).get("author_ATR"))
    result=dict(configuration=config,raw_count=len(rows),same_original_raw_identities=True,named=compact(rows,sorted(probes),public),
                evidence=evidence,chart_lines=bands,changed_details=changed_details,**changes,
                pairwise_effects_union=expected,pairwise_effects_match=expected==changes if expected is not None else None)
    publish_record(file,result)
    return key,len(evidence),result["public_added"],result["public_removed"]


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("keys",nargs="*")
    p.add_argument("--scope",choices=["panel","full"],default="panel")
    p.add_argument("--transfer",action="store_true")
    args=p.parse_args()
    keys=args.keys or list(DEFAULT)
    if args.transfer:
        keys=list(dict.fromkeys([*keys,*read(HERE/"exact_wick_transfer.json")["matches"]]))
    for key in keys:print(run(key,args.scope),flush=True)
