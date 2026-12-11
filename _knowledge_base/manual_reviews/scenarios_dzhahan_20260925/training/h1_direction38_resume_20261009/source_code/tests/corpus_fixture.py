"""Verified historical corpus geometry for current-runtime regression tests.

All original images/history/review/vector hashes remain checked. The producer
archive is explicit: changing today's training contract cannot retroactively
change which code produced these older prepared descriptors. Tests execute
current rules and rebuild current model features from the verified histories.
"""
from pathlib import Path
from knowledge_bot.train_market_scenario_models import load_prepared_cases as _load

ROOT = Path(__file__).resolve().parents[1]
PRODUCER = ROOT / ('_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/'
                   'training/paranormal_range18_20261008/source_code/knowledge_bot')


def load_prepared_cases(collection):
    return _load(collection, feature_code_root=PRODUCER)
