"""Isolated own-level comparative strength; no admission or trading mutation.

Native geometry/coefficients are injected. Foreign context is absent only from
the separately returned strength view. The original level/profile is untouched.
"""
from copy import deepcopy
from dataclasses import replace
from datetime import datetime
from math import isfinite

DAY_MS = 86_400_000


def _stamp(value):
    try:
        parsed = datetime.fromisoformat(value)
        return int(parsed.timestamp()*1000) if parsed.tzinfo is not None else None
    except (TypeError, ValueError, OverflowError):
        return None


def _own_proof_closed(proof, bars, origin, kind, price, *, PN=False):
    """Retain producer-validated own evidence only in its exact closed frame.

    This checks identity/availability; it does not manufacture PN or inflection
    evidence, or promote a failed native origin. Timestamps are bar-open unless
    explicitly named known_at_ms (bar-close).
    """
    known = proof.get('known_index' if PN else 'confirmation_index')
    if (type(known) is not int or not origin <= known < len(bars)
            or proof.get('index', origin) != origin or proof.get('kind', kind) != kind
            or proof.get('price', price) != price):
        return False
    if PN and (proof.get('PN', {}).get('confirmed') is not True
            or _stamp(proof.get('time')) != bars[origin].open_time
            or proof.get('known_at_ms') != bars[known].open_time+DAY_MS):
        return False
    if not PN and _stamp(proof.get('confirmation_time')) != bars[known].open_time:
        return False
    if 'known_at_ms' in proof and (type(proof['known_at_ms']) is not int
            or proof['known_at_ms'] != bars[known].open_time+DAY_MS):
        return False
    channel_clock = proof.get('context', {}).get('channel_known_at_ms')
    if channel_clock is not None and (type(channel_clock) is not int
            or channel_clock > bars[known].open_time+DAY_MS):
        return False
    return True


def strength_score(quality, episodes, profile, inflection, level, evidence, confluence):
    """The pre-existing native coefficients, shared by both separate views."""
    return (sum(quality[:2]) + 0.4*min(len(episodes),4)
            + 0.35*min(profile.get('precise_contact_count',0),4)
            + (1.0 if profile.get('mirror_pair') else 0.0)
            + (1.0 if profile.get('clean_limit_group') else 0.0)
            + (1.0 if profile.get('reinforced_round_origin') else 0.0)
            + (4.0 if inflection else 0.0)
            + (0.5 if profile.get('round_price_context') else 0.0)
            + (1.0 if level.higher_timeframe_confirmed else 0.0)
            + evidence['strength_bonus'] + confluence['strength_bonus'])


