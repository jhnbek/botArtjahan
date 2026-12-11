"""Research adapter for the single candidate own-strength implementation.

Use calculate() on an existing native Level and its closed input frame. This
adapter does not run discovery, PN, selection, or modify the source Level.
The earlier AST-injected prototype was replaced after integration to avoid
maintaining a second inconsistent comparison implementation.
"""
from independent_strength_verify import setup


def load_comparator():
    modules, frame, snapshot, raw, bars = setup()
    return modules['independent_strength'].IndependentStrengthComparator(), modules, frame, snapshot, raw, bars
