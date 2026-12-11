"""Bounded late ordinary-touch attribution to a precontact mirror boundary.

This is a causal engineering hypothesis, not a new formation/selection rule.
All boundary foreign guards are freshly reproduced before the contact opens.
Only positive expansion in the first crossed-boundary leg is partitioned;
a closed reclaim ends this old reaction search without restoring raw credit.
"""
from collections import ChainMap
from dataclasses import replace
from math import isfinite
from time import perf_counter

from .breakout_path import observe_next_close_cross, breakout_path_partition
from .detector_prototype import BREAKOUT_CLOSE_NEAR_LEVEL_ATR

DAY = 86400000
ROUTE = 'late_ordinary_touch_closed_start_native_priority'
ORIGIN_ROUTE = 'origin_touch_separate_formation_and_priority_clocks'


def clean_params(params):
    # Manual exclusions survive. Current automatic provenance is recomputed.
    return replace(params, automatic_origin_events=(), automatic_origin_exclusions=(),
                   research_PN_lineage_origins=(), current_leg_inflection=False,
                   own_current_leg_evidence=())


def eligible_contact(event, context, subject_origin_index, count):
    """The subject is explicit; equal-price BSUs are never guessed from a map."""
    index = event.get('index')
    return (type(subject_origin_index) is int and type(index) is int
            and 0 <= subject_origin_index < index < count - 1
            and event.get('kind') in ('H', 'L')
            and event.get('role') in ('touch', 'near_touch')
            and event.get('contact_rule') == 'close_wick'
            and event.get('confirms_level') is True
            and not event.get('entry_context_only')
            and type(event.get('known_index')) is int
            and index <= event['known_index'] < count
            and isinstance(context, dict) and context.get('basis') == 'rejection_tail'
            and type(context.get('known_index')) is int
            and index <= context['known_index'] < count
            and type(event.get('atr')) in (int, float)
            and isfinite(event['atr']) and event['atr'] > 0)


def first_closed_reclaim(rows, contact, end, kind, boundary_price):
    """Strict opposite close; touching the boundary is not a crossed reclaim."""
    direction = 1 if kind == 'L' else -1
    return next((i for i in range(contact + 2, end + 1)
                 if direction * (rows[i]['close'] - boundary_price) < 0), None)


