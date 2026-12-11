"""Conservative research ordering of comparable, already eligible own profiles.

This is a bounded engineering hypothesis, not a new author numeric rule.
No evidence family is necessary for a level to exist or qualify. Where the
families disagree we retain the prior order; no fitted tradeoff is introduced.
"""
from heapq import heappop, heappush
from math import isfinite
from .level_structure import profile_priority, same_price_zone


def evidence_vector(own, cutoff_ms):
    """Use existing independently calculated families, never native masking."""
    try:
        if (own['observed_closed_at_ms'] != cutoff_ms
                or own['as_of_ms'] != cutoff_ms
                or own['foreign_automatic_context_used']
                or own['foreign_reaction_attribution_used']):
            return None
        touches = own['touch_entry_evidence']
        for item in touches['ordinary_contacts'] + touches['LP_confirmations']:
            if item['known_at_ms'] > cutoff_ms:
                return None
        origin = own['origin_strength_evidence']
        values = {
            'score': own['score'],
            'ordinary_contacts': touches['ordinary_contact_count'],
            'LP_confirmations': touches['LP_pattern_count'],
            'body_evidence': origin['body_strength_score'],
            'arrival_evidence': origin['arrival_strength_score'],
            'confirmed_turn': int(own['confirmed_inflection']),
            'held_basis': int(own['independent_held_limit_basis'] is not None),
            'negative_chop_fraction': -own['interaction_chopping']['fraction'],
        }
        qualities = sorted((e['best']['quality'] for e in own['reaction_episodes']), reverse=True)
        if any(not isfinite(x) for x in [*values.values(), *qualities]):
            return None
        return {'families': values, 'reaction_qualities': qualities}
    except (KeyError, TypeError, ValueError):
        return None


def dominates(left, right):
    if left is None or right is None:
        return False
    a, b = left['families'], right['families']
    if a['score'] <= b['score'] or any(a[k] < b[k] for k in b):
        return False
    qa, qb = left['reaction_qualities'], right['reaction_qualities']
    return len(qa) >= len(qb) and all(x >= y for x, y in zip(qa, qb))


def ordered_eligible(levels, profiles, records, params, cutoff_ms):
    """Stable topological ordering; mixed evidence is never a pairwise cmp.

    Edges require a strictly higher own score, so they cannot form a cycle.
    Original exact/round/held-group/mirror-type priority is preserved. Only
    a later mirror chronology can be displaced, within the existing zone.
    """
    legacy = {v.price: profile_priority(profiles[v.price],
              comparison_strength=records[v.price]['strength_score']) for v in levels}
    vectors = {v.price: evidence_vector(records[v.price]['independent_strength'], cutoff_ms)
               for v in levels}
    by_price = {v.price: v for v in levels}
    assert len(by_price) == len(levels)
    outgoing = {p: [] for p in by_price}
    incoming = {p: 0 for p in by_price}
    for price in sorted(by_price):
        for other in sorted(by_price):
            if (price == other or legacy[price][:6] != legacy[other][:6]
                    or not same_price_zone(profiles[price], profiles[other], params)
                    or not dominates(vectors[price], vectors[other])):
                continue
            outgoing[price].append(other)
            incoming[other] += 1
    ready = []
    for price, count in incoming.items():
        if not count:
            heappush(ready, (legacy[price], price))
    result = []
    while ready:
        _, price = heappop(ready)
        result.append(by_price[price])
        for other in outgoing[price]:
            if legacy[price] > legacy[other]:
                records[other].setdefault('own_evidence_priority_review', []).append({
                    'preferred_price': price,
                    'preferred_evidence': vectors[price],
                    'other_evidence': vectors[other],
                    'scope': 'same_priority_class_existing_zone_closed_own_evidence',
                    'engineering_hypothesis_not_author_universal_rule': True,
                    'own_scores_and_contacts_unchanged': True,
                    'entry_authorized': False})
            incoming[other] -= 1
            if incoming[other] == 0:
                heappush(ready, (legacy[other], other))
    assert len(result) == len(levels), 'strict-score dominance graph must be acyclic'
    return result
