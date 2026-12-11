"""Use the verified last-closed ATR engine for unchanged modules."""
from pathlib import Path

__path__.append(str(Path(__file__).resolve().parents[3] / 'working_ATR_clock_20261130' / 'candidate/engine'))
