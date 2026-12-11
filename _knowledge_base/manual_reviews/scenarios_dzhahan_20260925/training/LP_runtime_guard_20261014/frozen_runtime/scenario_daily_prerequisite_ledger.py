"""Source-backed, deliberately partial D1 prerequisite registry for research.

This is not the author's complete checklist. Five distinct concepts are
observed: compression, near-level approach close, body close beyond the level, close at the bar extreme,
and a completed false breakout. Raw model features are never counted as votes.
The D1 context is frozen at the signal day's close; the entry day is excluded.
"""
from __future__ import annotations

from .prepare_market_training import DAY, HOUR, closed_prefix
from .scenario_author_compression import analyze_author_compression
from .scenario_prerequisites import analyze_prerequisites
from .scenario_author_daily_geometry import analyze_prerequisites_with_author_atr
from .scenario_author_atr import closed_author_atr
from .scenario_close_at_extreme import analyze_close_at_extreme
from .scenario_author_direction_review import reviewed_daily_direction_facts, apply_reviewed_daily_tie
from .scenario_daily_body_breakout import assess_daily_body_breakout
from .scenario_daily_tie_confirmation import apply_daily_tie_confirmation
from .scenario_reviewed_approach import reviewed_approach_fact, SCHEMA as APPROACH_REVIEW_SCHEMA
from .scenario_compression_review import reviewed_compression_fact, SCHEMA as COMPRESSION_REVIEW_SCHEMA
from .scenario_rounding_review import reviewed_rounding_fact, SCHEMA as ROUNDING_REVIEW_SCHEMA
from .scenario_daily_uninterrupted_approach import analyze_daily_uninterrupted_approach
from .scenario_no_reaction_review import validate_no_reaction_review
from .scenario_no_reaction_breakout import apply_reviewed_no_reaction_breakout


REGISTRY = 'partial_five_D1_prerequisites_false_breakout_near_close_excluded_v5'
LEGACY_DAILY_SCALE = 'legacy_prior_TR14'
AUTHOR_DAILY_SCALE = 'author_prior_closed_D1_ATR5'
PREREQUISITE_REVIEWS_SCHEMA = 'author_D1_prerequisite_reviews_v1'


def _split_direction_prerequisite_reviews(review):
    """Compose distinct reviewed premises without extending their validators.

    Every child retains its own market, D1, level and source binding. The
    caller must verify each child's source bytes as with a single review.
    A bundle grants no direction or entry permission of its own. None and
    historical single reviews retain the original dispatch and errors.
    """
    if not isinstance(review, dict) or review.get('schema') != PREREQUISITE_REVIEWS_SCHEMA:
        compression = review if isinstance(review, dict) and review.get('schema') == COMPRESSION_REVIEW_SCHEMA else None
        rounding = review if isinstance(review, dict) and review.get('schema') == ROUNDING_REVIEW_SCHEMA else None
        approach = None if compression is not None or rounding is not None else review
        return compression, rounding, approach
    if set(review) != {'schema', 'reviews'} or not isinstance(review['reviews'], list) or not review['reviews']:
        raise ValueError('prerequisite_reviews_require_nonempty_child_list')
    accepted = {COMPRESSION_REVIEW_SCHEMA, ROUNDING_REVIEW_SCHEMA, APPROACH_REVIEW_SCHEMA}
    children = {}
    for child in review['reviews']:
        if not isinstance(child, dict) or not isinstance(child.get('schema'), str):
            raise ValueError('invalid_prerequisite_review_child')
        schema = child['schema']
        if schema not in accepted or 'reviews' in child:
            raise ValueError('unknown_or_nested_prerequisite_review_child')
        if schema in children:
            raise ValueError('duplicate_prerequisite_review_child')
        children[schema] = child
    return (children.get(COMPRESSION_REVIEW_SCHEMA), children.get(ROUNDING_REVIEW_SCHEMA),
            children.get(APPROACH_REVIEW_SCHEMA))


