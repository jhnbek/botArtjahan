"""Replay a first mirrored daily contact against the unchanged working-level selection."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from contextlib import contextmanager, nullcontext
from importlib import import_module
from pathlib import Path
from unittest.mock import patch
from candidate_validation import HERE, read, digest
from combined_daily_validation import algorithm
from december_selection import publish_record
from snapshot_runtime_check import cached_geometry
from mirror_on_latest_wick import evidence, inputs


@contextmanager
def add_certified_origins(prefix, audit):
    group = import_module(prefix+"mirror_group_admission")
    foundation = import_module(prefix+"returning_chop_foundation")
    native = group.discover_mirror_groups
    def discover(bars,params,atrs,*,existing_prices):
        original = native(bars,params,atrs,existing_prices=existing_prices)
        reserved = set(existing_prices) | {p["price"] for p in original}
        seeds = {(c["index"],c["kind"]) for e in params.automatic_origin_events if e["role"]=="chop"
                 for c in e.get("suppressed_contacts",[])}
        accepted = defaultdict(list)
        counts = Counter()
        for i,side in sorted(seeds):
            price = bars[i].high if side=="H" else bars[i].low
            if price in reserved or not atrs[i]:
                continue
            parents = foundation.returning_neighbors(bars,i,price,side,params,atrs)
            if not parents:
                continue
            test = evidence(bars,i,side,price,params,atrs,foundation)
            counts[test["status"]] += 1
            if test["status"]!="mirror_and_departure_observed":
                continue
            own = foundation.mirror.own_geometry_params(params)
            events = foundation.geometry.level_events(bars,price,own,atrs)
            subject = next((e for e in foundation.mirror._ordinary(dict(events=events))[0]
                            if (e["index"],e["kind"])==(i,side) and foundation.geometry.exact_price(e["price"],price)),None)
            if subject is None:
                continue
            scope = foundation.scoped_contacts_params(params,[subject],parents,price,bars)
            profile = foundation.geometry.level_profile(bars,price,i,side,scope,atrs)
            if not profile["strong"] or not any(e["index"]==i and e["kind"]==side for e in foundation.mirror._ordinary(profile)[0]):
                continue
            # Reuse the native consumer that isolates the proved day/side. The comparator
            # for later additional returns runs only on its own distinct proof type.
            proof=dict(schema="first_mirror_completed_at_foreign_returning_chop",index=i,kind=side,price=price,
                       known_at_ms=test["confirmed_at"],first_open=test["first_open"],crossing_open=test["crossing_open"],
                       other_prices=test["other_prices"],distance_ATR=test["departure_ATR"])
            profile["returning_chop_own_wick_review"]=proof
            accepted[price].append((profile,proof))
        # Two competing origins for the same price need a separate comparison. Avoid
        # selecting an origin by traversal order in this isolated experiment.
        added=[items[0] for price,items in sorted(accepted.items()) if len(items)==1]
        audit.update(counts=counts,ambiguous_same_price=sorted(q for q,r in accepted.items() if len(r)>1),
                     additions=[proof for _,proof in added])
        return original+[profile for profile,_ in added]
    with patch.object(group,"discover_mirror_groups",discover):
        yield


def replay(key,arm):
    archive = key.startswith("AVAXUSDT_2023")
    folder=HERE/"latest_wick_native"
    folder.mkdir(exist_ok=True)
    file=folder/(key+"_"+arm+".json")
    bars,clock,refs=inputs(key,archive)
    fn,code,_=algorithm("confirmed_returns")
    cfg=dict(key=key,arm=arm,clock=clock,algorithm=code,sources=refs,days=len(bars),
             methods=[digest(Path(__file__)),digest(HERE/"mirror_on_latest_wick.py")])
    if file.exists() and read(file)["configuration"]==cfg:
        return read(file)
    prefix=fn.__module__.partition(".")[0]+".engine."
    details={}
    narrow=HERE/"confirmed_returns_panel"/(key+".json")
    if arm=="base" and not archive and narrow.exists():
        cached=read(narrow)
        c=cached["configuration"]
        assert c["sources"]==refs and c["clock"]==clock and c["days"]==len(bars) and c["algorithm"]==code
        data=dict(configuration=cfg,working=cached["working"],public=cached["public"],source=digest(narrow))
    else:
        with cached_geometry(fn), (add_certified_origins(prefix,details) if arm=="trial" else nullcontext()):
            snap=fn(bars,clock)
        assert snap["no_teacher_inputs"] and snap["as_of_ms"]==clock and snap["closed_D1_count"]==len(bars)
        audited={r["price"]:r for r in snap["selection_audit"]}
        working=sorted(p for p,r in audited.items() if r["decision"]=="kept")
        public=sorted(r["price"] for r in snap["levels"])
        assert set(public)<=set(working)
        for proof in details.get("additions",[]):
            assert proof["known_at_ms"]<=clock and proof["price"] in audited
            r=audited[proof["price"]]
            proof.update(native_decision=r["decision"],native_reasons=r["reasons"],representative=r.get("representative_price"),
                         stronger=r.get("stronger_price"),public=r["price"] in public)
        data=dict(configuration=cfg,working=working,public=public,measured=details)
    publish_record(file,data)
    return data


def main(keys):
    for key in keys:
        base=replay(key,"base")
        new=replay(key,"trial")
        changes={field:dict(added=sorted(set(new[field])-set(base[field])),removed=sorted(set(base[field])-set(new[field])))
                 for field in ("working","public")}
        evidence=new["measured"]["additions"]
        publish_record(HERE/"latest_wick_native"/(key+"_comparison.json"),dict(key=key,changes=changes,proposals=evidence,
            sources=base["configuration"]["sources"],scope="All candidate prices come from normal D1 market inputs. The selector and display filter run with their usual rules. Author labels are absent from discovery."))
        print(key,changes,[(p["price"],p["native_decision"]) for p in evidence],flush=True)


if __name__=="__main__":
    parser=ArgumentParser()
    parser.add_argument("keys",nargs="+")
    main(parser.parse_args().keys)
