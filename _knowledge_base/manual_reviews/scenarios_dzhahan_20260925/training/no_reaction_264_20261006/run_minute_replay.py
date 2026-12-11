"""Causal observed-price replay of the explicitly reviewed adhesion example."""
import json
from datetime import datetime, timezone
from pathlib import Path

from knowledge_bot.align_scenario_market import COLLECTION, digest
from knowledge_bot.evaluate_confirmation_zone_policy import write
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.evaluate_observed_entry_candidate import verify_minutes
from knowledge_bot.train_market_scenario_models import load_prepared_cases
from knowledge_bot.scenario_daily_prerequisite_ledger import predict_daily_majority_candidate
from knowledge_bot.scenario_entry_execution import consume_once
from knowledge_bot.prepare_market_training import DAY, HOUR


def run():
    t = COLLECTION / 'training'
    out = t / 'no_reaction_264_20261006'
    case = next(c for c in load_prepared_cases(COLLECTION)[0] if c['scenario_id'] == 264)
    daily, hourly = [load_case_history(COLLECTION, case, tf) for tf in ('daily', 'hourly')]
    review = json.loads((out / 'review_inputs.json').read_text(encoding='utf-8'))['264']
    if digest(COLLECTION / review['source_ref']) != review['source_sha256']:
        raise ValueError('author_source_hash_mismatch')
    model = json.loads((t / 'unified_setup_candidate/model.json').read_text(encoding='utf-8'))
    state = next(json.loads(line) for line in
        (t / 'confirmation_distance_20261002/training_states.jsonl').read_text(encoding='utf-8').splitlines()
        if json.loads(line)['scenario_id'] == 264)
    bounds = state['snapshot']['sides']['long']['confirmation']['level_bounds']
    data = verify_minutes(out / 'minutes/264.json', case, hourly)
    memory = None
    decisions = []
    previous = next(b['close'] for b in hourly if b['close_time_ms'] == data['start_ms'])
    first_decision = None
    for bar in data['bars']:
        for key, at in (('open', bar['open_time_ms']), ('close', bar['close_time_ms'])):
            price = bar[key]
            cutoff = at // HOUR * HOUR
            result = predict_daily_majority_candidate(daily, hourly, case['level'], cutoff,
                case['signal_d1_open_time_ms'], model, level_bounds=bounds,
                no_reaction_review=review, market_symbol=case['market_symbol'],
                market_category=case['market_category'],
                price_event=dict(price=price, previous_price=previous, observed_at_ms=at))
            result, memory = consume_once(result, memory)
            row = dict(observed_at_ms=at, utc=datetime.fromtimestamp(at/1000, timezone.utc).isoformat(),
                observed_price=price, previous_price=previous, action=result['action'],
                reason=result['reason'], setup_cycle=result['setup_cycle'],
                duplicate_suppressed=result.get('duplicate_signal_suppressed', False))
            decisions.append(row)
            if result['execution_signal'] and first_decision is None:
                first_decision = result
            previous = price
    signals = [r for r in decisions if r['action'] in ('long', 'short')]
    expected = case['signal_d1_open_time_ms'] + DAY + 2*HOUR + 11*60_000
    checks = dict(exact_60_M1_match_H1=len(data['bars']) == 60,
        one_observed_entry=len(signals) == 1,
        first_observed_entry_02_11=bool(signals) and signals[0]['observed_at_ms'] == expected,
        first_observed_price_634_1=bool(signals) and signals[0]['observed_price'] == 634.1,
        long_only=all(r['action'] != 'short' for r in decisions),
        no_entry_before_observed_breakout=all(r['action'] == 'wait' for r in decisions if r['observed_at_ms'] < expected),
        expiry_anchor_preserved=first_decision is not None and
            first_decision['setup_expiry']['setup_known_at_ms'] == case['signal_d1_open_time_ms'] + DAY)
    if not all(checks.values()):
        raise ValueError(checks)
    write(out / 'minute_replay.json', dict(scenario_id=264, checks=checks, signals=signals,
        first_decision=first_decision, decisions=decisions, explicit_author_supervision=True,
        source_sha256={str(p):digest(p) for p in [out/'review_inputs.json',
            out/'author_instruction.json',out/'minutes/264.json',out/'minutes/verification.json',
            t/'unified_setup_candidate/model.json']},
        code_sha256={str(p):digest(p) for p in [Path(__file__),
            Path('knowledge_bot/scenario_daily_prerequisite_ledger.py'),
            Path('knowledge_bot/scenario_no_reaction_review.py'),
            Path('knowledge_bot/scenario_no_reaction_breakout.py')]},
        exact_fill_assumed=False, profit_recomputed=False))
    print(json.dumps(dict(checks=checks, signals=signals), indent=2))


if __name__ == '__main__':
    run()
