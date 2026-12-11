"""Bind the author's rejection to the exact closed H1 available before03:30."""
from pathlib import Path
import json
import hashlib
import sys

ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'knowledge_bot').is_dir())
sys.path.insert(0, str(ROOT))
from knowledge_bot.align_scenario_market import COLLECTION
from knowledge_bot.train_market_scenario_models import load_prepared_cases
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.prepare_market_training import DAY, HOUR

OUT = Path(__file__).resolve().parent
T = OUT.parent
FIELDS = ('open_time_ms', 'close_time_ms', 'open', 'high', 'low', 'close')


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def read(p):
    return json.loads(p.read_text(encoding='utf-8'))


def write(p, value):
    p.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')


def main():
    case = next(c for c in load_prepared_cases(COLLECTION)[0] if c['scenario_id'] == 307)
    author_path = T / 'early_entry260_and_chart307_20261007/author_307_rejection.json'
    author = read(author_path)
    assert author['scenario_id'] == 307 and author['rejected_signal']['direction'] == 'short'
    daily, hourly = (load_case_history(COLLECTION, case, tf) for tf in ('daily', 'hourly'))
    permission = case['signal_d1_open_time_ms'] + DAY
    known = permission + 3 * HOUR
    signal = next(b for b in daily if b['open_time_ms'] == case['signal_d1_open_time_ms'])
    bars = [b for b in hourly if permission <= b['open_time_ms'] < known]
    assert len(bars) == 3 and bars[-1]['close_time_ms'] == known
    states_path = T / 'confirmation_distance_20261002/training_states.jsonl'
    state = next(json.loads(line) for line in states_path.read_bytes().splitlines() if json.loads(line)['scenario_id'] == 307)
    bounds = state['snapshot']['sides']['long']['confirmation']['level_bounds']
    review = dict(schema='reviewed_H1_false_breakout_direction_veto_v1',
        explicit_author_supervision=True,
        decision='reject_this_H1_LP_as_D1_tie_confirmation',
        scope='exact_reviewed_closed_H1_confirmation_only', forbidden_direction='short',
        market_symbol=case['market_symbol'], market_category=case['market_category'],
        level=case['level'], level_bounds=bounds,
        source_ref=author_path.relative_to(ROOT).as_posix(), source_sha256=sha(author_path),
        daily_known_at_ms=permission, known_at_ms=known,
        signal_daily_bar={k: signal[k] for k in FIELDS},
        hourly_bars=[{k: b[k] for k in FIELDS} for b in bars])
    write(OUT / 'review_inputs.json', {'307': review})
    last = bars[-1]
    body = abs(last['close'] - last['open'])
    upper = last['high'] - max(last['open'], last['close'])
    lower = min(last['open'], last['close']) - last['low']
    paths = [author_path, states_path, COLLECTION / 'images/1H_307.jpg']
    paths += [COLLECTION / case[f'source_{tf}_cache'] for tf in ('daily', 'hourly')]
    details = dict(author_source=review['source_ref'], author_source_sha256=review['source_sha256'],
        original_H1_caption='нету реакции на ложный пробой; ближний ретест через лп; твх в лонг после1атр на часовике',
        rejected_signal=author['rejected_signal'], known_at_ms=known,
        feature_measurements_not_automatic_thresholds=dict(body=body, upper_wick=upper,
            lower_wick=lower, lower_wick_to_body=lower/body, upper_wick_to_body=upper/body,
            penetration_beyond_level=last['high']-case['level'],
            penetration_percent=(last['high']/case['level']-1)*100),
        author_did_not_specify_universal_wick_ratio=True,
        reject_only_using_this_H1_to_resolve_tie=True,
        long_not_created_by_veto=True, daily_votes_unchanged=True,
        event_hour03_to04_OHLC_excluded=True,
        explicit_author_review_not_blind_test_or_automatic_detector=True,
        source_sha256={p.relative_to(ROOT).as_posix(): sha(p) for p in paths},
        script_sha256=sha(Path(__file__)), review_inputs_sha256=sha(OUT / 'review_inputs.json'))
    write(OUT / 'review_inputs_verification.json', details)
    print(json.dumps(dict(known_at_ms=known, bars=len(bars), upper_wick=upper, lower_wick=lower, body=body)))


if __name__ == '__main__':
    main()
