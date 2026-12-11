"""Replay the remaining D1 quality checks after resolving both sides of a proximity chain."""
from argparse import ArgumentParser
from contextlib import contextmanager, nullcontext
from hashlib import sha256
from importlib import import_module
from unittest.mock import patch
from candidate_validation import HERE, market_input, read, digest
from december_selection import algorithm, publish_record
from later_neighbor_trial import PROXIMITY, too_close
from restored_mirror_frame import observations

def surviving_endpoint(price, rows, kept):
    path=[]
    while price in rows and price not in kept and price not in path:
        row=rows[price]
        if not row["reasons"] or not set(row["reasons"])<=PROXIMITY:return None
        path.append(price)
        # A record may carry an older comparison as well as its final decision.
        pointers = {
            row["representative"] if reason == "same_area_qualified_origin" else row["stronger"]
            for reason in row["reasons"]
        }
        if len(pointers) != 1 or None in pointers:
            return None
        price = pointers.pop()
    if price not in kept:return None
    return path+[price]

def raw_identity(audit):
    signature = sha256()
    for row in audit:
        token = f"{row['bsu_index']},{row['bsu_time']},{float(row['price']).hex()}\n"
        signature.update(token.encode())
    return signature.hexdigest()


def proposals(rows, kept, atr, fraction, params, geometry, recovered):
    paths={p:surviving_endpoint(p,rows,kept) for p in rows if p not in kept}
    found=[]
    for p,path in paths.items():
        row=rows[p]
        if not path or len(path)<3 or (recovered and not row["recovered_held_group"]):continue
        if any(too_close(p,q,atr,fraction) for q in kept):continue
        zone=row["zone"]
        peers={}
        for q,other_path in paths.items():
            if q==p or not other_path:continue
            peer=rows[q]["zone"]
            if (too_close(p,q,atr,fraction) or geometry.same_price_zone(zone,peer,params) or
                    geometry.same_price_zone(peer,zone,params)):
                peers[q]=other_path
        if not all(q in peers or q==p for q in path[:-1] if too_close(p,q,atr,fraction)):
            raise ValueError("A disappearing direct-price competitor was not recorded")
        found.append(dict(price=p,origin=row["origin"],own_path=path,
                          cleared_peer_paths={str(q):v for q,v in peers.items()},own_contacts=row["ordinary_days"]))
    return found

@contextmanager
def retained_peer_comparisons(package,subject,withdrawn,trace):
    geometry=import_module(package+"level_structure")
    sel=import_module(package+"level_selection")
    holding=import_module(package+"held_boundary_priority")
    native=sel.select_working_levels
    native_area=geometry.same_price_zone
    native_spacing=holding.native_holding_spacing
    def select(bars,levels,config,*args,**kwargs):
        def area(a,b,policy):
            overlap=native_area(a,b,policy)
            if overlap and subject in (a["price"],b["price"]) and a["price"]!=b["price"]:
                other=b["price"] if a["price"]==subject else a["price"]
                if other in withdrawn:
                    trace["actual_area_comparisons"].add(other)
                    return False
            return overlap
        def spacing(eligible,records,profiles,policy,series,scores):
            own=next((x for x in eligible if x.price==subject),None)
            if own is None:
                trace["entered_percentage_comparison"]=False
                return native_spacing(eligible,records,profiles,policy,series,scores)
            trace["entered_percentage_comparison"]=True
            other_result,other_audit=native_spacing([x for x in eligible if x.price!=subject],records,profiles,policy,series,scores)
            trace["actual_percentage_peers_removed"]=[x.price for x in eligible if x.price in withdrawn]
            candidates,decisions=native_spacing([x for x in eligible if x.price not in withdrawn],records,profiles,policy,series,scores)
            decision=next(x for x in decisions if x["price"]==subject)
            trace["subject_percentage_decision"]=decision
            return (other_result+[own] if own in candidates else other_result),other_audit+[decision]
        with patch.object(geometry,"same_price_zone",area),patch.object(holding,"native_holding_spacing",spacing):
            return native(bars,levels,config,*args,**kwargs)
    with patch.object(sel,"select_working_levels",select):yield

