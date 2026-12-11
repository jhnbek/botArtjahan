"""Observe a closed one-bar LP recovery at an independently qualified boundary.

Geometry is not a working-strength verdict. This module does not select levels,
rewrite ordinary contacts, discover a parent or grant an entry. OHLC establishes
the sweep and the closing recovery, not their detailed intrabar path.
"""
from math import isfinite
from knowledge_bot.scenario_author_piercing import classify_level_piercing

DAY=86400000

def observe_recovery(bars,index,kind,subject_price,atr,boundaries,close_near_atr):
    """Return geometric observations with explicit independent-proof refusals.

The caller supplies only closed bars. The proximity argument is an existing
research parameter, never an author threshold introduced by this observer.
"""
    if (kind not in ('H','L') or type(index) is not int or not 0<index<len(bars)
        or not all(type(x) in (int,float) and isfinite(x) for x in (subject_price,atr,close_near_atr))
        or subject_price<=0 or atr<=0 or close_near_atr<0):return []
    bar,pre=bars[index],bars[index-1]
    if bar['open_time_ms']-pre['open_time_ms']!=DAY:return []
    direction=1 if kind=='L' else -1
    out=[]
    for boundary in boundaries:
        q=boundary.get('price')
        if type(q) not in (int,float) or not isfinite(q) or q<=0 or direction*(q-subject_price)<=0:continue
        distance=abs(bar['close']-q)/atr
        if distance>close_near_atr:continue
        # A long recovery sweeps below support; a short recovery above resistance.
        pre_detached=(pre['low']>q if kind=='L' else pre['high']<q)
        body_retained=all(direction*(bar[field]-q)>0 for field in ('open','close'))
        sweep=classify_level_piercing(q,bar['low' if kind=='L' else 'high'],
                                     'short' if kind=='L' else 'long')
        if not pre_detached or not body_retained or not sweep['breakout_confirmed']:continue
        refusals=[]
        origin,known,verified=(boundary.get(k) for k in ('origin_index','known_index','verification_known_index'))
        proof=boundary.get('proof_indices',[])
        clock_valid=(all(type(x) is int for x in (origin,known,verified))
            and 0<=origin<=known<=verified<index and boundary.get('source_closed_count')==verified+1
            and bool(proof) and all(type(i) is int and 0<=i<=known for i in proof))
        if not clock_valid:refusals.append('independent_boundary_not_proved_before_contact')
        origin_kind=boundary.get('kind')
        if (not clock_valid or origin_kind not in ('H','L')
            or bars[origin]['high' if origin_kind=='H' else 'low']!=q):
            refusals.append('boundary_origin_identity_not_verified')
        quality=boundary.get('quality_certificate',{})
        if (quality.get('fresh_closed_prefix') is not True
            or quality.get('independent_foundation_established') is not True
            or not quality.get('types')
            or quality.get('prefix_last_index')!=verified):
            refusals.append('prior_independent_foundation_not_established')
        out.append(dict(subject_price=subject_price,contact_index=index,kind=kind,
            boundary=boundary,LP=dict(index=index,known_index=index,prebar_index=index-1,
                separated_prebar=True,piercing=sweep,body_closed_back_on_original_side=True),
            known_index=index,known_after_close_ms=bar['open_time_ms']+DAY,
            distance_close_to_boundary_ATR=distance,existing_close_near_ATR=close_near_atr,
            quote_to_contact_close_ATR=direction*(bar['close']-subject_price)/atr,
            geometry='same_bar_LP_recovery',eligible_for_attribution_review=not refusals,
            refusals=refusals,intrabar_execution_path_known=False,ordinary_contact_role_changed=False,
            strength_change_authorized=False))
    return sorted(out,key=lambda x:(x['distance_close_to_boundary_ATR'],x['boundary']['price']))


def partition_after_recovery(bars,index,last,kind,price,atr,observation,already_excluded=None):
    """Diagnostic ablation: preserve initial recovery, separate later expansion.

This is a bounded accounting hypothesis, not a confirmed universal ownership
rule. A strength consumer must separately protect independently strong subjects.
"""
    if (type(index) is not int or type(last) is not int or not 0<index<=last<len(bars)
        or kind not in ('H','L') or not isfinite(price) or price<=0 or not isfinite(atr) or atr<=0):
        raise ValueError('invalid_closed_recovery_path')
    supplied=already_excluded or {}
    if any(type(i) is not int or not index<=i<=last for i in supplied):
        raise ValueError('excluded_gain_outside_path')
    validation=observe_recovery(bars[:last+1],index,kind,price,atr,
        [observation.get('boundary',{})],observation.get('existing_close_near_ATR',-1))
    accepted=bool(validation and validation[0]['eligible_for_attribution_review'])
    sign=1 if kind=='L' else -1;previous=price;steps=[]
    for i in range(index,last+1):
        close=bars[i]['close']
        if not isfinite(close):raise ValueError('nonfinite_close')
        gain=sign*(close-previous);deducted=supplied.get(i,0.)
        if not isfinite(deducted) or not 0<=deducted<=max(0.,gain):
            raise ValueError('excluded_gain_exceeds_positive_step')
        foreign=max(0.,gain)-deducted if accepted and i>index else 0.
        steps.append(dict(index=i,directional_step=gain,already_excluded_positive_gain=deducted,
                          recovery_excluded_positive_gain=foreign))
        previous=close
    prior=sum(x['already_excluded_positive_gain'] for x in steps)
    foreign=sum(x['recovery_excluded_positive_gain'] for x in steps)
    return dict(applied=accepted and foreign>0,steps=steps,
        adjusted_displacement=max(0.,sign*(bars[last]['close']-price)-prior-foreign),
        adjusted_path=max(0.,sum(abs(x['directional_step']) for x in steps)-prior-foreign),
        initial_recovery_preserved=True,negative_steps_preserved=True,
        total_new_exclusion=foreign,engineering_hypothesis=True,
        strength_change_authorized=False,
        refusals=[] if accepted else ['closed_boundary_and_LP_proof_not_validated'])
