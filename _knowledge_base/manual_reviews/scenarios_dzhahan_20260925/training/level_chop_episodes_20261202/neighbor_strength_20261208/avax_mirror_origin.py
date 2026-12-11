"""Identify the stage at which the probable 2023 AVAX wick disappears on real closed D1 inputs."""
from datetime import datetime, timezone
from importlib import import_module
from unittest.mock import patch
from candidate_validation import HERE, market_input, read, digest
from combined_daily_validation import algorithm
from later_wick_availability import older_repository_history
from snapshot_runtime_check import cached_geometry
from december_selection import publish_record


class PolicyObserved(Exception):
    pass


def inspect(date):
    author = read(HERE/"AVAX_17335_author.json")
    price = author["price"]
    guess = author["candidate_origin"]
    clock = int(datetime.fromisoformat(date).replace(tzinfo=timezone.utc).timestamp()*1000)
    market, _, _, refs = market_input("AVAXUSDT_2025-06-27")
    earlier, ref = older_repository_history("AVAXUSDT",market[0]["open_time_ms"])
    bars = [b for b in earlier+market if b["close_time_ms"] <= clock]
    receipt_path = HERE/"AVAX_17335_native"/(date+".json")
    normal = read(receipt_path)
    fn, version, _ = algorithm("confirmed_returns")
    assert normal["configuration"] == dict(algorithm=version,clock=clock,days=len(bars),sources=[ref,*refs],price=price)
    prefix = fn.__module__.partition(".")[0]+".engine."
    discovery = import_module(prefix+"level_discovery")
    geometry = import_module(prefix+"level_structure")
    mirror = import_module(prefix+"independent_mirror_certificate")
    result = {}
    def capture(active, preferred, policy):
        assert active[-1].open_time + 86_400_000 == clock
        dates = [b["open_time"][:10] for b in bars[-len(active):]]
        assert all(row.open_time == b["open_time_ms"] for row,b in zip(active,bars[-len(active):]))
        i = dates.index(guess["day"])
        assert active[i].low == price
        atrs = geometry.atr_series(active,policy.atr_period)
        observations = {}
        for name, rules in (("normal",policy),("independent",mirror.own_geometry_params(policy))):
            profile = geometry.level_profile(active,price,i,"L",rules,atrs)
            obs = [dict(date=dates[e["index"]],kind=e["kind"],wick=e["price"],role=e["role"],
                        known=dates[e["known_index"]]) for e in profile["events"] if e.get("confirms_level")]
            observations[name] = dict(strong=profile["strong"],basis=profile.get("basis_tags"),contacts=obs,
                exact_contacts=[v for v in obs if geometry.exact_price(v["wick"],price)],
                mirror_dates=[dates[j] for j in profile.get("mirror_pair") or []])
        affected = []
        contacts = {(v["date"],v["kind"]) for v in observations["independent"]["contacts"]}
        for parent in policy.automatic_origin_events:
            for hit in parent.get("suppressed_contacts",[]):
                j = hit["index"]
                if (dates[j],hit["kind"]) in contacts and abs(hit["price"]-price) <= policy.merge_atr*atrs[j]:
                    affected.append(dict(date=dates[j],side=hit["kind"],price=hit["price"],other_price=parent["origin_price"],
                        reason=parent["role"],known=dates[parent["known_index"]]))
        result.update(profiles=observations,foreign_events=affected,origin_range_ATR=(active[i].high-active[i].low)/atrs[i],
            origin_PN=geometry.paranormal_bar(active,i,atrs[i]),origin_is_swing=(i,"L") in discovery.swing_pivots(active,discovery.DiscoveryParams().pivot_wing))
        raise PolicyObserved
    try:
        with cached_geometry(fn),patch.object(discovery,"discover_strong_levels",capture):
            fn(bars,clock)
    except PolicyObserved:
        pass
    assert result
    return dict(date=date,algorithm=version,author_price=price,origin_certainty=author["origin_label"],
        normal_receipt=digest(receipt_path),native_raw=normal["raw"],native_working=normal["working"],**result)


if __name__ == "__main__":
    results = [inspect(day) for day in ("2023-04-14","2023-04-23")]
    publish_record(HERE/"AVAX_17335_mirror_origin.json",dict(records=results,author_source=digest(HERE/"AVAX_17335_author.json")))
    print([(r["date"],r["profiles"]["normal"]["basis"],r["profiles"]["independent"]["basis"],r["foreign_events"])
           for r in results],flush=True)
