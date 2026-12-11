"""Candidate-independent diagnosis of a channel leg role, never runtime admission."""
from trace import *
from copy import deepcopy
from hashlib import sha256


def witness(profile, prefix, params=None):
    p=params or s.StructureParams()
    origin=profile['bsu_index']; kind=profile['kind']; price=profile['price']
    if origin+1>=len(prefix):return []
    sign=1 if kind=='H' else -1
    atrs=s.atr_series(prefix,p.atr_period)
    atr=atrs[origin]
    if not atr:return []
    out=[]
    for channel in profile.get('channels',[]):
        if channel['upper' if kind=='H' else 'lower']!=price:continue
        visits=channel['visits']
        start=visits[0]['index']
        opposite=[v['index'] for v in visits if v['side']!=kind and v['index']<origin]
        geometry=(start<origin<=channel['end_index'] and bool(opposite))
        if not geometry:continue
        leg=opposite[-1]
        extreme=all(sign*(prefix[origin].close-b.close)>0 for b in prefix[start:origin])
        held=sign*(prefix[origin+1].close-prefix[origin].close)<=0
        incoming=sign*(price-prefix[leg].close)/atr
        travel=sum(abs(prefix[j].close-prefix[j-1].close) for j in range(leg+1,origin+1))
        efficiency=sign*(prefix[origin].close-prefix[leg].close)/travel if travel else 0
        # Preserve old full native reversal magnitude/window for this new route.
        # The strong-reaction1.5 threshold is deliberately NOT substituted.
        inf=d.DiscoveryParams()
        reaction_params=replace(p,reaction_bars=inf.reversal_lookahead,strong_reaction_atr=inf.inflection_move_atr)
        end=min(len(prefix),origin+inf.reversal_lookahead+1)
        dep=s.ordinary_held_departure(prefix[:end],origin,price,kind,reaction_params,atrs[:end])
        contact=s.confirming_contact(prefix[:end],origin,price,kind,p,atrs[:end])
        checks=dict(new_channel_directional_close_extreme=extreme,next_close_does_not_extend=held,
            incoming_passes_existing_native_ATR=incoming>=inf.inflection_move_atr,
            leg_efficiency_passes_existing_native_requirement=efficiency>=inf.inflection_min_efficiency,
            ordinary_origin_contact=contact is not None,
            ordinary_reversal_passes_existing_native_ATR=dep is not None)
        known=int(datetime.fromisoformat(channel['known_time']).timestamp()*1000)+86400000
        out.append(dict(channel=channel,origin_index=origin,origin_date=d.bar_time(prefix[origin]),
            leg_start_index=leg,leg_start_date=d.bar_time(prefix[leg]),
            previous_channel_close_extreme=(max if kind=='H' else min)(b.close for b in prefix[start:origin]),
            origin_close=prefix[origin].close,incoming_ATR=incoming,efficiency=efficiency,
            ordinary_departure=dep,checks=checks,passes=all(checks.values()),
            known_at_ms=max(known,prefix[dep['known_index']].open_time+86400000 if dep else 0,
                            prefix[origin+1].open_time+86400000),
            earlier_native_broad_context_not_modified=True))
    return out


def main():
    rows=json.loads((BASE/'result/preselection.json').read_text(encoding='utf-8'))
    allrows=[]
    for row in rows:
        profile=row.get('structure') or {}
        if not profile.get('channels'):continue
        obs=witness(profile,bars)
        if obs:allrows.append(dict(price=row['price'],bsu_time=row['bsu_time'],checks=obs))
    focused={str(price):next((x for x in allrows if x['price']==price),None) for price in
        [74900,64935.7,94550,111950,117239.5,108955.5,119844.9,107432.6,123742.2]}
    passed=[r for r in allrows if any(w['passes'] for w in r['checks'])]
    result=dict(schema='channel_origin_witness_hypothesis_probe_v1',scope='Post-hoc prototype applied to frozen preselection profiles. Channels are not retroactive. Not a detector change or complete native-role evaluation.',
        full_candidate_count=len(rows),profiles_with_candidate_channel=len(allrows),
        prospective_pass_count=len(passed),prospective_passes=passed,focused=focused,
        numeric_thresholds_changed=False,teacher_price_or_date_used_inside_witness=False,
        previous_60D_and_current_leg_routes_unchanged=True,known_time_from_retrospective_channel_not_proved_first_available=True)
    (OUT/'witness_probe.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'profiles':len(allrows),'passes':[(r['price'],r['bsu_time']) for r in passed]},indent=2))

if __name__=='__main__':main()
