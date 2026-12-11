"""Read-only Bybit minute history; validate every H1 aggregate against frozen data."""
from pathlib import Path
import json
import sys

ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'knowledge_bot').is_dir())
sys.path.insert(0, str(ROOT))
from knowledge_bot.align_scenario_market import COLLECTION, digest
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.evaluate_observed_entry_candidate import verify_minutes
from knowledge_bot.prepare_market_training import DAY, HOUR
from knowledge_bot.scenario_bybit_history import BybitHistoryClient
from knowledge_bot.train_market_scenario_models import load_prepared_cases

OUT = Path(__file__).resolve().parent


def main():
    cases = {c['scenario_id']: c for c in load_prepared_cases(COLLECTION)[0]}
    client = BybitHistoryClient(OUT / 'minutes/cache', retries=1, timeout=15)
    results = []
    for sid, start_hour, end_hour in ((185, 0, 5), (307, 0, 9), (260, 5, 15)):
        case = cases[sid]
        formation = case['signal_d1_open_time_ms'] + DAY
        path = OUT / f'minutes/{sid}.json'
        try:
            data = client.fetch_range(case['market_symbol'], '1m', formation + start_hour * HOUR,
                formation + end_hour * HOUR, category=case['market_category'])
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
            verified = verify_minutes(path, case, load_case_history(COLLECTION, case, 'hourly'))
            row = dict(scenario_id=sid, verified=True, minutes=len(verified['bars']),
                path=path.relative_to(ROOT).as_posix(), sha256=digest(path),
                all_H1_aggregates_match_frozen_history=True)
        except Exception as exc:
            row = dict(scenario_id=sid, verified=False, error=str(exc), error_type=type(exc).__name__)
        results.append(row)
        print(json.dumps(row), flush=True)
    (OUT / 'minutes_verification.json').write_text(json.dumps(dict(results=results,
        fetch_script_sha256=digest(Path(__file__))), indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
