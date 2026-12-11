"""Conservative direct comparison of two already eligible own profiles.

This is a bounded engineering hypothesis, not a new author numeric rule.
No evidence family is necessary for a level to exist or qualify. Where the
families disagree we retain the prior order; no fitted tradeoff is introduced.
"""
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
        reinforcement = own.get('chop_reinforcement_evidence')
        has_chop_reinforcement = False
        if reinforcement is not None:
            if (reinforcement['schema'] != 'own_close_wick_chop_reinforcement_v1'
                    or reinforcement['entry_authorized']
                    or reinforcement['numeric_ranking_weight'] is not None):
                return None
            facts = reinforcement['facts']
            if any(f['known_at_ms'] > cutoff_ms
                   or f['source_basis']['known_index'] >= f['index']
                   or f['source_basis']['known_at_ms'] > f['known_at_ms']
                   or f['role'] != 'chop' or f['entry_authorized']
                   or f['ordinary_contact'] or f['LP_pattern'] for f in facts):
                return None
            has_chop_reinforcement = bool(facts)
            if reinforcement['has_closed_close_wick_reinforcement'] != has_chop_reinforcement:
                return None
        values = {
            'score': own['score'],
            'ordinary_contacts': touches['ordinary_contact_count'],
            'LP_confirmations': touches['LP_pattern_count'],
            'body_evidence': origin['body_strength_score'],
            'arrival_evidence': origin['arrival_strength_score'],
            'confirmed_turn': int(own['confirmed_inflection']),
            'held_basis': int(own['independent_held_limit_basis'] is not None),
            'negative_chop_fraction': -own['interaction_chopping']['fraction'],
            # Qualitative corroboration only; no reward for repeated bar count.
            'closed_close_wick_reinforcement': int(has_chop_reinforcement),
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


def prefer_own_evidence(candidate, established, profiles, records, params, cutoff_ms):
    """Replace the current representative only on a direct proven comparison.

    The legacy traversal is unchanged. This is not a pairwise sort comparator
    or topological reorder: no third level jumps ahead of a mixed-evidence pair.
    Declining an override does not reject the level or waive another policy.
    """
    new = records[candidate.price]['independent_strength']
    old = records[established.price]['independent_strength']
    first = profile_priority(profiles[candidate.price], comparison_strength=new['score'])
    second = profile_priority(profiles[established.price], comparison_strength=old['score'])
    if (first[:6] != second[:6]
            or not same_price_zone(profiles[candidate.price], profiles[established.price], params)):
        return None
    a, b = evidence_vector(new, cutoff_ms), evidence_vector(old, cutoff_ms)
    if not dominates(a, b):
        return None
    return dict(preferred_price=candidate.price, displaced_price=established.price,
        preferred_evidence=a, other_evidence=b, known_at_ms=cutoff_ms,
        scope='direct_same_area_same_priority_class_closed_own_evidence',
        legacy_traversal_unchanged=True,
        engineering_hypothesis_not_author_universal_rule=True,
        own_scores_and_contacts_unchanged=True, missing_admission_waived=False,
        entry_authorized=False)

