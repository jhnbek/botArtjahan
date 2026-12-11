"""Unwired proof prototype for own limit groups under delayed foreign chop.

Only existing native group geometry is used. The foreign event is reproduced by
the original pending-origin producer at its recorded closed prefix. It remains
an event of its own parent; only explicitly proved endpoints are scoped in this
one candidate's geometry. No score, working selection or historical earliest
discovery is authorized by this certificate.
"""
from copy import deepcopy
from dataclasses import replace
from math import isfinite

from . import level_structure as geometry
from .independent_mirror_certificate import own_geometry_params
from .level_evidence_strength import separated_stopping_group

DAY = 86_400_000


def _ready(index, count):
    return type(index) is int and 0 <= index < count


def _contact_key(contact):
    return contact.get('timestamp'), contact.get('kind'), contact.get('price')


def _ordinary(profile):
    forbidden = {i for e in profile['events'] if e.get('entry_context_only')
                 or e.get('role') in ('chop', 'false_breakout', 'false_breakout_two_bar')
                 for i in e.get('indices', [e['index']])}
    return [e for e in profile['events'] if e.get('confirms_level') is True
            and e.get('role') in ('touch', 'near_touch') and not e.get('entry_context_only')
            and e['index'] not in forbidden]


def _group(bars, profile, atrs, discovery_params, *, participants=None):
    from .level_selection import interaction_chopping, stopping_contexts
    chopping = interaction_chopping(bars, profile['price'], profile['events'], atrs, discovery_params)
    contexts = stopping_contexts(bars, profile['price'], profile['events'], discovery_params,
                                chopping['runs'], origin_index=profile['bsu_index'])
    contacts = [e for e in _ordinary(profile) if e['kind'] == profile['kind']
                and (participants is None or e['index'] in participants)]
    group = separated_stopping_group(contacts, contexts, profile['price'],
                                    chop_runs=chopping['runs'], bars=bars, events=profile['events'])
    return group, contexts


def _scoped_params(params, sources):
    """Keep all other owners, manual constraints and unmatched/orphan masks."""
    retained = tuple(e for e in params.automatic_origin_events if e not in sources)
    removed = {_contact_key(c) for e in sources for c in e['suppressed_contacts']}
    still_owned = {_contact_key(c) for e in retained for c in e.get('suppressed_contacts', [])}
    return replace(params, automatic_origin_events=retained,
                   automatic_origin_exclusions=tuple(c for c in params.automatic_origin_exclusions
                       if tuple(c) not in removed or tuple(c) in still_owned))


class _AuthoritativeOwners:
    """One call's private cache; consumers cannot supply invented native proofs."""
    def __init__(self, bars, atrs, discovery_params):
        self.bars, self.atrs, self.discovery_params = bars, atrs, discovery_params
        self.prefixes = {}

    def prefix(self, known):
        if known not in self.prefixes:
            from . import level_discovery as discovery
            from .level_origin_context import pending_reversal_origins, prior_origin_false_breakouts
            bars, atrs = self.bars[:known+1], self.atrs[:known+1]
            # Same pre-PN seam as discovery. Foreign evidence is produced here,
            # not fed back as if it were an explicit manual restriction.
            params = replace(self.discovery_params, automatic_origin_exclusions=(),
                             automatic_origin_events=(), research_PN_lineage_origins=())
            structure = discovery.structure_params(params)
            anchors = discovery.inflection_anchors(bars, replace(params, current_leg_inflection=False))
            origins = pending_reversal_origins(bars, params, structure,
                lambda i, k, a: discovery.inflection_context(bars, i, k, a, params),
                lambda i, k, a: discovery.historical_mirror_confirmation(bars, i, k, a, params),
                anchors, atrs)
            _, events = prior_origin_false_breakouts(bars, origins, structure, atrs)
            self.prefixes[known] = events
        return self.prefixes[known]

    def validate(self, source, endpoint, kind):
        count = len(self.bars)
        known, parent, parent_known = (source.get(k) for k in
                                      ('known_index', 'origin_index', 'origin_known_index'))
        if (source.get('context_source') != 'prior_origin' or source.get('role') != 'chop'
                or source.get('index') != endpoint or source.get('indices') != [endpoint]
                or source.get('participating_indices', [endpoint]) != [endpoint]
                or source.get('event_indices', [endpoint]) != [endpoint]
                or source.get('origin_kind', kind) != kind
                or source.get('kind') != kind or not _ready(known, count) or known < endpoint
                or not _ready(parent, count) or not _ready(parent_known, count)
                or not parent <= parent_known < endpoint):
            return 'unsupported_foreign_role_or_clock'
        for name, value in [('known_at_ms', self.bars[known].open_time+DAY),
                            ('origin_known_at_ms', self.bars[parent_known].open_time+DAY)]:
            if name in source and source[name] != value:
                return 'foreign_timestamp_mismatch'
        fields = ('index', 'indices', 'time', 'kind', 'role', 'known_index', 'known_time',
                  'context_source', 'entry_context_only', 'confirms_level', 'origin_index',
                  'origin_time', 'origin_price', 'origin_known_index', 'origin_status', 'suppressed_contacts')
        signature = {k: source.get(k) for k in fields}
        matches = [e for e in self.prefix(known) if {k: e.get(k) for k in fields} == signature]
        if len(matches) != 1:
            return 'foreign_event_not_reproduced_on_recorded_closed_prefix'
        return None