class LateContactAttribution:
    def __init__(self, owner, params):
        self.owner = owner
        self.params = clean_params(params)
        self.proposals = {}
        self.prefixes = {}
        self.guarded_discovery_params = {}
        self.proofs = {}
        self.qualifications = {}
        self.observations = {}
        self.applied = {}
        self.terminations = {}
        self.refused = {}
        from .native_boundary_priority import NativeBoundaryPriority
        self.priority = NativeBoundaryPriority(owner.full, self.params)
        self.priority_observations = {}
        self.dependencies = {}
        self.return_crossings = {}
        self.stats = dict(screened_contacts=0, candidate_seed_count=0,
                          native_mirror_proposal_count=0, PN_prefix_count=0,
                          proof_count=0, PN_seconds=0.0)
        self.frame_valid = bool(owner.full) and all(
            type(b.open_time) is int and b.open_time % DAY == 0
            and all(type(v) in (int, float) and isfinite(v) and v > 0
                    for v in (b.open, b.high, b.low, b.close))
            and b.high >= max(b.open, b.close) >= min(b.open, b.close) >= b.low
            for b in owner.full) and all(
                b.open_time - a.open_time == DAY for a, b in zip(owner.full, owner.full[1:]))

    def for_subject(self, origin_index, price, kind=None):
        return SubjectAttribution(self, origin_index, price, kind)

    def screen(self, contact, kind, price, atr):
        """No PN replay: actual next-close cross plus native mirror proposal.

        The unmasked view can only propose, never prove or release a guard.
        Proposal cache is independent of the disputed subject's price.
        """
        from . import level_discovery as d
        from . import level_structure as g
        direction = 1 if kind == 'L' else -1
        current, following = self.owner.full[contact:contact + 2]
        if direction * (following.close - current.close) <= 0:
            return []
        prefix = self.owner.full[:contact]
        seeds = [(i, k, getattr(b, 'high' if k == 'H' else 'low'))
                 for i, b in enumerate(prefix) for k in ('H', 'L')
                 if direction * (getattr(b, 'high' if k == 'H' else 'low') - price) > 0
                 and direction * (getattr(b, 'high' if k == 'H' else 'low') - current.close) >= 0
                 and direction * (following.close - getattr(b, 'high' if k == 'H' else 'low')) > 0
                 and abs(getattr(b, 'high' if k == 'H' else 'low') - current.close) / atr <= BREAKOUT_CLOSE_NEAR_LEVEL_ATR]
        self.stats['candidate_seed_count'] += len(seeds)
        eligible=[]
        for seed in seeds:
            # If this contact body first LOSES a boundary already behind its
            # open, the next close is a return across it. This bounded route
            # cannot use that return to claim exclusive departure credit from
            # the subject's lower/upper turn. The boundary and its LP/chop roles
            # remain intact; the original adjacent PN/LP route is untouched.
            if direction*(current.open-seed[2])>0:
                self.return_crossings[contact,kind,price,seed]=dict(
                    contact_index=contact,subject_price=price,kind=kind,
                    boundary_origin_index=seed[0],boundary_origin_kind=seed[1],boundary_price=seed[2],
                    open=current.open,close=current.close,next_close=following.close,
                    known_index=contact+1,known_at_ms=following.open_time+DAY,
                    reason='return_across_boundary_lost_by_contact_body_not_exclusive_departure_proof',
                    ordinary_contact_and_own_strength_unchanged=True)
            else:
                eligible.append(seed)
        seeds=eligible
        sp = d.structure_params(self.params)
        atrs = g.atr_series(prefix, self.params.atr_period)
        accepted = []
        for seed in seeds:
            key = (contact, *seed)
            if key not in self.proposals:
                index, seed_kind, quote = seed
                profile = g.level_profile(prefix, quote, index, seed_kind, sp, atrs)
                ordinary = [e for e in profile['events'] if e.get('confirms_level')
                            and e.get('role') in ('touch', 'near_touch')]
                own = next((e for e in ordinary if (e['index'], e['kind'], e['price']) == seed), None)
                blocked = {(j, e['kind']) for e in profile['events']
                           if e.get('entry_context_only') or e.get('role') == 'chop'
                           for j in e.get('indices', [e['index']])}
                proposal = False
                for other in ordinary if own else ():
                    if other['kind'] == seed_kind or other['index'] == index:
                        continue
                    first, second = sorted((own, other), key=lambda e: e['index'])
                    cross_direction = 'long' if first['kind'] == 'H' else 'short'
                    if any((j, first['kind']) not in blocked
                           and g.piercing(quote, prefix[j].close, cross_direction)
                           for j in range(first['index'] + 1, second['index'] + 1)):
                        proposal = True
                        break
                self.proposals[key] = proposal
            if self.proposals[key]:
                accepted.append(seed)
        self.stats['native_mirror_proposal_count'] += len(accepted)
        return accepted

    def guarded_prefix(self, contact):
        if contact in self.prefixes:
            return self.prefixes[contact]
        from . import level_discovery as d
        from . import level_structure as g
        from .historical_PN_context import build_historical_PN_context
        from .breakout_attribution import closed_guard
        prefix = self.owner.full[:contact]
        started = perf_counter()
        self.stats['PN_prefix_count'] += 1
        try:
            history = build_historical_PN_context(prefix, prefix, {'start_index': 0}, self.params)
        except RuntimeError as error:
            if str(error) != 'historical_PN_graph_unresolved_do_not_use_proposed_retained':
                raise
            history = None
        self.stats['PN_seconds'] += perf_counter() - started
        if history is None or history['full_history_resolution'].get('blocked_external_late_reclassification'):
            self.refused[contact] = dict(contact_index=contact, reason='unresolved_precontact_PN')
            self.prefixes[contact] = None
            return None
        sp = d.structure_params(self.params)
        atrs = g.atr_series(prefix, self.params.atr_period)
        anchors = d.inflection_anchors(prefix, self.params)
        origins = d.pending_reversal_origins(prefix, self.params, sp,
            lambda i, k, a: d.inflection_context(prefix, i, k, a, self.params),
            lambda i, k, a: d.historical_mirror_confirmation(prefix, i, k, a, self.params), anchors, atrs)
        constraints, events = d.prior_origin_false_breakouts(prefix, origins, sp, atrs)
        all_events = [*events, *history['events']]
        _, verified_constraints, invalid = closed_guard(all_events, prefix)
        supplied = set(constraints) | set(map(tuple, history['constraints']))
        if invalid or not supplied <= set(verified_constraints):
            self.refused[contact] = dict(contact_index=contact, reason='invalid_or_orphan_precontact_guard', invalid=invalid)
            self.prefixes[contact] = None
            return None
        guarded = replace(self.params,
            research_PN_lineage_origins=tuple(history['retained_origins']),
            automatic_origin_exclusions=tuple(sorted(supplied)),
            automatic_origin_events=tuple(all_events))
        self.guarded_discovery_params[contact] = guarded
        result = (d.structure_params(guarded), atrs)
        self.prefixes[contact] = result
        return result

    def certificates(self, contact, seeds):
        from . import level_structure as g
        from .boundary_qualification import qualify_boundary
        from own_mirror_foundation import find_own_mirror
        frame = self.guarded_prefix(contact)
        if frame is None:
            return []
        params, atrs = frame
        prefix = self.owner.full[:contact]
        certificates = []
        for seed in seeds:
            key = (contact, *seed)
            if key not in self.proofs:
                index, kind, price = seed
                native = g.level_profile(prefix, price, index, kind, params, atrs)
                level = dict(price=price, bsu_index=index, bsu_time=g.time_of(prefix[index]))
                try:
                    witness = find_own_mirror(prefix, level, native, params, atrs)
                except ValueError:
                    witness = None
                qualification = None
                if witness:
                    qualification = qualify_boundary(prefix, price, index, kind,
                        self.guarded_discovery_params[contact],
                        as_of_ms=prefix[-1].open_time + DAY)
                    self.qualifications[key] = qualification
                if not qualification or not qualification['qualified']:
                    self.proofs[key] = None
                    continue
                selected_quality = qualification['evidence'][0]
                quality_indices = selected_quality['indices'] + [selected_quality['known_index']]
                if type(selected_quality.get('reaction_end_index')) is int:
                    quality_indices.append(selected_quality['reaction_end_index'])
                self.proofs[key] = (dict(price=price, origin_index=index, origin_kind=kind,
                    known_index=max(witness['known_index'], qualification['known_index']),
                    known_at_ms=prefix[max(witness['known_index'], qualification['known_index'])].open_time+DAY,
                    proof_indices=sorted(set(witness['indices'] + [witness['ordinary_close_cross']['index']] + quality_indices)),
                    source_field='fresh_native_guarded_ordinary_mirror_before_contact',
                    source_closed_count=contact, verification_known_index=contact - 1,
                    evaluated_for_contact_index=contact,
                    native_mirror_witness=witness, currently_chopped=native['currently_chopped'],
                    native_boundary_qualification=qualification,
                    working_selection_proved=False, causal_ownership_is_engineering_hypothesis=True)
                    if witness else None)
                if witness:
                    self.stats['proof_count'] += 1
            if self.proofs[key] is not None:
                certificates.append(self.proofs[key])
        return certificates

    def export(self):
        return dict(schema='late_ordinary_touch_attribution_v1', route=ROUTE,
                    stats=dict(self.stats, PN_seconds=round(self.stats['PN_seconds'], 6)),
                    precontact_prefixes=sorted(self.prefixes),
                    observations=[v for v in self.observations.values() if v],
                    applied_paths=list(self.applied.values()),
                    reclaim_terminations=list(self.terminations.values()),
                    refusals=list(self.refused.values()),
                    boundary_qualifications=list(self.qualifications.values()),
                    closed_start_priority=list(self.priority_observations.values()),
                    qualification_dependencies=list(self.dependencies.values()),
                    return_crossing_refusals=list(self.return_crossings.values()),
                    contacts_and_foreign_roles_changed=False,
                    numerical_parameters_changed=False, author_inputs_used=False)


