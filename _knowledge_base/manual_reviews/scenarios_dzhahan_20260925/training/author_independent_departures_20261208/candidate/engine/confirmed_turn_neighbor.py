"""Bounded qualitative comparison within an existing spacing conflict.

An independently confirmed turn with separated earlier/later confirmations and
stronger ordinary/LP corroboration can outweigh a technical mirror origin.
This research hypothesis changes no score, admission, reaction or contact role.
It is not a rule that every level needs a strong single origin.
"""
from datetime import datetime, timezone
from math import isfinite

DAY = 86400000


def prefer_confirmed_turn_group(candidate, incumbent, records, bars):
    """Return a dated comparison or decline; caller establishes eligibility/gap."""
    try:
        if not bars:
            return None
        cutoff = bars[-1].open_time + DAY

        def closed(i):
            return type(i) is int and 0 <= i < len(bars)

        def own_data(level):
            row = records[level.price]
            own = row['independent_strength']
            touches = own['touch_entry_evidence']
            i = level.bsu_index
            if (not closed(i) or row['bsu_index'] != i
                    or row['bsu_time'] != level.bsu_time
                    or level.bsu_time != datetime.fromtimestamp(bars[i].open_time / 1000, timezone.utc).isoformat()
                    or own['price'] != level.price or own['origin_index'] != i
                    or not own['exact_origin_wick'] or own['manual_level_exclusion_present']
                    or not own['manual_constraints_retained']
                    or own['as_of_ms'] != cutoff or own['observed_closed_at_ms'] != cutoff
                    or own['foreign_automatic_context_used'] or own['foreign_reaction_attribution_used']
                    or not isfinite(own['score'])):
                return None
            ordinary, lp = touches['ordinary_contacts'], touches['LP_confirmations']
            source_events = own['profile']['events']
            if (touches['ordinary_contact_count'] != len(ordinary)
                    or touches['LP_pattern_count'] != len(lp)):
                return None
            for items, roles in ((ordinary, {'touch', 'near_touch'}),
                                 (lp, {'false_breakout', 'false_breakout_two_bar'})):
                if len({(tuple(e['indices']), e['kind']) for e in items}) != len(items):
                    return None
                for event in items:
                    i, known = event['index'], event['known_index']
                    if (not closed(i) or not closed(known) or known < i
                            or event['known_at_ms'] != bars[known].open_time + DAY
                            or event['role'] not in roles):
                        return None
                    source = next((e for e in source_events if all(e.get(k) == event[k]
                        for k in ('index', 'known_index', 'kind', 'role', 'indices'))), None)
                    if source is None:
                        return None
                    if event['role'] in {'touch', 'near_touch'}:
                        if not source.get('confirms_level') or source.get('entry_context_only'):
                            return None
                    elif not source.get('entry_context_only') or source.get('confirms_level'):
                        return None
            return row, own, touches

        left, right = own_data(candidate), own_data(incumbent)
        if left is None or right is None:
            return None
        row, own, touches = left
        other, other_own, other_touches = right
        proof = row.get('own_current_leg_evidence')
        if (not row['confirmed_inflection'] or not own['confirmed_inflection']
                or not proof or proof.get('status') != 'confirmed'):
            return None
        origin, known, kind = proof['index'], proof['confirmation_index'], proof['kind']
        if (origin != candidate.bsu_index or not closed(origin) or not closed(known)
                or known <= origin or kind not in ('H', 'L') or proof['price'] != candidate.price
                or getattr(bars[origin], 'low' if kind == 'L' else 'high') != candidate.price):
            return None
        context = proof['context']
        validation = proof['closed_ordinary_departure_validation']
        if (not context['eligible'] or not context['new_leg_close_extreme']
                or context['next_close_extends_leg'] or not closed(origin + 1)
                or context['origin_close'] != bars[origin].close
                or context['next_close'] != bars[origin + 1].close
                or context['known_index'] != origin + 1
                or not closed(context['parent_index'])
                or not closed(context['parent_confirmation_index'])
                or context['parent_index'] > context['parent_confirmation_index']
                or context['parent_confirmation_index'] >= origin
                or context['parent_kind'] != ('H' if kind == 'L' else 'L')
                or context['parent_price'] != getattr(bars[context['parent_index']], 'high' if kind == 'L' else 'low')
                or validation['known_index'] != known
                or validation['known_at_ms'] != bars[known].open_time + DAY
                or not validation['origin_is_ordinary_contact']
                or validation['ordinary_contact_known_index'] != origin
                or validation['ordinary_reaction_atr'] < validation['threshold_ATR']):
            return None
        continues = (bars[origin + 1].close < bars[origin].close if kind == 'L'
                     else bars[origin + 1].close > bars[origin].close)
        if continues:
            return None

        ordinary_by_index = {e['index']: e for e in touches['ordinary_contacts'] if e['kind'] == kind}
        groups = []
        for evidence, stopping in ((row['origin_evidence'], row['stopping_contacts']),
                                   (own['origin_strength_evidence'], own['stopping_contexts'])):
            group = evidence.get('separated_stopping_group')
            if (not evidence.get('valid') or not evidence.get('original_foundation_valid')
                    or not group or group.get('holding_mode') != 'separated_ordinary_confirmations'
                    or not group.get('independent_stopping_contexts_verified')
                    or group.get('continuous_holding_required')
                    or group['kind'] != kind or origin not in group['indices']
                    or not closed(group['known_index'])
                    or not any(i < origin for i in group['indices'])
                    or not any(i > known for i in group['indices'])):
                return None
            for i in group['indices']:
                event = ordinary_by_index.get(i)
                context_at_contact = next((c for c in stopping if c['index'] == i and c['kind'] == kind), None)
                if (event is None or event['known_index'] > group['known_index']
                        or not context_at_contact or not context_at_contact.get('basis')
                        or context_at_contact.get('formation_chop')
                        or not closed(context_at_contact['known_index'])
                        or not i <= context_at_contact['known_index'] <= group['known_index']):
                    return None
            groups.append(group)

        opponent = other['origin_evidence']
        opponent_own = other_own['origin_strength_evidence']
        if (other['confirmed_inflection'] or other_own['confirmed_inflection']
                or other.get('own_current_leg_evidence')
                or other.get('independent_held_limit_basis') or other_own['independent_held_limit_basis']
                or not opponent.get('own_mirror_research_route')):
            return None
        for evidence in (opponent, opponent_own):
            if (evidence.get('original_foundation_valid') or evidence.get('confirmed_PN_research_route')
                    or evidence.get('own_reactions') or evidence.get('separated_stopping_group')):
                return None
        witness = opponent.get('own_mirror_witness')
        if (not witness or witness['origin_index'] != incumbent.bsu_index
                or witness['price'] != incumbent.price or witness['origin_kind'] not in ('H','L')
                or getattr(bars[incumbent.bsu_index], 'low' if witness['origin_kind']=='L' else 'high') != incumbent.price
                or not witness.get('origin_is_participant') or not witness.get('fresh_prefix_validated')
                or not closed(witness['known_index'])
                or witness['known_at_ms'] != bars[witness['known_index']].open_time + DAY):
            return None
        if any(touches[key] <= other_touches[key] for key in ('ordinary_contact_count', 'LP_pattern_count')):
            return None
        if not any(e['known_index'] < origin for e in touches['LP_confirmations']):
            return None
        # The comparison uses counts over the complete observed prefix. Its
        # availability is that prefix's close, not the old turn's confirmation.
        return dict(rule='closed_turn_group_over_technical_mirror_neighbor',
            preferred_price=candidate.price, other_price=incumbent.price,
            preferred_origin_index=origin, other_origin_index=incumbent.bsu_index,
            turn_confirmation_index=known,
            native_group_indices=list(groups[0]['indices']), own_group_indices=list(groups[1]['indices']),
            ordinary_contacts=[touches['ordinary_contact_count'], other_touches['ordinary_contact_count']],
            LP_patterns=[touches['LP_pattern_count'], other_touches['LP_pattern_count']],
            known_at_ms=cutoff, comparison_known_index=len(bars)-1,
            engineering_hypothesis_not_universal_author_rule=True,
            numeric_scores_unchanged=True, historical_reactions_preserved=True,
            source_scope='already_eligible_direct_spacing_conflict_only', entry_authorized=False)
    except (KeyError, TypeError, ValueError, AttributeError, IndexError):
        return None