def _owners_for_endpoint(bars, index, price, kind, params, atrs, validator):
    atr, bar = atrs[index], bars[index]
    if not isinstance(atr, (int, float)) or not isfinite(atr) or atr <= 0:
        return None, 'endpoint_ATR_unavailable'
    def matches(constraint):
        return (len(constraint) == 3 and constraint[0] == bar.open_time and constraint[1] == kind
                and isinstance(constraint[2], (int, float))
                and abs(price-constraint[2]) <= params.merge_atr*atr)
    if any(matches(c) for c in params.excluded_contacts):
        return None, 'explicit_manual_constraint'
    sources = []
    for constraint in params.automatic_origin_exclusions:
        if not matches(constraint):
            continue
        owners = [e for e in params.automatic_origin_events
                  if any(_contact_key(c) == tuple(constraint) for c in e.get('suppressed_contacts', []))]
        if not owners:
            return None, 'orphan_automatic_constraint'
        for source in owners:
            owner_price = source.get('origin_price')
            if type(owner_price) not in (int, float) or not isfinite(owner_price):
                return None, 'invalid_foreign_price'
            if geometry.exact_price(owner_price, price):
                return None, 'own_quote_is_not_foreign'
            reason = validator.validate(source, index, kind)
            if reason:
                return None, reason
            if source not in sources:
                sources.append(source)
    return sources, None


