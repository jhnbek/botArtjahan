"""Conservative working-set pruning of local boundaries born in PN chop.

This is a research subset, not a universal prohibition of local levels.
Inputs are produced on closed history at the same as-of instant. Geometric
known times are lower bounds only; final scores/selection are not backdated.
"""
from datetime import datetime, timezone
from math import isclose


def local_chop_neighbor_relation(bars, child, parent, records):
    if not bars or child.price == parent.price:
        return None
    c, p = records[child.price], records[parent.price]
    cp, pp = child.structure, parent.structure
    ce, pe = c['origin_evidence'], p['origin_evidence']
    tags = set(child.basis_tags)
    if (c['decision'] != 'kept' or p['decision'] != 'kept'
            or not tags or not tags <= {'limit_level', 'two_bar_limit'}
            or c['confirmed_inflection'] or child.higher_timeframe_confirmed
            or ce.get('confirmed_PN_research_route') or ce.get('own_mirror_research_route')
            or cp.get('mirror_pair') or cp.get('reinforced_round_origin')
            or not pe.get('valid') or not pe.get('confirmed_PN_research_route')
            or p['strength_score'] <= c['strength_score']
            or not parent.bsu_index < child.bsu_index):
        return None
    kind = cp.get('kind')
    if kind not in ('H', 'L') or pp.get('kind') != kind:
        return None
    parent_known = pe.get('PN_route_known_index')
    if type(parent_known) is not int or not parent.bsu_index <= parent_known < len(bars):
        return None
    runs = [r for r in p['interaction_chopping']['runs']
            if child.bsu_index in r['indices']
            and min(r['indices']) > parent.bsu_index
            and max(r['indices']) < len(bars)]
    if not runs:
        return None
    boundary = 'upper' if kind == 'H' else 'lower'
    by_time = {b.open_time:i for i,b in enumerate(bars)}
    witnesses = []
    for channel in cp.get('channels', []):
        if (not isclose(channel[boundary], child.price, rel_tol=1e-12, abs_tol=1e-9)
                or not channel['lower'] < parent.price < channel['upper']
                or not parent.bsu_index < channel['start_index'] <= child.bsu_index <= channel['end_index']
                or channel['end_index'] >= len(bars)):
            continue
        try:
            stamp = datetime.fromisoformat(channel['known_time'])
            if stamp.tzinfo is None:
                continue
            channel_known = by_time.get(round(stamp.timestamp()*1000))
        except (KeyError, ValueError, TypeError):
            continue
        if channel_known is None or channel_known < channel['end_index']:
            continue
        for run in runs:
            if not channel['start_index'] <= min(run['indices']) <= max(run['indices']) <= channel['end_index']:
                continue
            witnesses.append(dict(channel=channel, parent_chop=run,
                geometry_known_index=max(parent_known,channel_known,max(run['indices'])),
                PN_route_known_index=parent_known,channel_known_index=channel_known))
    if not witnesses:
        return None
    witness = min(witnesses,key=lambda w:(w['geometry_known_index'],w['channel']['start_index']))
    return dict(rule='local_limit_origin_in_earlier_selected_PN_chop',
        parent_price=parent.price,parent_bsu_index=parent.bsu_index,parent_bsu_time=parent.bsu_time,
        child_bsu_index=child.bsu_index,child_bsu_time=child.bsu_time,
        parent_score=p['strength_score'],child_score=c['strength_score'],
        **witness,known_index=len(bars)-1,
        known_time=datetime.fromtimestamp((bars[-1].open_time+86400000)/1000,timezone.utc).isoformat(),
        detection_scope='current_closed_history_as_of_not_backdated_to_geometry',
        foundation_exists_unchanged=True,ordinary_reaction_strength_preserved=True)


def prune_local_chop_neighbors(bars, selected, records):
    """Monotone final selection: no fallback admission and no deletion cascade."""
    rejected = {}
    for child in selected:
        candidates = [v for parent in selected
                      if (v := local_chop_neighbor_relation(bars,child,parent,records)) is not None]
        if candidates:
            rejected[child.price] = max(candidates,key=lambda r:(r['parent_score'],-r['parent_price']))
    # A child is pure-limit and a parent is own confirmed PN; no child can
    # suppress another candidate. Apply decisions only after observing all pairs.
    for price, relation in rejected.items():
        assert relation['parent_price'] not in rejected
        records[price].update(decision='rejected',reasons=['local_chop_neighbor_of_stronger_PN'],
            local_chop_neighbor=relation)
    return [level for level in selected if level.price not in rejected]
