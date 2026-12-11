"""Quality of the actual price origin and the movements stopped by a level.

All inputs are ordinary contacts of closed bars. No manual target price enters
the calculation. The limits below are explicit ranking heuristics, not a claim
that a small candle can never form a useful limit group.
"""
from math import isclose, isfinite


def progressive_body_strength(body_atr):
    """Continuous size weight: 1 ATR = 1 point, tending to 2.5 points.

    This explicit ranking heuristic has no jump at the paranormal threshold.
    It keeps growing above the former hard cap while limiting outlier influence.
    """
    if not isfinite(body_atr) or body_atr < 0:
        raise ValueError('body / ATR must be finite and non-negative')
    return 2.5 * (body_atr / (body_atr + 1.5))


def body_strength_evidence(bars, contacts, events, contexts, sources):
    """Weight admissible ordinary bars, once per bar and never an LP bar.

    Sources are (index, justification, known_index). A clean group may support
    a bar even when it is not the best departure candle in its reaction episode.
    """
    forbidden = {i for e in events if e.get('entry_context_only')
                 for i in e.get('indices', [e['index']])}
    evidence = {}
    for index, source, known in sources:
        if index in forbidden:
            continue
        for event in contacts:
            if event['index'] != index or event.get('atr', 0) <= 0:
                continue
            context = contexts.get((index, event['kind']), {})
            if not context.get('basis'):
                continue
            ratio = abs(bars[index].close-bars[index].open)/event['atr']
            ready = max(index, known, context['known_index'], event.get('known_index', index))
            if ready >= len(bars):
                continue
            record = evidence.setdefault(index, {
                'index': index, 'known_index': ready, 'body_atr': ratio,
                'weight': progressive_body_strength(ratio), 'sources': [],
            })
            record['known_index'] = min(record['known_index'], ready)
            if source not in record['sources']:
                record['sources'].append(source)
    ranked = sorted(evidence.values(), key=lambda e: (-e['weight'], e['index']))
    for number, record in enumerate(ranked):
        record['contributes_to_score'] = number < 2
    return sorted(ranked, key=lambda e: e['index'])


def separated_stopping_group(contacts, contexts, price, precision_atr=0.02, chop_runs=(),
                         *, bars, events=()):
    """Repeated ordinary stops may be separated by gaps and rebounds.

    Do not require adjacency or uninterrupted same-side opens/closes between
    confirmations. Each participant still needs its own ordinary stopping
    context. Intervening LP/chop stays in the price history but neither supplies
    a confirmation nor erases unrelated ordinary contacts on other days.
    The historical function/key name is retained for existing audit consumers;
    this record does NOT claim one clean_hold episode or a joint departure.
    """
    forbidden = {i for e in events if e.get('entry_context_only') or e.get('role') == 'chop'
                 for i in e.get('indices', [e['index']])}
    forbidden.update(i for run in chop_runs for i in run['indices'])
    by_kind = {'H': [], 'L': []}
    for event in contacts:
        index,kind,known=event.get('index'),event.get('kind'),event.get('known_index')
        context=contexts.get((index,kind),{})
        context_known=context.get('known_index')
        if (event.get('confirms_level') and not event.get('entry_context_only')
                and kind in by_kind and type(index) is int and 0<=index<len(bars)
                and type(known) is int and index<=known<len(bars)
                and type(context_known) is int and known<=context_known<len(bars)
                and index not in forbidden and context.get('basis')
                and not context.get('continuation_context')):
            by_kind[kind].append(event)
    groups = []
    for kind, ordinary in by_kind.items():
        # LP/chop participants were removed above. A historical run BETWEEN
        # independent ordinary contacts is not an unconditional group veto.
        group = _dense_price_group(ordinary, contexts, price, precision_atr)
        if group:
            group.update(kind=kind,holding_mode='separated_ordinary_confirmations',
                continuous_holding_required=False,held_side_verified=False,
                independent_stopping_contexts_verified=True,
                one_continuous_departure_claimed=False)
            groups.append(group)
    return min(groups, key=lambda g: (-g['density'], g['indices'][0])) if groups else None