def certificate_for_seed(bars, index, kind, params, atrs, discovery_params, *, as_of_ms=None):
    """Return (certificate, scoped_profile, diagnostic); no caller mutation.

    The optional returned profile contains only exact proved scopes. Its scalar
    strength is a diagnostic native calculation, not authorized new credit.
    Current-owner validation uses the entire supplied closed observation set;
    group availability cannot predate any of those owner proofs.
    """
    diagnostic = dict(schema='delayed_foreign_chop_limit_prototype_diagnostic_v1',
                      refusals=[], native_owner_prefixes=[], scope='one_exact_seed_only')
    def refuse(reason):
        diagnostic['reason'] = reason
        return None, None, diagnostic
    if (not _ready(index, len(bars)) or kind not in ('H', 'L') or len(atrs) != len(bars)
            or any(type(b.open_time) is not int for b in bars)
            or any(b.open_time-a.open_time != DAY for a, b in zip(bars, bars[1:]))):
        return refuse('invalid_closed_bar_sequence_or_seed')
    cutoff = bars[-1].open_time+DAY
    if as_of_ms is not None and (type(as_of_ms) is not int or cutoff > as_of_ms):
        return refuse('unclosed_bar_in_input')
    if not atrs[index] or not isfinite(atrs[index]) or atrs[index] <= 0:
        return refuse('seed_ATR_unavailable')
    price = getattr(bars[index], 'high' if kind == 'H' else 'low')
    own = geometry.level_profile(bars, price, index, kind, own_geometry_params(params), atrs)
    own_contacts = _ordinary(own)
    if not any(e['index'] == index and e['kind'] == kind
               and geometry.exact_price(e['price'], price) for e in own_contacts):
        return refuse('seed_not_current_own_ordinary')
    validator = _AuthoritativeOwners(bars, atrs, discovery_params)
    seed_sources, reason = _owners_for_endpoint(bars, index, price, kind, params, atrs, validator)
    if reason:
        return refuse(reason)
    if not any(e['known_index'] > index for e in seed_sources):
        return refuse('seed_has_no_validated_delayed_foreign_chop')
    foreign_known = max(e['known_index'] for e in seed_sources)
    proposals = {max(foreign_known, e['known_index']) for e in own_contacts
                 if e['kind'] == kind and _ready(e.get('known_index'), len(bars))
                 and e['known_index'] >= index}
    proposals.add(foreign_known)
    attempted = set()
    while proposals-attempted:
        known = min(proposals-attempted)
        attempted.add(known)
        prefix, prefix_atrs = bars[:known+1], atrs[:known+1]
        view = geometry.level_profile(prefix, price, index, kind, own_geometry_params(params), prefix_atrs)
        group, _ = _group(prefix, view, prefix_atrs, discovery_params)
        if not group or index not in group['indices'] or group['kind'] != kind:
            diagnostic['refusals'].append(dict(at_index=known, reason='native_group_does_not_include_seed'))
            continue
        sources, valid = [], True
        for participant in group['indices']:
            owners, reason = _owners_for_endpoint(bars, participant, price, kind, params, atrs, validator)
            if reason:
                diagnostic['refusals'].append(dict(at_index=known, participant_index=participant, reason=reason))
                valid = False
                break
            sources.extend(e for e in owners if e not in sources)
        if not valid:
            continue
        available = max(group['known_index'], *(e['known_index'] for e in sources))
        if available > known:
            proposals.add(available)
            continue
        scoped = _scoped_params(params, sources)
        # Full current masks stay in place even during a proof-prefix check.
        # A future contradiction can conservatively refuse; it cannot backdate
        # positive evidence by disappearing from the owner's list.
        fresh = geometry.level_profile(prefix, price, index, kind, scoped, prefix_atrs)
        verified, contexts = _group(prefix, fresh, prefix_atrs, discovery_params,
                                    participants=set(group['indices']))
        if not verified or index not in verified['indices'] or verified['indices'] != group['indices']:
            diagnostic['refusals'].append(dict(at_index=known, reason='group_not_reproduced_with_exact_scopes'))
            continue
        current = geometry.level_profile(bars, price, index, kind, scoped, atrs)
        current_group, current_contexts = _group(bars, current, atrs, discovery_params,
                                               participants=set(verified['indices']))
        if not current_group or current_group['indices'] != verified['indices']:
            diagnostic['refusals'].append(dict(at_index=known, reason='group_not_current_under_all_remaining_guards'))
            continue
        available = max(available, verified['known_index'], current_group['known_index'])
        if available > known:
            proposals.add(available)
            continue
        fields = ('index', 'time', 'kind', 'price', 'role', 'known_index', 'contact_rule', 'atr', 'gap_atr')
        contacts = [e for e in _ordinary(fresh) if e['kind'] == kind and e['index'] in verified['indices']]
        certificate = dict(schema='independent_ordinary_limit_group_under_delayed_foreign_chop_v1',
            price=price, technical_price_endpoint=dict(index=index, kind=kind, price=price,
                time=geometry.time_of(bars[index]), author_BSU_assignment=False),
            formation_group=deepcopy(verified),
            ordinary_contacts=[{k: deepcopy(e[k]) for k in fields if k in e} for e in contacts],
            stopping_contexts=[dict(index=i, kind=kind, **deepcopy(contexts[i, kind])) for i in verified['indices']],
            foreign_context_evidence=deepcopy(sources),
            group_known_index=verified['known_index'], foreign_known_index=max(e['known_index'] for e in sources),
            known_index=available, known_at_ms=bars[available].open_time+DAY,
            current_evaluated_at_index=len(bars)-1, current_evaluated_after_close_ms=cutoff,
            prefix_checks=dict(closed_count=known+1, authoritative_owner_closed_counts=sorted(k+1 for k in validator.prefixes),
                scoped_native_group_reproduced=True, all_current_owners_checked=True),
            scope='exact_proved_group_endpoints_only_foreign_roles_preserved',
            existence_proof_only=True, working_selection_authorized=False, strength_change_authorized=False,
            PN_required=False, continuous_holding_required=False, single_strong_origin_required=False,
            new_numeric_threshold=False, native_PN_graph_changed=False,
            earliest_full_engine_availability_claimed=False, engineering_prototype=True)
        diagnostic.update(reason=None, native_owner_prefixes=sorted(k+1 for k in validator.prefixes),
                          candidate_proof_indices=sorted(attempted), full_unmasked_profile_returned=False)
        return certificate, current, diagnostic
    diagnostic['native_owner_prefixes'] = sorted(k+1 for k in validator.prefixes)
    return refuse('no_current_proved_seed_group')
