"""Override the native selector order and share the other engine modules."""
from pathlib import Path

__path__.append(str(Path(__file__).resolve().parents[3] / 'candidate' / 'engine'))
