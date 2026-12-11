"""Read-only review coverage by dated ordinary wicks and a retained mirror pair.

This module does not select levels, reject prices, or recalculate geometry. A match
only says that a current profile still presents the reviewed historical group.
Material new support and later author decisions require a separate scope review.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import datetime
from decimal import Decimal, InvalidOperation

ORDINARY_ROLES = frozenset({"touch", "near_touch"})
MARKET_KEYS = ("exchange", "market", "symbol", "interval")


class InvalidEvidence(ValueError):
    pass


def wick_identity(event):
    """Exact observed wick identity, independent of a profile's local indices."""
    if not isinstance(event, Mapping):
        raise InvalidEvidence("contact is not an object")
    kind = event.get("kind")
    if kind not in {"H", "L"}:
        raise InvalidEvidence("contact has no H/L wick kind")
    try:
        stamp = datetime.fromisoformat(event["time"].replace("Z", "+00:00"))
        if stamp.utcoffset() is None:
            raise InvalidEvidence("contact time must have an explicit timezone")
        milliseconds = stamp.timestamp() * 1000
        if not milliseconds.is_integer():
            raise InvalidEvidence("sub-millisecond identity is unsupported")
        milliseconds = int(milliseconds)
        if "open_time_ms" in event and event["open_time_ms"] != milliseconds:
            raise InvalidEvidence("conflicting contact timestamp fields")
        if isinstance(event.get("price"), bool):
            raise InvalidEvidence("boolean wick price")
        price = Decimal(str(event["price"]))
        if not price.is_finite() or price <= 0:
            raise InvalidEvidence("wick price must be finite and positive")
    except (KeyError, TypeError, AttributeError, ValueError, InvalidOperation) as exc:
        raise InvalidEvidence(str(exc)) from exc
    return milliseconds, kind, str(price.normalize())


def _market(value):
    if not isinstance(value, Mapping):
        raise InvalidEvidence("missing market identity")
    identity = tuple(value.get(key) for key in MARKET_KEYS)
    if any(not isinstance(item, str) or not item for item in identity):
        raise InvalidEvidence("incomplete market identity")
    return identity


def signature(profile, market_identity, *, required_contacts=None):
    """Adapt a serialized profile, using its explicit ordinary/mirror evidence.

    required_contacts narrows a source contract to its already reviewed core.
    It is not a minimum-contact detector and is never inferred from price gaps.
    All declared core contacts and mirror endpoints must exist in this profile.
    """
    market = _market(market_identity)
    if not isinstance(profile, Mapping):
        raise InvalidEvidence("profile is not an object")
    structure = profile.get("structure")
    if not isinstance(structure, Mapping):
        raise InvalidEvidence("missing structure")
    events = structure.get("events")
    if not isinstance(events, list):
        raise InvalidEvidence("missing structure events")
    ordinary = [event for event in events if isinstance(event, Mapping)
                and event.get("role") in ORDINARY_ROLES
                and event.get("confirms_level") is True]
    indexed = {}
    identities = set()
    for event in ordinary:
        identity = wick_identity(event)
        index = event.get("index")
        if not isinstance(index, int) or isinstance(index, bool):
            raise InvalidEvidence("ordinary contact has no integer local index")
        indexed.setdefault(index, []).append(identity)
        identities.add(identity)
    pair = structure.get("mirror_pair")
    if not isinstance(pair, (list, tuple)) or len(pair) != 2:
        raise InvalidEvidence("missing explicit two-endpoint mirror pair")
    endpoints = []
    for index in pair:
        if not isinstance(index, int) or isinstance(index, bool):
            raise InvalidEvidence("mirror index is not an integer")
        candidates = set(indexed.get(index, []))
        if len(candidates) != 1:
            raise InvalidEvidence("mirror endpoint absent or ambiguous in ordinary evidence")
        endpoints.append(next(iter(candidates)))
    if endpoints[0][0] >= endpoints[1][0] or endpoints[0][1] == endpoints[1][1]:
        raise InvalidEvidence("mirror must preserve temporal order and opposite wick sides")
    core = identities
    if required_contacts is not None:
        if not isinstance(required_contacts, Sequence) or isinstance(required_contacts, (str, bytes)):
            raise InvalidEvidence("source core is not a contact sequence")
        core = {wick_identity(event) for event in required_contacts}
        if len(core) != len(required_contacts) or not core:
            raise InvalidEvidence("source core is empty or duplicated")
        if not core.issubset(identities):
            raise InvalidEvidence("source core absent from profile ordinary evidence")
        if not set(endpoints).issubset(core):
            raise InvalidEvidence("source core omits a reviewed mirror endpoint")
    return {"market_identity": market, "ordinary_wicks": frozenset(core),
            "mirror_pair": tuple(endpoints)}