def build_daily_prerequisite_ledger(daily, level, cutoff, signal_daily_open, *,
                                    intraday_accumulation_review=None,
                                    direction_prerequisite_review=None,
                                    no_reaction_review=None,
                                    market_symbol=None, market_category=None,
                                    daily_scale_method=LEGACY_DAILY_SCALE):
    if daily_scale_method not in (LEGACY_DAILY_SCALE, AUTHOR_DAILY_SCALE):
        raise ValueError('unknown_daily_prerequisite_scale_method')
    if (type(cutoff) is not int or cutoff % HOUR or type(signal_daily_open) is not int
            or signal_daily_open % DAY or cutoff < signal_daily_open + DAY):
        raise ValueError('daily_prerequisites_require_closed_signal_D1')
    known = signal_daily_open + DAY
    d = closed_prefix(daily, known, DAY)
    if d[-1]['open_time_ms'] != signal_daily_open:
        raise ValueError('daily_prerequisite_signal_bar_missing')
    geometry = (analyze_prerequisites(d, level) if daily_scale_method == LEGACY_DAILY_SCALE
                else analyze_prerequisites_with_author_atr(d, level))
    false_breakouts = {side: [e for e in geometry['evidence'][side]
        if e['code'] in ('false_breakout', 'false_breakout_two_bar')]
        for side in ('long', 'short')}
    has_false_breakout = any(false_breakouts.values())
    uncertain_false_breakouts = geometry.get('uncertain_false_breakouts', [])
    compression = analyze_author_compression(d, level, observation_window=4)
    compression_input, rounding_input, approach_input = _split_direction_prerequisite_reviews(
        direction_prerequisite_review)
    compression_fact = reviewed_compression_fact(compression_input, d, level,
        signal_daily_open, cutoff, market_symbol=market_symbol, market_category=market_category)
    rounding_fact = reviewed_rounding_fact(rounding_input, d, level,
        signal_daily_open, cutoff, market_symbol=market_symbol, market_category=market_category)
    bar = d[-1]
    facts = []

    def fact(code, side, confirmed, evidence):
        facts.append(dict(prerequisite_id=code, direction=side, confirmed=confirmed,
            known_at_ms=known, timeframe='D1', evidence=evidence))

    # One compression, not three votes for its three adjacent pairs.
    for side in ('long', 'short'):
        rule = compression['sides'][side]
        if rule['confirmed']:
            fact('D1.compression', side, True, rule)
    compression_vote_added = compression_fact is not None and not any(
        f['prerequisite_id'] == 'D1.compression' and f['direction'] == compression_fact['direction']
        for f in facts)
    if compression_vote_added:
        facts.append(compression_fact)
    if rounding_fact is not None:
        # A separately numbered author premise, not an extra vote inferred
        # from the numerical compression pairs or an automatic shape detector.
        facts.append(rounding_fact)

    scale = geometry.get('scale_value', geometry['scale_prior_tr'])
    distance = abs(bar['close'] - level) / scale
    # Near/on/beyond are different relations. An actual side-changing close
    # is not simultaneously labelled as an incoming near-level close.
    recent_closes = [b['close'] for b in d[-4:]]
    incoming = ('long' if bar['open'] < level and all(p < level for p in recent_closes)
                    and recent_closes[-1] > recent_closes[0]
                else 'short' if bar['open'] > level and all(p > level for p in recent_closes)
                    and recent_closes[-1] < recent_closes[0]
                else None)
    # A returned close near the level is inherent in a false breakout. It
    # supplies no independent approach vote, on either side of that event.
    near_close = dict(geometry_qualifies=incoming is not None and distance < .5,
        incoming_direction=incoming, distance_prior_TR=distance,
        excluded_by_false_breakout=has_false_breakout,
        rule='no_independent_near_close_vote_on_D1_false_breakout')
    if near_close['geometry_qualifies'] and not has_false_breakout and not uncertain_false_breakouts:
        fact('D1.close_near_level', incoming, True,
            dict(distance_prior_TR=distance, threshold_exclusive=.5,
                 prior_scale=scale, close=bar['close'],
                 scale_convention='existing_up_to14_prior_daily_TR_mean_not_reestimated_on_entry_day',
                 source_rule='near_level_less_than_half_ATR; not_the_execution_0.3percent_limit',
                 approach_closes=recent_closes,
                 approach_requires_actual_four_bar_progress_toward_level=True,
                 approach_side_assignment_is_research_convention=True))

    # PN has one author-ATR definition even when a historical caller explicitly
    # chooses legacy scaling for unrelated geometric measurements.
    pn_scale = (scale if daily_scale_method == AUTHOR_DAILY_SCALE else
                closed_author_atr(d[:-1], signal_daily_open, interval_ms=DAY)['value'])
    extreme = analyze_close_at_extreme(bar, pn_scale,
        intraday_accumulation_review=intraday_accumulation_review,
        market_symbol=market_symbol, market_category=market_category)
    if extreme['body_wick_qualifies']:
        fact('D1.close_at_extreme', extreme['direction'], extreme['confirmed'], extreme)
    reviewed_facts, direction_review = reviewed_daily_direction_facts(bar, level, extreme)
    facts.extend(reviewed_facts)
    body_breakout = assess_daily_body_breakout(bar, level,
        false_breakout_events=geometry['evidence']['long'] + geometry['evidence']['short'])
    if body_breakout['confirmed'] and not any(f['prerequisite_id'] == 'D1.close_beyond_level' for f in facts):
        fact('D1.close_beyond_level', body_breakout['direction'], True, body_breakout)

    # LP1 and LP2 describe one current false-breakout prerequisite. Never
    # add separate votes for its returned close or several closes below.
    for side in ('long','short'):
        events = false_breakouts[side]
        if events:
            fact('D1.false_breakout',side,True,events)
    for event in uncertain_false_breakouts:
        fact('D1.false_breakout',event['direction'],None,event)
    approach_fact = reviewed_approach_fact(
        approach_input, bar, level,
        [{**event, 'direction': side} for side, events in false_breakouts.items()
         for event in events], market_symbol=market_symbol, market_category=market_category)
    automatic_approach = None
    if daily_scale_method == AUTHOR_DAILY_SCALE:
        automatic_approach = analyze_daily_uninterrupted_approach(daily,level,
            signal_daily_open,cutoff,
            [{**event,'direction':side} for side,events in false_breakouts.items() for event in events],
            market_symbol=market_symbol,market_category=market_category)
    automatic_fact = automatic_approach['fact'] if automatic_approach is not None else None
    if automatic_approach is not None:
        automatic_approach['candidate_status'] = automatic_approach['status']
        automatic_approach['registry_vote_applied'] = False
        automatic_approach['registry_policy'] = 'validated_author_review_agreement_only'
    if automatic_fact is not None:
        if approach_fact is not None:
            if automatic_fact['direction'] != approach_fact['direction']:
                # Explicit author supervision remains authoritative on conflict.
                automatic_approach['status'] = 'conflicts_with_author_review_not_applied'
                facts.append(approach_fact)
            else:
                automatic_fact['evidence']['corroborating_author_review'] = approach_fact
                facts.append(automatic_fact)
                automatic_approach['registry_vote_applied'] = True
                automatic_approach['status'] = 'author_review_corroborated_by_automatic_geometry'
        else:
            # A computed run is not the full contextual directional checklist.
            # Keep unreviewed candidates visible without introducing new votes
            # that could override explicit nearby-retest/H1 author instructions.
            automatic_approach['status'] = 'withheld_pending_full_context_audit'
    elif approach_fact is not None:
        facts.append(approach_fact)
    no_reaction_context = validate_no_reaction_review(no_reaction_review, d, level,
        signal_daily_open, market_symbol=market_symbol, market_category=market_category,
        daily_scale_method=daily_scale_method)
    if no_reaction_context is not None:
        facts.extend(no_reaction_context['facts'])
    for code in {f['prerequisite_id'] for f in facts}:
        matching = [f for f in facts if f['prerequisite_id'] == code]
        if len({f['direction'] for f in matching}) > 1:
            for f in matching:
                f['confirmed'] = None
                f['ambiguous_both_directions'] = True
    result = dict(registry=REGISTRY,facts=facts,cutoff_ms=cutoff,context_known_at_ms=known,
        signal_daily_open_time_ms=signal_daily_open,
        context_bar_open_times=[b['open_time_ms'] for b in d[-4:]],
        compression=compression,scale_prior_TR=scale,close_at_extreme=extreme,
        author_daily_direction_review=direction_review,
        daily_body_breakout=body_breakout,
        near_level_close=near_close,
        author_uninterrupted_approach_review_applied=approach_fact is not None,
        author_no_reaction_context=no_reaction_context,
        complete_author_checklist=False,unknown_prerequisites_are_not_false=True,
        excluded_derived_votes=['mere_close_above_or_below','three_closes_same_side',
            'directional_body_without_separate_author_pattern','H1_entry_confirmation'],
        limitations=['Only five source-defined concepts are implemented.',
            'PN accumulation may use explicit per-D1 author supervision; the general H1 detector remains undefined and unknown adds no vote.',
            'Long uninterrupted approach can use a source-bound author review; automatic D1 direction-vote detection is not established.',
            'Counts from this subset are not the total author prerequisite count.',
            'Prior daily TR scale and near-close approach-side assignment are research conventions.',
            'Market-relative strength, room to other levels and other contextual prerequisites are not supplied.'],
        research_only=True,automatic_order_execution_allowed=False)
    if compression_fact is not None:
        result['author_compression_review'] = dict(fact=compression_fact,
            added_distinct_vote=compression_vote_added,
            generic_compression_window=4, generic_compression_diagnostic_preserved=True)
    if rounding_fact is not None:
        result['author_rounding_review'] = dict(fact=rounding_fact,
            added_distinct_vote=True, automatic_detector_implemented=False,
            complete_author_checklist=False)
    if automatic_approach is not None:
        result['automatic_daily_uninterrupted_approach'] = automatic_approach
    if daily_scale_method == AUTHOR_DAILY_SCALE:
        # Historical TR field names survive only on the exact legacy branch.
        result.update(registry=REGISTRY+'_author_prior_ATR5_v1', scale_prior_TR=None,
            daily_scale_method=daily_scale_method, scale_value=scale,
            daily_ATR=geometry['scale_evidence'],
            scale_series_evidence=geometry['scale_series_evidence'],
            frozen_model_features_unchanged=True,
            daily_ATR_freeze_convention=geometry['freeze_convention'],
            daily_ATR_freeze_convention_is_project_choice=True)
        result.update(piercing_method=geometry['piercing_method'],
            uncertain_false_breakouts=uncertain_false_breakouts,
            piercing_observations=geometry['piercing_observations'])
        result['near_level_close']['excluded_by_uncertain_false_breakout'] = bool(uncertain_false_breakouts)
        result['near_level_close']['distance_prior_ATR'] = result['near_level_close'].pop('distance_prior_TR')
        result['limitations'] = [x for x in result['limitations'] if not x.startswith('Prior daily TR scale')]
        result['limitations'].append('Author ATR formula on prior closed D1; freeze timing and near-close approach assignment remain project conventions.')
        for f in facts:
            if f['prerequisite_id'] == 'D1.close_near_level':
                e = f['evidence']
                e['distance_prior_ATR'] = e.pop('distance_prior_TR')
                e['scale_convention'] = geometry['freeze_convention']
                e['ATR_source'] = geometry['scale_evidence']
    return result


