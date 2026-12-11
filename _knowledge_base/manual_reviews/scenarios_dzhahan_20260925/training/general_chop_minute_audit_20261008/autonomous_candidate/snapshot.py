"""Causal, closed-D1-only adapter; author/manual level labels are not inputs."""
from dataclasses import asdict
from math import isfinite
from .author_scale import DAY


def discover_author_daily_levels(daily, as_of_ms, *, historical=False, raw=False):
    if type(as_of_ms) is not int or as_of_ms < DAY:
        raise ValueError('invalid_as_of_ms')
    if historical:
        from .historical_engine.level_discovery import Bar,DiscoveryParams,discover_levels
    else:
        from .author_engine.level_discovery import Bar,DiscoveryParams,discover_levels
    observed=[]
    for row in daily:
        opening=row.get('open_time_ms')
        if type(opening) is not int or opening < 0 or opening % DAY:
            raise ValueError('invalid_D1_timestamp')
        # Source archives sometimes store the last-update timestamp as close;
        # interval-derived completion is explicit and identical in both lanes.
        if opening+DAY > as_of_ms:
            continue
        vals=[row.get(k) for k in ('open','high','low','close')]
        if any(type(v) not in (int,float) or not isfinite(v) or v<=0 for v in vals):
            raise ValueError('invalid_closed_D1_OHLC')
        op,hi,lo,cl=vals
        if hi<max(op,cl) or lo>min(op,cl):
            raise ValueError('invalid_closed_D1_geometry')
        if observed and opening != observed[-1].open_time+DAY:
            raise ValueError('noncontiguous_closed_D1')
        observed.append(Bar(opening,op,hi,lo,cl,0.0))
    params=DiscoveryParams(working_selection=not raw)
    audit=[]
    levels=discover_levels(observed,params,as_of_ms=as_of_ms,interval='1d',selection_audit=audit)
    return dict(schema='isolated_D1_level_snapshot_v1',as_of_ms=as_of_ms,
        scale='historical_prior_TR14' if historical else 'author_prior_closed_D1_ATR5',
        level_piercing='historical_ATR_policy' if historical else 'price_0.03percent_inclusive',
        no_teacher_inputs=True,raw_candidates_requested=raw,
        closed_D1_count=len(observed),last_closed_D1_open=observed[-1].open_time if observed else None,
        source_close_field_used=False,close_time_convention='fixed_UTC_D1_open_plus_DAY',
        levels=[asdict(lv) for lv in levels],selection_audit=audit,
        active_model_connected=False,automatic_orders_allowed=False)
