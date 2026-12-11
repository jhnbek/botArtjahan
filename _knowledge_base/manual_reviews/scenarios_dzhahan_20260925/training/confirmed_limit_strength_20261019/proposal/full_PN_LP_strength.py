"""Bounded hypothesis: known foreign LP endpoints cannot bootstrap strength.

Raw profiles remain immutable. Existing independently established own origins
are protected; a same-event ordinary departure is not its own prerequisite.
This consumer uses the saved complete PN ledger, never changes that graph.
"""
from copy import deepcopy


def scoped_strength_profile(bars, level, profile, p, *, full_events, retained, offset,
                            rebase, stopping_contexts, chopping, own_proofs):
    if not profile.get('events'):
        return profile, None
    ordinary={(e['index'],e['kind']):e for e in profile['events'] if e.get('confirms_level')}
    matching=[]
    for source in full_events:
        if source.get('role') not in ('false_breakout','false_breakout_two_bar'):
            continue
        key=(source['origin_index'],source['origin_kind'],source['origin_price'])
        parent=retained.get(key)
        if parent is None:
            continue
        known=source.get('known_index')
        origin_known=source.get('origin_known_index')
        if (type(known) is not int or type(origin_known) is not int
                or known>=offset+len(bars) or origin_known!=parent['known_index']):
            continue
        contacts=[]
        for contact in source.get('suppressed_contacts',[]):
            i=contact['index']-offset; kind=contact['kind']
            if not (0<=i<len(bars)) or (i,kind) not in ordinary:
                continue
            if (origin_known>=contact['index'] or source.get('origin_known_at_ms',0)>bars[i].open_time
                    or contact.get('timestamp')!=bars[i].open_time
                    or contact.get('price')!=(bars[i].high if kind=='H' else bars[i].low)):
                continue
            contacts.append((i,kind))
        if contacts:
            local=rebase(source,-offset)
            local['context_source']='complete_retained_PN_ledger_strength_consumer'
            local['confirms_level']=False
            local['entry_context_only']=True
            local['positive_strength_contribution']=False
            matching.append((local,contacts))
    if not matching:
        return profile,None
    all_masked=deepcopy(profile)
    all_masked['events']=[*all_masked['events'],*[s for s,_ in matching]]
    runs=chopping(bars,level.price,all_masked['events'],p)['runs']
    contexts=stopping_contexts(bars,level.price,all_masked['events'],p,runs,
                               origin_index=level.bsu_index)
    proofs=own_proofs(bars,level,all_masked,contexts,p,runs)
    for origin in p.research_PN_lineage_origins:
        if (origin['index']==level.bsu_index and origin['kind']==profile['kind']
                and origin['price']==level.price and origin['known_index']<len(bars)):
            proofs.append({'kind':'independently_confirmed_PN','known_index':origin['known_index'],
                           'indices':[level.bsu_index]})
    own_limit=profile.get('independent_limit_foundation')
    if own_limit and own_limit['known_index']<len(bars):
        proofs.append({'kind':'independent_own_limit','known_index':own_limit['known_index'],
                       'indices':[level.bsu_index]})
    restricted=[];protected=[]
    for source,contacts in matching:
        prior=[proof for proof in proofs if all(proof['known_index']<i for i,_ in contacts)]
        record={'source':source,'matched_endpoints':[{'index':i,'kind':kind} for i,kind in contacts]}
        if prior:
            protected.append({**record,'independent_prior_own_proofs':prior})
        else:
            restricted.append(record)
    result=deepcopy(profile)
    result['events']=[*result['events'],*[x['source'] for x in restricted]]
    return result,{'restriction_sources':restricted,'protected_sources':protected,
        'raw_profile_mutated':False,'PN_graph_changed':False,
        'scope':'current_closed_history_strength_only_not_raw_existence',
        'author_price_or_date_override':False,
        'circular_same_event_proof_allowed':False}