def dense_stopping_group(contacts, contexts, price, precision_atr=0.02, chop_runs=(),
                         *, bars, events=()):
    """Optional compact-series strength evidence, not general limit admission.

    Use the existing stopping_contexts held-side invariant, without a new day
    limit: all intervening opens/closes hold the same side. LP bars cannot be
    structural contacts or connect a held group across a broken episode.
    """
    forbidden = {i for e in events if e.get('entry_context_only')
                 for i in e.get('indices', [e['index']])}
    by_index = {}
    for event in contacts:
        if (event.get('confirms_level') and not event.get('entry_context_only')
                and event['index'] not in forbidden):
            by_index.setdefault((event['index'], event['kind']), []).append(event)
    groups = []
    for kind, direction in (('L', 1), ('H', -1)):
        held_contacts = []
        for index, bar in enumerate(bars):
            broken = (index in forbidden or direction*(bar.open-price) < 0
                      or direction*(bar.close-price) < 0)
            if broken:
                if held_contacts:
                    group = _dense_price_group(held_contacts, contexts, price,
                                               precision_atr, chop_runs)
                    if group:
                        group['kind'] = kind
                        group['held_side_verified'] = True
                        groups.append(group)
                held_contacts = []
                continue
            held_contacts.extend(by_index.get((index, kind), ()))
        if held_contacts:
            group = _dense_price_group(held_contacts, contexts, price,
                                       precision_atr, chop_runs)
            if group:
                group['kind'] = kind
                group['held_side_verified'] = True
                groups.append(group)
    return min(groups, key=lambda g: (-g['density'], g['indices'][0])) if groups else None


def _dense_price_group(contacts, contexts, price, precision_atr=0.02, chop_runs=()):
    """A compact group containing the quoted price, without chained outliers."""
    valid = sorted((e for e in contacts
                    if e.get('price') is not None and e.get('atr', 0) > 0
                    and contexts.get((e['index'], e['kind']), {}).get('basis')),
                   key=lambda e: (e['price'], e['index']))
    groups = []
    for start, first in enumerate(valid):
        group = []
        tolerance = float('inf')
        for event in valid[start:]:
            lo, hi = min(price, first['price']), max(price, event['price'])
            if hi - lo > tolerance:
                break
            proposed_tolerance = min(tolerance, precision_atr * event['atr'])
            if hi - lo > proposed_tolerance:
                continue
            tolerance = proposed_tolerance
            group.append(event)
            indices = sorted({e['index'] for e in group})
            if len(indices) < 2:
                continue
            if any(indices[0] < r['indices'][-1] and r['indices'][0] < indices[-1]
                   for r in chop_runs):
                continue
            span = max(e['price'] for e in group) - first['price']
            density = min(len(indices), 4) / (1 + span / tolerance)
            groups.append({'indices': indices, 'price_span': span,
                           'tolerance': tolerance, 'density': density,
                           'known_index': max(contexts[e['index'], e['kind']]['known_index']
                                              for e in group)})
    return min(groups, key=lambda g: (-g['density'], g['indices'][0])) if groups else None


def _independent_PN_origin_body(bars, level, profile, first, context, witness, forbidden):
    """Existing own PN size evidence, never a new reaction or admission route.

    The native lineage producer supplies the confirmed PN witness. Require its
    exact identity and both closed clocks, plus this strength profile's current
    ordinary origin and stopping context. The existing body scorer remains the
    sole weight/deduplication producer.
    """
    from datetime import datetime
    from .level_structure import paranormal_bar

    index, kind = level.bsu_index, profile.get('kind')
    if (not first or not witness or kind not in ('H', 'L')
            or type(index) is not int or not 0 <= index < len(bars)
            or (index, kind) in forbidden or not context.get('basis')
            or first.get('index') != index or first.get('kind') != kind
            or not first.get('confirms_level') or first.get('entry_context_only')
            or first.get('role') == 'chop' or witness.get('index') != index
            or witness.get('kind') != kind or witness.get('price') != level.price
            or witness.get('PN', {}).get('confirmed') is not True):
        return None
    clocks = [witness.get('known_index'), first.get('known_index'), context.get('known_index')]
    if any(type(k) is not int or not index <= k < len(bars) for k in clocks):
        return None
    known = witness['known_index']
    if (type(witness.get('known_at_ms')) is not int
            or witness['known_at_ms'] != bars[known].open_time + 86_400_000):
        return None
    try:
        stamp = datetime.fromisoformat(witness['time'])
        if stamp.tzinfo is None or int(stamp.timestamp()*1000) != bars[index].open_time:
            return None
    except (KeyError, TypeError, ValueError, OverflowError):
        return None
    actual = getattr(bars[index], 'high' if kind == 'H' else 'low')
    atr = first.get('atr')
    if (not isclose(actual, level.price, rel_tol=1e-12, abs_tol=1e-9)
            or type(atr) not in (int, float) or not isfinite(atr) or atr <= 0
            or not paranormal_bar(bars, index, atr)):
        return None
    ready = max(clocks)
    return dict(index=index, kind=kind, price=level.price, known_index=ready,
        known_at_ms=bars[ready].open_time+86_400_000,
        PN_confirmation_known_index=known, PN_confirmation_known_at_ms=witness['known_at_ms'],
        body_atr=abs(bars[index].close-bars[index].open)/atr,
        full_range_atr=(bars[index].high-bars[index].low)/atr,
        source='closed_confirmed_own_PN_ordinary_origin',
        scope='independent_strength_only_not_native_admission',
        ordinary_reaction_created=False, new_PN_criterion=False, new_body_weight=False)


