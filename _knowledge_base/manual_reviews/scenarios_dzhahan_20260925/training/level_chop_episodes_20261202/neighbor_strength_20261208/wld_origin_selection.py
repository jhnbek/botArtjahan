"""Explain the effect of archived pre-2024 daily history at the same WLD decision clock."""
from pathlib import Path
from candidate_validation import HERE, market_input, read, digest
from combined_daily_validation import algorithm
from december_selection import publish_record
from later_wick_availability import older_repository_history
from own_contact_cycles import describe
from snapshot_runtime_check import cached_geometry
from all_wick_scope import modules


def measure(label, rows, clock, sources, expected):
    folder = HERE / "WLD_origin_selection"
    folder.mkdir(exist_ok=True)
    file = folder / (label + ".json")
    selector, version, _ = algorithm("confirmed_returns")
    config = dict(label=label, as_of=clock, sources=sources, selector=version,
                  study=digest(Path(__file__)), previous_receipt=digest(expected))
    if file.exists() and read(file)["configuration"] == config:
        return read(file)
    reference = read(expected)
    assert reference["configuration"]["days"] == len(rows)
    assert reference["configuration"]["clock"] == clock
    assert reference["configuration"]["sources"] == sources
    with cached_geometry(selector):
        snap = selector(rows, clock)
    assert snap["no_teacher_inputs"] and snap["as_of_ms"] == clock and snap["closed_D1_count"] == len(rows)
    active, _ = modules()[-1].daily_level_history(rows, interval="1d", as_of_ms=clock)
    audit = {r["price"]: r for r in snap["selection_audit"]}
    kept = {p for p, r in audit.items() if r["decision"] == "kept"}
    printed = {r["price"] for r in snap["levels"]}
    assert sorted(kept) == reference["working"] and sorted(printed) == reference["public"]
    records = {}
    for price in (2.145, 2.148, 2.457, 2.46, 2.532):
        subject = describe(active, price)
        r = audit.get(price)
        if r is None:
            records[price] = dict(raw=False, independent_days=subject["dates"])
            continue
        assert active[r["bsu_index"]]["open_time"][:10] == r["bsu_time"][:10]
        own = r["independent_strength"]
        assert not own["foreign_automatic_context_used"] and not own["foreign_reaction_attribution_used"]
        records[price] = dict(raw=True, origin=r["bsu_time"][:10], decision=r["decision"],
                              reasons=r["reasons"], public=price in printed,
                              origin_evidence=r["origin_evidence"], clean_contact_count=r["clean_contact_count"],
                              dated_native_reactions=r["reaction_episodes"], confirmed_inflection=r["confirmed_inflection"],
                              independent_native_evidence=own, independent_days=subject["dates"],
                              independent_departures=subject["ordinary_movements"],
                              ordinary_departures_before_next_intersection=subject["early_movements"],
                              representative=r.get("representative_price"), stronger=r.get("stronger_price"),
                              held_limit=r.get("independent_held_limit_basis"), previously_chopped=r["interaction_chopping"])
    result=dict(configuration=config,active_first=active[0]["open_time"][:10], levels=records)
    publish_record(file, result)
    return read(file)


def main():
    key="WLDUSDT_2024-10-30"
    base, clock, _, refs = market_input(key)
    extra, ref = older_repository_history("WLDUSDT",base[0]["open_time_ms"])
    assert extra[-1]["close_time_ms"] == base[0]["open_time_ms"]
    for name, rows, sources, receipt in (
            ("since_2024",base,refs,HERE/"confirmed_returns_full"/(key+".json")),
            ("from_listing",extra+base,[ref,*refs],HERE/"WLD_from_listing_native.json")):
        result=measure(name,rows,clock,sources,receipt)
        print(name, [(q,r.get("origin"),r.get("decision"),len(r.get("dated_native_reactions",[])),
                      len(r.get("independent_departures",[])),r.get("reasons")) for q,r in result["levels"].items()],flush=True)


if __name__ == "__main__":
    main()
