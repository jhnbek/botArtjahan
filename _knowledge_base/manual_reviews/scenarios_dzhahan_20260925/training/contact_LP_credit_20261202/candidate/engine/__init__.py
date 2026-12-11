"""Reuse unchanged modules from the two dated research selectors."""
from pathlib import Path

training = Path(__file__).resolve().parents[3]
for stage in ("origin_LP_credit_20261202", "working_ATR_clock_20261130"):
    __path__.append(str(training / stage / "candidate/engine"))