def origin_evidence(bars, level, profile, contexts, episodes, p, chop_runs=(), *,
                    attribution=None, independent_PN_body_strength=False):
    """Do not nominate a weak isolated exact wick using another bar's reaction.

    A small BSU is valid when separated ordinary stops support it. Otherwise the
    origin itself needs an ordinary departure, or an independently established
    inflection / reinforced round origin. False-breakout contacts never count.
    """
    from .level_selection import ordinary_departures

    contacts = [e for e in profile['events'] if e.get('confirms_level')]
    own = [e for e in contacts if e['index'] == level.bsu_index
           and e.get('price') is not None
           and isclose(e['price'], level.price, rel_tol=1e-12, abs_tol=1e-9)]
    group = dense_stopping_group(contacts, contexts, level.price, chop_runs=chop_runs,
                                 bars=bars, events=profile['events'])
    separated = separated_stopping_group(contacts, contexts, level.price, chop_runs=chop_runs,
        bars=bars, events=profile['events'])
    inflection = bool(level.inflection_check and level.inflection_check.get('status') == 'confirmed')
    round_origin = profile.get('reinforced_round_origin')
    clean_group = profile.get('clean_limit_group')
    if clean_group and any(min(clean_group['indices']) < r['indices'][-1]
                           and r['indices'][0] < max(clean_group['indices']) for r in chop_runs):
        clean_group = None
    structural = ((inflection and bool(own))
                  or bool(round_origin and level.bsu_index in round_origin['indices'])
                  or bool(clean_group and level.bsu_index in clean_group['indices'])
                  or bool(group and level.bsu_index in group['indices'])
                  or bool(separated and level.bsu_index in separated['indices']))
    own_events = own + [e for e in profile['events'] if e.get('entry_context_only')]
    credit_audit=[]
    own_reactions = ordinary_departures(bars, level.price, own_events, p,
                                       contexts=contexts, attribution=attribution,
                                       role_events=profile['events'],subject_origin_index=level.bsu_index,
                                       subject_origin_kind=profile['kind'], origin_credit_audit=credit_audit)
    original_valid = bool(own and (structural or own_reactions))
    witness = next((r for r in p.research_PN_lineage_origins
                    if r['index'] == level.bsu_index and r['kind'] == profile['kind']
                    and r['price'] == level.price and r['known_index'] < len(bars)), None)
    forbidden = {(j,e['kind']) for e in profile['events'] if e.get('entry_context_only') or e.get('role') == 'chop'
                 for j in e.get('indices', [e['index']])}
    confirmed_PN_route = bool(own and witness and (level.bsu_index,profile['kind']) not in forbidden)
    own_mirror = None
    if own and not original_valid and not confirmed_PN_route:
        from own_mirror_foundation import find_own_mirror
        from .level_discovery import structure_params
        from .level_structure import atr_series
        own_mirror = find_own_mirror(bars, level, profile, structure_params(p), atr_series(bars, p.atr_period))
    # Additive admission only: no new body credit, score, precision or BSU move.
    from .mirror_group_admission import known_formation
    mirror_formation = known_formation(profile, bars)
    current_mirror_formation = (mirror_formation if profile.get('mirror_pair_current_ordinary_scope', {}).get('all_endpoints_ordinary') else None)
    valid = original_valid or confirmed_PN_route or own_mirror is not None or current_mirror_formation is not None
    first = own[0] if own else None
    body = (abs(bars[first['index']].close - bars[first['index']].open) / first['atr']
            if first and first['atr'] > 0 else None)

    # Separated confirmations admit their own price origin, but they are
    # not a compact-series density/body bonus or a fabricated departure.
    # Arrival counts once per independent reaction. Body size is a separate
    # continuous factor, including legitimate dense-group confirmation bars.
    movements = []
    body_sources = []
    for episode in episodes:
        best = episode['best']
        i = best['index']
        event = next((e for e in contacts if e['index'] == i
                      and e['kind'] == best.get('kind')), None)
        context = best.get('stopping_context', {})
        if event is None or not context.get('basis'):
            continue
        body_atr = abs(bars[i].close - bars[i].open) / event['atr']
        arrival = max(0.0, context.get('arrival_atr', 0.0))
        magnitude = min(2.5, arrival)
        movements.append({'index': i, 'known_index': best['known_index'],
                          'body_atr': body_atr, 'arrival_atr': arrival,
                          'magnitude': magnitude})
        body_sources.append((i, 'ordinary_reaction', best['known_index']))
    if group:
        body_sources.extend((i, 'dense_group', group['known_index']) for i in group['indices'])
    if original_valid and first:
        origin_ready = []
        if own_reactions:
            origin_ready.append(min(e['best']['known_index'] for e in own_reactions))
        if inflection:
            origin_ready.append(level.inflection_check.get('confirmation_index', level.bsu_index))
        for foundation in (round_origin, clean_group, group):
            if foundation and level.bsu_index in foundation['indices']:
                origin_ready.append(foundation['known_index'])
        if origin_ready:
            body_sources.append((level.bsu_index, 'price_origin', min(origin_ready)))
    independent_PN_body = None
    if independent_PN_body_strength and confirmed_PN_route:
        independent_PN_body = _independent_PN_origin_body(bars, level, profile,
            first, contexts.get((level.bsu_index, profile['kind']), {}), witness, forbidden)
        if independent_PN_body is not None:
            body_sources.append((level.bsu_index, 'confirmed_own_PN_origin',
                                 independent_PN_body['known_index']))
    body_evidence = body_strength_evidence(bars, contacts, profile['events'], contexts, body_sources)
    body_score = sum(e['weight'] for e in body_evidence if e['contributes_to_score'])
    stopped_score = sum(sorted((m['magnitude'] for m in movements), reverse=True)[:2])
    density_score = group['density'] if group else 0.0
    return {'valid': valid, 'bsu_body_atr': body, 'dense_group': group,
            **({'departure_after_separate_LP':credit_audit} if credit_audit else {}),
            **({'separated_stopping_group': separated} if separated else {}),
            'original_foundation_valid': original_valid,
            **({'independent_mirror_group_admission': current_mirror_formation,
                'mirror_group_current_pair_available': current_mirror_formation is not None,
                'mirror_group_supplies_body_credit': False} if mirror_formation else {}),
            'own_mirror_research_route': own_mirror is not None,
            'own_mirror_witness': own_mirror,
            'confirmed_PN_research_route': confirmed_PN_route,
            'PN_route_known_index': witness['known_index'] if confirmed_PN_route else None,
            'PN_route_is_subset_not_universal_rule': True,
            'own_reactions': own_reactions, 'stopped_movements': movements,
            'stopped_movement_score': stopped_score, 'density_score': density_score,
            'arrival_strength_score': stopped_score,
            'body_strength_evidence': body_evidence, 'body_strength_score': body_score,
            **({'independent_PN_origin_body': independent_PN_body}
               if independent_PN_body_strength else {}),
            'body_strength_rule': '2.5 * body_atr / (body_atr + 1.5); top 2 distinct ordinary bars',
            'strength_bonus': stopped_score + density_score + body_score}
