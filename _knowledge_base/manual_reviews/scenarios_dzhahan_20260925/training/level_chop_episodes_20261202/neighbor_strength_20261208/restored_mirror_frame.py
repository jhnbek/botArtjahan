"""Restore only original own contacts whose separately dated evidence survives the foreign-chop checks."""
from contextlib import contextmanager, ExitStack
from importlib import import_module
from unittest.mock import patch
from returning_chop_foundation import returning_neighbors,geometry,mirror,scoped_contacts_params
from returning_chop_retests import additions


@contextmanager
def observations(package,receipts):
    group=import_module(package+"mirror_group_admission")
    lookup=group.discover_mirror_groups
    params_for=group.params_for_profile
    def discover(bars,params,atrs,*,existing_prices):
        known=lookup(bars,params,atrs,existing_prices=existing_prices)
        extra=additions(bars,params,atrs,[*existing_prices,*[p["price"] for p in known]])
        for profile,proof in extra:
            receipts[(proof["price"],bars[proof["index"]].open_time)]=proof
        return [*known,*[profile for profile,proof in extra]]
    def scoped(params,profile,bars):
        normal=params_for(params,profile,bars)
        proof=profile.get("returning_chop_own_wick_review")
        if not proof:return normal
        price=profile["price"]
        assert price==proof["price"] and proof["known_at_ms"]<=bars[-1].open_time+86_400_000
        endpoints=[(proof["index"],proof["kind"]),*[(e["index"],e["kind"]) for e in proof.get("later_ordinary_contacts",[])]]
        atrs=geometry.atr_series(bars,params.atr_period)
        own,_=mirror._ordinary(profile)
        accepted=[];parents=[]
        for i,k in endpoints:
            witnesses=[e for e in own if e["index"]==i and e["kind"]==k]
            covering=returning_neighbors(bars,i,price,k,normal,atrs)
            if len(witnesses)!=1 or not covering:return normal
            accepted.append(witnesses[0])
            parents.extend(value for value in covering if value not in parents)
        return scoped_contacts_params(normal,accepted,parents,price,bars)
    with ExitStack() as stack:
        stack.enter_context(patch.object(group,"discover_mirror_groups",discover))
        stack.enter_context(patch.object(group,"params_for_profile",scoped))
        yield
