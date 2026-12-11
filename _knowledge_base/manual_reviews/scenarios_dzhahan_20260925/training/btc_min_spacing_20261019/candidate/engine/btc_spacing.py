"""Explicit BTC percentage floor on the already selected working set.

This is a final monotone selection policy, independent of ATR and of the
unchanged earlier spacing/ranking filters. It never admits another raw level.
"""
from math import isclose, isfinite

BTC_MINIMUM_WORKING_GAP = 0.035
BTC_SYMBOLS = frozenset(('BTC', 'BTCUSDT', 'BTCUSD', 'BTCUSDC'))


def btc_spacing_policy(symbol, *, interval=None, working_selection=True):
    if symbol is not None and not isinstance(symbol, str):
        raise ValueError('symbol must be a string or None')
    normalized = symbol.strip().upper() if symbol is not None else None
    # Recognize the explicit base/quote spelling as well as venue tickers.
    normalized = normalized.replace('/', '').replace('-', '') if normalized else normalized
    applies = normalized in BTC_SYMBOLS
    is_daily = isinstance(interval, str) and interval.strip().lower() in ('1d', 'd1', 'd', 'daily')
    return dict(rule='author_BTC_minimum_working_level_gap_3_5_percent',
        symbol=symbol, normalized_symbol=normalized,
        symbol_scope_matched=applies,
        interval=interval, daily_scope_matched=is_daily,
        working_selection_evaluated=bool(working_selection),
        enabled=bool(applies and is_daily and working_selection),
        minimum_gap_fraction=BTC_MINIMUM_WORKING_GAP if applies else None,
        denominator='min(price_a,price_b)', equality_allowed=True,
        scope='final_subset_of_previously_selected_working_levels',
        unknown_or_missing_symbol_preserves_previous_behavior=True,
        ATR_equivalence_claimed=False, strength_scores_changed=False,
        raw_foundations_changed=False, previously_rejected_candidates_reconsidered=False)


def prune_btc_working_spacing(selected, records, *, symbol=None, interval=None):
    policy = btc_spacing_policy(symbol, interval=interval)
    if not policy['enabled'] or not selected:
        return list(selected)
    for level in selected:
        row = records.get(level.price)
        if (type(level.price) not in (int, float) or not isfinite(level.price) or level.price <= 0
                or row is None or row.get('decision') != 'kept'
                or type(row.get('strength_score')) not in (int, float)
                or not isfinite(row['strength_score'])
                or type(level.bsu_index) is not int):
            raise ValueError('BTC spacing requires valid already selected levels and finite scores')
    if len({level.price for level in selected}) != len(selected):
        raise ValueError('BTC spacing requires unique selected prices')
    ranked = sorted(selected, key=lambda lv: (-records[lv.price]['strength_score'], lv.bsu_index, lv.price))
    kept = []
    for level in ranked:
        conflicts = []
        for winner in kept:
            gap = abs(winner.price-level.price)/min(winner.price,level.price)
            # Same machine-equality convention as enforce_minimum_spacing.
            if gap < BTC_MINIMUM_WORKING_GAP and not isclose(
                    gap, BTC_MINIMUM_WORKING_GAP, rel_tol=1e-12, abs_tol=1e-15):
                conflicts.append((winner, gap))
        row = records[level.price]
        if not conflicts:
            kept.append(level)
            row['BTC_working_spacing'] = {**policy, 'decision':'kept'}
            continue
        winner, gap = conflicts[0]
        score = row['strength_score']
        winner_score = records[winner.price]['strength_score']
        strictly_stronger = winner_score > score
        reason = ('BTC_minimum_gap_stronger_selected_neighbor' if strictly_stronger
                  else 'BTC_minimum_gap_equal_strength_deterministic_tie')
        row.update(decision='rejected', reasons=[reason],
            stronger_price=winner.price if strictly_stronger else None,
            gap_percent=100*gap,
            BTC_working_spacing={**policy, 'decision':'rejected',
                'winner_price':winner.price, 'winner_bsu_index':winner.bsu_index,
                'winner_bsu_time':winner.bsu_time,
                'winner_strength_score':winner_score, 'strength_score':score,
                'winner_is_strictly_stronger':strictly_stronger,
                'comparison':'strictly_stronger' if strictly_stronger else 'equal_strength_tie_break',
                'tie_break_order':['earlier_bsu_index','lower_price'] if not strictly_stronger else None,
                'gap_fraction':gap, 'gap_price':abs(winner.price-level.price),
                'pre_policy_decision':'kept'})
    survivor_prices = {level.price for level in kept}
    # Input order among survivors is preserved; ranking resolves conflicts only.
    return [level for level in selected if level.price in survivor_prices]
