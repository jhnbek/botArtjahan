"""An independently evidenced stopping group can represent its price area.

Only an existing same-area collision is reconsidered. The alternative needs
its own origin inside an already recognised ordinary stopping group; the old
representative must fail the existing mirror-only salience check. This does
not reopen every rejected neighbour or invent a new contact/distance rule.
"""
from .origin_salience import reinforced_own_mirror, review_origin_salience


def salience_review(profile, details, closed_count):
    contexts = {(r['index'], r['kind']): r for r in details['stopping_contacts']}
    mirror = reinforced_own_mirror(details['origin_evidence'], contexts,
        profile['events'], details['reaction_episodes'], closed_count)
    return review_origin_salience(details['origin_evidence'], details['confirmed_inflection'],
        details.get('independent_held_limit_basis'), contexts, profile['events'], closed_count,
        mirror_salience=mirror, profile=profile)


def prefer_own_stopping_group(candidate, incumbent, profiles, records, closed_count):
    """Return a bounded replacement proof, using only closed existing evidence."""
    current, old = records[candidate.price], records[incumbent.price]
    profile = profiles[candidate.price]
    evidence = current['origin_evidence']
    group = evidence.get('separated_stopping_group') or evidence.get('dense_group')
    if (current['decision'] == 'rejected' or old['decision'] == 'rejected'
            or not evidence.get('original_foundation_valid') or not group):
        return None
    indices, known, kind = group.get('indices', []), group.get('known_index'), group.get('kind')
    ready = lambda index: type(index) is int and 0 <= index < closed_count
    if (not ready(known) or kind != profile.get('kind')
            or candidate.bsu_index not in indices or len(set(indices)) < 2
            or any(not ready(index) or index > known for index in indices)):
        return None
    forbidden = {i for event in profile['events'] if event.get('entry_context_only')
        or event.get('role') in ('chop', 'false_breakout', 'false_breakout_two_bar')
        for i in event.get('indices', [event['index']])}
    ordinary = {event['index']: event for event in profile['events']
        if event.get('confirms_level') and event.get('kind') == kind
        and not event.get('entry_context_only') and event.get('role') in ('touch', 'near_touch')
        and ready(event.get('known_index')) and event['index'] <= event['known_index'] <= known}
    contexts = {(r['index'], r['kind']): r for r in current['stopping_contacts']}
    for index in indices:
        context = contexts.get((index, kind), {})
        if (index not in ordinary or index in forbidden
                or context.get('basis') not in ('rejection_tail', 'incoming_stop', 'clean_hold', 'confirmed_inflection')
                or context.get('formation_chop') or context.get('continuation_context')
                or not ready(context.get('known_index')) or not index <= context['known_index'] <= known):
            return None
    if salience_review(profile, current, closed_count) is not None:
        return None
    rejection = salience_review(profiles[incumbent.price], old, closed_count)
    if rejection is None or rejection['reason'] != 'mirror_alignment_without_salient_own_foundation':
        return None
    return dict(schema='own_stopping_group_over_inadmissible_mirror_representative_v1',
        group=group, origin_index=candidate.bsu_index, selected_price=candidate.price,
        displaced_price=incumbent.price, rejected_representative_review=rejection,
        group_known_index=known, evaluated_at_index=closed_count-1,
        scope='current_same_area_collision_only_all_following_filters_still_apply',
        original_scores_and_contact_roles_unchanged=True, new_numeric_threshold=False,
        single_reaction_fallback_authorized=False, engineering_hypothesis=True)
