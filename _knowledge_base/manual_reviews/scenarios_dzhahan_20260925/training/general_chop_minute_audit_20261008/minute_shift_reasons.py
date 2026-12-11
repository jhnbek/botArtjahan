"""Explain signal shifts using only the frozen saved before/after M1 replay."""
from datetime import datetime, timezone
import gzip
import hashlib
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def utc(at):
    return None if at is None else datetime.fromtimestamp(at/1000, timezone.utc).isoformat()


def brief(s):
    return None if s is None else {k: s[k] for k in ('utc', 'at_ms', 'price', 'action', 'selected_setup')}


def main():
    v = read(OUT/'minute_verification.json')
    assert v['all_checks_passed']
    for name, value in v['artifacts_sha256'].items():
        assert sha(OUT/name) == value
    rows = []
    changed_sides = 0
    first_changed = 0
    for sid in v['cases']:
        case = read(OUT/f'minute_case_{sid}.json')
        with gzip.open(OUT/case['quote_file'], 'rt', encoding='utf-8') as f:
            quotes = {q['at_ms']: q for q in (json.loads(line) for line in f)}
        sides = []
        for side in ('long', 'short'):
            old, new = (case['first_signal_per_side'][variant][side] for variant in ('before', 'current'))
            identity = lambda r: None if r is None else (r['at_ms'], r['price'], r['action'])
            changed = identity(old) != identity(new)
            item = dict(direction=side, changed=changed, previous_first=brief(old), current_first=brief(new))
            if changed:
                changed_sides += 1
                assert new is not None, 'Existing first-side entry lost'
                raw = new['decision']
                auto = raw.get('automatic_chop_atr') or {}
                assert raw['selected_setup'] == 'automatic_tied_D1_chop_ATR'
                assert auto['previous_action'] == 'wait'
                q = quotes[new['at_ms']]
                previous = q['before']['raw']
                assert previous['action'] == 'wait' and not previous['execution_signal']
                counts = auto['prerequisite_counts']
                assert counts['long'] == counts['short'] and counts['long'] > 0
                observation = auto['market_observation']
                comparison = auto['quote_comparison']
                assert comparison['threshold_met'] and comparison['band_held']
                assert observation['first_post_D1_chop_known_at_ms'] <= raw['decision_time_ms'] <= new['at_ms']
                old_trigger = None if old is None else old['decision'].get('execution_condition') or {}
                item.update(
                    cause='Confirmed general positive-D1-tie + already-closed H1 chop + observed one-author-H1-ATR supplements the earlier WAIT.',
                    previous_decision_at_same_quote=previous,
                    original_later_trigger=None if old_trigger is None else {k: old_trigger.get(k) for k in
                        ('trigger', 'status', 'confirmation_known_at_ms', 'full_H1_known_at_ms', 'observed_price')},
                    lead_minutes=None if old is None else (old['at_ms']-new['at_ms'])//60_000,
                    D1_counts=counts, D1_votes=auto['prerequisite_votes_changed'],
                    closed_context_cutoff_ms=raw['decision_time_ms'], closed_context_cutoff_utc=utc(raw['decision_time_ms']),
                    first_chop_known_at_ms=observation['first_post_D1_chop_known_at_ms'],
                    first_chop_known_at_utc=utc(observation['first_post_D1_chop_known_at_ms']),
                    quote_comparison=comparison, prior_ATR_chop=observation['prior_ATR_chop'],
                    automatic_confirmation_selection=raw.get('automatic_confirmation_zone_selection'),
                    original_expiry=raw['setup_expiry'],
                    preserved_original_D1_clock=True, model_or_label_change_used=False,
                    no_future_H1_extremes_used=auto['ongoing_H1_high_low_used_for_signal'] is False,
                    source_general_rule=auto['source'])
                item['prerequisite_votes_changed'] = item.pop('D1_votes')
            sides.append(item)
        a, b = (case['first_chronological_signal'][k] for k in ('before', 'current'))
        identity = lambda r: None if r is None else (r['at_ms'], r['price'], r['action'])
        first_diff = identity(a) != identity(b)
        first_changed += first_diff
        rows.append(dict(scenario_id=sid, symbol=case['symbol'], level=case['level'],
            first_chronological_signal_changed=first_diff,
            first_chronological_before=brief(a), first_chronological_current=brief(b),
            directions=sides))
    result = dict(schema='general_chop_M1_signal_shift_reasons_v1', all_checks_passed=True,
        records=rows, changed_first_sides=changed_sides,
        changed_first_chronological_episodes=first_changed,
        strict_scope='Before any potential new review of case38 D1 compression/rounding. Existing published runtime and mappings only.',
        explanation_uses_saved_public_outputs_only=True,
        first_observed_M1_open_is_not_continuous_tick_first_touch=True,
        both_side_signals_do_not_prove_two_filled_orders_or_positions=True,
        earlier_signal_is_not_claimed_better=True, no_labels_reassigned=True,
        source_sha256=v['artifacts_sha256'], script_sha256=sha(Path(__file__)))
    path = OUT/'minute_shift_reasons.json'
    with path.open('x', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2, allow_nan=False); f.write('\n')
    print(json.dumps(dict(checked=True, changed_first_sides=changed_sides,
        changed_first_chronological_episodes=first_changed, sha256=sha(path))))


if __name__ == '__main__':
    main()
