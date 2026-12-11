"""Reuse the unchanged modules of the preceding research selectors."""
from pathlib import Path

training = Path(__file__).resolve().parents[3]
for stage in ("level_chop_episodes_20261202", "contact_LP_credit_20261202", "origin_LP_credit_20261202", "working_ATR_clock_20261130"):
    __path__.append(str(training / stage / "candidate/engine"))
