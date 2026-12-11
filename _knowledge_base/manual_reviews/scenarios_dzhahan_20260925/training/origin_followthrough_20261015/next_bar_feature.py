"""Closed next-bar observations, not an origin veto or a reversal definition."""
from datetime import datetime,timezone
from math import isfinite

DAY=86400000
def utc(ms):return datetime.fromtimestamp(ms/1000,timezone.utc).isoformat()
def _validate(bar):
    values=[bar.get(k) for k in ['open','high','low','close']]
    if any(type(v) not in (int,float) or not isfinite(v) or v<=0 for v in values):
        raise ValueError('invalid_closed_OHLC')
    o,h,l,c=values
    if h<max(o,c) or l>min(o,c) or h<l:raise ValueError('invalid_closed_geometry')

def next_closed_bar_followthrough(daily,as_of_ms,*,origin_time_ms,kind):
    if kind not in ('H','L') or type(as_of_ms) is not int:
        raise ValueError('invalid_observation_request')
    base=dict(schema='next_closed_bar_followthrough_vector_v1',origin_time_ms=origin_time_ms,
        origin_time_UTC=utc(origin_time_ms),kind=kind,feature_only=True,
        score_changed=False,admission_changed=False,main_reversal_inferred=False,
        global_PN_or_mirror_veto=False)
    if origin_time_ms+DAY>as_of_ms:
        return dict(base,status='origin_not_closed',known_at_ms=None)
    found=next((i for i,b in enumerate(daily) if b.get('open_time_ms')==origin_time_ms),None)
    if found is None:return dict(base,status='origin_missing',known_at_ms=None)
    origin=daily[found];_validate(origin)
    if origin_time_ms+2*DAY>as_of_ms:
        # Future OHLC may be malformed/poisoned and must not even be inspected.
        return dict(base,status='next_bar_not_closed',known_at_ms=None)
    if found+1>=len(daily) or daily[found+1]['open_time_ms']!=origin_time_ms+DAY:
        return dict(base,status='next_bar_missing',known_at_ms=None)
    following=daily[found+1];_validate(following)
    edge='high' if kind=='H' else 'low';direction=1 if kind=='H' else -1
    price=origin[edge]
    wick=direction*(following[edge]-price)
    progress=direction*(following['close']-origin['close'])
    beyond=direction*(following['close']-price)
    return dict(base,status='observed',origin_extreme=price,
        origin_OHLC={k:origin[k] for k in ['open','high','low','close']},
        next_OHLC={k:following[k] for k in ['open','high','low','close']},
        next_time_ms=following['open_time_ms'],known_at_ms=origin_time_ms+2*DAY,
        known_at_UTC=utc(origin_time_ms+2*DAY),
        wick_extension_price=wick,wick_extension_percent=wick/price*100,
        close_progress_vs_origin_close_price=progress,
        close_beyond_origin_extreme_price=beyond,
        wick_extended=wick>0,close_progressed_in_continuation_direction=progress>0,
        both_wick_and_close_progressed=wick>0 and progress>0,
        closed_beyond_origin_extreme=beyond>0,
        body_held_on_reaction_side=direction*(following['open']-price)<=0 and beyond<=0,
        wick_extended_but_close_moved_away=wick>0 and progress<0 and beyond<=0,
        interpretation='Keep wick/close/body observations separate. Neither a one-bar hold nor a one-bar extension defines a main-trend reversal.')
