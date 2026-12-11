"""Proposed preservation of a closed entry-pattern termination witness.

Research proposal only. This module does not alter any event, ordinary mask,
displacement, strength formula, formation proof, or selected level.
Native use: copy into the candidate engine package, preserving the imports.
"""
from math import isfinite
from chop_context import separated_prebar
from ..author_scale import piercing

DAY=86400000

def prior_closed_own_lp_witnesses(bars, price, role_events):
    """Own first sweep currently classified as chop but previously closed LP.

    The native single-LP conditions use only this bar and its preceding bar:
    proper same-side open/close, author piercing and native separated prebar.
    A body crossing/pending LP2 cannot pass. Current own-chop classification is
    also required to be closed. Null primary owner never hides a foreign owner.
    This is a reaction witness, NOT a restoration of the old native event role.
    """
    if type(price) not in (float,int) or not isfinite(price) or price<=0:
        raise ValueError('positive_finite_quote_required')
    found={}
    for event in role_events:
        if event.get('role')!='chop':continue
        owners=[event.get(k) for k in ('origin_price','protected_origin_price') if event.get(k) is not None]
        if any(type(v) not in (float,int) or not isfinite(v) or v!=price for v in owners):continue
        i=event.get('index');known=event.get('known_index');kind=event.get('kind')
        if (type(i) is not int or type(known) is not int or not 0<i<known<len(bars)
                or kind not in ('H','L') or event.get('indices')!=[i]):continue
        if event.get('known_at_ms',bars[known].open_time+DAY)!=bars[known].open_time+DAY:continue
        bar=bars[i];sign=1 if kind=='H' else -1
        wick=bar.high if kind=='H' else bar.low
        if (event.get('price')!=wick or sign*(bar.open-price)>=0 or sign*(bar.close-price)>=0
                or not piercing(price,wick,'long' if kind=='H' else 'short')
                or not separated_prebar(bars[:i+1],i,price)):continue
        found[i,kind]=dict(index=i,kind=kind,price=price,prior_role='false_breakout',
            prior_role_known_index=i,prior_role_known_at_ms=bar.open_time+DAY,
            current_role='chop',current_role_known_index=known,
            current_role_known_at_ms=bars[known].open_time+DAY,
            same_contact_termination_only=True,ordinary_role_changed=False,
            positive_displacement_mask_changed=False)
    return [found[k] for k in sorted(found)]

def prior_entry_termination_at(witnesses, patterns, contact_index, scan_index, context, *, pattern_known_indices):
    """Use the existing >1-pattern stop; a later ordinary contact starts fresh.

    Existing current pattern accounting is preserved. A historical witness
    already covered by a current pattern is not counted a second time.
    Caller must supply the full role context even for an origin-only reaction
    recomputation, while preserving that computation's ordinary contacts.
    """
    history=[w for w in witnesses if contact_index<w['index']<=scan_index
             and not any(w['index'] in pattern for pattern in patterns)]
    if not history:return None
    if len(pattern_known_indices)!=len(patterns):return None
    # Require simultaneous closed evidence at the earlier LP's own close.
    # Two separately erased historical roles alone do not prove that the old
    # consumer ever saw two patterns together. Nor does a later current LP.
    qualified=[]
    for witness in history:
        current=[n for n,indices in enumerate(patterns)
                 if type(pattern_known_indices[n]) is int and pattern_known_indices[n]<=witness['index']
                 and any(contact_index<=j<=witness['index'] for j in indices)]
        if current:qualified.append((witness,current))
    if not qualified:return None
    witness,current=min(qualified,key=lambda pair:pair[0]['index'])
    context_known=context.get('known_index') if context else None
    if context and context.get('basis')=='clean_hold' and type(context_known) is int and context_known<=scan_index:
        return None
    return dict(reason='preserve_prior_closed_repeated_entry_termination',
        contact_index=contact_index,termination_index=witness['index'],
        historical_entry_indices=[witness['index']],current_pattern_ordinals=current,
        termination_proof_known_index=max([witness['prior_role_known_index']]+[pattern_known_indices[n] for n in current]),
        historical_witness_known_index=witness['prior_role_known_index'],
        current_reclassification_known_index=witness['current_role_known_index'],
        ordinary_roles_and_math_unchanged=True,new_contacts_after_termination_allowed=True)
