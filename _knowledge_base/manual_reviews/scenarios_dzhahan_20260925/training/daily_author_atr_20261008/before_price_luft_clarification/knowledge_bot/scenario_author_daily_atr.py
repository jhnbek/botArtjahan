"""Explicit version of the research executor using the supplied prior-D1 ATR.

Only the daily prerequisite ledger uses this scale. Frozen numerical model
features and weights, H1 ATR, entry geometry, expiry and author reviews retain
their established versions. No process-global settings or monkey patches.
"""
from .scenario_automatic_confirmation_zone import predict_with_automatic_confirmation_zone, AUTO_POLICY
from .scenario_daily_prerequisite_ledger import AUTHOR_DAILY_SCALE


def predict_with_author_daily_atr(daily, hourly, level, cutoff, signal_daily_open,
        model, *, entry_policy=AUTO_POLICY, h1_false_breakout_review=None,
        reverse_lp_atr_review=None, level_bounds=None, price_event=None,
        intraday_accumulation_review=None, direction_prerequisite_review=None,
        no_reaction_review=None, market_symbol=None, market_category=None):
    return predict_with_automatic_confirmation_zone(daily, hourly, level, cutoff,
        signal_daily_open, model, entry_policy=entry_policy,
        h1_false_breakout_review=h1_false_breakout_review,
        reverse_lp_atr_review=reverse_lp_atr_review, level_bounds=level_bounds,
        price_event=price_event, intraday_accumulation_review=intraday_accumulation_review,
        direction_prerequisite_review=direction_prerequisite_review,
        no_reaction_review=no_reaction_review, market_symbol=market_symbol,
        market_category=market_category, daily_scale_method=AUTHOR_DAILY_SCALE)
