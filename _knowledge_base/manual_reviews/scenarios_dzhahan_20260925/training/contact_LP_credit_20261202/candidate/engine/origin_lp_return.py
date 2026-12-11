"""Find a separate closed return to the price of an ordinary rejection tail."""
from chop_context import qualifying_two_bar_return, separated_prebar
from ..author_scale import DAY, piercing


def independent_return(bars, price, origin, kind, limit, events, historical_sweeps, *, contact_wick=None):
    """Use the level's own LP and the intervening daily closes on its departure side."""
    upper = kind == 'H'
    wick = 'high' if upper else 'low'
    # An ordinary close-wick contact may be a near-touch on this price.
    # The subsequent LP is always verified against the line being evaluated.
    if getattr(bars[origin], wick) != (price if contact_wick is None else contact_wick):
        return None
    sign = 1 if upper else -1
    prior = {(w['index'], w['kind']) for w in historical_sweeps}
    witnesses = []
    for event in events:
        first = event['index']
        if (event['kind'] != kind or not origin < first < limit
                or any(event.get(key) not in (None,price) for key in ('origin_price','protected_origin_price'))):
            continue
        role = event.get('role')
        if role == 'chop' and (first,kind) in prior:
            role, known = 'false_breakout', first
        elif event.get('entry_context_only') and role in ('false_breakout','false_breakout_two_bar'):
            known = event['known_index']
        else:
            continue
        if role == 'false_breakout_two_bar':
            if (known != first+1 or known >= limit or event['indices'] != [first,known]
                    or not qualifying_two_bar_return(bars,first,price,upper,end=known+1)):
                continue
        elif (known != first or event['indices'] != [first] or not separated_prebar(bars, first, price)
                or max(sign*(bars[first].open-price), sign*(bars[first].close-price)) >= 0
                or not piercing(price,getattr(bars[first],wick),'long' if upper else 'short')):
            continue
        # A close already turns back toward the origin while its entire bar
        # is still on the departure side. The LP itself cannot supply this bar.
        retreat = next((j for j in range(origin+1,first)
                       if sign*(getattr(bars[j],wick)-price) < 0
                       and sign*(bars[j].close-bars[j-1].close) > 0),None)
        if retreat is not None:
            witnesses.append(dict(origin_index=origin,kind=kind,return_approach_index=retreat,
                                  first_index=first,known_index=known,role=role,
                                  known_at_ms=bars[known].open_time+DAY))
    return min(witnesses,key=lambda w:w['known_index']) if witnesses else None
