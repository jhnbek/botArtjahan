"""Closed-D1 research discovery with author ATR and causal breakout attribution."""
from dataclasses import asdict
from math import isfinite

DAY = 86_400_000


def discover_author_daily_levels(daily, as_of_ms, *, raw=False):
    from .engine.level_discovery import Bar, DiscoveryParams, discover_levels
    if type(as_of_ms) is not int or as_of_ms < DAY:
        raise ValueError('invalid_as_of_ms')
    observed = []
    for row in daily:
        opening = row.get('open_time_ms')
        if type(opening) is not int or opening < 0 or opening % DAY:
            raise ValueError('invalid_D1_timestamp')
        if opening + DAY > as_of_ms:
            continue
        values = [row.get(key) for key in ('open', 'high', 'low', 'close')]
        if any(type(v) not in (int, float) or not isfinite(v) or v <= 0 for v in values):
            raise ValueError('invalid_closed_D1_OHLC')
        o, h, low, c = values
        if h < max(o, c) or low > min(o, c):
            raise ValueError('invalid_closed_D1_geometry')
        if observed and opening != observed[-1].open_time + DAY:
            raise ValueError('noncontiguous_closed_D1')
        observed.append(Bar(opening, o, h, low, c, 0.0))
    params = DiscoveryParams(working_selection=not raw)
    audit = []
    observation = {}
    breakout_attribution = {}
    formation_catalog = {}
    levels = discover_levels(observed, params, as_of_ms=as_of_ms, interval='1d',
                             selection_audit=audit, observation_audit=observation,
                             breakout_attribution_audit=breakout_attribution,
                             formation_catalog_audit=formation_catalog)
    relations = observation.pop('relations', [])
    return dict(schema='isolated_D1_level_snapshot_PNrange18_v1', as_of_ms=as_of_ms,
        scale='author_prior_closed_D1_ATR5', working_spacing_scale='author_last_closed_D1_ATR5',
        level_piercing='price_0.03percent_inclusive',
        PN_criterion='High-Low >= 1.8 prior closed author ATR',
        no_teacher_inputs=True, raw_candidates_requested=raw,
        closed_D1_count=len(observed), last_closed_D1_open=observed[-1].open_time if observed else None,
        source_close_field_used=False, close_time_convention='fixed_UTC_D1_open_plus_DAY',
        levels=[asdict(level) for level in levels], selection_audit=audit,
        historical_mirror_relations=relations, historical_mirror_observation=observation,
        breakout_attribution=breakout_attribution,
        formation_catalog=formation_catalog,
        active_model_connected=False, automatic_orders_allowed=False)
