"""Select working levels from discovered candidates, without manual price targets.

The contact detector stays available for audits. This stage measures ordinary
departures and selects stronger, sufficiently spaced levels before KB ranking.
"""
from math import isclose, isfinite

from .level_structure import (StructureParams, atr_series, level_profile, chopping_runs,
                              paranormal_bar, ordinary_held_departure)
from .level_evidence_strength import origin_evidence
from .local_chop_selection import prune_local_chop_neighbors
from .neighbor_spacing import prune_nearby_selected_levels
from ..author_scale import last_closed_daily_atr
from .fresh_retest_context import recover_fresh_retests
from .corroborated_departure import DepartureComparison, prior_departure_at_origin, resolve_single_spacing_conflict
from .established_pn_retest import preferred_established_retest


def prior_confirmed_PN_foundation(level, details, channel):
    """A later channel contact does not make an older PN foundation local.

    This narrow research guard uses the already verified, own-origin PN route.
    A PN tag alone is insufficient. The foundation must predate the observed
    channel window and be known before every affected contact bar opens.
    Channel windows are observations, not inferred dates of channel birth.
    """
    evidence = details.get('origin_evidence', {})
    known = evidence.get('PN_route_known_index')
    origin = level.bsu_index
    if (evidence.get('confirmed_PN_research_route') is not True
            or type(known) is not int or type(origin) is not int
            or known < origin or origin >= channel['start_index']):
        return False
    contacts = [e['best']['index'] for e in details.get('reaction_episodes', [])
                if channel['start_index'] <= e['best']['index'] <= channel['end_index']]
    return bool(contacts) and all(known < index for index in contacts)


def level_type_confluence(bars, level, profile):
    """Different evidenced types strengthen one price; aliases are one type."""
    tags = set(level.basis_tags)
    events = profile.get('events', [])
    forbidden = {i for e in events if e.get('entry_context_only')
                 for i in e.get('indices', [e['index']])}
    contacts = [e for e in events if e.get('confirms_level') and e['index'] not in forbidden]
    kinds = {kind: {e['index'] for e in contacts if e['kind'] == kind} for kind in ('H', 'L')}
    types = []
    if tags & {'limit_level', 'two_bar_limit'} and any(len(indices) >= 2 for indices in kinds.values()):
        types.append('limit_level')
    pair = profile.get('mirror_pair')
    if 'mirror_level' in tags and pair and (
            pair[0] in kinds['H'] and pair[1] in kinds['L']
            or pair[0] in kinds['L'] and pair[1] in kinds['H']):
        types.append('mirror_level')
    if 'paranormal_bar' in tags and any(
            e.get('atr', 0) > 0 and paranormal_bar(bars, e['index'], e['atr']) for e in contacts):
        types.append('paranormal_bar')
    if ('inflection' in tags and level.inflection_check.get('status') == 'confirmed'
            and any(e['index'] == level.bsu_index for e in contacts)):
        types.append('inflection')
    # Explicit initial ranking coefficient, not a learned probability.
    return {'types': types, 'type_count': len(types),
            'strength_bonus': 0.5 * max(0, len(types)-1)}


def enforce_minimum_spacing(levels, min_fraction, score_by_price):
    if not isfinite(min_fraction) or min_fraction < 0:
        raise ValueError('minimum spacing must be finite and non-negative')
    for level in levels:
        if not isfinite(level.price) or level.price <= 0:
            raise ValueError('level prices must be finite and positive')
        if not isfinite(score_by_price[level.price]):
            raise ValueError('strength scores must be finite')
    ranked=sorted(levels,key=lambda lv:(-score_by_price[lv.price],lv.bsu_index,lv.price))
    selected=[]
    audit=[]
    for candidate in ranked:
        conflict=None
        for stronger in selected:
            gap=(max(candidate.price,stronger.price)-min(candidate.price,stronger.price))/min(candidate.price,stronger.price)
            if gap < min_fraction and not isclose(gap,min_fraction,rel_tol=1e-12,abs_tol=1e-15):
                conflict=(stronger,gap)
                break
        if conflict:
            stronger,gap=conflict
            audit.append({'price':candidate.price,'decision':'rejected',
                          'reasons':['too_close_to_stronger_level'],
                          'stronger_price':stronger.price,'gap_percent':gap*100})
        else:
            selected.append(candidate)
            audit.append({'price':candidate.price,'decision':'kept','reasons':[]})
    return selected,audit


def previous_wick_passed_level(bars, index, price, kind):
    """Do not credit an incoming stop below/above the preceding traded extreme.

    This veto concerns the close-only incoming_stop shortcut, not all level
    foundations. Exact touches and existing author-defined wick luft remain.
    """
    if index <= 0:
        return False
    from ..author_scale import piercing
    wick = bars[index-1].high if kind == 'H' else bars[index-1].low
    return piercing(price, wick, 'long' if kind == 'H' else 'short')


