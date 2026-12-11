"""Frozen descriptive H1 windows and explicit author labels; no model fitting."""
from collections import Counter
from pathlib import Path
import json

from knowledge_bot.align_scenario_market import COLLECTION, digest
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.prepare_market_training import DAY
from knowledge_bot.scenario_intraday_accumulation_features import describe_intraday_accumulation
from knowledge_bot.train_market_scenario_models import load_prepared_cases


def run():
    out = Path(__file__).parent
    training = COLLECTION / 'training'
    reviews = json.loads((training / 'direction_accumulation_reviews_20261002/review_inputs.json').read_text(encoding='utf-8'))
    cases, _, _ = load_prepared_cases(COLLECTION)
    counts, labels, summaries, cache_hashes = Counter(), [], {}, {}
    with (out / 'intraday_feature_cases.jsonl').open('w', encoding='utf-8') as fh:
        for case in cases:
            sid, opening = case['scenario_id'], case['signal_d1_open_time_ms']
            hourly = load_case_history(COLLECTION, case, 'hourly')
            features = describe_intraday_accumulation(hourly, opening, opening + DAY)
            review = reviews.get(str(sid))
            label = review['accumulation_present'] if review else None
            if review:
                source = COLLECTION / review['source_ref']
                assert digest(source) == review['source_sha256']
                assert review['known_at_ms'] == opening + DAY
                assert case['split'] == 'train'
                labels.append(dict(scenario_id=sid, split=case['split'], accumulation=label,
                    source_ref=review['source_ref'], source_sha256=review['source_sha256']))
            assert features['accumulation_confirmed'] is None
            assert all(opening <= w['start_ms'] < w['end_ms_exclusive'] <= opening+DAY
                       for w in features['windows'])
            row = dict(scenario_id=sid, split=case['split'], symbol=case['market_symbol'],
                source_hourly_cache=case['source_hourly_cache'],
                source_hourly_cache_sha256=case['source_hourly_cache_sha256'],
                author_accumulation_label=label, features=features)
            fh.write(json.dumps(row) + '\n')
            counts[case['split']] += 1
            cache_hashes[case['source_hourly_cache']] = case['source_hourly_cache_sha256']
            if sid in (144, 145, 273, 327):
                summaries[sid] = dict(final_directional_body_suffix=features['final_directional_body_suffix'],
                    accumulation_confirmed=None, author_label=label,
                    window_count=len(features['windows']))
    report = dict(scenario_count=sum(counts.values()), split_counts=counts,
        explicit_author_labels=labels, validation_labels=0, test_labels=0,
        model_fitted=False, classifier_implemented=False, automatic_labels_emitted=False,
        window_sizes_are_observation_conventions_not_author_thresholds=True,
        feature_summaries=summaries,
        why_not_fit='Only two source-bound whole-D1 labels, both training; no verified PN accumulation validation label.',
        additional_candidates='label_inventory.json', source_hourly_cache_sha256=cache_hashes,
        source_sha256={str(p): digest(p) for p in [Path(__file__),
            Path('knowledge_bot/scenario_intraday_accumulation_features.py'),
            training/'direction_accumulation_reviews_20261002/review_inputs.json']},
        features_sha256=digest(out/'intraday_feature_cases.jsonl'),
        candidate_promoted=False, automatic_order_execution_allowed=False)
    (out/'intraday_feature_report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps({k: report[k] for k in ['scenario_count','split_counts','explicit_author_labels','feature_summaries']}, indent=2))


if __name__ == '__main__':
    run()
