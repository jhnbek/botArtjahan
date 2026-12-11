"""Trace native comparisons for an independently observed level that still has a nearby working rival."""
from argparse import ArgumentParser
from candidate_validation import HERE, read, digest, market_input
from combined_daily_validation import algorithm
from december_selection import publish_record
from snapshot_runtime_check import cached_geometry
from final_peer_replay import raw_identity


def trace(key, quotes, scope="full", arm="confirmed_returns"):
    bars, at, _, sources = market_input(key)
    if scope == "panel":
        bars = bars[-365:]
    fn, version, _ = algorithm(arm)
    with cached_geometry(fn):
        snapshot = fn(bars, at)
    assert snapshot["no_teacher_inputs"] and snapshot["as_of_ms"] == at and snapshot["closed_D1_count"] == len(bars)
    rows = {r["price"]: r for r in snapshot["selection_audit"]}
    published = {v["price"] for v in snapshot["levels"]}
    selected = {q for q, r in rows.items() if r["decision"] == "kept"}
    assert published <= selected
    details = {}
    paths = {}
    for quote in quotes:
        price = quote
        chain = []
        while price is not None and price not in chain and price in rows:
            chain.append(price)
            r = rows[price]
            own = r["independent_strength"]
            assert own["price"] == price and own["observed_closed_at_ms"] == at
            assert not own["foreign_automatic_context_used"] and not own["foreign_reaction_attribution_used"]
            details[price] = dict(origin=r["bsu_time"], decision=r["decision"], reasons=r["reasons"],
                published=price in published, score=own["score"],
                ordinary_days=len({e["index"] for e in own["touch_entry_evidence"]["ordinary_contacts"]}),
                ordinary_contact_count=own["touch_entry_evidence"]["ordinary_contact_count"],
                departures=len(own["reaction_episodes"]), confirmed_turn=own["confirmed_inflection"],
                held_limit=bool(r.get("independent_held_limit_basis")), ordinary_reaction_episodes=own["reaction_episodes"],
                own_entries=own["touch_entry_evidence"], own_chop_fraction=own["interaction_chopping"]["fraction"],
                representative=r.get("representative_price"), stronger=r.get("stronger_price"))
            if price in selected:
                break
            fields = {"same_area_qualified_origin":"representative_price",
                      "same_area_more_independent_departures":"representative_price",
                      "too_close_to_stronger_level":"stronger_price",
                      "nearby_stronger_level_within_snapshot_author_ATR":"stronger_price"}
            if any(reason not in fields for reason in r["reasons"]):
                break
            pointers = {r.get(fields[reason]) for reason in r["reasons"]}
            price = pointers.pop() if len(pointers) == 1 else None
        paths[quote] = chain
    working, public = sorted(selected), sorted(published)
    raw = raw_identity(snapshot["selection_audit"])
    previous = HERE / ("confirmed_neighbors_"+scope) / (key+".json")
    earlier = read(previous)
    assert earlier["configuration"]["sources"] == sources and earlier["configuration"]["clock"] == at
    if arm == "remaining":
        assert working == earlier["working"] and public == earlier["public"] and raw == earlier["raw_sha256"]
    result = dict(key=key, scope=scope, arm=arm, clock=at, sources=sources, algorithm=version, bars=len(bars), raw_sha256=raw,
        working=working, public=public, requested_quotes=quotes, decisions=details, paths=paths,
        preceding_algorithm_result=digest(previous), same_working_as_broad=working == earlier["working"],
        same_public_as_broad=public == earlier["public"], previous_raw_same=raw == earlier["raw_sha256"],
        interpretation="Daily inputs only. The dated author comparison is an evaluation target and was not supplied to the selector.")
    path = HERE / (key+"_surviving_neighbor_trace.json" if (scope, arm)==("full","confirmed_returns")
                   else key+"_"+scope+"_"+arm+"_neighbor_trace.json")
    publish_record(path, result)
    print(key, paths, [(q,r["score"],r["ordinary_days"],r["departures"]) for q,r in details.items()],flush=True)


if __name__ == "__main__":
    parser = ArgumentParser()
    parser.add_argument("key")
    parser.add_argument("prices",type=float,nargs="+")
    parser.add_argument("--scope", choices=("panel","full"), default="full")
    parser.add_argument("--arm", choices=("remaining","confirmed_returns"), default="confirmed_returns")
    args = parser.parse_args()
    trace(args.key,args.prices,args.scope,args.arm)
