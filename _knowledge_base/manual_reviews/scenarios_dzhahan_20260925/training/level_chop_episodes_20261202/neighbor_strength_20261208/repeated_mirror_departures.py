"""Investigate independently completed ordinary movements at one previously observed mirror price."""
from importlib import import_module


def repeated_mirror_proof(bars, profile, params, geometry, discovery):
    if not (profile.get("strong") and profile.get("mirror_pair") and
            "limit_level" in profile.get("basis_tags", ())):
        return None
    origin = profile["bsu_index"]
    side = profile["kind"]
    price = profile["price"]
    contacts = sorted((event for event in profile["events"] if event.get("confirms_level")
                       and event["role"] in ("touch", "near_touch") and event["known_index"] < len(bars)),
                      key=lambda event: event["index"])
    origin_event = next((event for event in contacts if event["index"] == origin and
                         event["kind"] == side and geometry.exact_price(event["price"], price)), None)
    if origin_event is None or not any(event["index"] > origin + 1 for event in contacts):
        return None
    policy = discovery.structure_params(params)
    atrs = geometry.atr_series(bars, params.atr_period)
    initial = geometry.ordinary_held_departure(bars, origin, price, side, policy, atrs)
    if initial is None:
        return None
    def witness(event, departure):
        return dict(index=event["index"], kind=event["kind"], wick=event["price"],
                    movement_end=departure["known_index"], known_index=max(event["known_index"], departure["known_index"]),
                    distance_atr=departure["ordinary_reaction_atr"],
                    excluded_LP_gain=departure["LP_positive_gain_excluded"])
    first = witness(origin_event, initial)
    mirror_indices = profile["mirror_pair"]
    mirror_clocks = [event["known_index"] for event in contacts if event["index"] in mirror_indices]
    if set(mirror_indices) != {event["index"] for event in contacts if event["index"] in mirror_indices}:
        return None
    base_ready = max(profile["qualified_index"], *mirror_clocks, first["known_index"])
    contenders = []
    for event in contacts:
        if event["index"] <= first["known_index"] + 1:
            continue
        if not any((bar.low > price if side == "L" else bar.high < price)
                   for bar in bars[origin+1:event["index"]]):
            continue
        follow = geometry.ordinary_held_departure(bars, event["index"], price, event["kind"], policy, atrs)
        if follow is None:
            continue
        second = witness(event, follow)
        contenders.append(dict(basis="separate_ordinary_returns_at_an_established_mirror",
            known_index=max(base_ready, second["known_index"]), indices=[origin, event["index"]],
            kind=side, mirror_indices=mirror_indices, ordinary_visits=[first, second]))
    return min(contenders, key=lambda p:(p["known_index"],p["indices"])) if contenders else None


def proposed_minimum(package):
    geometry = import_module(package + "level_structure")
    discovery = import_module(package + "level_discovery")
    module = import_module(package + "reaction_minimum_clock")
    native = module.reaction_minimum
    def choose(bars, profile, params):
        original, previous = native(bars, profile, params)
        # Keep prior certificates and the existing public selector's ordinary trade/LP checks.
        if previous is not None or original <= geometry.StructureParams().strong_reaction_atr:
            return original, previous
        proof = repeated_mirror_proof(bars, profile, params, geometry, discovery)
        return (geometry.StructureParams().strong_reaction_atr, proof) if proof else (original, previous)
    return module, choose