def predict_daily_majority_candidate(daily, hourly, level, cutoff, signal_daily_open,
                                     model, *, entry_policy='at_confirmation',
                                     level_bounds=None, price_event=None,
                                     intraday_accumulation_review=None,
                                     direction_prerequisite_review=None,
                                     no_reaction_review=None,
                                     market_symbol=None, market_category=None,
                                     daily_scale_method=LEGACY_DAILY_SCALE):
    """Experimental guard with a PARTIAL registry, never the default model.

    Missing families can produce tied or incorrect subset majorities. Caller
    must evaluate those regressions; this function does not claim to implement
    the complete author checklist or select a missing opposite-side trigger.
    """
    from .scenario_pre_daily_reclaim import predict_with_pre_daily_reclaim
    from .scenario_prerequisite_majority import count_prerequisites, apply_prerequisite_majority
    ledger=build_daily_prerequisite_ledger(daily,level,cutoff,signal_daily_open,
        intraday_accumulation_review=intraday_accumulation_review,
        direction_prerequisite_review=direction_prerequisite_review,
        no_reaction_review=no_reaction_review,
        market_symbol=market_symbol,market_category=market_category,
        daily_scale_method=daily_scale_method)
    majority=count_prerequisites(ledger['facts'],ledger['context_known_at_ms'])
    base=predict_with_pre_daily_reclaim(daily,hourly,level,cutoff,signal_daily_open,model,
        entry_policy=entry_policy,level_bounds=level_bounds,price_event=price_event,
        daily_scale_method=daily_scale_method)
    result=apply_daily_tie_confirmation(base,ledger,majority,hourly,level,cutoff,
        signal_daily_open,level_bounds=level_bounds)
    result=apply_reviewed_no_reaction_breakout(result,ledger,majority,hourly,level,cutoff,
        signal_daily_open,level_bounds=level_bounds,price_event=price_event)
    return {**result,'daily_prerequisite_ledger':ledger,
            'majority_registry_complete':False,'candidate_promoted':False}
