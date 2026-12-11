"""Independent ordinary D1 departures for an exact, previously held wick price."""
from math import isclose

from . import level_structure as geometry
from .independent_mirror_certificate import own_geometry_params


def prior_departure_at_origin(bars, index, kind, price, atr, params):
    """Confirm a new large departure at the origin and a separate earlier one."""
    bar = bars[index]
    direction = 1 if kind == 'L' else -1
    extreme = bar.low if kind == 'L' else bar.high
    if index < 2 or not atr or price != extreme or not geometry.paranormal_bar(bars, index, atr):
        return None
    from .level_discovery import structure_params
    own = own_geometry_params(structure_params(params))
    if (direction * (bars[index-1].close-price) < 0
            or direction * (bar.close-price) < own.strong_reaction_atr * atr
            or abs(bar.open-price) > min(own.touch_atr * atr, own.touch_price_fraction * price)):
        return None
    closed = bars[:index+1]
    atrs = geometry.atr_series(closed, params.atr_period)
    at_origin = geometry.level_events(closed, price, own, atrs)
    if not any(e['kind'] == kind and e['index'] == e['known_index'] == index and e.get('confirms_level')
               for e in at_origin):
        return None
    earlier = closed[:index-1]
    prior_atrs = atrs[:index-1]
    for event in geometry.level_events(earlier, price, own, prior_atrs):
        if event['kind'] != kind or not event.get('confirms_level'):
            continue
        prior = geometry.ordinary_held_departure(earlier, event['index'], price, kind, own, prior_atrs)
        if prior:
            return dict(origin_index=index, prior_index=event['index'], prior_contact_known_index=event['known_index'],
                        prior_departure_known_index=prior['known_index'], known_index=index, kind=kind,
                        prior_distance_atr=prior['ordinary_reaction_atr'], origin_distance_atr=direction*(bar.close-price)/atr)
    return None


class DepartureComparison:
    """Snapshot-local counts, computed only for prices in an actual comparison."""

    def __init__(self, bars, params, atrs, records):
        self.bars = bars
        self.params = own_geometry_params(params)
        self.atrs = atrs
        self.records = records
        self.by_price = {}

    def intervals(self, price):
        if price in self.by_price:
            return self.by_price[price]
        groups = []
        profile = self.records[price]['independent_strength']['profile']
        for event in sorted(profile['events'], key=lambda e: e['index']):
            if not event.get('confirms_level'):
                continue
            start = event['index']
            departure = geometry.ordinary_held_departure(self.bars, start, price, event['kind'], self.params, self.atrs)
            if departure is None:
                continue
            end = max(event['known_index'], departure['known_index'])
            if groups and start <= groups[-1]['known_index']:
                groups[-1]['known_index'] = max(end, groups[-1]['known_index'])
            else:
                groups.append(dict(index=start, known_index=end))
        self.by_price[price] = groups
        return groups

    def preference(self, candidate, neighbor):
        if not self.records[candidate].get('corroborated_origin_departure'):
            return None
        new, old = self.intervals(candidate), self.intervals(neighbor)
        if len(new) <= len(old):
            return None
        return dict(preferred_price=candidate, other_price=neighbor, preferred_departures=new,
                    other_departures=old, proof=self.records[candidate]['corroborated_origin_departure'],
                    known_index=len(self.bars)-1)


def resolve_single_spacing_conflict(selected, kept, records, current_atr, comparison):
    if not current_atr:
        return kept
    kept_prices = {v.price for v in kept}
    swaps = []
    for level in selected:
        p = level.price
        if p in kept_prices or not records[p].get('corroborated_origin_departure'):
            continue
        neighbors = [v.price for v in kept if abs(p-v.price) < current_atr
                     and not isclose(abs(p-v.price), current_atr, rel_tol=1e-12)]
        if len(neighbors) == 1:
            proof = comparison.preference(p, neighbors[0])
            if proof:
                swaps.append(proof)
    if len(swaps) != 1:
        return kept
    proof = swaps[0]
    p, old = proof['preferred_price'], proof['other_price']
    winner, loser = records[p], records[old]
    winner.update(decision='kept', reasons=[], independent_departure_spacing=proof)
    for field in ('stronger_price','gap_percent'):
        winner.pop(field, None)
    for row, decision in ((winner,'kept'),(loser,'rejected')):
        row['neighbor_ATR_postfilter'] = {
            'rule':'more_independent_departures_against_one_conflicting_working_price',
            'decision':decision, 'author_ATR':current_atr,
            'known_index':proof['known_index'], 'preference':proof,
            'prior_ATR_decision':row['neighbor_ATR_postfilter']}
    loser.update(decision='rejected', reasons=['nearby_more_independent_departures'],
                 stronger_price=p, gap_percent=100*abs(old-p)/min(old,p), independent_departure_spacing=proof)
    survivors = (kept_prices-{old})|{p}
    return [v for v in selected if v.price in survivors]
