"""Typed PN/LP/continuation chain observation, never a strength or entry rule.

Boundary certificates must come from an independent closed-prefix structural
pass. Author prices, dates and selection labels are not inputs to this module.
The exact adjacent sequence and held-close predicate are engineering hypotheses.
"""
from math import isclose
from knowledge_bot.paranormal_scale import prior_author_atr_observation
from knowledge_bot.detector_prototype import is_paranormal_range
from knowledge_bot.scenario_author_piercing import classify_level_piercing

DAY = 86400000


def value(bar, field):
    return bar[field] if isinstance(bar, dict) else getattr(bar, field)


def opening(bar):
    return value(bar, 'open_time_ms') if isinstance(bar, dict) else value(bar, 'open_time')


def screen_origin(bars, index, price, kind):
    if kind not in ('H', 'L') or type(index) is not int or index < 12 or index+1 >= len(bars):
        return None
    if value(bars[index], 'low' if kind == 'L' else 'high') != price:
        return None
    pn, lp, origin, following = bars[index-2:index+2]
    if any(opening(bars[j+1])-opening(bars[j]) != DAY for j in range(index-2,index+1)):
        return None
    sign = 1 if kind == 'L' else -1
    scale = prior_author_atr_observation(bars, index-2, interval_ms=DAY)
    if scale['value'] is None or not is_paranormal_range(value(pn,'high'),value(pn,'low'),scale['value']):
        return None
    if sign*(value(pn,'close')-value(pn,'open')) <= 0:
        return None
    if any(sign*(value(b,'close')-value(pn,'close')) < 0 for b in (lp,origin)):
        return None
    extreme = lambda b: sign*value(b,'high' if sign == 1 else 'low')
    lower = max(extreme(pn),extreme(origin),sign*value(lp,'open'),sign*value(lp,'close'),sign*value(following,'open'))
    upper = min(extreme(lp),sign*value(following,'close'))
    if lower >= upper:
        return None
    return dict(origin_index=index, origin_price=price, kind=kind, direction='long' if sign == 1 else 'short',
                PN_index=index-2, LP_index=index-1, following_index=index+1,
                oriented_boundary_interval=[lower,upper], PN_scale=scale,
                PN_range_ATR=(value(pn,'high')-value(pn,'low'))/scale['value'])


def observe_chain(bars, index, price, kind, boundaries):
    screened = screen_origin(bars,index,price,kind)
    if screened is None:
        return []
    sign = 1 if kind == 'L' else -1
    boundary_kind = 'H' if kind == 'L' else 'L'
    lower,upper = screened['oriented_boundary_interval']
    lp = bars[index-1]
    atr = prior_author_atr_observation(bars,index,interval_ms=DAY)['value']
    result = []
    for boundary in boundaries:
        q, bsu, known = (boundary.get(k) for k in ('price','origin_index','known_index'))
        verified = boundary.get('verification_known_index')
        if (boundary.get('kind') != boundary_kind or type(bsu) is not int or type(known) is not int
                or type(verified) is not int or not 0 <= bsu <= known <= verified < index-2
                or not boundary.get('causal_verification',{}).get('passed')
                or boundary.get('source_closed_count') != verified+1
                or not isinstance(q,(int,float))
                or value(bars[bsu], 'high' if boundary_kind == 'H' else 'low') != q
                or not lower < sign*q < upper):
            continue
        piercing = classify_level_piercing(q,value(lp,'high' if sign == 1 else 'low'),
                                           'long' if sign == 1 else 'short')
        if not piercing['breakout_confirmed']:
            continue
        proof_indices = boundary.get('proof_indices',[])
        if not proof_indices or any(type(i) is not int or not 0 <= i <= verified for i in proof_indices):
            continue
        result.append(dict(**screened, boundary=boundary,
            observation_known_index=index+1, observation_known_at_ms=opening(bars[index+1])+DAY,
            PN_known_at_ms=opening(bars[index-2])+DAY, LP_known_at_ms=opening(lp)+DAY,
            subject_context_known_at_ms=opening(bars[index])+DAY,
            LP=dict(kind=boundary_kind,role='false_breakout',index=index-1,known_index=index-1,
                    separated_prebar_index=index-2,piercing=piercing),
            subject_close_boundary_distance_ATR=abs(value(bars[index],'close')-q)/atr,
            following_open_boundary_distance_ATR=abs(value(bars[index+1],'open')-q)/
                prior_author_atr_observation(bars,index+1,interval_ms=DAY)['value'],
            close_hold_predicate_is_engineering=True, qualitative_no_pullback_equivalence_claimed=False,
            prior_boundary_independent_of_origin=True, full_historical_working_selection_established=False,
            old_contact_role_rewritten=False, strength_contribution=0.0,
            automatic_strength_veto=False, entry_permission=False))
    return result
