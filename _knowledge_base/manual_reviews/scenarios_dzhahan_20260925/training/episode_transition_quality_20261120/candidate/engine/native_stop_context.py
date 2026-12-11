"""Remove unsupported incoming-stop credit without deleting contacts.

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
