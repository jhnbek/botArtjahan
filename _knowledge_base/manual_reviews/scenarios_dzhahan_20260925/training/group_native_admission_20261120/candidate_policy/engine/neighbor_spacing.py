"""Research-only monotone spacing in the existing calculated daily ATR scale.

The KB describes <1 calculated D1 ATR as limited trade room. Using that scale
to choose stronger nearby working levels is an explicit engineering transfer,
not a quoted universal author cutoff. Foundation/admission are unchanged.
Call only with the already selected set and closed D1 bars. Never resurrect
previously rejected candidates. Equal strength is not grounds for deletion.
"""
from datetime import datetime, timezone
from math import isclose, isfinite

DAY_MS = 86_400_000


def prune_nearby_selected_levels(bars, selected, records, current_atr):
    """Return a subset, changing only selection and its explicit provenance.

    ``current_atr`` must be the existing ``atr_series(bars)[-1]`` value, whose
    author-scale implementation excludes the last subject bar. Scores belong
    to the current closed-history selection, not to the ATR's earlier known time.
    A missing warmup ATR leaves the input selection unchanged.
    """
    if not selected:
        return []
    if not bars:
        raise ValueError('selected levels require closed D1 bars')
    if current_atr is None:
        return list(selected)
    if (type(current_atr) not in (int, float) or not isfinite(current_atr)
            or current_atr <= 0):
        raise ValueError('current author ATR must be finite and positive')
    for lv in selected:
        if (type(lv.price) not in (int, float) or not isfinite(lv.price)
                or lv.price <= 0 or lv.price not in records
                or records[lv.price]['decision'] != 'kept'
                or type(records[lv.price]['strength_score']) not in (int, float)
                or not isfinite(records[lv.price]['strength_score'])):
            raise ValueError('postfilter requires valid already selected levels and scores')
    def stamp(ms):
        return datetime.fromtimestamp(ms/1000,timezone.utc).isoformat()
    context = dict(
        rule='research_monotone_stronger_neighbor_under_one_author_D1_ATR',
        proximity_ATR=1.0, author_ATR=current_atr,
        scale='author_prior_closed_D1_ATR5', subject_index=len(bars)-1,
        ATR_known_at_ms=bars[-1].open_time,
        ATR_known_at_UTC=stamp(bars[-1].open_time),
        ATR_latest_input_index=len(bars)-2,
        ATR_latest_input_close_ms=(bars[-2].open_time+DAY_MS if len(bars)>1 else None),
        evidence_available_after_last_bar_close_ms=bars[-1].open_time+DAY_MS,
        evidence_available_after_last_bar_close_UTC=stamp(bars[-1].open_time+DAY_MS),
        snapshot_as_of_may_be_later_than_last_closed_D1=True,
        bar_index_scope='input_bar_sequence_rebased_by_snapshot_finalizer',
        scope='current_closed_history_subset_only_not_historical_backdating',
        source_scope_transfer='KB_trade_room_to_working_selection_engineering_hypothesis',
        universal_author_numeric_rule=False, foundation_unchanged=True,
        previous_spacing_and_local_chop_filters_preserved=True)
    kept=[]
    ranked=sorted(selected,key=lambda lv:(-records[lv.price]['strength_score'],lv.bsu_index,lv.price))
    for lv in ranked:
        score=records[lv.price]['strength_score']
        stronger=next((old for old in kept
            if records[old.price]['strength_score'] > score
            and abs(old.price-lv.price) < current_atr
            and not isclose(abs(old.price-lv.price),current_atr,rel_tol=1e-12,abs_tol=0.0)),None)
        if stronger is None:
            kept.append(lv)
            records[lv.price]['neighbor_ATR_postfilter']={**context,'decision':'kept'}
            continue
        gap=abs(stronger.price-lv.price)
        records[lv.price].update(decision='rejected',
            reasons=['nearby_stronger_level_within_snapshot_author_ATR'],
            stronger_price=stronger.price,gap_percent=gap/min(lv.price,stronger.price)*100,
            neighbor_ATR_postfilter={**context,'decision':'rejected',
                'stronger_price':stronger.price,'stronger_bsu_index':stronger.bsu_index,
                'stronger_bsu_time':stronger.bsu_time,
                'stronger_strength_score':records[stronger.price]['strength_score'],
                'strength_score':score,'gap_price':gap,'gap_ATR':gap/current_atr})
    # Preserve the incoming order among survivors; ranking only resolves conflicts.
    survivor_prices={lv.price for lv in kept}
    return [lv for lv in selected if lv.price in survivor_prices]
