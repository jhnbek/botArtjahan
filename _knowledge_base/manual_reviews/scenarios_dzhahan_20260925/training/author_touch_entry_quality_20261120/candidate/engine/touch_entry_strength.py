"""Own closed touches and LP confirmations, separate from ordinary movement.

The geometry producer still owns LP/prebar/chop classification. An LP is
evidence of an entry opportunity at this price, not a proved profitable trade
or permission to form a new level from its wick.
"""


def touch_entry_evidence(bars, profile):
    ordinary, patterns = {}, {}
    for event in profile.get('events', []):
        index, known = event.get('index'), event.get('known_index', event.get('index'))
        if (type(index) is not int or type(known) is not int
                or not 0 <= index <= known < len(bars) or event.get('kind') not in ('H','L')):
            continue
        role = event.get('role')
        if (role in ('touch','near_touch') and event.get('confirms_level') is True
                and not event.get('entry_context_only')):
            ordinary[index, event['kind']] = dict(index=index,known_index=known,
                kind=event['kind'],role=role,indices=[index],known_at_ms=bars[known].open_time+86400000)
        elif role in ('false_breakout','false_breakout_two_bar') and event.get('entry_context_only') is True:
            indices = event.get('indices', [index])
            expected = 1 if role=='false_breakout' else 2
            if (len(indices)!=expected or indices[0]!=index
                    or any(type(i) is not int or not index<=i<=known for i in indices)
                    or (expected==2 and indices[1]!=index+1)):
                continue
            key=(tuple(indices),event['kind'])
            patterns[key]=dict(index=index,known_index=known,indices=list(indices),kind=event['kind'],
                role=role,known_at_ms=bars[known].open_time+86400000)
    touches=sorted(ordinary.values(),key=lambda e:(e['index'],e['kind']))
    entries=sorted(patterns.values(),key=lambda e:(e['index'],e['kind']))
    count=len(touches)+len(entries)
    return dict(schema='own_touch_and_entry_confirmations_v1',ordinary_contacts=touches,
        LP_confirmations=entries,ordinary_contact_count=len(touches),LP_pattern_count=len(entries),
        confirmation_count=count,
        existing_contact_coefficient=0.35,experimental_strength_component=0.35*count,
        coefficient_is_engineering_transfer_not_author_specified=True,
        LP2_counted_once_as_one_pattern=True,unclassified_chop_not_counted_as_LP=True,
        geometry_source='already_classified_current_own_level_profile',
        historical_entry_availability_proved=False,profitable_trade_count=None,
        ordinary_reaction_credit_added=False,new_origin_authorized=False,entry_permission=False)