def stopping_contexts(bars, price, events, p, runs=(), *, origin_index=None, allow_corroborated_origin=False):
    """A close wick needs an arrival/rejection or a clean held series.

    A candle opening near the line while continuing the previous move is not
    an independent stop. Clean adjacent contacts need no large rejection tail.
    """
    contacts = [e for e in events if e.get('confirms_level')]
    forbidden = {i for e in events if e.get('entry_context_only')
                 for i in e.get('indices', [e['index']])}
    contexts = {}
    for event in contacts:
        i, kind, atr = event['index'], event['kind'], event['atr']
        if atr <= 0 or i in forbidden:
            continue
        direction = 1 if kind == 'L' else -1
        bar = bars[i]
        tail = (min(bar.open, bar.close)-bar.low if kind == 'L'
                else bar.high-max(bar.open, bar.close)) / atr
        start = max(0, i-p.working_stop_lookback)
        arrival = (direction*(bars[start].close-bars[i-1].close)/atr if i > start else 0.0)
        arrived_from_held_side = i > 0 and direction*(bars[i-1].close-price) >= 0
        holds = []
        hold_ready = {}
        for other in contacts:
            j = other['index']
            if other['kind'] != kind or not 0 < abs(j-i) <= p.working_hold_max_gap:
                continue
            lo, hi = sorted((i, j))
            if any(k in forbidden or direction*(bars[k].open-price) < 0
                   or direction*(bars[k].close-price) < 0 for k in range(lo, hi+1)):
                continue
            holds.append(j)
            hold_ready[j] = max(j, other.get('known_index', j))
        nearby_runs = [r for r in runs if i-p.working_formation_chop_bars <= r['indices'][-1] <= i]
        # A new clean series can establish a fresh foundation after old chop.
        after_chop_holds = [j for j in holds if not nearby_runs
                           or j > max(r['indices'][-1] for r in nearby_runs)]
        clean_hold = bool(after_chop_holds)
        partner = (min(after_chop_holds, key=lambda j: (max(i, hold_ready[j]), j))
                   if clean_hold else None)
        reason = ('clean_hold' if clean_hold else 'rejection_tail'
                  if tail >= p.working_rejection_tail_atr else 'incoming_stop'
                  if arrived_from_held_side and arrival >= p.working_min_arrival_atr else None)
        prior_wick_veto = (i == origin_index and reason == 'incoming_stop' and
                           previous_wick_passed_level(bars, i, price, kind))
        corroborated = None
        if prior_wick_veto and allow_corroborated_origin and not nearby_runs:
            corroborated = prior_departure_at_origin(bars, i, kind, price, atr, p)
        if prior_wick_veto and corroborated is None:
            reason = None
        if nearby_runs and not clean_hold:
            reason = None
        support = event.get('held_contact_support')
        # This path was already validated by ordinary historical holding and
        # a later LP-excluded departure. Preserve that proof through selection.
        if support and support['known_index'] < len(bars):
            supported = support['indices']
            if (i in supported and not any(j in forbidden for j in supported)
                    and all(any(e['index'] == j and e['kind'] == kind
                                for e in contacts) for j in supported)):
                reason = 'clean_hold'
                clean_hold = True
                partner = next(j for j in supported if j != i)
                hold_ready[partner] = support['known_index']
        contexts[i, kind] = {
            'basis': reason, 'tail_atr': max(0.0, tail), 'arrival_atr': arrival,
            'hold_indices': sorted([i, partner]) if clean_hold else [],
            'known_index': max(event.get('known_index', i),
                               hold_ready[partner] if clean_hold else i),
            'formation_chop': nearby_runs,
        }
        if corroborated and reason == 'incoming_stop':
            contexts[i, kind]['corroborated_origin_departure'] = corroborated
        if prior_wick_veto and corroborated is None:
            contexts[i, kind]['incoming_stop_rejected_by_prior_wick'] = {
                'prior_index': i-1,
                'prior_wick': bars[i-1].high if kind == 'H' else bars[i-1].low,
                'reason': 'preceding_bar_already_traded_beyond_this_price'}
    # Separate an ordinary breakout's continuation from an independent
    # rejection. Own LP/LP2 returns and clean holding remain intact.
    from .continuation_context import separate_continuation_tail_contexts
    contexts, _ = separate_continuation_tail_contexts(bars, price, events, contexts)
    return contexts


def interaction_chopping(bars, price, events, atrs, p):
    """Distant future candles cannot dilute historical interaction damage."""
    params = StructureParams(atr_period=p.atr_period)
    pairs = {tuple(e.get('indices', [])) for e in events
             if e.get('role') == 'false_breakout_two_bar'}
    all_runs = chopping_runs(bars, price, params, atrs)
    runs = [r for r in all_runs
            if tuple(r['indices']) not in pairs]
    # An isolated two-bar return is not a hard invalidation, but its crossings
    # still belong to the price's interaction history rather than disappearing.
    crossings = {i for run in all_runs for i in run['indices']}
    interactions = [i for i, bar in enumerate(bars) if atrs[i]
                    and bar.low <= price+params.chop_side_atr*atrs[i]
                    and bar.high >= price-params.chop_side_atr*atrs[i]]
    return {'runs': runs, 'crossing_count': len(crossings),
            'interaction_count': len(interactions),
            'fraction': len(crossings)/max(1, len(interactions))}


