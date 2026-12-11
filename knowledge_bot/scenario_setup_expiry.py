"""Causal 30-hour lifetime for an unexecuted scenario's entry opportunity.

The formation time belongs to the scenario, never to its latest H1 confirmation
or quote. This controls entry signals only; it does not close existing trades.
"""
from .prepare_market_training import HOUR


SCENARIO_LIFETIME_MS = 30 * HOUR


def apply_setup_expiry(base, *, setup_known_at_ms, observed_at_ms=None):
    if type(setup_known_at_ms) is not int or setup_known_at_ms < 0:
        raise ValueError('invalid_setup_formation_time')
    prior = base.get('setup_expiry')
    cycle = base.get('setup_cycle')
    if (prior is not None and prior.get('setup_cycle') == cycle
            and prior.get('setup_known_at_ms') != setup_known_at_ms):
        raise ValueError('same_scenario_cannot_reset_formation_time')
    at = observed_at_ms
    if at is None:
        at = base.get('observed_at_ms', base.get('decision_time_ms'))
    if type(at) is not int or at < 0:
        raise ValueError('invalid_setup_observation_time')
    deadline = setup_known_at_ms + SCENARIO_LIFETIME_MS
    expiry = dict(rule_version='scenario_entry_expires_after_30h_v2',
                  setup_cycle=cycle, setup_known_at_ms=setup_known_at_ms, deadline_ms=deadline,
                  observed_at_ms=at, lifetime_ms=SCENARIO_LIFETIME_MS,
                  expired=at >= deadline, active=setup_known_at_ms <= at < deadline,
                  remaining_ms=max(0, deadline-at),
                  confirmation_or_zone_resets_clock=False,
                  existing_positions_closed=False)
    result = {**base, 'setup_expiry': expiry}
    if expiry['active']:
        return result
    reason = 'scenario_expired_after_30h' if expiry['expired'] else 'scenario_not_yet_formed'
    condition = {**(base.get('execution_condition') or {}),
                 'execution_signal': False, 'trigger': None,
                 'status': reason, 'setup_expiry': expiry}
    return {**result, 'action': 'wait', 'predicts_entry': False,
            'execution_signal': False, 'setup_ready': False,
            'reason': reason, 'execution_condition': condition}
