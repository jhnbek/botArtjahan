"""Measure memoization of pure D1 geometry and compare entire dated snapshots."""
from argparse import ArgumentParser
from collections import defaultdict, OrderedDict, Counter
from contextlib import contextmanager, ExitStack
from copy import deepcopy
from functools import lru_cache
from hashlib import sha256
from importlib import import_module
import json
import sys
from time import perf_counter
from unittest.mock import patch
from candidate_validation import HERE, market_input, digest
from december_selection import algorithm, publish_record


@contextmanager
def cached_geometry(fn):
    prefix = fn.__module__.partition(".")[0]
    scale = import_module(prefix + ".author_scale")
    geometry = import_module(prefix + ".engine.level_structure")
    original_events = geometry.contextual_entry_events
    original_exclusion = geometry.contact_is_excluded
    cached_piercing = lru_cache(maxsize=16384)(scale.piercing)
    last_rules = OrderedDict()
    contexts = OrderedDict()
    measurements = Counter()

    def excluded(bar, price, kind, atr, params):
        manual, automatic = params.excluded_contacts, params.automatic_origin_exclusions
        if not isinstance(manual, tuple) or not isinstance(automatic, tuple):
            return original_exclusion(bar, price, kind, atr, params)
        key = (id(manual), id(automatic))
        if key not in last_rules:
            rows = defaultdict(list)
            for stamp, side, quote in (*manual, *automatic):
                rows[stamp, side].append(quote)
            last_rules[key] = (manual, automatic, rows)
            if len(last_rules) > 8:
                last_rules.popitem(last=False)
        last_rules.move_to_end(key)
        for quote in last_rules[key][2].get((bar.open_time, kind), ()):
            if abs(price - quote) <= params.merge_atr * atr:
                return True
        return False

    def events(bars, price, params, atrs):
        if not params.automatic_origin_events:
            return []
        key = (id(bars),id(params),id(atrs))
        if key not in contexts:
            contexts[key] = (bars, params, atrs, {})
            if len(contexts) > 4:
                contexts.popitem(last=False)
        contexts.move_to_end(key)
        memo = contexts[key][3]
        if price not in memo:
            memo[price] = original_events(bars, price, params, atrs)
        else:
            measurements["reused_context"] += 1
        # The native caller extends the returned list while forming level events.
        return deepcopy(memo[price]) if memo[price] else []

    # Patch existing references and restore late imports too. The underlying source
    # files and immutable snapshots remain identical for non-benchmark consumers.
    original = {scale.piercing: cached_piercing, original_events: events, original_exclusion: excluded}
    inverse = {id(v):k for k,v in original.items()}
    mapping = {id(k):v for k,v in original.items()}
    def modules():
        return [v for k,v in tuple(sys.modules.items()) if k.startswith(prefix+".") and v is not None]
    with ExitStack() as stack:
        for module in modules():
            for name, value in tuple(vars(module).items()):
                if id(value) in mapping:
                    stack.enter_context(patch.object(module, name, mapping[id(value)]))
        try:
            yield measurements
        finally:
            measurements.update({"piercing_cache_hits": cached_piercing.cache_info().hits,
                                 "piercing_cache_misses": cached_piercing.cache_info().misses})
            for module in modules():
                for name, value in tuple(vars(module).items()):
                    if id(value) in inverse:
                        setattr(module, name, inverse[id(value)])


def signature(data):
    h = sha256()
    for chunk in json.JSONEncoder(sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(",",":")).iterencode(data):
        h.update(chunk.encode())
    return h.hexdigest()


def check(key, days, arm):
    raw, clock, _, refs = market_input(key)
    bars = raw[-days:] if days else raw
    fn, version, _ = algorithm(arm)
    start = perf_counter()
    first = fn(bars, clock)
    native = perf_counter() - start
    first_clock = first["breakout_attribution"]["late_ordinary_contacts"]["stats"].pop("PN_seconds")
    original = signature(first)
    del first
    with cached_geometry(fn) as counts:
        start = perf_counter()
        second = fn(bars, clock)
        optimized = perf_counter() - start
    second_clock = second["breakout_attribution"]["late_ordinary_contacts"]["stats"].pop("PN_seconds")
    after = signature(second)
    assert original == after, (original, after)
    result = dict(key=key,days=len(bars),arm=arm,algorithm=version,sources=refs,clock=clock,
        snapshot_sha256=original,raw_prices=len(second["selection_audit"]),native_seconds=native,
        memoized_seconds=optimized,cache_counts=counts,
        excluded_performance_counter="breakout_attribution.late_ordinary_contacts.stats.PN_seconds",
        native_PN_seconds=first_clock,memoized_PN_seconds=second_clock,study=digest(HERE/"snapshot_runtime_check.py"))
    path=HERE/"runtime_equivalence"
    path.mkdir(exist_ok=True)
    publish_record(path/(key+"_"+arm+"_"+str(len(bars))+".json"), result)
    print(key,len(bars),round(native,2),round(optimized,2),counts,flush=True)


if __name__ == "__main__":
    p=ArgumentParser()
    p.add_argument("key")
    p.add_argument("--days",type=int,default=365)
    p.add_argument("--arm",choices=("base","trial","visits"),default="trial")
    args=p.parse_args()
    if args.arm=="visits":
        import mirror_visit_validation
    check(args.key,args.days,args.arm)
