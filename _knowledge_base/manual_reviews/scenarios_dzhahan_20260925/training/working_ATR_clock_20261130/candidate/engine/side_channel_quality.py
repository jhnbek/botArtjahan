"""Bounded current-quality hypothesis; never a historical causal allocation.

An isolated ordinary rejection inside a recorded channel is compared with the
boundary on its own side. An unrelated weaker opposite boundary cannot prove
that this local rejection is an independent useful boundary. Existing own
strength, physical episodes, contacts, LP roles and foundation admission remain
unchanged. This is NOT a universal single-bar veto or a PN/large-BSU requirement.
"""
from copy import deepcopy
from datetime import datetime
from math import isclose, isfinite

DAY = 86_400_000


def _time(value):
    try:
        parsed = datetime.fromisoformat(value.replace('Z', '+00:00'))
        return int(parsed.timestamp()*1000) if parsed.tzinfo is not None else None
    except (AttributeError, TypeError, ValueError, OverflowError):
        return None


def _number(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and isfinite(x)


def _ordinary(profile, index, kind):
    return next((e for e in profile.get('events', [])
        if e.get('index') == index and e.get('kind') == kind
        and e.get('confirms_level') is True and not e.get('entry_context_only')
        and e.get('role') in ('touch', 'near_touch')), None)


def _side_witness(bars, profile, details, side, subject_index, subject_end=None):
    """Require a distinct, native own-origin departure of the compared edge."""
    subject_end = subject_index if subject_end is None else subject_end
    origin = profile.get('bsu_index')
    if (type(origin) is not int or not 0 <= origin < len(bars)
            or profile.get('kind') != side or origin == subject_index):
        return None
    price = profile.get('price')
    wick = bars[origin].high if side == 'H' else bars[origin].low
    if not _number(price) or not isclose(price, wick, rel_tol=1e-12, abs_tol=1e-9):
        return None
    event = _ordinary(profile, origin, side)
    if event is None:
        return None
    for ep in details.get('origin_evidence', {}).get('own_reactions', []):
        best = ep.get('best', {})
        end = best.get('reaction_end_index', best.get('known_index'))
        known = best.get('known_index')
        context = best.get('stopping_context', {})
        clocks = (event.get('known_index'), context.get('known_index'), known, end)
        if (best.get('index') != origin or best.get('kind') != side
                or any(type(i) is not int or not 0 <= i < len(bars) for i in clocks)
                or not origin < end <= known or ep.get('end_index') != end
                or max(origin, subject_index) <= min(end, subject_end)
                or event['known_index'] > known or context['known_index'] > known
                or not context.get('basis') or best.get('quality', 0) <= 0
                or best.get('distance_atr', 0) <= 0):
            continue
        return dict(origin_index=origin, kind=side, observed_wick=wick,
            reaction=deepcopy(ep), known_index=known,
            known_at_ms=bars[known].open_time+DAY,
            shared_subject_reaction_used_as_independent_witness=False)
    return None


def review_side_channel_quality(bars, level, profile, details, *, channels,
        records, profiles, base_scores, eligible_prices):
    """Return a negative current-selection review, or None; mutate nothing.

All indices share one coordinate system. `eligible_prices` and `base_scores`
are the existing pre-channel admissible set / channel quality scores, not a
new fitted ranking. `channels` retains recorded availability and visits.
    """
    from .channel_reaction_evidence import weak_boundary_exception
    from .level_selection import prior_confirmed_PN_foundation
    from .mirror_group_admission import mirror_group_reinforcement
    from .limit_group_admission import limit_group_reinforcement

    price = profile.get('price')
    if (not bars or not _number(price) or price != details.get('price')
            or price != level.price or price not in eligible_prices
            or profile.get('bsu_index') != details.get('bsu_index')
            or profile.get('bsu_index') != level.bsu_index
            or profile.get('strong') is not True
            or details.get('confirmed_inflection')
            or details.get('independent_held_limit_basis')):
        return None
    episodes = details.get('reaction_episodes', [])
    if len(episodes) != 1:
        return None
    episode = episodes[0]
    best = episode.get('best', {})
    index, kind = best.get('index'), best.get('kind')
    reaction_end, reaction_known = episode.get('end_index'), best.get('known_index')
    context = best.get('stopping_context', {})
    if (type(index) is not int or not 0 <= index < len(bars) or kind not in ('H', 'L')
            or context.get('basis') != 'rejection_tail'
            or episode.get('index') != index
            or type(reaction_end) is not int or type(reaction_known) is not int
            or not index <= reaction_end <= reaction_known < len(bars)
            or best.get('reaction_end_index', reaction_end) != reaction_end
            or context.get('known_index') != index or context.get('formation_chop')
            or best.get('quality', 0) <= 0 or best.get('distance_atr', 0) <= 0):
        return None
    contact = _ordinary(profile, index, kind)
    if contact is None or contact.get('known_index') != index:
        return None
    physical = bars[index].high if kind == 'H' else bars[index].low
    if (not isclose(contact.get('price', float('nan')), physical,
                    rel_tol=1e-12, abs_tol=1e-9)
            or _time(contact.get('time')) != bars[index].open_time):
        return None
    subject_score = base_scores.get(price)
    if not _number(subject_score):
        return None
    for channel in channels:
        lo, hi = channel.get('lower'), channel.get('upper')
        start, end = channel.get('start_index'), channel.get('end_index')
        known_open = _time(channel.get('known_time'))
        if (not _number(lo) or not _number(hi) or not lo < price < hi
                or type(start) is not int or type(end) is not int
                or not 0 <= start <= index <= end < len(bars)
                or known_open is None or known_open < bars[end].open_time
                or known_open+DAY > bars[-1].open_time+DAY
                or not {lo, hi}.issubset(eligible_prices)
                or not all(profiles.get(v, {}).get('strong') is True for v in (lo, hi))):
            continue
        side_price, other_price = (hi, lo) if kind == 'H' else (lo, hi)
        side_score, other_score = base_scores.get(side_price), base_scores.get(other_price)
        if (not _number(side_score) or not _number(other_score)
                or not other_score <= subject_score < side_score):
            continue
        # The missing part of the old min(lower,upper) check only. Existing
        # two-sided review is neither bypassed nor applied a second time.
        if prior_confirmed_PN_foundation(level, details, channel):
            continue
        witness = _side_witness(bars, profiles[side_price], records[side_price], kind,
                                index, reaction_end)
        if witness is None:
            continue
        scoped = dict(details, channel_context=[channel])
        rejected_exception = weak_boundary_exception(profile, scoped)
        if rejected_exception is None:
            continue
        if (mirror_group_reinforcement(bars, profile, scoped) is not None
                or limit_group_reinforcement(bars, profile, scoped) is not None):
            continue
        same_bar = reaction_end == index and reaction_known == index
        return dict(schema=('current_same_side_channel_quality_review_v1' if same_bar
                            else 'current_multibar_same_side_channel_quality_review_v1'),
            reason=('same_bar_local_rejection_below_independent_same_side_boundary' if same_bar
                    else 'single_multibar_local_rejection_below_independent_same_side_boundary'),
            price=price, kind=kind, contact_index=index, physical_reaction=deepcopy(episode),
            channel=deepcopy(channel), same_side_boundary_price=side_price,
            opposite_boundary_price=other_price, subject_native_score=subject_score,
            same_side_native_score=side_score, opposite_native_score=other_score,
            same_side_native_witness=witness, existing_exception_review=rejected_exception,
            context_known_at_ms=known_open+DAY,
            quality_evidence_known_at_ms=max(known_open+DAY, witness['known_at_ms'],
                bars[reaction_known].open_time+DAY),
            evaluation_known_at_ms=bars[-1].open_time+DAY,
            earliest_historical_admission_or_trade_claimed=False,
            reaction_causally_allocated_to_boundary=False,
            single_bar_rejection_alone_is_not_veto=True,
            independent_strength_unchanged=True, physical_reactions_preserved=True,
            ordinary_contacts_and_LP_roles_preserved=True,
            foundation_admission_unchanged=True, new_numeric_threshold=False,
            historical_boundary_at_subject_contact_claimed=False,
            previously_rejected_neighbors_not_restored=True,
            engineering_hypothesis_not_verbatim_author_rule=True)
    return None
