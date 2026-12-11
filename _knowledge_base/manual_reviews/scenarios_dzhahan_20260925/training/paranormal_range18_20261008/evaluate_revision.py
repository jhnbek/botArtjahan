"""Full public API regression after the global PN range18 migration."""
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True
from knowledge_bot.active_scenario_model import predict_active_scenario
from knowledge_bot.align_scenario_market import COLLECTION
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.train_market_scenario_models import load_prepared_cases

KEYS = ('action', 'predicted_direction', 'chosen_direction', 'selected_setup',
        'reason', 'execution_signal', 'setup_cycle', 'setup_expiry')
sources = {}


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def record(p, expected=None):
    value = sha(p)
    assert expected is None or expected == value, str(p)
    sources[p.relative_to(ROOT).as_posix()] = value
    return p


def read(p):
    return json.loads(record(p).read_text(encoding='utf8'))


def save(name, value):
    with (OUT / name).open('x', encoding='utf8') as f:
        json.dump(value, f, ensure_ascii=False, indent=2, allow_nan=False)
        f.write('\n')


def main():
    checkpoint = read(OUT / 'source_checkpoint/TRAINING_STATE.json')
    code = {p.relative_to(ROOT).as_posix(): sha(p) for p in (ROOT / 'knowledge_bot').glob('*.py')}
    record(Path(__file__))
    manifest = read(OUT / 'candidate_active_model.json')
    record(ROOT / manifest['model_path'], manifest['model_sha256'])
    states = [json.loads(line) for line in record(T / checkpoint['latest_training_label_view']['path']).read_bytes().splitlines()]
    previous = {(r['scenario_id'], r['cutoff_ms']): r for r in
                read(T / 'general_chop_minute_audit_20261008/rounding_boundary_predictions.json')}
    assert len(states) == len(previous) == 2433
    reviews = {key: read(T / path) for key, path in checkpoint['current_context_review_inputs'].items()}
    for mapping in reviews.values():
        for review in mapping.values():
            if review.get('source_ref'):
                source = ROOT / review['source_ref']
                if not source.is_file():
                    source = COLLECTION / review['source_ref']
                record(source, review['source_sha256'])
    cases = {c['scenario_id']: c for c in load_prepared_cases(COLLECTION, feature_code_root=OUT / 'source_code/knowledge_bot')[0]}
    record(T / 'market_v2/cases.jsonl')
    histories, rows, changes, scores = {}, [], [], {v: Counter() for v in ('previous', 'current')}
    for index, state in enumerate(sorted(states, key=lambda s: (s['scenario_id'], s['cutoff_ms']))):
        sid, at = state['scenario_id'], state['cutoff_ms']
        case = cases[sid]
        if sid not in histories:
            histories[sid] = {tf: load_case_history(COLLECTION, case, tf) for tf in ('daily', 'hourly')}
            for tf in histories[sid]:
                record(COLLECTION / case[f'source_{tf}_cache'], case[f'source_{tf}_cache_sha256'])
        hist = histories[sid]
        raw = predict_active_scenario(hist['daily'], hist['hourly'], case['level'], at,
            case['signal_d1_open_time_ms'], manifest_path=OUT / 'candidate_active_model.json',
            level_bounds=state['snapshot']['sides']['long']['confirmation']['level_bounds'],
            price_event=dict(price=state['snapshot']['last_closed_price'], observed_at_ms=at),
            market_symbol=case['market_symbol'], market_category=case['market_category'],
            **{key: mapping.get(str(sid)) for key, mapping in reviews.items()})
        old = previous[sid, at]
        assert (old['label'], old['split']) == (state['label'], state['split'])
        row = dict(scenario_id=sid, cutoff_ms=at, label=state['label'], split=state['split'],
                   previous=old['current'], current={k: raw.get(k) for k in KEYS})
        ledger = raw['daily_prerequisite_ledger']
        extreme = ledger['close_at_extreme']
        row['PN_observation'] = {key: value for key, value in extreme.items()
            if key not in ('intraday_accumulation_review',)}
        row['daily_facts'] = [{k: f[k] for k in ('prerequisite_id', 'direction', 'confirmed')}
                             for f in ledger['facts']]
        if sid == 38:
            assert extreme['paranormal'] is True
            assert extreme['intraday_accumulation_confirmed'] is True
            assert not extreme['confirmed']
            assert raw['action'] != 'short'
        if any(row['previous'][k] != row['current'][k] for k in ('action', 'execution_signal')):
            changes.append(row)
        rows.append(row)
        for variant in scores:
            score, value, label = scores[variant], row[variant], state['label']
            score['states'] += 1
            if label in ('long', 'short'):
                score['positive_states'] += 1
                score['correct'] += value['action'] == label
                score['opposite'] += value['action'] not in ('wait', label)
            elif label == 'wait':
                score['wait_targets'] += 1
                score['signals_on_wait'] += bool(value['execution_signal'])
            else:
                score['unknown_not_scored'] += 1
        if (index + 1) % 300 == 0:
            print(f'Public boundary {index+1}/2433', flush=True)
    for name, value in {**sources, **code}.items():
        assert sha(ROOT / name) == value, ('source_changed_during_replay', name)
    save('PN_boundary_predictions.json', rows)
    save('PN_boundary_report.json', dict(states=len(rows), diagnostic_cases=len(histories),
        scores=scores, action_or_emission_changes=changes,
        changed_scenario_ids=sorted({row['scenario_id'] for row in changes}), labels_changed=False,
        corpus_scores_are_not_winrate=True, profitability_evaluated=False,
        PN_rule='High-Low>=1.8_author_prior_closed_ATR', accumulation_still_source_bound=True))
    save('PN_verification.json', dict(all_checks_passed=True,
        completed_utc=datetime.now(timezone.utc).isoformat(), public_calls=len(rows),
        states=len(rows), cases=len(histories), code_sha256=code, source_sha256=sources,
        outputs_sha256={name: sha(OUT / name) for name in
            ('PN_boundary_predictions.json', 'PN_boundary_report.json')}))
    print(json.dumps(dict(all_checks_passed=True, states=len(rows), scores=scores,
                         changed_states=len(changes)), ensure_ascii=False), flush=True)


if __name__ == '__main__':
    main()