def execute(key,scope,recovered):
    raw,at,_,sources=market_input(key)
    if scope=="panel":raw=raw[-365:]
    fn,code,_=algorithm("trial")
    package=fn.__module__.partition(".")[0]+".engine."
    geo=import_module(package+"level_structure")
    discover=import_module(package+"level_discovery")
    selector=import_module(package+"level_selection")
    p=discover.DiscoveryParams()
    params=discover.structure_params(p)
    atr=selector.last_closed_daily_atr([discover.Bar(b["open_time_ms"],b["open"],b["high"],b["low"],b["close"],0) for b in raw[-10:]])
    folder=HERE/("final_neighbor_"+("restored_" if recovered else "native_")+scope)
    folder.mkdir(exist_ok=True)
    file=folder/(key+".json");seed=folder/(key+"_base.json")
    config=dict(key=key,scope=scope,at=at,version=code,sources=sources,recovered_origins=recovered,
        study=digest(HERE/"final_peer_replay.py"),source_graph=digest(HERE/"restored_mirror_frame.py"),
        raw_sources=[digest(HERE/name) for name in ("returning_chop_foundation.py","returning_chop_retests.py")])
    if file.exists() and read(file)["configuration"]==config:return key,"cached"
    def observe(receipts):
        return observations(package,receipts) if recovered else nullcontext()
    if seed.exists() and read(seed)["configuration"]==config:
        base=read(seed)
    else:
        receipts={}
        with observe(receipts):snap=fn(raw,at)
        assert snap["no_teacher_inputs"] and snap["as_of_ms"]==at and snap["closed_D1_count"]==len(raw)
        rows={}
        for r in snap["selection_audit"]:
            price=r["price"];own=r["independent_strength"];profile=own["profile"]
            assert own["price"]==price and not own["foreign_automatic_context_used"]
            proof=receipts.get((price,raw[r["bsu_index"]]["open_time_ms"]))
            rows[price]=dict(origin=r["bsu_time"],decision=r["decision"],reasons=r["reasons"],
                stronger=r.get("stronger_price"),representative=r.get("representative_price"),
                zone={k:profile.get(k) for k in ("price","atr_at_bsu","precise_mirror")},
                recovered_held_group=bool(proof and proof.get("later_ordinary_contacts") and r.get("independent_held_limit_basis")),
                ordinary_days=own["touch_entry_evidence"]["ordinary_contact_count"])
        kept={pr for pr,r in rows.items() if r["decision"]=="kept"}
        probes=proposals(rows,kept,atr,p.min_level_distance_fraction,params,geo,recovered)
        base=dict(configuration=config,working=sorted(kept),public=sorted(r["price"] for r in snap["levels"]),
                  probes=probes,raw_identities=len(rows),raw_sha256=raw_identity(snap["selection_audit"]),last_closed_ATR=atr)
        previous=HERE/("later_neighbor_"+scope)/(key+"_base.json")
        if recovered and previous.is_file():
            frozen=read(previous)
            assert frozen["configuration"]["code"]==code and frozen["working"]==base["working"] and sorted(frozen["public"])==base["public"]
        publish_record(seed,base)
        del snap,rows
    kept,public=set(base["working"]),set(base["public"])
    results=[]
    for probe in base["probes"]:
        price=probe["price"];trace={"actual_area_comparisons":set()}
        withdrawn=set(map(float,probe["cleared_peer_paths"]))
        assert not withdrawn&kept and price not in withdrawn
        with observe({}),retained_peer_comparisons(package,price,withdrawn,trace):snap=fn(raw,at)
        assert snap["no_teacher_inputs"] and snap["as_of_ms"]==at
        assert raw_identity(snap["selection_audit"]) == base["raw_sha256"]
        rows={r["price"]:r for r in snap["selection_audit"]};assert len(rows)==base["raw_identities"]
        working={pr for pr,r in rows.items() if r["decision"]=="kept"}
        display={r["price"] for r in snap["levels"]}
        trace["actual_area_comparisons"]=sorted(trace["actual_area_comparisons"])
        fresh=rows[price]
        accepted=working==kept|{price} and display-{price}==public
        results.append(dict(**probe,actual_comparisons=trace,working_added=sorted(working-kept),working_removed=sorted(kept-working),
            public_added=sorted(display-public),public_removed=sorted(public-display),passed_in_isolation=accepted,
            reached_public=price in display,final_reasons=fresh["reasons"],stronger=fresh.get("stronger_price"),representative=fresh.get("representative_price")))
        del snap,rows
    publish_record(file,dict(configuration=config,baseline=seed.name,comparisons=results,
        scope_note="Only the candidate under review ignores previously rejected proximity peers, each with a recorded path to a surviving price. The other prices keep their normal comparisons. Admission, late salience and the final D1 ATR check run again. Separate successful trials are not combined."))
    return key,[(x["price"],x["passed_in_isolation"],x["final_reasons"]) for x in results]

if __name__=="__main__":
    p=ArgumentParser()
    p.add_argument("--scope",choices=["panel","full"],default="panel")
    p.add_argument("--restored",action="store_true")
    p.add_argument("keys",nargs="+")
    args=p.parse_args()
    for key in args.keys:print(execute(key,args.scope,args.restored),flush=True)