def compare_reviewed_group(source_profile, current_profile, market_identity, *,
                           required_contacts, current_market_identity=None):
    """Fail closed on incomplete evidence; never return an automatic rejection."""
    base = {"historical_group_match": False,
            "automatic_working_rejection": False,
            "material_new_support_evaluated": False,
            "requires_current_scope_review": True}
    try:
        source = signature(source_profile, market_identity,
                           required_contacts=required_contacts)
        current = signature(current_profile, current_market_identity or market_identity)
    except InvalidEvidence as exc:
        return {**base, "status": "unavailable", "reason": str(exc)}
    same_market = source["market_identity"] == current["market_identity"]
    missing = source["ordinary_wicks"] - current["ordinary_wicks"]
    same_mirror = source["mirror_pair"] == current["mirror_pair"]
    match = same_market and not missing and same_mirror
    return {**base, "historical_group_match": match,
            "status": "matched_historical_group" if match else "different_or_unproved_group",
            "same_market_identity": same_market,
            "all_source_core_wicks_present": not missing,
            "same_explicit_mirror_pair": same_mirror,
            "missing_core_wicks": sorted(missing),
            "current_ordinary_wicks_outside_core": sorted(
                current["ordinary_wicks"] - source["ordinary_wicks"]),
            "source_core_wicks": sorted(source["ordinary_wicks"]),
            "source_mirror_pair": list(source["mirror_pair"])}


def support_delta(source_profile, current_profile, *, reviewed_as_of_ms,
                  current_as_of_ms, bar_duration_ms):
    """Expose changed observations/roles without deciding their materiality."""
    def inventory(profile):
        result = {}
        for event in profile["structure"]["events"]:
            if event.get("kind") not in {"H", "L"} or "price" not in event:
                continue
            key = wick_identity(event)
            result.setdefault(key, set()).add((event.get("role"), event.get("confirms_level") is True))
        return result
    before, after = inventory(source_profile), inventory(current_profile)
    ordinary_after = {wick_identity(event) for event in current_profile["structure"]["events"]
                      if event.get("role") in ORDINARY_ROLES and event.get("confirms_level") is True}
    changed = [
        {"identity": key, "reviewed_roles": sorted(before[key]),
         "current_roles": sorted(after[key]),
         "bar_was_closed_at_reviewed_market_cutoff": key[0] + bar_duration_ms <= reviewed_as_of_ms}
        for key in sorted(ordinary_after & before.keys()) if before[key] != after[key]]
    return {
        "reviewed_market_as_of_ms": reviewed_as_of_ms,
        "current_market_as_of_ms": current_as_of_ms,
        "new_observed_ordinary_wicks": sorted(ordinary_after - before.keys()),
        "ordinary_wicks_with_changed_roles": changed,
        "ordinary_contacts_on_bars_closed_only_after_reviewed_cutoff": sorted(
            key for key in ordinary_after
            if reviewed_as_of_ms < key[0] + bar_duration_ms <= current_as_of_ms),
        "ordinary_contacts_not_closed_at_current_cutoff": sorted(
            key for key in ordinary_after if key[0] + bar_duration_ms > current_as_of_ms),
        "removed_observed_wicks": sorted(before.keys() - after.keys()),
        "materiality_inferred": False,
        "all_other_support_types_audited": False,
    }
