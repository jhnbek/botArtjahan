"""Explicit version of the research executor using the supplied prior-D1 ATR.

Daily prerequisite and entry rules use the supplied formula. Wick piercing
uses the author's price-depth bounds independently of ATR. Frozen numerical
model features and weights retain their historical schema; H1 already uses
the same formula. No process-global settings or monkey patches.
"""
from .scenario_automatic_confirmation_zone import predict_with_automatic_confirmation_zone, AUTO_POLICY
from .scenario_daily_prerequisite_ledger import AUTHOR_DAILY_SCALE
from .scenario_reviewed_confirmation_zone import apply_reviewed_confirmation_zone
from .scenario_daily_direction_guard import apply_daily_direction_guard
from .scenario_daily_chop import apply_daily_chop_guard
from .scenario_reviewed_chop_atr import REVIEW_SCHEMA, apply_reviewed_chop_atr
from .scenario_lp_response_trace import trace_lp_response
from .scenario_automatic_chop_atr import apply_automatic_chop_atr
from .scenario_reviewed_entry_family import apply_reviewed_entry_family
from .scenario_hourly_direction_guard import apply_hourly_direction_guard
from .scenario_intraday_breakout import apply_intraday_breakout, apply_breakout_entry_distance


def predict_with_author_daily_atr(daily, hourly, level, cutoff, signal_daily_open,
        model, *, entry_policy=AUTO_POLICY, h1_false_breakout_review=None,
        reverse_lp_atr_review=None, level_bounds=None, price_event=None,
        intraday_accumulation_review=None, direction_prerequisite_review=None,
        no_reaction_review=None, market_symbol=None, market_category=None,
        confirmation_zone_review=None, daily_direction_review=None, entry_family_review=None,
        hourly_direction_review=None, intrahour_minutes=(), conditional_local_level=False):
    # V2 selects a reviewed family, while closed market bars determine when
    # chop is observable. V1 remains an explicit historical replay input.
    chop_review = (reverse_lp_atr_review if isinstance(reverse_lp_atr_review, dict)
        and reverse_lp_atr_review.get('schema') == REVIEW_SCHEMA else None)
    legacy_review = None if chop_review is not None else reverse_lp_atr_review
    result = predict_with_automatic_confirmation_zone(daily, hourly, level, cutoff,
        signal_daily_open, model, entry_policy=entry_policy,
        h1_false_breakout_review=h1_false_breakout_review,
        reverse_lp_atr_review=legacy_review, level_bounds=level_bounds,
        price_event=price_event, intraday_accumulation_review=intraday_accumulation_review,
        direction_prerequisite_review=direction_prerequisite_review,
        no_reaction_review=no_reaction_review, market_symbol=market_symbol,
        market_category=market_category, daily_scale_method=AUTHOR_DAILY_SCALE)
    result = apply_reviewed_confirmation_zone(result, daily, hourly, level, cutoff,
        signal_daily_open, confirmation_zone_review=confirmation_zone_review,
        level_bounds=level_bounds, price_event=price_event,
        market_symbol=market_symbol, market_category=market_category)
    result = apply_automatic_chop_atr(result, daily, hourly, level, cutoff,
        signal_daily_open, entry_policy=entry_policy, level_bounds=level_bounds,
        price_event=price_event, market_symbol=market_symbol,
        market_category=market_category)
    result = apply_reviewed_chop_atr(result, daily, hourly, level, cutoff,
        signal_daily_open, chop_atr_review=chop_review, entry_policy=entry_policy,
        level_bounds=level_bounds, price_event=price_event,
        market_symbol=market_symbol, market_category=market_category)
    if chop_review is not None:
        result['post_D1_LP_response_trace'] = trace_lp_response(
            daily, hourly, level, cutoff, signal_daily_open, level_bounds=level_bounds)
    result = apply_reviewed_entry_family(result, daily, hourly, level, cutoff, signal_daily_open,
        entry_family_review=entry_family_review, entry_policy=entry_policy,
        level_bounds=level_bounds, price_event=price_event,
        market_symbol=market_symbol, market_category=market_category)
    if (entry_policy==AUTO_POLICY and confirmation_zone_review is None and entry_family_review is None
            and reverse_lp_atr_review is None and h1_false_breakout_review is None):
        result = apply_intraday_breakout(result, hourly, level, cutoff, signal_daily_open,
            level_bounds=level_bounds, price_event=price_event)
    result = apply_hourly_direction_guard(result, daily, hourly, level, cutoff,
        signal_daily_open, hourly_direction_review=hourly_direction_review,
        daily_direction_review=daily_direction_review, level_bounds=level_bounds,
        price_event=price_event, market_symbol=market_symbol, market_category=market_category)
    result = apply_daily_direction_guard(result, daily, level, cutoff, signal_daily_open,
        daily_direction_review=daily_direction_review, price_event=price_event,
        market_symbol=market_symbol, market_category=market_category)
    result = apply_daily_chop_guard(result, daily, level, cutoff, hourly=hourly,
                                 minutes=intrahour_minutes, price_event=price_event,
                                 conditional_local_level=conditional_local_level)
    return apply_breakout_entry_distance(result, hourly, level, cutoff, price_event=price_event)
