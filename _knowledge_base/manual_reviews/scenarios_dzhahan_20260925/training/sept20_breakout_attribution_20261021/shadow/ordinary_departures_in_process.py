def ordinary_departures(bars, price, events, p, minimum=None, *, contexts=None):
    """Fast efficient reactions only; entry-pattern bars cannot supply strength."""
    minimum=p.working_min_reaction_atr if minimum is None else minimum
    forbidden={i for e in events if e.get('entry_context_only') for i in e.get('indices',[e['index']])}
    patterns = [set(e.get('indices', [e['index']])) for e in events if e.get('entry_context_only')]
    result=[]
    for event in events:
        if not event.get('confirms_level') or event['index'] in forbidden:
            continue
        atr=event['atr']
        if atr <= 0:continue
        context = contexts.get((event['index'], event['kind']), {}) if contexts is not None else None
        if context is not None and not context.get('basis'):
            continue
        direction=1 if event['kind']=='L' else -1
        previous=price
        path=0.0
        best=None
        entry_gain = 0.0
        entry_gain_steps = {}
        seen_patterns = set()
        started = False
        for i in range(event['index'],min(len(bars),event['index']+p.working_reaction_bars+1)):
            close=bars[i].close
            displacement=direction*(close-price)
            step = direction*(close-previous)
            # Keep the full path until the LP's positive contribution is
            # removed symmetrically from displacement and efficiency below.
            path+=abs(close-previous)
            previous=close
            if i in forbidden:
                entry_gain += max(0.0, step)
                entry_gain_steps[i] = max(0.0, step)
                seen_patterns.update(n for n, indices in enumerate(patterns) if i in indices)
                # A previously established clean series can survive repeated
                # sweeps. They still contribute zero positive displacement;
                # only a later ordinary departure can supply strength.
                if len(seen_patterns) > 1 and not (context and context['basis'] == 'clean_hold'
                                                  and context['known_index'] <= i):
                    break
                continue
            if displacement < 0:break
            ordinary_displacement = max(0.0, displacement-entry_gain)
            distance=ordinary_displacement/atr
            # A large LP departure cannot earn strength or dilute a later,
            # independent ordinary reaction. Opposite steps still penalize
            # efficiency, including an outside close in a two-bar LP.
            ordinary_path = max(0.0, path-entry_gain)
            adjusted = adjust_path(event, context, price, i, atr, entry_gain_steps)
            if adjusted is not None:
                ordinary_displacement = adjusted['adjusted_displacement']
                ordinary_path = adjusted['adjusted_path']
                distance = ordinary_displacement/atr
            efficiency=ordinary_displacement/ordinary_path if ordinary_path else 0
            if distance >= p.working_reaction_start_atr:
                started = True
            if (context is not None and context['basis'] != 'clean_hold' and not started
                    and i-event['index'] >= p.working_reaction_start_bars):
                break
            if (distance >= minimum and efficiency >= p.working_min_reaction_efficiency
                    and i >= event.get('known_index',event['index'])
                    and (context is None or i >= context['known_index'])):
                value=min(distance,4.0)*efficiency
                if best is None or value>best['quality']:
                    best={'index':event['index'],'known_index':i,'kind':event['kind'],
                          'distance_atr':distance,'efficiency':efficiency,'quality':value}
                    if context is not None:
                        best['stopping_context'] = context
                    best['entry_gain_excluded_atr'] = entry_gain/atr
        if best:result.append(best)
    # Consecutive touches followed by the same departure are one episode.
    episodes=[]
    for item in sorted(result,key=lambda e:e['index']):
        if episodes and item['index'] <= episodes[-1]['end_index']:
            episodes[-1]['end_index']=max(episodes[-1]['end_index'],item['known_index'])
            if item['quality']>episodes[-1]['best']['quality']:episodes[-1]['best']=item
        else:
            episodes.append({'index':item['index'],'end_index':item['known_index'],'best':item})
    return episodes
