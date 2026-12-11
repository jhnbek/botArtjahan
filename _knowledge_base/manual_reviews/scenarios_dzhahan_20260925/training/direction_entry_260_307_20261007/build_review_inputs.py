"""Bind already reviewed reverse-LP examples to their exact closed market bars.

The source images and old direct author instruction supply qualitative labels.
This is supervised research input, not an automatic no-reaction detector. No
parameter is fitted to test307; the family and ATR rule are supported by train185.
"""
from pathlib import Path
import hashlib
import json
import sys

ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'knowledge_bot').is_dir())
sys.path.insert(0, str(ROOT))
from knowledge_bot.align_scenario_market import COLLECTION
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.prepare_market_training import DAY, HOUR
from knowledge_bot.train_market_scenario_models import load_prepared_cases

OUT = Path(__file__).resolve().parent
T = OUT.parent
FIELDS = ('open_time_ms', 'close_time_ms', 'open', 'high', 'low', 'close')


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def read(p):
    return json.loads(p.read_text(encoding='utf-8'))


def write(p, v):
    p.write_text(json.dumps(v, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')


def main():
    cases = {c['scenario_id']: c for c in load_prepared_cases(COLLECTION)[0]}
    states_path = T / 'confirmation_distance_20261002/training_states.jsonl'
    states = [json.loads(line) for line in states_path.read_bytes().splitlines()]
    author_path = T / 'author_h1_atr_corrections_20260928.json'
    author = {r['scenario_id']: r for r in read(author_path)['instructions']}
    inputs, sources, records = {}, {}, []
    for sid, hours in ((185, 3), (307, 6)):
        case = cases[sid]
        assert author[sid]['direction'] == 'long'
        daily = load_case_history(COLLECTION, case, 'daily')
        hourly = load_case_history(COLLECTION, case, 'hourly')
        permission = case['signal_d1_open_time_ms'] + DAY
        known = permission + hours * HOUR
        bars = [b for b in hourly if permission <= b['open_time_ms'] < known]
        assert len(bars) == hours
        assert all(b['close_time_ms'] <= known for b in bars)
        signal = next(b for b in daily if b['open_time_ms'] == case['signal_d1_open_time_ms'])
        state = next(s for s in states if s['scenario_id'] == sid)
        bounds = state['snapshot']['sides']['long']['confirmation']['level_bounds']
        paths = [author_path, states_path] + [COLLECTION / case[f'source_{tf}_cache'] for tf in ('daily', 'hourly')]
        paths += [COLLECTION / f'images/{tf}_{sid}.jpg' for tf in ('1D', '1H')]
        local_sources = {p.relative_to(ROOT).as_posix(): sha(p) for p in paths}
        sources.update(local_sources)
        record = dict(scenario_id=sid, split=case['split'],
            provenance='existing author images and direct saved ATR correction; manually inspected',
            direct_author_text=author[sid]['author_text'],
            interpretation=(
                'D1 caption explicitly permits LONG if tomorrow has no LP reaction. H1 caption: no pullback after strong rise, accumulation near level, one H1 ATR entry.' if sid == 185 else
                'H1 caption: no reaction to LP, nearby retest through LP, LONG after one H1 ATR.'),
            reviewed_context_known_at_ms=known,
            reviewed_context_excludes_entry_H1=True,
            closed_prefix_only=True, automatic_detector_claimed=False,
            training_basis_scenario_id=185,
            test_used_for_parameter_fitting=False,
            test_is_author_reviewed_not_blind=True,
            source_sha256=local_sources)
        record_path = OUT / f'source_review_{sid}.json'
        write(record_path, record)
        records.append(record)
        inputs[str(sid)] = dict(schema='author_reviewed_reverse_LP_ATR_v1',
            explicit_author_supervision=True, source_ref=record_path.relative_to(ROOT).as_posix(),
            source_sha256=sha(record_path), market_symbol=case['market_symbol'],
            market_category=case['market_category'], level=case['level'], level_bounds=bounds,
            direction='long', signal_daily_bar={k: signal[k] for k in FIELDS},
            daily_known_at_ms=permission, known_at_ms=known,
            hourly_bars=[{k: b[k] for k in FIELDS} for b in bars],
            no_false_breakout_reaction_confirmed=True, entry_trigger='observed_one_H1_ATR')
    write(OUT / 'review_inputs.json', inputs)
    write(OUT / 'review_inputs_verification.json', dict(source_sha256=sources,
        script_sha256=sha(Path(__file__)), review_inputs_sha256=sha(OUT / 'review_inputs.json'),
        bound_source_reviews_sha256={f'source_review_{sid}.json': sha(OUT / f'source_review_{sid}.json') for sid in (185, 307)},
        existing_author_labels_reused=True, new_author_answers_invented=False,
        entry_hour_high_low_not_in_review=True, automatic_no_reaction_detector=False))
    print(json.dumps(dict(reviews=list(inputs), source_hashes=len(sources))))


if __name__ == '__main__':
    main()
