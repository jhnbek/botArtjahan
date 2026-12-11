"""Isolate a narrow native stop-credit correction; preserve own comparison."""
import shutil
from common import *

candidate = OUT / 'candidate'
assert not candidate.exists()
shutil.copytree(PREV / 'candidate', candidate, ignore=shutil.ignore_patterns('__pycache__'))
path = candidate / 'engine/level_selection.py'
source = path.read_text(encoding='utf-8')
needle = '        from .reaction_minimum_clock import reaction_minimum\n'
assert source.count(needle) == 1
source = source.replace(needle, '''        # A historical confirmation remains a contact, but its close-only
        # incoming-stop shortcut cannot claim a fresh stop when the preceding
        # bar already traded beyond the same line. This native admission view
        # is separate from the unchanged independent strength comparison.
        from .native_stop_context import separate_native_stop_contexts
        contexts = separate_native_stop_contexts(bars, level.price, contexts)
''' + needle)
path.write_text(source, encoding='utf-8')
(candidate / 'engine/native_stop_context.py').write_text('''"""Remove unsupported incoming-stop credit without deleting contacts.

This is a bounded engineering interpretation of the author's continuation
examples, not a new universal definition of a valid level or retest.
"""


def separate_native_stop_contexts(bars, price, contexts):
    from .level_selection import previous_wick_passed_level
    result = {}
    for (index, kind), context in contexts.items():
        updated = dict(context)
        if (context.get('basis') == 'incoming_stop'
                and previous_wick_passed_level(bars, index, price, kind)):
            updated['basis'] = None
            updated['native_stop_credit_refusal'] = dict(
                original_basis='incoming_stop', prior_index=index-1,
                prior_wick=bars[index-1].high if kind == 'H' else bars[index-1].low,
                reason='preceding_bar_already_traded_beyond_same_level',
                known_index=index, ordinary_contact_preserved=True,
                independent_strength_unchanged=True)
        result[index, kind] = updated
    return result
''', encoding='utf-8')
print('Isolated native stop-context candidate prepared')