def ordinary_departures(bars, price, events, p, minimum=None, *, contexts=None, attribution=None,
                        role_events=None, minimum_evidence=None, subject_origin_index=None,
                        subject_origin_kind=None, origin_credit_audit=None):
    """Fast efficient reactions only; entry-pattern bars cannot supply strength."""
    minimum=p.working_min_reaction_atr if minimum is None else minimum
    if attribution is not None and hasattr(attribution, 'for_subject'):
        attribution = attribution.for_subject(subject_origin_index, price, subject_origin_kind)
    forbidden={i for e in events if e.get('entry_context_only') for i in e.get('indices',[e['index']])}
    patterns = [set(e.get('indices', [e['index']])) for e in events if e.get('entry_context_only')]
    pattern_known_indices = [e.get('known_index') for e in events if e.get('entry_context_only')]
    from .reaction_termination import prior_closed_own_lp_witnesses, prior_entry_termination_at
    termination_witnesses = prior_closed_own_lp_witnesses(
        bars, price, events if role_events is None else role_events)
    result=[]
    for event in events:
        if not event.get('confirms_level') or event['index'] in forbidden:
            continue
        atr=event['atr']
        if atr <= 0:continue
        context = contexts.get((event['index'], event['kind']), {}) if contexts is not None else None
        if context is not None and not context.get('basis'):
            continue
        from .reaction_credit_context import excluded_reaction_credit
        if excluded_reaction_credit(bars,price,event,events,context) is not None:
            continue
        if attribution is not None and hasattr(attribution, 'prepare'):
            attribution.prepare(event, context, price)
        from .independent_limit_clock import reaction_clock, time_of
        clock = reaction_clock(bars, price, event, context, attribution=attribution)
        if clock is None and event.get('delayed_mirror_reaction_clock'):
            from .delayed_mirror_clock import reaction_clock as mirror_reaction_clock
            clock = mirror_reaction_clock(bars, price, event, context, attribution=attribution)
        direction=1 if event['kind']=='L' else -1
        previous=price
        path=0.0
        best=None
        return_to_origin = None
        if (context and context.get('basis') == 'rejection_tail'
                and event.get('role') in ('touch', 'near_touch')
                and event.get('contact_rule') == 'close_wick'):
            from .origin_lp_return import independent_return
            return_to_origin = independent_return(
                bars, price, event['index'], event['kind'],
                min(len(bars), event['index']+p.working_reaction_bars+1),
                events if role_events is None else role_events, termination_witnesses,
                contact_wick=event['price'])
        unproved_at_return = False
        entry_gain = 0.0
        entry_gain_steps = {}
        seen_patterns = set()
        started = False
        for i in range(event['index'],min(len(bars),event['index']+p.working_reaction_bars+1)):
            if return_to_origin and i==return_to_origin['known_index']:
                unproved_at_return = best is None or best['known_index']>=return_to_origin['first_index']
            # A later chop classification must not erase the already closed
            # repeated-entry termination of this particular old reaction.
            # Current roles, ordinary credit math and new contacts are intact.
            if termination_witnesses and prior_entry_termination_at(
                    termination_witnesses, patterns, event['index'], i, context,
                    pattern_known_indices=pattern_known_indices) is not None:
                break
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
            adjusted = (attribution.adjust(event, context, price, i, atr, entry_gain_steps)
                        if attribution is not None else None)
            if adjusted is not None:
                if adjusted.get('terminate_old_episode'):
                    break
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
                    and ((clock is not None and i >= clock['market_ready_index']
                          and clock['available_index'] < len(bars))
                         or (clock is None and i >= event.get('known_index',event['index'])
                             and (context is None or i >= context['known_index'])))):
                value=min(distance,4.0)*efficiency
                if best is None or value>best['quality']:
                    best={'index':event['index'],'known_index':i,'kind':event['kind'],
                          'distance_atr':distance,'efficiency':efficiency,'quality':value}
                    if clock is not None:
                        best['reaction_end_index'] = i
                        best['reaction_end_time'] = time_of(bars[i])
                        best['known_index'] = max(i, clock['available_index'])
                        best['known_time'] = time_of(bars[best['known_index']])
                        best['known_at_ms'] = bars[best['known_index']].open_time + 86400000
                        if clock.get('scope') == 'delayed_mirror':
                            best['independent_mirror_delayed_admission'] = True
                        else:
                            best['independent_limit_delayed_admission'] = True
                    if minimum_evidence is not None and distance < p.working_min_reaction_atr:
                        # Keep market geometry separate from the availability
                        # of the later proof that relaxes the existing minimum.
                        best['reaction_end_index'] = i
                        best['reaction_end_time'] = time_of(bars[i])
                        best['known_index'] = max(best['known_index'], minimum_evidence['known_index'])
                        best['known_time'] = time_of(bars[best['known_index']])
                        best['known_at_ms'] = bars[best['known_index']].open_time + 86400000
                        best['minimum_evidence'] = dict(minimum_evidence)
                    if context is not None:
                        best['stopping_context'] = context
                    best['entry_gain_excluded_atr'] = entry_gain/atr
        if best and unproved_at_return and best.get('reaction_end_index',best['known_index'])>=return_to_origin['known_index']:
            if origin_credit_audit is not None:
                origin_credit_audit.append(dict(independent_return=return_to_origin,observed_departure=best))
        elif best:
            result.append(best)
    # Consecutive touches followed by the same departure are one episode.
    episodes=[]
    for item in sorted(result,key=lambda e:e['index']):
        if episodes and item['index'] <= episodes[-1]['end_index']:
            episodes[-1]['end_index']=max(episodes[-1]['end_index'],item.get('reaction_end_index',item['known_index']))
            if item['quality']>episodes[-1]['best']['quality']:episodes[-1]['best']=item
        else:
            episodes.append({'index':item['index'],'end_index':item.get('reaction_end_index',item['known_index']),'best':item})
    return episodes


