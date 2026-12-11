"""Research context from a previously confirmed turn, with closed-bar provenance."""
from knowledge_bot.author_bar_progression import updates_lows


def current_leg_context(bars, index, kind, anchors):
    """Return an additional context witness, never a standalone reversal signal.

    Numeric reaction/efficiency requirements remain the caller's responsibility.
    The high-side reflection is an engineering counterpart of the author's low
    definition; neither wick nor the level's own price is redefined.
    """
    if kind not in ('H', 'L') or not 0 < index < len(bars) - 1:
        return None
    ready = [((i, side), evidence) for (i, side), evidence in anchors.items()
             if i < index and i <= evidence.get('confirmation_index', index) < index
             and evidence.get('status') == 'confirmed']
    if not ready:
        return None
    latest = max(i for (i, _), _ in ready)
    latest_anchors = [(key, evidence) for key, evidence in ready if key[0] == latest]
    # Do not jump backwards past a newer same-side turn or ambiguous two-sided turn.
    if len(latest_anchors) != 1:
        return None
    (start, parent_kind), parent = latest_anchors[0]
    if parent_kind == kind:
        return None
    sign = 1 if kind == 'L' else -1
    current = bars[index].close
    # New close extreme of the current leg, not a new wick extreme of old history.
    if any(sign * (current - b.close) >= 0 for b in bars[start:index]):
        return None
    parent_price = parent['price']
    if any(sign * (b.close - parent_price) > 0 for b in bars[start + 1:index + 1]):
        return None
    next_extends = updates_lows(sign * current, sign * bars[index + 1].close)
    if next_extends:
        return None
    return {
        'eligible': True, 'reason': 'closed_current_leg_from_confirmed_opposite_turn',
        'parent_index': start, 'parent_kind': parent_kind, 'parent_price': parent_price,
        'parent_confirmation_index': parent['confirmation_index'],
        'new_leg_close_extreme': True, 'origin_close': current,
        'next_close': bars[index + 1].close, 'next_close_extends_leg': False,
        'known_index': index + 1,
        'author_low_comparison': 'Close[current] < Close[previous]',
        'high_side_reflection_is_engineering': kind == 'H',
    }
