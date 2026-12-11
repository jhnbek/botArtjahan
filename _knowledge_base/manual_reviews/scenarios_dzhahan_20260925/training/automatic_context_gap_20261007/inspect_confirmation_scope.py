"""Inventory existing prior-ATR/chop geometry; do not infer an entry policy."""
from collections import Counter
import json
from pathlib import Path

import check_context_dependency as helpers

p, ROOT, T, OUT = helpers.p, helpers.ROOT, helpers.T, helpers.OUT


def main():
    states = [json.loads(line) for line in (T/'confirmation_distance_20261002/training_states.jsonl').read_bytes().splitlines()]
    cases, _, _ = p.load_prepared_cases(p.COLLECTION)
    cases = {c['scenario_id']: c for c in cases}
    model = p.read(T/'unified_setup_candidate/model.json')
    histories = {}
    rows = []
    for state in states:
        sid, cutoff = state['scenario_id'], state['cutoff_ms']
        c = cases[sid]
        if sid not in histories:
            histories[sid] = {tf: p.load_case_history(p.COLLECTION, c, tf) for tf in ('daily', 'hourly')}
        h = histories[sid]
        bounds = state['snapshot']['sides']['long']['confirmation']['level_bounds']
        args = (h['hourly'], c['level'], cutoff, c['signal_d1_open_time_ms'])
        event = dict(price=state['snapshot']['last_closed_price'], observed_at_ms=cutoff)
        kwargs = dict(level_bounds=bounds, price_event=event)
        base = p.execution_from_inputs(h['daily'], *args, model, state['features'], state['snapshot'], **kwargs)
        base = p.apply_prior_atr_chop(base, *args, **kwargs)
        rule = base.get('prior_atr_chop') or {}
        if not rule.get('applies'):
            continue
        base = p.apply_entry_revision(base, *args, **kwargs)
        condition = base.get('execution_condition') or {}
        side = base['predicted_direction']
        known = condition.get('full_H1_known_at_ms')
        bar = next((b for b in h['hourly'] if b['close_time_ms'] == known), None)
        distance = None if bar is None else abs(bar['close']/c['level']-1)
        rows.append(dict(scenario_id=sid, split=state['split'], cutoff_ms=cutoff, utc=p.utc(cutoff),
            label=state['label'], direction=side, selected_setup=base['selected_setup'],
            current_pre_policy_action=base['action'], level=c['level'],
            original_D1_permission_ms=c['signal_d1_open_time_ms']+p.DAY,
            full_H1_known_at_ms=known, full_H1_close=None if bar is None else bar['close'],
            full_H1_close_distance_fraction=distance,
            full_H1_close_farther_than_0_3_percent=None if distance is None else distance>.003+1e-12,
            current_price=event['price'], prior_context=rule,
            current_family_still_D1_continuation=base['selected_setup']=='daily_breakout_continuation'))
    helpers.write('confirmation_scope.json', dict(
        status='geometry_inventory_only_automatic_policy_not_enabled',
        state_count=len(states), cases=len(cases), qualifying_states=len(rows),
        qualifying_scenario_ids=sorted({r['scenario_id'] for r in rows}),
        per_split=dict(Counter(r['split'] for r in rows)),
        source_sha256={name:p.digest(T/name) for name in ('confirmation_distance_20261002/training_states.jsonl','unified_setup_candidate/model.json')},
        inspector_sha256=p.digest(Path(__file__)),
        awaiting_author_general_scope_answer=True, rows=rows))
    print(json.dumps([dict(scenario_id=sid,
        observations=[{k:r[k] for k in ('utc','label','direction','full_H1_close_distance_fraction','selected_setup')}
                      for r in rows if r['scenario_id']==sid]) for sid in sorted({r['scenario_id'] for r in rows})]))


if __name__ == '__main__':
    main()
