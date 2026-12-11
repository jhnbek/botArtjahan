"""Read-only prewindow foreign-role context, with strength consumption disabled.

Output may be stored as separate audit metadata. It must not replace native
contacts, admission witnesses, reaction episodes, roles or selection scores.
"""
from copy import deepcopy

DAY_MS=86_400_000

def observe_foreign_contact_roles(bars,price,origin_index,events,full_resolution,offset):
    result={'schema':'prewindow_foreign_role_observation_v1','status':'unavailable_context',
        'raw_price':price,'raw_origin_index':origin_index,'matches':[],
        'strength_consumer_enabled':False,'strength_score_delta':0.0,
        'changes_native_contacts':False,'changes_admission':False,'changes_selection':False,
        'interpretation':'A role at another parent price is context, not an automatic same-price strength veto.'}
    if (not bars or not isinstance(offset,int) or offset<0 or not full_resolution
            or full_resolution.get('closed_count')!=len(bars)+offset
            or full_resolution.get('as_of_ms')!=bars[-1].open_time+DAY_MS
            or not isinstance(origin_index,int) or not 0<=origin_index<len(bars)
            or price not in (bars[origin_index].high,bars[origin_index].low)):
        return result
    cutoff=bars[-1].open_time+DAY_MS
    ordinary={(e['index'],e['kind']) for e in events if e.get('confirms_level')}
    retained={(x['index'],x['kind'],x['price']):x for x in full_resolution['retained_origins']}
    for source in full_resolution['events']:
        if source.get('role') not in ('false_breakout','false_breakout_two_bar','chop'):
            continue
        if not 0<=source.get('origin_index',-1)<offset:
            continue
        parent=retained.get((source['origin_index'],source['origin_kind'],source['origin_price']))
        if (not parent or source.get('origin_known_index')!=parent.get('known_index')
                or source.get('origin_known_at_ms')!=parent.get('known_at_ms')
                or not 0<=source.get('known_index',-1)<len(bars)+offset
                or source.get('known_at_ms',float('inf'))>cutoff):
            continue
        for contact in source.get('suppressed_contacts',[]):
            i=contact['index']-offset;kind=contact['kind']
            if not 0<=i<len(bars) or (i,kind) not in ordinary:
                continue
            if (source['origin_known_index']>=contact['index']
                    or source['origin_known_at_ms']>bars[i].open_time
                    or contact.get('timestamp')!=bars[i].open_time
                    or contact.get('price')!=(bars[i].high if kind=='H' else bars[i].low)):
                continue
            result['matches'].append({'contact_index':i,'contact_global_index':contact['index'],
                'kind':kind,'position_relative_to_origin':'before' if i<origin_index else 'own' if i==origin_index else 'later',
                'foreign_parent_price':source['origin_price'],'parent_origin_global_index':source['origin_index'],
                'parent_known_global_index':source['origin_known_index'],
                'parent_known_at_ms':source['origin_known_at_ms'],'role':source['role'],
                'role_known_global_index':source['known_index'],'source_event_global_indices':deepcopy(source)})
    result.update(status='observed',observed_cutoff_ms=cutoff,
        scope='Exact ordinary native endpoints associated with prewindow currently retained PN parents; not all historical foundation types.')
    return result
