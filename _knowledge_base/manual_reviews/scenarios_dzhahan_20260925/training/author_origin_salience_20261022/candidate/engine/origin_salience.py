"""Research working admission: mirror geometry alone is not own strength.

This does not remove geometric candidates, invalidate mirror confirmations or
define a new body/ATR threshold. Existing independent roles and held groups
remain valid. It is evaluated after the native own-role classification.
"""


def review_origin_salience(evidence, confirmed_inflection, held_limit,
                           contexts, events, closed_count):
    if (not evidence.get('own_mirror_research_route')
        or evidence.get('original_foundation_valid')
        or evidence.get('confirmed_PN_research_route')
        or confirmed_inflection):return None
    if held_limit and type(held_limit.get('known_index')) is int and held_limit['known_index']<closed_count:
        return None
    ordinary={(e['index'],e['kind']):e for e in events
              if e.get('confirms_level') and not e.get('entry_context_only')
              and type(e.get('known_index')) is int and e['known_index']<closed_count}
    for (index,kind),context in contexts.items():
        if context.get('basis')!='clean_hold' or (index,kind) not in ordinary:continue
        known=context.get('known_index');indices=context.get('hold_indices',[])
        if (type(known) is int and 0<=known<closed_count and len(set(indices))>=2
            and all(type(i) is int and 0<=i<=known and (i,kind) in ordinary
                    and ordinary[i,kind]['known_index']<=known for i in indices)):
            return None
    return dict(reason='mirror_alignment_without_salient_own_foundation',
        scope='working_admission_only',geometric_mirror_preserved=True,
        existing_own_roles_evaluated_before_guard=True,
        independently_held_groups_checked=True,new_body_or_ATR_threshold=False,
        numeric_prices_or_dates_used=False,engineering_hypothesis=True)