class IndependentStrengthComparator:
    def __init__(self):
        # Imports are local because origin evidence uses the selector consumer.
        from . import level_structure, level_discovery, level_selection
        from . import independent_mirror_certificate, level_evidence_strength
        self.engine = dict(geometry=level_structure, discovery=level_discovery,
            selection=level_selection, mirror=independent_mirror_certificate,
            strength=level_evidence_strength)

    def calculate(self, bars, level, params, *, as_of_ms, atrs=None):
        if (type(as_of_ms) is not int or not bars
                or any(type(b.open_time) is not int or b.open_time+DAY_MS > as_of_ms for b in bars)
                or any(b.open_time-a.open_time != DAY_MS for a,b in zip(bars,bars[1:]))):
            raise ValueError('Expected contiguous closed daily bars in one coordinate frame')
        if (type(level.bsu_index) is not int or not 0 <= level.bsu_index < len(bars)
                or not isfinite(level.price) or level.price <= 0):
            raise ValueError('Invalid existing level identity')
        g, d, s = (self.engine[x] for x in ('geometry','discovery','selection'))
        own_level = deepcopy(level)
        kind = 'H' if abs(bars[level.bsu_index].high-level.price) <= abs(bars[level.bsu_index].low-level.price) else 'L'
        exact_origin_wick = g.exact_price(getattr(bars[level.bsu_index], 'high' if kind=='H' else 'low'), level.price)
        own_params = self.engine['mirror'].own_geometry_params(d.structure_params(params))
        # No foreign PN route, breakout partition, or cross-level current-leg
        # anchor can suppress/boost this comparison. Explicit manual constraints
        # stay unchanged; native own LP/chop detection is recomputed normally.
        own_PN = tuple(r for r in params.research_PN_lineage_origins
            if r.get('index') == level.bsu_index and r.get('kind') == kind
            and r.get('price') == level.price
            and _own_proof_closed(r, bars, level.bsu_index, kind, level.price, PN=True))
        own_discovery = replace(params, automatic_origin_events=(), automatic_origin_exclusions=(),
            research_PN_lineage_origins=own_PN, own_current_leg_evidence=(), working_breakout_attribution=False)
        atrs = atrs if atrs is not None else g.atr_series(bars, params.atr_period)
        profile = g.level_profile(bars, level.price, level.bsu_index, kind, own_params, atrs)
        own_level.structure = profile
        # Structural type tags must be produced by this own geometry view;
        # retain a genuine own PN/inflection tag only when its native test passes.
        own_level.basis_tags = list(profile['basis_tags'])
        if profile['round_price_context']:
            own_level.basis_tags.append('round_number')
        own_inflection = bool(own_level.inflection_check and own_level.inflection_check.get('status') == 'confirmed')
        if own_inflection and not _own_proof_closed(own_level.inflection_check,
                bars, level.bsu_index, kind, level.price):
            own_inflection = False
            own_level.inflection_check = {}
        if own_inflection:
            own_level.basis_tags.append('inflection')
        if 'paranormal_bar' in level.basis_tags and any(e.get('confirms_level') and e.get('atr',0)>0
                and g.paranormal_bar(bars,e['index'],e['atr']) for e in profile['events']):
            own_level.basis_tags.append('paranormal_bar')
        chop = s.interaction_chopping(bars, level.price, profile['events'], atrs, own_discovery)
        contexts = s.stopping_contexts(bars, level.price, profile['events'], own_discovery, chop['runs'],
                                      origin_index=level.bsu_index, allow_corroborated_origin=True)
        contexts, fresh_retests = s.recover_fresh_retests(bars, own_level, profile, contexts, own_discovery, chop['runs'])
        anchor = contexts.get((level.bsu_index,kind))
        # Native own-role classification is added after ordinary departures.
        # It must not postpone that independently observed physical reaction.
        if (own_inflection and anchor and not anchor['formation_chop']
                and own_level.inflection_check.get('scope') != 'own_role_only_no_foreign_veto'):
            anchor['basis'] = anchor['basis'] or 'confirmed_inflection'
            anchor['known_index'] = max(anchor['known_index'],own_level.inflection_check['confirmation_index'])
        from .reaction_minimum_clock import reaction_minimum
        minimum, minimum_evidence = reaction_minimum(bars, profile, own_discovery)
        credit_audit=[]
        episodes = s.ordinary_departures(bars,level.price,profile['events'],own_discovery,minimum,
            contexts=contexts,attribution=None,role_events=profile['events'],minimum_evidence=minimum_evidence,
            subject_origin_index=level.bsu_index,subject_origin_kind=kind,origin_credit_audit=credit_audit)
        evidence = self.engine['strength'].origin_evidence(bars,own_level,profile,contexts,episodes,
            own_discovery,chop['runs'],attribution=None,independent_PN_body_strength=True)
        held = s.independent_held_limit_basis(bars,profile,contexts,own_params,atrs)
        # A previously validated own inflection/turn remains the subject's
        # evidence. Do not build a new channel from competing level profiles.
        own_channel = (own_level.inflection_check if own_inflection and
            own_level.inflection_check.get('role') == 'channel_boundary_own_turn' else None)
        confluence = s.level_type_confluence(bars,own_level,profile)
        quality = sorted((e['best']['quality'] for e in episodes),reverse=True)
        from .touch_entry_strength import touch_entry_evidence
        touch_evidence = touch_entry_evidence(bars, profile)
        from .chop_reinforcement import chop_reinforcement_evidence
        reinforcement = chop_reinforcement_evidence(bars, profile, own_params, atrs)
        from .consolidation_episodes import established_level_episodes
        consolidation = established_level_episodes(bars, profile, own_params, atrs, own_PN, reinforcement)
        raw_score = strength_score(quality, episodes, profile, own_inflection, own_level, evidence, confluence)
        score = max(0.,raw_score-params.working_interaction_chop_penalty*chop['fraction'])
        return dict(schema='independent_own_level_strength_v1',price=level.price,origin_index=level.bsu_index,
            **({'departure_after_separate_LP':credit_audit} if credit_audit else {}),
            as_of_ms=as_of_ms,observed_closed_at_ms=bars[-1].open_time+DAY_MS,
            score=score,existing_score_coefficients_unchanged=True,exact_origin_wick=exact_origin_wick,
            touch_entry_evidence=touch_evidence,
            chop_reinforcement_evidence=reinforcement,
            existing_level_consolidations=consolidation,
            own_PN_lineage_evidence=list(own_PN),fresh_retest_contexts=fresh_retests,
            profile=profile,stopping_contexts=[dict(index=i,kind=k,**v)for(i,k),v in sorted(contexts.items())],
            reaction_episodes=episodes,origin_strength_evidence=evidence,type_confluence=confluence,
            interaction_chopping=chop,independent_held_limit_basis=held,own_channel_origin_evidence=own_channel,
            confirmed_inflection=own_inflection,
            manual_constraints_retained=own_params.excluded_contacts==d.structure_params(params).excluded_contacts,
            raw_profile_used_for_strength=False,
            manual_level_exclusion_present=any(g.exact_price(level.price,x)for x in params.excluded_level_prices),
            foreign_automatic_context_used=False,foreign_reaction_attribution_used=False,
            raw_existence_changed=False,working_admission_authorized=False,entry_permission=False,
            score_scope='own_level_before_population_channel_or_neighbor_policy',
            limitation='A comparative strength view only. It does not waive manual level rejection, change native admission, or authorize selection/trading.')
