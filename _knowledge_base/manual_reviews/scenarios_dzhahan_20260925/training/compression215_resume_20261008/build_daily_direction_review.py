"""Bind the author's final307 D1 direction without adding prerequisite votes."""
import hashlib
import json
from pathlib import Path
import sys

STAGE = Path(__file__).resolve().parent
ROOT = next(p for p in STAGE.parents if (p/'knowledge_bot').is_dir())
sys.path.insert(0, str(ROOT))
from knowledge_bot.align_scenario_market import COLLECTION
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.prepare_market_training import DAY
from knowledge_bot.scenario_daily_direction_guard import REVIEW_SCHEMA
from knowledge_bot.train_market_scenario_models import load_prepared_cases


def run():
    source = STAGE/'author_307_D1_long_context.json'
    instruction = json.loads(source.read_text(encoding='utf-8'))
    case = next(c for c in load_prepared_cases(COLLECTION)[0] if c['scenario_id'] == 307)
    known = case['signal_d1_open_time_ms']+DAY
    bars = load_case_history(COLLECTION, case, 'daily')
    signal = next(b for b in bars if b['close_time_ms'] == known)
    review = dict(schema=REVIEW_SCHEMA, explicit_author_supervision=True,
        scope='exact_reviewed_original_D1_episode',
        confirmed_direction=instruction['interpretation']['confirmed_direction'],
        market_symbol=case['market_symbol'], market_category=case['market_category'], level=case['level'],
        known_at_ms=known, signal_daily_bar={k: signal[k] for k in
            ('open_time_ms', 'close_time_ms', 'open', 'high', 'low', 'close')},
        source_ref=source.relative_to(ROOT).as_posix(),
        source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(), source_quote=instruction['author_quote'])
    target = STAGE/'reviewed_daily_direction_inputs.json'
    target.write_text(json.dumps({'307': review}, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')
    print(target)


if __name__ == '__main__':
    run()
