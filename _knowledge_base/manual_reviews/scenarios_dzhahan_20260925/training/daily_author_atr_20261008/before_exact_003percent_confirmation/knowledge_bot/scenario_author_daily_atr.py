"""Explicit version of the research executor using the supplied prior-D1 ATR.

Daily prerequisite and entry rules use the supplied formula. Wick piercing
uses the author's price-depth bounds independently of ATR. Frozen numerical
model features and weights retain their historical schema; H1 already uses
the same formula. No process-global settings or monkey patches.
"""
from .scenario_automatic_confirmation_zone import predict_with_automatic_confirmation_zone, AUTO_POLICY
from .scenario_daily_prerequisite_ledger import AUTHOR_DAILY_SCALE


def apply_author_piercing_guard(result):
    """Do not trade through a D1 LP/chop ambiguity in the unconfirmed gap.

    WAIT is an explicit conservative implementation choice, not a third
    author threshold. Other established setup clocks and context stay intact.
    """
    unknown = result['daily_prerequisite_ledger']['uncertain_false_breakouts']
    if not unknown:
        return result
    condition = {**(result.get('execution_condition') or {}),
        'execution_signal':False, 'trigger':None, 'status':'daily_piercing_depth_unresolved'}
    return {**result, 'action':'wait', 'predicts_entry':False,
        'execution_signal':False, 'setup_ready':False,
        'reason':'daily_piercing_depth_unresolved', 'execution_condition':condition,
        'author_piercing_guard':dict(uncertain_events=unknown,
            wait_is_conservative_project_choice=True,
            author_intermediate_threshold_defined=False)}


def predict_with_author_daily_atr(daily, hourly, level, cutoff, signal_daily_open,
        model, *, entry_policy=AUTO_POLICY, h1_false_breakout_review=None,
        reverse_lp_atr_review=None, level_bounds=None, price_event=None,
        intraday_accumulation_review=None, direction_prerequisite_review=None,
        no_reaction_review=None, market_symbol=None, market_category=None):
    result = predict_with_automatic_confirmation_zone(daily, hourly, level, cutoff,
        signal_daily_open, model, entry_policy=entry_policy,
        h1_false_breakout_review=h1_false_breakout_review,
        reverse_lp_atr_review=reverse_lp_atr_review, level_bounds=level_bounds,
        price_event=price_event, intraday_accumulation_review=intraday_accumulation_review,
        direction_prerequisite_review=direction_prerequisite_review,
        no_reaction_review=no_reaction_review, market_symbol=market_symbol,
        market_category=market_category, daily_scale_method=AUTHOR_DAILY_SCALE)
    return apply_author_piercing_guard(result)
