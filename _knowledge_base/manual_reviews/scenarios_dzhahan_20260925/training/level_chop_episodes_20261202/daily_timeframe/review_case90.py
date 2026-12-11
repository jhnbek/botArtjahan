"""Rebuild the revised HYPE supervision and verify its first eligible closed bar."""
import gzip
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
TRAINING = HERE.parent.parent
ROOT = next(p for p in TRAINING.parents if (p / 'knowledge_bot').is_dir())
sys.path.insert(0, str(ROOT))
from knowledge_bot.active_scenario_model import predict_active_scenario
from knowledge_bot.align_scenario_market import COLLECTION
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.prepare_market_training import DAY, HOUR
from knowledge_bot.unified_setup_pipeline import AUTHOR_ATR_SCHEMA, build_inputs


def main():
    cases = (json.loads(row) for row in (TRAINING/'market_v2/cases.jsonl').read_bytes().splitlines())
    case = next(c for c in cases if c['scenario_id'] == 90)
    daily, hourly = (load_case_history(COLLECTION, case, tf) for tf in ('daily', 'hourly'))
    source = TRAINING/'LP_runtime_guard_20261014/feature_states.jsonl.gz'
    with gzip.open(source, 'rb') as f:
        rows = list(f)
    original = {x['cutoff_ms']: x for row in rows if (x := json.loads(row))['scenario_id'] == 90}
    old_entry = original[case['decision_time_ms']]
    assert old_entry['label'] == 'long' and case['decision_time_ms'] == 1775728800000
    bounds = old_entry['snapshot']['sides']['long']['confirmation']['level_bounds']
    first = case['signal_d1_open_time_ms'] + DAY
    assert first + DAY == 1775779200000
    corrected, audit = [], []
    for at in range(first, first+DAY+HOUR, HOUR):
        closed = at == first + DAY
        signal_day = first if closed else first - DAY
        expected = 'long' if closed else 'wait'
        d = [b for b in daily if b['close_time_ms'] <= at]
        h = [b for b in hourly if b['close_time_ms'] <= at]
        args = (d, h, case['level'], at, signal_day)
        features, snapshot = build_inputs(*args, level_bounds=bounds, feature_schema=AUTHOR_ATR_SCHEMA)
        if at in original:
            assert original[at]['features'] == features and original[at]['snapshot'] == snapshot
        price = h[-1]['close']
        result = predict_active_scenario(*args, level_bounds=bounds,
            price_event=dict(observed_at_ms=at, price=price),
            market_category=case['market_category'], market_symbol=case['market_symbol'])
        assert result['action'] == expected and not result['automatic_order_execution_allowed']
        if closed:
            assert result['daily_chop_guard']['active']
            assert result['daily_chop_guard']['independent_setup']['elevated_reversal_risk']
        audit.append(dict(cutoff_ms=at, signal_daily_open_time_ms=signal_day,
                          action=expected, observed_close=price, reason=result['reason']))
        corrected.append(dict(scenario_id=90, group=case['group'], split=case['split'],
            cutoff_ms=at, label=expected, signal_daily_open_time_ms=signal_day,
            features=features, snapshot=snapshot, feature_schema=AUTHOR_ATR_SCHEMA))
    assert len(original) == 11 and len(corrected) == 25
    output = HERE/'training_states.jsonl'
    pending = output.with_suffix('.tmp')
    inserted = False
    with pending.open('wb') as out:
        for raw in rows:
            if json.loads(raw)['scenario_id'] != 90:
                out.write(raw)
            elif not inserted:
                for row in corrected:
                    out.write((json.dumps(row, ensure_ascii=False, separators=(',', ':'))+'\n').encode())
                inserted = True
    pending.replace(output)
    report = dict(scenario=90, old_entry_ms=case['decision_time_ms'], first_eligible_ms=first+DAY,
        source=source.relative_to(TRAINING).as_posix(), original_states=len(rows),
        revised_states=len(rows)-len(original)+len(corrected), original_case_states=len(original),
        revised_case_states=len(corrected), unaffected_rows_copied_verbatim=len(rows)-len(original),
        feature_schema=AUTHOR_ATR_SCHEMA, feature_parity_on_original_case_hours=True,
        prior_D1_open_ms=first-DAY, revised_signal_D1_open_ms=first, source_price_is_a_close=True,
        training_state_sha256=hashlib.sha256(output.read_bytes()).hexdigest(), hourly_replay=audit)
    (HERE/'case90_verification.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
    print(report['revised_states'], audit[-1])


if __name__ == '__main__':
    main()
