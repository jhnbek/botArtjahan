"""Independently check ablation outputs against the public inference interface."""
import json
from pathlib import Path

import check_context_dependency as run

p, T, OUT = run.p, run.T, run.OUT


def main():
    verification = p.read(OUT/'verification.json')
    for path, digest in verification['source_sha256'].items():
        assert p.digest(run.ROOT/path) == digest, path
    assert p.digest(OUT/'check_context_dependency.py') == verification['script_sha256']
    rows = p.read(OUT/'boundary_predictions.json')
    cases, _, _ = p.load_prepared_cases(p.COLLECTION)
    cases = {c['scenario_id']:c for c in cases}
    states = {(s['scenario_id'],s['cutoff_ms']):s for s in
              [json.loads(line) for line in (T/'confirmation_distance_20261002/training_states.jsonl').read_bytes().splitlines()]}
    model = p.read(T/'unified_setup_candidate/model.json')
    policies = {int(k):v for k,v in p.read(T/'confirmation_distance_20261002/report.json')['explicit_policies'].items()}
    checked = []
    for sid in (129,145,185,195,260,262,264,273,283,307):
        c = cases[sid]
        history = {tf:p.load_case_history(p.COLLECTION,c,tf) for tf in ('daily','hourly')}
        for row in (r for r in rows if r['scenario_id']==sid):
            cutoff = row['cutoff_ms']
            state = states[sid,cutoff]
            event = dict(price=state['snapshot']['last_closed_price'], observed_at_ms=cutoff)
            bounds = state['snapshot']['sides']['long']['confirmation']['level_bounds']
            for mode in ('without_context_reviews','without_both'):
                selected_policy = policies.get(sid,'at_confirmation') if mode=='without_context_reviews' else 'at_confirmation'
                actual = run.predict_with_reviewed_h1_lp_veto(history['daily'],history['hourly'],c['level'],cutoff,
                    c['signal_d1_open_time_ms'],model,entry_policy=selected_policy,level_bounds=bounds,
                    price_event=event,market_symbol=c['market_symbol'],market_category=c['market_category'])
                assert p.describe(actual)==row['decisions'][mode],(sid,cutoff,mode)
                checked.append(dict(scenario_id=sid,cutoff_ms=cutoff,mode=mode,exact_match=True))
    summary = p.read(OUT/'boundary_summary.json')
    assert len(rows)==2433 and len({r['scenario_id'] for r in rows})==404
    actions = [r for r in rows if r['decisions']['reviewed']['action']!=r['decisions']['without_both']['action']]
    assert {r['scenario_id'] for r in actions}=={129,195,262,264}
    assert sum(s['correct_boundary_actions'] for s in summary['modes']['reviewed'].values())==34
    assert sum(s['correct_boundary_actions'] for s in summary['modes']['without_both'].values())==33
    minutes = {r['scenario_id']:r for r in p.read(OUT/'minute_replay.json')}
    assert sum(r['observations'] for r in minutes.values())==2880
    assert minutes[307]['first_per_original_D1_level']['without_both'][0]['decision']['action']=='short'
    assert minutes[307]['first_per_original_D1_level']['reviewed'][0]['decision']['action']=='long'
    assert minutes[260]['first_per_original_D1_level']['reviewed']==minutes[260]['first_per_original_D1_level']['without_both']
    run.write('independent_verification.json',dict(all_checks_passed=True,public_calls=len(checked),checks=checked,
        action_change_ids=[129,195,262,264],minute_observations=2880,
        source_sha256={f.name:p.digest(f) for f in [OUT/'boundary_predictions.json',OUT/'minute_replay.json',OUT/'verification.json']},
        verifier_sha256=p.digest(Path(__file__))))
    print(json.dumps(dict(all_checks_passed=True,independent_public_calls=len(checked))))


if __name__=='__main__':
    main()