def chop_end_index(profile, first_recent_index, bars):
    """First closed whole bar outside the latest observed chopping run.

    Inputs are a closed-bar prefix. A new touch/rebound is not required to
    restore working eligibility. This is not a reaction or an entry signal.
    A later chopping run supersedes an earlier departure. Historical roles,
    contacts and comparative strength are left intact.
    """
    entry_pairs = {tuple(e.get('indices', [])) for e in profile['events']
                   if e.get('role') == 'false_breakout_two_bar'}
    runs = [run for run in profile.get('chopping_runs', [])
            if run['indices'] and run['indices'][-1] >= first_recent_index
            and tuple(run['indices']) not in entry_pairs]
    if not runs:
        return None
    last_cross = max(run['indices'][-1] for run in runs)
    price = profile['price']
    # Scan actual bars: isolated crossings after a classified run can still
    # belong to the same chop, even when omitted from run metadata.
    return next((i for i in range(last_cross+1, len(bars))
                 if bars[i].low > price or bars[i].high < price), None)


def unresolved_chopping(profile, first_recent_index, bars):
    """A confirmed two-bar entry pattern alone does not invalidate its level."""
    if not profile.get('currently_chopped'):
        return False
    entry_pairs={tuple(e.get('indices', [])) for e in profile['events']
                 if e.get('role') == 'false_breakout_two_bar'}
    runs=[run for run in profile.get('chopping_runs', [])
          if run['indices'][-1] >= first_recent_index
          and tuple(run['indices']) not in entry_pairs]
    if not runs:
        return False
    return chop_end_index(profile, first_recent_index, bars) is None


def independent_held_limit_basis(bars, profile, contexts, params, atrs):
    """Use an already confirmed ordinary limit group as its own foundation.

    This does not promote every historical pair, erase LPs or award a fabricated
    reaction. The existing clean group requires three close same-side wicks,
    an adjacent pair and a separate ordinary reaction. Here the actual pair
    must additionally be recognized as a clean hold, already known at cutoff.
    """
    forbidden = {i for e in profile['events'] if e.get('entry_context_only')
                 for i in e.get('indices', [e['index']])}
    for event in profile['events']:
        support = event.get('held_contact_support')
        if not support or support['known_index'] >= len(bars):
            continue
        indices = support['indices']
        if (event.get('confirms_level') and not any(i in forbidden for i in indices)
                and contexts.get((event['index'], event['kind']), {}).get('basis') == 'clean_hold'
                and all(any(e.get('confirms_level') and e['index'] == i
                            and e['kind'] == event['kind'] for e in profile['events'])
                        for i in indices)):
            return {'basis': 'held_retest_with_ordinary_departure', 'indices': indices,
                    'known_index': support['known_index'],
                    'ordinary_departure': support, 'fabricated_fast_reaction': False}
    group = profile.get('clean_limit_group')
    if not group or group['known_index'] >= len(bars):
        return None
    contacts = {e['index']: e for e in profile['events']
                if e.get('confirms_level') and e['kind'] == group['kind']}
    departures = [ordinary_held_departure(bars, i, profile['price'], group['kind'], params, atrs)
                  for i in group['indices'] if i in contacts and i not in forbidden]
    departures = [d for d in departures if d is not None]
    if not departures:
        return None
    departure = min(departures, key=lambda d: d['known_index'])
    for pair in group.get('limit_pairs', []):
        indices = pair['indices']
        if any(i in forbidden or i not in contacts for i in indices):
            continue
        if all(contexts.get((i, group['kind']), {}).get('basis') == 'clean_hold'
               and contexts[i, group['kind']]['known_index'] < len(bars)
               for i in indices):
            return {'basis': 'independently_confirmed_held_limit_group',
                    'indices': group['indices'], 'limit_pair': {'indices': indices},
                    'ordinary_departure': departure,
                    'known_index': max(group['known_index'], departure['known_index'],
                        *(contexts[i, group['kind']]['known_index'] for i in indices)),
                    'fabricated_fast_reaction': False}
    return None


