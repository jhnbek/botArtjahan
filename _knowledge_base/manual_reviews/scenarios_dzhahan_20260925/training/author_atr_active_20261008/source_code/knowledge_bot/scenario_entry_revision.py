"""Combined research entry revision; no baseline replacement or live orders.

Restore a selected full confirmation ending pre-D1 chop, and distinguish a
distant first preconfirmed impulse from its later closed H1 false return.
The underlying prior-ATR family still has an unresolved author disagreement;
the composite is an experiment, not a globally validated strategy selector.
"""
from .scenario_prior_atr_chop import predict_with_prior_atr_chop
from .scenario_extended_confirmation_retest import apply_extended_confirmation_retest
from .scenario_pre_daily_chop_confirmation import apply_pre_daily_chop_confirmation


def apply_entry_revision(base,hourly,level,cutoff,signal_daily_open,*,
                         level_bounds=None,price_event=None):
    """Apply new routes to an already evaluated prior-ATR decision."""
    result=apply_extended_confirmation_retest(base,hourly,level,cutoff,signal_daily_open,
        level_bounds=level_bounds,price_event=price_event)
    result=apply_pre_daily_chop_confirmation(result,hourly,level,cutoff,signal_daily_open,
        level_bounds=level_bounds,price_event=price_event)
    return {**result,'entry_revision':'pre_D1_chop_and_extended_confirmation_retest_v1',
            'strategy_family_selection_validated':False,'research_only':True,
            'automatic_order_execution_allowed':False}


def predict_entry_revision(daily,hourly,level,cutoff,signal_daily_open,model,*,
                           level_bounds=None,price_event=None, daily_scale_method='legacy_prior_TR14'):
    base=predict_with_prior_atr_chop(daily,hourly,level,cutoff,signal_daily_open,model,
        level_bounds=level_bounds,price_event=price_event, daily_scale_method=daily_scale_method)
    return apply_entry_revision(base,hourly,level,cutoff,signal_daily_open,
        level_bounds=level_bounds,price_event=price_event)
