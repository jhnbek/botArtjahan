"""Versioned adaptation of the prior verified continuous scanner."""
from pathlib import Path
OUT=Path(__file__).resolve().parent
old=OUT.parent/'portfolio_sep_2r_20261007/scan_latest.py'
s=old.read_text('utf8')
s=s.replace('from knowledge_bot.unified_setup_pipeline import build_inputs', '''from knowledge_bot.unified_setup_pipeline import build_inputs as original_build_inputs
from knowledge_bot.active_scenario_model import load_active_model, predict_active_scenario
from knowledge_bot.scenario_daily_prerequisite_ledger import AUTHOR_DAILY_SCALE
from knowledge_bot.scenario_reviewed_reverse_lp_atr import apply_reviewed_reverse_lp_atr
from knowledge_bot.scenario_full_h1_zone_tie import apply_full_h1_zone_tie
from knowledge_bot.scenario_reviewed_h1_lp_veto import apply_reviewed_h1_lp_veto
from knowledge_bot.scenario_automatic_confirmation_zone import (AUTO_POLICY,
    select_automatic_confirmation_policy, apply_automatic_confirmation_selection)
from knowledge_bot.scenario_reviewed_confirmation_zone import apply_reviewed_confirmation_zone
from knowledge_bot.scenario_automatic_chop_atr import apply_automatic_chop_atr
from knowledge_bot.scenario_reviewed_chop_atr import apply_reviewed_chop_atr
from knowledge_bot.scenario_reviewed_entry_family import apply_reviewed_entry_family
from knowledge_bot.scenario_hourly_direction_guard import apply_hourly_direction_guard
from knowledge_bot.scenario_daily_direction_guard import apply_daily_direction_guard

def build_inputs(*args, **kwargs):
    return original_build_inputs(*args, feature_schema='joint_closed_context_author_ATR_LP_prebar_v3', **kwargs)
''')
start=s.index('def execute_cached(')
end=s.index('\n\ndef load_sources',start)
s=s[:start]+'''def execute_cached(daily, hourly, level, cutoff, signal_open, model, features, snapshot,
                   frozen_ledger, assessment, event):
    """Current public author-ATR chain, caching closed features and D1 ledger only."""
    ledger = {**frozen_ledger, "cutoff_ms": cutoff}
    common = (hourly, level, cutoff, signal_open)
    args = (daily, hourly, level, cutoff, signal_open)
    def base_policy(policy):
        base = execution_from_inputs(*args, model, features, snapshot,
            price_event=event, daily_scale_method=AUTHOR_DAILY_SCALE)
        base = apply_prior_atr_chop(base, *common, price_event=event)
        base = apply_entry_revision(base, *common, price_event=event)
        base = apply_confirmation_zone_policy(base, *common, entry_policy=policy, price_event=event)
        base = apply_pre_daily_reclaim(base, *common, price_event=event)
        base = apply_daily_tie_confirmation(base, ledger, assessment, *common)
        base = apply_reviewed_no_reaction_breakout(base, ledger, assessment, *common, price_event=event)
        base = {**base, "daily_prerequisite_ledger": ledger,
            "majority_registry_complete": False, "candidate_promoted": False}
        base = apply_retained_chop_breakout(base, *args, entry_policy=policy, price_event=event)
        base = apply_reviewed_reverse_lp_atr(base, *args, entry_policy=policy,
            price_event=event, daily_scale_method=AUTHOR_DAILY_SCALE)
        base = apply_full_h1_zone_tie(base, *args, price_event=event)
        return apply_reviewed_h1_lp_veto(base, *args, price_event=event)
    raw = base_policy('at_confirmation')
    selection = select_automatic_confirmation_policy(raw, *common, price_event=event)
    result = base_policy('after_full_H1_zone') if selection['selected_policy']=='after_full_H1_zone' else raw
    result = apply_automatic_confirmation_selection(raw, result, selection, *common, price_event=event)
    result = apply_reviewed_confirmation_zone(result, *args, price_event=event)
    result = apply_automatic_chop_atr(result, *args, entry_policy=AUTO_POLICY, price_event=event)
    result = apply_reviewed_chop_atr(result, *args, entry_policy=AUTO_POLICY, price_event=event)
    result = apply_reviewed_entry_family(result, *args, entry_policy=AUTO_POLICY, price_event=event)
    result = apply_hourly_direction_guard(result, *args, price_event=event)
    return apply_daily_direction_guard(result, daily, level, cutoff, signal_open, price_event=event)
'''+s[end:]
s=s.replace('model_path = TRAINING / "unified_setup_candidate/model.json"\n    if digest(model_path) != MODEL_SHA:\n        raise ValueError("frozen_model_changed")\n    record(model_path)\n    return data, json.loads(model_path.read_text(encoding="utf-8")), source', '''manifest_path = TRAINING / 'ACTIVE_SCENARIO_MODEL.json'
    manifest = json.loads(manifest_path.read_text('utf8'))
    model_path = ROOT / manifest['model_path']
    model = load_active_model()
    record(manifest_path)
    record(model_path)
    return data, model, source''')
s=s.replace('actual = predict_with_retained_chop_breakout(d, h, level, cutoff, permission-DAY,\n            model, entry_policy="at_confirmation", price_event=event,\n            market_symbol=symbol, market_category="linear")', '''actual = predict_active_scenario(d, h, level, cutoff, permission-DAY,
            price_event=event, market_symbol=symbol, market_category="linear")
        actual.pop('active_model')''')
s=s.replace('level_path = OLD / "levels"', 'level_path = STAGE / "levels"')
s=s.replace('market_symbol=symbol, market_category="linear")\n            assessment', 'market_symbol=symbol, market_category="linear", daily_scale_method=AUTHOR_DAILY_SCALE)\n            assessment')
s=s.replace('entry_policy="at_confirmation", manual_review_inputs_supplied=False', 'entry_policy=AUTO_POLICY, manual_review_inputs_supplied=False')
s=s.replace('entry_policy="at_confirmation", automatic_entry_policy_selector_trained=False', 'entry_policy=AUTO_POLICY, automatic_entry_policy_selector_trained=False')
s=s.replace('Explicit per-scenario confirmation-zone and review inputs are unavailable in a continuous stream; default at_confirmation is used.', 'Active automatic prior-ATR chop zone policy is used; source-bound qualitative reviews remain unavailable for new dates.')
s=s.replace('MODEL_SHA = "519fe364caf607d4803540511b3f7afced20e41d925aeeb10cc3e16dc32013bd"', '# Model selected strictly by current active manifest.')
(OUT/'scan_current.py').write_text(s,encoding='utf8')
