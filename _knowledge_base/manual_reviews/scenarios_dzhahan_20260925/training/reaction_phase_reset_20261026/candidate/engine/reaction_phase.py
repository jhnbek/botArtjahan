"""Separate an old contact's reaction from a subsequently confirmed own chop.

This bounded engineering hypothesis changes the evaluated reaction segment,
not the contact/formation identity. A new ordinary stopping contact after the
chop can start its own reaction. A single LP and another line's chop do not
end this phase. No teaching prices, dates or new numerical limits are used.
"""

DAY = 86_400_000


def next_own_chop(bars, price, contact_index, events):
    candidates = []
    for event in events:
        if event.get('role') != 'chop':
            continue
        owner = event.get('origin_price', event.get('protected_origin_price', price))
        if owner is not None and owner != price:
            continue
        known = event.get('known_index')
        indices = event.get('indices', [event.get('index')])
        if (type(known) is not int or not 0 <= known < len(bars)
                or not indices or any(type(i) is not int or not 0 <= i <= known for i in indices)):
            continue
        first = min(indices)
        if contact_index >= first:
            continue
        expected_close = bars[known].open_time + DAY
        if event.get('known_at_ms', expected_close) != expected_close:
            continue
        candidates.append(dict(start_index=first, known_index=known,
            known_at_ms=expected_close, source_role='own_chop',
            scope='old_contact_reaction_extension_only',
            historical_cap_not_known_before_proof_close=True,
            later_ordinary_contacts_allowed=True,
            numerical_penalty_added=False))
    return min(candidates, key=lambda row:(row['start_index'], row['known_index'])) if candidates else None