class SubjectAttribution:
    """Explicit subject binding keeps a late touch distinct from another BSU."""
    def __init__(self, late, origin_index, price, kind=None):
        self.late, self.owner = late, late.owner
        self.origin_index, self.price = origin_index, price
        self.origin_kind = kind
        self.offset, self.refused = self.owner.offset, self.owner.refused
        self.prepared = {}
        self.lookup = ChainMap(self.owner.lookup, self.prepared)

    def prepare(self, event, context, price):
        identity = (event['index'] + self.offset, price, event['kind'])
        if identity in self.owner.lookup or identity in self.prepared:
            return
        self.prepared[identity] = []
        from .origin_closed_priority import eligible_origin_contact
        if (self.late.frame_valid and price == self.price
                and self.origin_kind == event.get('kind')
                and eligible_origin_contact(event, context, self.origin_index,
                                            len(self.owner.full) - self.offset)):
            self.prepare_origin(event, context, price, identity)
            return
        if (not self.late.frame_valid or price != self.price
                or self.origin_kind not in ('H','L')
                or not eligible_contact(event, context, self.origin_index, len(self.owner.full) - self.offset)):
            return
        contact = identity[0]
        subject = dict(origin_index=self.origin_index+self.offset,kind=self.origin_kind,price=price)
        # Same quote at different BSUs must not share a priority decision.
        key = (contact, subject['origin_index'], self.origin_kind, price, event['kind'], event['atr'])
        if key not in self.late.observations:
            self.late.stats['screened_contacts'] += 1
            seeds = self.late.screen(contact, event['kind'], price, event['atr'])
            boundaries = self.late.certificates(contact, seeds) if seeds else []
            supported=[]
            for boundary in boundaries:
                comparison=self.late.priority.compare(subject,boundary,cutoff=contact,
                    guarded_params=self.late.guarded_discovery_params[contact])
                self.late.priority_observations[key+(boundary['origin_index'],boundary['origin_kind'],boundary['price'])]=comparison
                if comparison['supported']:
                    from .witness_dependency import filter_dependent_qualification
                    qualified,dependencies=filter_dependent_qualification(self.late,subject,boundary)
                    if qualified is None:
                        continue
                    if qualified is not boundary:
                        comparison=self.late.priority.compare(subject,qualified,cutoff=contact,
                            guarded_params=self.late.guarded_discovery_params[contact])
                        if not comparison['supported']:
                            continue
                    # The formation can be older than the closed comparison.
                    # Expose both clocks; allocation uses all precontact data.
                    supported.append(dict(qualified,closed_start_priority=comparison,
                        qualification_dependency_review=dependencies,
                        formation_known_index=qualified['known_index'],
                        formation_known_at_ms=qualified['known_at_ms'],
                        known_index=contact-1,known_at_ms=self.owner.full[contact-1].open_time+DAY,
                        proof_indices=sorted(set(qualified['proof_indices']+[contact-1]))))
            observations = observe_next_close_cross(self.owner.rows[:contact + 2], contact,
                event['kind'], price, event['atr'], supported, BREAKOUT_CLOSE_NEAR_LEVEL_ATR)
            choices = [o for o in observations if o['eligible_for_attribution_review']]
            self.late.observations[key] = choices[0] if choices else None
        observation = self.late.observations[key]
        if observation:
            self.prepared[identity] = [observation]

    def prepare_origin(self, event, context, price, identity):
        """A prior boundary and a newly closed origin need separate clocks.

        The boundary is independently qualified before the origin opens.
        Both own scores are compared only after the origin has closed, before
        the following movement. No current/future level tags enter either view.
        """
        from .origin_closed_priority import origin_closed_boundary
        from .witness_dependency import filter_dependent_qualification
        contact = identity[0]
        subject = dict(origin_index=self.origin_index + self.offset,
                       kind=self.origin_kind, price=price)
        key = (contact, subject['origin_index'], self.origin_kind, price,
               event['kind'], event['atr'], ORIGIN_ROUTE)
        if key not in self.late.observations:
            self.late.stats['screened_contacts'] += 1
            seeds = self.late.screen(contact, event['kind'], price, event['atr'])
            boundaries = self.late.certificates(contact, seeds) if seeds else []
            supported = []
            frame = self.late.guarded_prefix(contact + 1) if boundaries else None
            if frame is not None:
                for boundary in boundaries:
                    qualified, dependencies = filter_dependent_qualification(
                        self.late, subject, boundary)
                    if qualified is None:
                        continue
                    comparison = self.late.priority.compare(
                        subject, qualified, cutoff=contact + 1,
                        guarded_params=self.late.guarded_discovery_params[contact + 1])
                    self.late.priority_observations[key + (
                        qualified['origin_index'], qualified['origin_kind'], qualified['price'])] = comparison
                    contract = origin_closed_boundary(
                        subject, qualified, comparison, self.owner.full[:contact + 1])
                    if contract['accepted']:
                        supported.append(dict(contract['boundary'],
                            qualification_dependency_review=dependencies,
                            origin_contact_route=ORIGIN_ROUTE))
            observations = observe_next_close_cross(
                self.owner.rows[:contact + 2], contact, event['kind'], price,
                event['atr'], supported, BREAKOUT_CLOSE_NEAR_LEVEL_ATR)
            choices = [o for o in observations if o['eligible_for_attribution_review']]
            self.late.observations[key] = choices[0] if choices else None
        observation = self.late.observations[key]
        if observation:
            self.prepared[identity] = [observation]

    def adjust(self, event, context, price, last, atr, excluded):
        identity = (event['index'] + self.offset, price, event['kind'])
        # Preserve the original adjacent PN/LP route byte-for-byte.
        if identity in self.owner.lookup:
            return self.owner.adjust(event, context, price, last, atr, excluded)
        self.prepare(event, context, price)
        choices = self.prepared.get(identity)
        if not choices:
            return None
        contact, end = identity[0], last + self.offset
        if (event.get('known_index') != event['index'] or not context
                or context.get('known_index') != event['index']
                or not contact < end < len(self.owner.full)):
            return None
        observation = choices[0]
        boundary = observation['boundary']
        if (boundary['verification_known_index'] != contact - 1
                or boundary['known_index'] >= contact):
            return None
        origin_route = boundary.get('origin_contact_route') == ORIGIN_ROUTE
        if origin_route and (
                contact != self.origin_index + self.offset
                or boundary.get('comparison_known_index') != contact
                or boundary.get('comparison_known_at_ms') != self.owner.full[contact].open_time + DAY):
            return None
        reclaim = first_closed_reclaim(self.owner.rows, contact, end, event['kind'], boundary['price'])
        metadata = dict(route=ORIGIN_ROUTE if origin_route else ROUTE, subject_origin_index=self.origin_index + self.offset,
                        subject_price=price, contact_index=contact, kind=event['kind'],
                        evaluated_through_index=end, boundary=boundary)
        if reclaim is not None:
            result = dict(terminate_old_episode=True, reclaim_index=reclaim,
                          known_index=reclaim, known_at_ms=self.owner.full[reclaim].open_time + DAY)
            self.late.terminations[(self.origin_index, *identity, reclaim)] = dict(metadata, **result)
            return result
        result = breakout_path_partition(self.owner.rows, contact, end, event['kind'], price, atr,
            observation, {i + self.offset: gain for i, gain in excluded.items()})
        if not result['applied']:
            return None
        self.late.applied[(self.origin_index, *identity, end)] = dict(metadata, partition=result)
        return result
