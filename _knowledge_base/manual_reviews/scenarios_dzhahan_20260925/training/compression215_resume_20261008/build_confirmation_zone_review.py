"""Bind the latest 215 zone instruction to its exact archived market context."""
import hashlib
import json
from pathlib import Path
import sys

STAGE = Path(__file__).resolve().parent
ROOT = next(p for p in STAGE.parents if (p / 'knowledge_bot').is_dir())
sys.path.insert(0, str(ROOT))
from knowledge_bot.align_scenario_market import COLLECTION
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.prepare_market_training import DAY
from knowledge_bot.scenario_reviewed_confirmation_zone import REVIEW_SCHEMA
from knowledge_bot.train_market_scenario_models import load_prepared_cases


def run():
    t = COLLECTION / 'training'
    source = STAGE / 'author_entry215_zone.json'
    instruction = json.loads(source.read_text(encoding='utf-8'))
    case = next(c for c in load_prepared_cases(COLLECTION)[0] if c['scenario_id'] == 215)
    daily = load_case_history(COLLECTION, case, 'daily')
    hourly = load_case_history(COLLECTION, case, 'hourly')
    permission = case['signal_d1_open_time_ms'] + DAY
    known = instruction['confirmation_known_at_ms']
    assert instruction['level'] == case['level']
    assert instruction['signal_daily_open_ms'] == case['signal_d1_open_time_ms']
    assert instruction['market_symbol'] == case['market_symbol']
    assert instruction['market_category'] == case['market_category']
    assert instruction['author_reply_verbatim'] == 'Ждать зону 0,2–0,3%'
    bounds = next(row['snapshot']['sides']['long']['confirmation']['level_bounds']
        for row in (json.loads(line) for line in (t/'unified_setup_candidate/feature_states.jsonl').read_text().splitlines())
        if row['scenario_id'] == 215)
    def trim(bar):
        return {key: bar[key] for key in ('open_time_ms', 'close_time_ms', 'open', 'high', 'low', 'close')}
    review = dict(schema=REVIEW_SCHEMA, explicit_author_supervision=True,
        decision='wait_observed_0_2_to_0_3_percent_after_full_H1',
        scope='exact_reviewed_D1_confirmation_episode', direction='long',
        market_symbol=case['market_symbol'], market_category=case['market_category'],
        level=case['level'], level_bounds=bounds,
        daily_known_at_ms=permission, known_at_ms=known,
        signal_daily_bar=trim(next(b for b in daily if b['close_time_ms'] == permission)),
        hourly_bars=[trim(b) for b in hourly if permission <= b['open_time_ms'] and b['close_time_ms'] <= known],
        source_ref=source.relative_to(ROOT).as_posix(),
        source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
        source_quote=instruction['author_reply_verbatim'])
    target = STAGE / 'reviewed_confirmation_zone_inputs.json'
    target.write_text(json.dumps({'215': review}, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')
    print(target)


if __name__ == '__main__':
    run()