def select_working_levels(bars, levels, p, audit=None, *, full_bars=None,
                          working_offset=0, attribution_audit=None):
    attribution = None
    if p.working_breakout_attribution:
        from .breakout_attribution import BreakoutAttribution
        attribution = BreakoutAttribution(bars, levels, p,
            full_bars=full_bars, working_offset=working_offset)
    params=StructureParams(atr_period=p.atr_period,paranormal_lookback=p.paranormal_lookback,
                           excluded_contacts=p.excluded_contacts,
                           automatic_origin_exclusions=p.automatic_origin_exclusions,
                           automatic_origin_events=p.automatic_origin_events,
                           independent_confirmed_PN_origins=p.research_PN_lineage_origins)
    atrs=atr_series(bars,p.atr_period)
    records={}
    eligible=[]
    scores={}
    admission_scores={}
    profiles={}
    strength_profiles={}
    from .independent_strength import IndependentStrengthComparator, strength_score
    strength_comparator = IndependentStrengthComparator()
    for level in levels:
        kind='H' if abs(bars[level.bsu_index].high-level.price) <= abs(bars[level.bsu_index].low-level.price) else 'L'
        profile=level.structure or level_profile(bars,level.price,level.bsu_index,kind,params,atrs)
        if profile.get('independent_limit_foundation') or any(e.get('independent_limit_reaction_clock') for e in profile.get('events', [])):
            from .independent_limit_clock import prepare_recovered_limit_profile
            profile = prepare_recovered_limit_profile(profile, bars, params, atrs)
            level.structure = profile
        from .mirror_group_admission import params_for_profile
        if (profile.get('independent_mirror_formation', {}).get('schema') ==
                'independent_delayed_mirror_after_foreign_LP2_v1'
                or any(e.get('delayed_mirror_reaction_clock') for e in profile.get('events', []))):
            from .delayed_mirror_clock import prepare_profile
            profile = prepare_profile(profile, bars, params, atrs)
            level.structure = profile
        own_params = params_for_profile(params, profile, bars)
        profiles[level.price]=profile
        chop = interaction_chopping(bars, level.price, profile['events'], atrs, p)
        contexts = stopping_contexts(bars, level.price, profile['events'], p, chop['runs'],
                                     origin_index=level.bsu_index, allow_corroborated_origin=True)
        contexts, _ = recover_fresh_retests(bars, level, profile, contexts, p, chop['runs'])
        inflection=bool(level.inflection_check and level.inflection_check.get('status')=='confirmed')
        anchor_context = contexts.get((level.bsu_index, kind))
        if inflection and anchor_context and not anchor_context['formation_chop']:
            # The inflection detector already checked the larger incoming move
            # and reversal. Do not replace it with a three-bar arrival shortcut.
            anchor_context['basis'] = anchor_context['basis'] or 'confirmed_inflection'
            anchor_context['known_index'] = max(anchor_context['known_index'],
                level.inflection_check.get('confirmation_index', level.bsu_index))
        from .reaction_minimum_clock import reaction_minimum
        minimum, minimum_evidence = reaction_minimum(bars, profile, p)
        origin_credit_audit=[]
        episodes=ordinary_departures(bars,level.price,profile['events'],p,minimum,
            contexts=contexts,attribution=attribution,minimum_evidence=minimum_evidence,
            subject_origin_index=level.bsu_index,subject_origin_kind=kind,origin_credit_audit=origin_credit_audit)
        evidence=origin_evidence(bars,level,profile,contexts,episodes,p,chop['runs'],
                                 attribution=attribution)
        held_limit = independent_held_limit_basis(bars, profile, contexts, own_params, atrs)
        confluence=level_type_confluence(bars,level,profile)
        contacts=[e for e in profile['events'] if e.get('confirms_level')]
        reasons=[]
        if not level.structure.get('strong') and not inflection:
            reasons.append('no_confirmed_structural_basis')
        if any(isclose(level.price,price,rel_tol=1e-12,abs_tol=1e-9) for price in p.excluded_level_prices):
            reasons.append('explicit_user_rejection')
        if not episodes and held_limit is None:reasons.append('no_fast_strong_reaction')
        if not evidence['valid']:reasons.append('weak_price_origin')
        if len({e['index'] for e in contacts})<2 and not inflection:
            reasons.append('insufficient_clean_confirmations')
        if unresolved_chopping(profile, len(bars)-params.chop_window, bars):
            reasons.append('unresolved_chop')
        own_leg = next((a for a in p.own_current_leg_evidence
                        if a['index'] == level.bsu_index and a['kind'] == kind
                        and a['price'] == level.price and a['confirmation_index'] < len(bars)), None)
        own_channel = None
        if (not reasons and not inflection and own_leg is None
                and not profile.get('independent_limit_foundation')):
            from .channel_origin_role import channel_origin_role
            own_channel = channel_origin_role(bars, level, profile, p, params, atrs)
        own_role = own_leg or own_channel
        # Classify only an independently eligible own origin. No missing basis,
        # missing ordinary contact or pre-existing rejection is waived here.
        prior_inflection = inflection
        prior_confluence_bonus = confluence['strength_bonus']
        admission_evidence = evidence
        if own_role and not reasons and not inflection:
            inflection = True
            level.inflection_check = {**own_role, 'scope': 'own_role_only_no_foreign_veto'}
            level.basis_tags = [*level.basis_tags, 'inflection']
            confluence = level_type_confluence(bars, level, profile)
            # A validated own turn is an ordinary origin just like a native
            # confirmed inflection. Credit its existing body evidence at the
            # role's confirmation, without inventing a fast-reaction episode.
            # Admission and channel eligibility keep the pre-role evidence.
            evidence = origin_evidence(bars, level, profile, contexts, episodes, p, chop['runs'],
                                       attribution=attribution)
        quality=sorted((e['best']['quality'] for e in episodes),reverse=True)
        score=strength_score(quality, episodes, profile, inflection, level, evidence, confluence)
        score=max(0.0,score-p.working_interaction_chop_penalty*chop['fraction'])
        role_bonus = ((4.0 if inflection and not prior_inflection else 0.0)
                      + confluence['strength_bonus'] - prior_confluence_bonus
                      + evidence['strength_bonus'] - admission_evidence['strength_bonus'])
        admission_scores[level.price] = max(0.0, score-role_bonus)
        details={'price':level.price,'bsu_index':level.bsu_index,'bsu_time':level.bsu_time,
                 'decision':'rejected' if reasons else 'eligible','reasons':reasons,
                 'strength_score':score,'reaction_episodes':episodes,
                 'clean_contact_count':len({e['index'] for e in contacts}),
                 'min_distance_percent':p.min_level_distance_fraction*100,
                 'confirmed_inflection':inflection}
        details['interaction_chopping'] = chop
        if origin_credit_audit:
            details['departure_after_separate_LP']=origin_credit_audit
        details['origin_evidence'] = evidence
        if anchor_context and anchor_context.get('basis') == 'incoming_stop' and anchor_context.get('corroborated_origin_departure'):
            details['corroborated_origin_departure'] = anchor_context['corroborated_origin_departure']
        if profile.get('independent_mirror_formation'):
            details['independent_mirror_formation'] = profile['independent_mirror_formation']
            details['postformation_confirmations'] = profile['postformation_confirmations']
            details['later_ordinary_contact_certificates'] = profile['later_ordinary_contact_certificates']
            details['later_ordinary_scoping_refusals'] = profile['later_ordinary_scoping_refusals']
        if profile.get('independent_limit_foundation'):
            details['independent_limit_foundation'] = profile['independent_limit_foundation']
            details['independent_limit_clock_audit'] = profile.get('independent_limit_clock_audit')
        if own_leg and not reasons:
            details['own_current_leg_evidence'] = own_leg
            details['ordinary_strength_before_current_leg'] = admission_scores[level.price]
            details['origin_evidence_before_current_leg'] = admission_evidence
            details['own_role_origin_strength_delta'] = (
                evidence['strength_bonus'] - admission_evidence['strength_bonus'])
        if own_channel and not reasons:
            details['own_channel_origin_evidence'] = own_channel
            details['ordinary_strength_before_channel_role'] = admission_scores[level.price]
            details['origin_evidence_before_channel_role'] = admission_evidence
            details['own_role_origin_strength_delta'] = (
                evidence['strength_bonus'] - admission_evidence['strength_bonus'])
        if held_limit is not None:
            details['independent_held_limit_basis'] = held_limit
        details['type_confluence'] = confluence
        details['stopping_contacts'] = [{'index':i, 'kind':kind, **context}
                                        for (i,kind),context in sorted(contexts.items())]
        from .reaction_credit_context import excluded_reaction_credit
        excluded_credits=[observation for event in profile['events']
            if (observation:=excluded_reaction_credit(bars,level.price,event,profile['events'],
                contexts.get((event['index'],event['kind'])))) is not None]
        if excluded_credits:
            details['excluded_continuation_reaction_credit']=excluded_credits
        # Independent comparison sees this price's own ordinary/LP/chop roles.
        # Native formation and all eligibility evidence above remain unchanged.
        independent = strength_comparator.calculate(bars, level, p,
            as_of_ms=bars[-1].open_time+86_400_000, atrs=atrs)
        strength_profiles[level.price] = independent['profile']
        details['native_admission_strength_score'] = score
        details['independent_strength'] = independent
        details['strength_score'] = independent['score']
        details['strength_score_scope'] = 'independent_own_level_comparison'
        records[level.price]=details
        if not reasons:
            eligible.append(level)
            scores[level.price]=independent['score']
    # A weak local reaction within an evidenced channel is less useful than its
    # boundaries. The observed channel window is not a date of origin.
    channels={ (c['lower'],c['upper'],c['start_index'],c['end_index'])
               for profile in profiles.values() for c in profile.get('channels',[]) }
    # Channel eligibility uses the pre-feature score on both sides. A new
    # classification bonus must not hide an existing weak-interior rejection.
    # Existing channel weakness policy receives a separate causal stop view.
    # Contacts, actual departures, native foundations and own strength stay intact.
    from .channel_stop_quality import channel_stop_quality, channel_review_details
    channel_views = {}
    for level in levels:
        channel_views[level.price] = channel_stop_quality(
            bars, level, profiles[level.price], records[level.price], p, attribution=attribution)
        if channel_views[level.price].get('excluded_stop_contacts'):
            records[level.price]['channel_standalone_stop_quality'] = channel_views[level.price]
    base_scores={price:channel_views[price]['native_admission_score'] for price in scores}
    # Retain actual channel availability/visits and the pre-channel admissible
    # universe for the final current-quality review. No new ranking is fitted.
    pre_channel_eligible_prices=frozenset(level.price for level in eligible)
    full_recorded_channels=[c for profile in profiles.values() for c in profile.get('channels', [])]
    for level in eligible:
        details=records[level.price]
        quality_details=channel_review_details(details,channel_views[level.price])
        quality_episodes=channel_views[level.price]['reaction_episodes']
        internal=[{'lower':lo,'upper':hi,'start_index':start,'end_index':end}
                  for lo,hi,start,end in sorted(channels)
                  if lo<level.price<hi
                  and any(start<=e['best']['index']<=end for e in details['reaction_episodes'])
                  and lo in profiles and hi in profiles
                  and profiles[lo].get('strong') and profiles[hi].get('strong')
                  and lo in base_scores and hi in base_scores
                  and base_scores[level.price] < min(base_scores[lo], base_scores[hi])
                  and not (details['confirmed_inflection']
                           and not details.get('own_current_leg_evidence')
                           and not details.get('own_channel_origin_evidence'))]
        later_contacts = [c for c in internal if prior_confirmed_PN_foundation(level, details, c)]
        if later_contacts:
            # Preserve the geometry as confirmation context; only its use as
            # evidence of a weak *local origin* is withdrawn.
            details['later_channel_confirmation_context'] = later_contacts
            details['channel_origin_attribution'] = 'independently_confirmed_PN_predates_observed_window'
            internal = [c for c in internal if c not in later_contacts]
        if internal:
            details['channel_context']=internal
            own_hold = any(e['best'].get('stopping_context', {}).get('basis') == 'clean_hold'
                           for e in quality_episodes)
            confined = all(any(c['start_index'] <= e['best']['index'] <= c['end_index']
                               for c in internal) for e in quality_episodes)
            own_boundary = any(
                c['start_index'] <= e['best']['index'] <= c['end_index']
                for c in profiles[level.price].get('channels', [])
                for e in quality_episodes)
            from .mirror_group_admission import mirror_group_reinforcement
            group_support = mirror_group_reinforcement(bars, profiles[level.price], quality_details)
            if group_support is not None:
                details['independent_mirror_group_reinforcement'] = group_support
            else:
                from .limit_group_admission import limit_group_reinforcement
                group_support = limit_group_reinforcement(bars, profiles[level.price], quality_details)
                if group_support is not None:
                    details['independent_limit_group_reinforcement'] = group_support
            if confined and not own_hold and not own_boundary and group_support is None and len(quality_episodes) < 2:
                details.update(decision='rejected', reasons=[*details['reasons'], 'weak_channel_interior'])
            # Relational channel classification stays separate from the own
            # comparison score. It cannot weaken this price's own evidence.
            details['relational_channel_strength_context'] = {
                'legacy_multiplier': 0.75, 'applied_to_independent_strength': False,
                'native_admission_score': details['native_admission_strength_score'],
                'legacy_context_score': details['native_admission_strength_score']*0.75,
                'scope': 'selection_context_only_no_strength_change'}
    eligible = [v for v in eligible if records[v.price]['decision'] != 'rejected']
    # Keep the existing exact-price / held-limit / early-mirror priorities,
    # but only allow an independently eligible origin to suppress alternatives.
    # Removing the old early merge entirely changes the price-choice rule;
    # moving it here preserves its purpose without retaining weak origins.
    from .level_structure import profile_priority, same_price_zone
    departure_comparison = DepartureComparison(bars, params, atrs, records)
    representatives = []
    for level in sorted(eligible, key=lambda v: profile_priority(
            strength_profiles[v.price], comparison_strength=scores[v.price])):
        winner = next((old for old in representatives
                       if same_price_zone(strength_profiles[level.price], strength_profiles[old.price], params)), None)
        if winner is None:
            representatives.append(level)
        else:
            from .own_evidence_preference import prefer_own_evidence
            evidence = departure_comparison.preference(level.price, winner.price)
            if evidence:
                records[winner.price].update(decision='rejected', reasons=['same_area_more_independent_departures'],
                    representative_price=level.price, representative_bsu_time=level.bsu_time)
                records[level.price]['independent_departure_representative'] = evidence
                representatives[representatives.index(winner)] = level
                continue
            retest = preferred_established_retest(bars, strength_profiles, level.price, winner.price,
                                                  departure_comparison.params, atrs)
            if retest:
                records[winner.price].update(decision='rejected', reasons=['neighbor_wick_after_established_PN_retest'],
                    representative_price=level.price, representative_bsu_time=level.bsu_time)
                records[level.price]['established_PN_retest_comparison'] = retest
                representatives[representatives.index(winner)] = level
                continue
            own_preference = prefer_own_evidence(level, winner, strength_profiles,
                records, params, bars[-1].open_time + 86_400_000)
            if own_preference is not None:
                records[winner.price].update(decision='rejected',
                    reasons=['same_area_dominated_own_evidence'],
                    representative_price=level.price,
                    representative_bsu_time=level.bsu_time)
                records[level.price]['own_evidence_representative_comparison'] = own_preference
                representatives[representatives.index(winner)] = level
                continue
            # A late mirror-only salience failure must not discard an already
            # evidenced own stopping group in the same area. Preserve native
            # priority among qualifying alternatives and all later filters.
            from .own_group_representative import prefer_own_stopping_group
            group_preference = prefer_own_stopping_group(level, winner, profiles, records, len(bars))
            if group_preference is not None:
                review = group_preference['rejected_representative_review']
                records[winner.price].update(decision='rejected', reasons=[review['reason']],
                    origin_salience_review={**review, 'checked_before_same_area_suppression': True},
                    representative_price=level.price, representative_bsu_time=level.bsu_time)
                records[level.price]['own_group_representative_comparison'] = group_preference
                representatives[representatives.index(winner)] = level
                continue
            # A chronological mirror tie-break must not outweigh an independently
            # established stronger main-turn origin. Preserve higher exact-price
            # support, reinforced round origins and existing confirmed turns.
            current = records[level.price]
            old = records[winner.price]
            preferred = (current.get('own_current_leg_evidence')
                and not old['confirmed_inflection']
                and scores[level.price] > scores[winner.price]
                and strength_profiles[level.price]['exact_price_contact_count'] >= strength_profiles[winner.price]['exact_price_contact_count']
                and not strength_profiles[winner.price].get('reinforced_round_origin'))
            if preferred:
                old.update(decision='rejected', reasons=['same_area_stronger_current_leg_origin'],
                    representative_price=level.price, representative_bsu_time=level.bsu_time)
                current['same_area_origin_comparison'] = {
                    'displaced_price': winner.price, 'own_strength': scores[level.price],
                    'other_strength': scores[winner.price], 'exact_price_support_preserved': True,
                    'no_missing_basis_waived': True, 'scope': 'current_asof_same_area_only'}
                representatives[representatives.index(winner)] = level
                continue
            records[level.price].update(
                decision='rejected', reasons=['same_area_qualified_origin'],
                representative_price=winner.price,
                representative_bsu_time=winner.bsu_time)
    # An origin that fails its own quality review cannot suppress another
    # candidate at the earlier percentage-distance comparison.
    from .origin_salience import review_origin_salience, reinforced_own_mirror
    retained=[]
    for level in representatives:
        details=records[level.price]
        own_contexts={(r['index'],r['kind']):r for r in details['stopping_contacts']}
        mirror_salience=reinforced_own_mirror(details['origin_evidence'],own_contexts,
            profiles[level.price]['events'],details['reaction_episodes'],len(bars))
        if mirror_salience is not None:
            details['confirmed_own_mirror_salience']=mirror_salience
        salient=review_origin_salience(details['origin_evidence'],details['confirmed_inflection'],
            details.get('independent_held_limit_basis'),own_contexts,profiles[level.price]['events'],len(bars),
            mirror_salience=mirror_salience,profile=profiles[level.price])
        if salient is None:
            retained.append(level)
        else:
            details.update(decision='rejected',reasons=[*details['reasons'],salient['reason']],
                origin_salience_review={**salient,'previously_rejected_neighbors_not_restored':True})
    eligible = retained
    from .held_boundary_priority import native_holding_spacing
    selected,spacing=native_holding_spacing(eligible,records,profiles,p,bars,scores)
    for item in spacing:records[item['price']].update(item)
    selected=prune_local_chop_neighbors(bars,selected,records)
    # A stricter proof of a selected exception must not revive previously
    # rejected neighbors or displace independently selected strong boundaries.
    from .channel_reaction_evidence import weak_boundary_exception
    retained=[]
    for level in selected:
        details=records[level.price]
        quality_details=channel_review_details(details,channel_views[level.price])
        review=weak_boundary_exception(profiles[level.price], quality_details)
        if review is not None:
            from .mirror_group_admission import mirror_group_reinforcement
            group_support = mirror_group_reinforcement(bars, profiles[level.price], quality_details)
            if group_support is not None:
                details['independent_mirror_group_reinforcement'] = group_support
                review = None
            else:
                from .limit_group_admission import limit_group_reinforcement
                group_support = limit_group_reinforcement(bars, profiles[level.price], quality_details)
                if group_support is not None:
                    details['independent_limit_group_reinforcement'] = group_support
                    review = None
        if review is None:
            retained.append(level)
        else:
            details.update(decision='rejected',reasons=[*details['reasons'],'weak_channel_interior'],
                channel_boundary_exception_review=review)
    selected=retained
    # A proved PN transition can bound a local held price together with its
    # independently established, later mirrored opposite boundary. Keep this
    # current-set relation separate from historical reactions and raw existence.
    from .enclosed_local_selection import prune_enclosed_local_levels
    selected=prune_enclosed_local_levels(bars,selected,records)
    # This final rejection is monotone: no old neighbour is reconsidered and
    # no contact, physical reaction, own score or foundation is changed.
    from .side_channel_quality import review_side_channel_quality
    retained=[]
    for level in selected:
        details=records[level.price]
        quality_details=channel_review_details(details,channel_views[level.price])
        review=review_side_channel_quality(bars,level,profiles[level.price],quality_details,
            channels=full_recorded_channels,records=records,profiles=profiles,
            base_scores=base_scores,eligible_prices=pre_channel_eligible_prices)
        if review is None:
            retained.append(level)
        else:
            details.update(decision='rejected',reasons=[*details['reasons'],review['reason']],
                same_side_channel_quality_review=review)
    selected=retained
    # Only a line that qualifies as a working level can displace a neighbor.
    current_atr = last_closed_daily_atr(bars)
    before_spacing = selected
    selected = prune_nearby_selected_levels(bars, before_spacing, records, current_atr)
    selected = resolve_single_spacing_conflict(before_spacing, selected, records, current_atr, departure_comparison)
    for level in levels:level.selection=records[level.price]
    if audit is not None:audit.extend(records.values())
    if attribution_audit is not None:
        attribution_audit.update(attribution.export() if attribution is not None else
                                 dict(status='disabled',matched_origin_count=0))
    return selected
