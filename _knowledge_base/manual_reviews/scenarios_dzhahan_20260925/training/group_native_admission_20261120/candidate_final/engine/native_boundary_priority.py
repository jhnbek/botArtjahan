"""Necessary native-allocation priority from independently scored closed prefixes.

No PN resolver, selector, attribution constructor or current Level is used here.
The caller supplies a producer-validated native boundary and its complete guarded
DiscoveryParams frame. Validation here checks that contract, not formation anew.
All indices are global in the constructor's full bars; cutoff is an exclusive
closed-bar count. A supported result is not causal ownership or entry permission.
"""
from copy import deepcopy
from dataclasses import asdict, replace
from datetime import datetime
from hashlib import sha256
import json
from math import isfinite

DAY = 86_400_000


def _fingerprint(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                             allow_nan=False).encode()).hexdigest()


def _stamp(value):
    try:
        dt = datetime.fromisoformat(value)
        return int(dt.timestamp()*1000) if dt.tzinfo is not None else None
    except (TypeError, ValueError, OverflowError):
        return None


class NativeBoundaryPriority:
    def __init__(self, full_bars, params):
        self.full = tuple(deepcopy(full_bars))
        self.params = deepcopy(params)
        self._frames = {}
        self._scores = {}
        self.stats = dict(frame_builds=0, score_calculations=0, score_cache_hits=0)

    def _frame(self, cutoff, supplied):
        from . import level_discovery as d, level_structure as g
        from .breakout_attribution import closed_guard
        from .independent_strength import _own_proof_closed
        if type(cutoff) is not int or not 0 < cutoff <= len(self.full):
            return None, 'invalid_cutoff'
        bars = self.full[:cutoff]
        if (any(type(b.open_time) is not int or b.open_time % DAY != 0
                or any(type(v) not in (int, float) or not isfinite(v) or v <= 0
                       for v in (b.open, b.high, b.low, b.close))
                or not b.low <= min(b.open, b.close) <= max(b.open, b.close) <= b.high
                for b in bars)
                or any(b.open_time-a.open_time != DAY for a, b in zip(bars, bars[1:]))):
            return None, 'invalid_closed_bar_frame'
        if not isinstance(supplied, d.DiscoveryParams):
            return None, 'invalid_parameters'
        try:
            values = asdict(supplied)
            parameter_hash = _fingerprint(values)
        except (TypeError, ValueError):
            return None, 'invalid_parameters'
        if (tuple(supplied.excluded_contacts) != tuple(self.params.excluded_contacts)
                or tuple(supplied.excluded_level_prices) != tuple(self.params.excluded_level_prices)):
            return None, 'manual_constraints_changed'
        key = (cutoff, parameter_hash)
        if key in self._frames:
            return self._frames[key], None
        # closed_guard verifies price/index provenance, but downstream native
        # geometry also consumes these source timestamps and role fields.
        # Refuse malformed records before that consumer, rather than crashing
        # or reconstructing a missing timestamp from an unverified identity.
        for event in supplied.automatic_origin_events:
            if (not isinstance(event, dict)
                    or not isinstance(event.get('suppressed_contacts'), (list, tuple))
                    or not all(isinstance(c, dict) for c in event['suppressed_contacts'])
                    or event.get('role') not in ('chop', 'false_breakout', 'false_breakout_two_bar')
                    or not isinstance(event.get('indices'), (list, tuple))):
                return None, 'invalid_native_guard_record'
            for field, index_field in (('time', 'index'), ('known_time', 'known_index'),
                                       ('origin_time', 'origin_index')):
                index = event.get(index_field)
                if (type(index) is not int or not 0 <= index < cutoff
                        or _stamp(event.get(field)) != bars[index].open_time):
                    return None, 'invalid_native_guard_timestamp'
            if any(type(i) is not int or not 0 <= i <= event['known_index']
                   for i in event['indices']):
                return None, 'invalid_native_guard_indices'
        _, constraints, invalid = closed_guard(supplied.automatic_origin_events, bars)
        try:
            orphan = not set(map(tuple, supplied.automatic_origin_exclusions)) <= set(constraints)
        except (TypeError, ValueError):
            orphan = True
        if invalid or orphan:
            return None, 'invalid_or_orphan_native_guard'
        for proof in supplied.research_PN_lineage_origins:
            if not isinstance(proof, dict):
                return None, 'invalid_closed_PN_proof'
            origin, kind, price = (proof.get(k) for k in ('index', 'kind', 'price'))
            if (type(origin) is not int or not 0 <= origin < cutoff or kind not in ('H', 'L')
                    or price != getattr(bars[origin], 'high' if kind == 'H' else 'low')
                    or not _own_proof_closed(proof, bars, origin, kind, price, PN=True)):
                return None, 'invalid_closed_PN_proof'
        # Prevent any downstream helper from opting into allocation. The anchor
        # producer is OHLC-only, with the exact supplied native/manual guards.
        params = replace(deepcopy(supplied), working_selection=False, working_breakout_attribution=False,
                         own_current_leg_evidence=())
        atrs = g.atr_series(bars, params.atr_period)
        anchors = d.inflection_anchors(bars, params)
        frame = dict(bars=bars, params=params, atrs=atrs, anchors=anchors, key=key,
                     parameter_sha256=parameter_hash,
                     prefix_sha256=_fingerprint([[b.open_time, b.open, b.high, b.low, b.close]
                                                 for b in bars]),
                     as_of_ms=bars[-1].open_time+DAY)
        self._frames[key] = frame
        self.stats['frame_builds'] += 1
        return frame, None

    @staticmethod
    def _identity(identity, frame):
        if not isinstance(identity, dict):
            return None, 'invalid_identity'
        i, kind, price = (identity.get(k) for k in ('origin_index', 'kind', 'price'))
        bars = frame['bars']
        if (type(i) is not int or not 0 <= i < len(bars) or kind not in ('H', 'L')
                or type(price) not in (int, float) or not isfinite(price) or price <= 0):
            return None, 'identity_not_closed_or_invalid'
        if price != getattr(bars[i], 'high' if kind == 'H' else 'low'):
            return None, 'identity_not_exact_own_wick'
        # The shared comparator chooses the closest wick. A zero-range candle
        # cannot silently turn a supplied L identity into that comparator's H.
        actual_kind = 'H' if abs(bars[i].high-price) <= abs(bars[i].low-price) else 'L'
        if actual_kind != kind:
            return None, 'ambiguous_native_wick_kind'
        if identity.get('time') is not None and _stamp(identity['time']) != bars[i].open_time:
            return None, 'identity_time_mismatch'
        if identity.get('origin_time_ms') is not None and identity['origin_time_ms'] != bars[i].open_time:
            return None, 'identity_time_mismatch'
        if identity.get('higher_timeframe_confirmed'):
            return None, 'HTF_evidence_not_supported_by_D1_provider'
        return dict(origin_index=i, kind=kind, price=price, origin_time_ms=bars[i].open_time), None

    def _score(self, identity, frame):
        from . import level_discovery as d, level_structure as g
        from .independent_mirror_certificate import own_geometry_params
        from .independent_strength import IndependentStrengthComparator, _own_proof_closed
        identity, reason = self._identity(identity, frame)
        if reason:
            return dict(status='unavailable', reason=reason)
        i, kind, price = (identity[k] for k in ('origin_index', 'kind', 'price'))
        bars, params, atrs = (frame[k] for k in ('bars', 'params', 'atrs'))
        if any(g.exact_price(price, excluded) for excluded in params.excluded_level_prices):
            return dict(status='unavailable', reason='explicitly_excluded_price', identity=identity)
        if g.contact_is_excluded(bars[i], price, kind, atrs[i] or 0.,
                                 own_geometry_params(d.structure_params(params))):
            return dict(status='unavailable', reason='manual_origin_exclusion', identity=identity)
        key = (*frame['key'], i, kind, price)
        if key in self._scores:
            self.stats['score_cache_hits'] += 1
            return deepcopy(self._scores[key])
        own_params = own_geometry_params(d.structure_params(params))
        profile = g.level_profile(bars, price, i, kind, own_params, atrs)
        tags = list(profile['basis_tags'])
        if any(e.get('confirms_level') and e.get('atr', 0) > 0
               and g.paranormal_bar(bars, e['index'], e['atr']) for e in profile['events']):
            tags.append('paranormal_bar')
        inflection = deepcopy(frame['anchors'].get((i, kind), {}))
        if inflection and not _own_proof_closed(inflection, bars, i, kind, price):
            return dict(status='unavailable', reason='invalid_prefix_inflection_clock', identity=identity)
        level = d.Level(price=price, bsu_index=i, bsu_time=g.time_of(bars[i]),
                        side='resistance' if kind == 'H' else 'support', basis_tags=tags,
                        higher_timeframe_confirmed=False, inflection_check=inflection, structure=profile)
        value = IndependentStrengthComparator().calculate(
            bars, level, params, as_of_ms=frame['as_of_ms'], atrs=atrs)
        self.stats['score_calculations'] += 1
        result = dict(status='available', identity=identity, score=value['score'],
                      cutoff=len(bars), as_of_ms=frame['as_of_ms'],
                      prefix_sha256=frame['prefix_sha256'], parameter_sha256=frame['parameter_sha256'],
                      own_evidence={k: value[k] for k in (
                          'origin_strength_evidence', 'reaction_episodes', 'own_PN_lineage_evidence',
                          'confirmed_inflection', 'interaction_chopping', 'type_confluence',
                          'independent_held_limit_basis', 'touch_entry_evidence')},
                      inflection_evidence=inflection,
                      inflection_source='native_OHLC_prefix_anchors_with_supplied_guards',
                      higher_timeframe_evidence='not_supplied_not_computed',
                      current_tags_imported=False, foreign_reaction_attribution_used=False)
        self._scores[key] = deepcopy(result)
        return result

    def score(self, identity, *, cutoff, guarded_params):
        """Pure D1 prefix view, not native formation or selection authorization."""
        frame, reason = self._frame(cutoff, guarded_params)
        if reason:
            return dict(status='unavailable', reason=reason)
        return self._score(identity, frame)

    def compare(self, subject, boundary_certificate, *, cutoff, guarded_params):
        """A valid boundary must strictly outrank the subject before movement.

        Certificate fields: origin_index/origin_kind/price, known_index and
        known_at_ms, proof_indices, source_closed_count, verification_known_index.
        Proof validation by its producer remains a caller prerequisite. No
        fallback to a current/future Level, numeric margin or new score is used.
        """
        from . import level_discovery as d, level_structure as g
        result = dict(schema='native_closed_start_priority_v1', status='unavailable', supported=False,
                      cutoff=cutoff, causal_ownership_proved=False, allocation_authorized=False,
                      working_admission_authorized=False, entry_permission=False)
        def refuse(reason):
            return dict(result, reason=reason)
        frame, reason = self._frame(cutoff, guarded_params)
        if reason:
            return refuse(reason)
        bars = frame['bars']
        result.update(as_of_ms=frame['as_of_ms'], prefix_sha256=frame['prefix_sha256'],
                      parameter_sha256=frame['parameter_sha256'])
        if not isinstance(boundary_certificate, dict):
            return refuse('invalid_boundary_certificate')
        cert = boundary_certificate
        identity = dict(origin_index=cert.get('origin_index'), kind=cert.get('origin_kind'),
                        price=cert.get('price'))
        for name in ('time', 'origin_time_ms', 'higher_timeframe_confirmed'):
            if name in cert:
                identity[name] = cert[name]
        identity, reason = self._identity(identity, frame)
        if reason:
            return refuse('boundary_'+reason)
        origin, kind, price = (identity[k] for k in ('origin_index', 'kind', 'price'))
        known, count, verified = (cert.get(k) for k in (
            'known_index', 'source_closed_count', 'verification_known_index'))
        indices = cert.get('proof_indices')
        if (not all(type(x) is int for x in (known, count, verified))
                or not origin <= known < count <= cutoff or verified != count-1
                or type(cert.get('known_at_ms')) is not int
                or cert['known_at_ms'] != bars[known].open_time+DAY
                or not isinstance(indices, (list, tuple)) or not indices or origin not in indices
                or any(type(i) is not int or not 0 <= i <= known for i in indices)):
            return refuse('invalid_or_future_boundary_proof_clock')
        # Validate the current guarded seed, not merely an unmasked own score.
        native = g.level_profile(bars, price, origin, kind, d.structure_params(frame['params']), frame['atrs'])
        ordinary = [e for e in native['events'] if e.get('confirms_level') is True
                    and e.get('role') in ('touch', 'near_touch')
                    and not e.get('entry_context_only')]
        forbidden = {(i, e['kind']) for e in native['events']
                     if e.get('entry_context_only') or e.get('role') == 'chop'
                     for i in e.get('indices', [e['index']])}
        if ((origin, kind) in forbidden or not any(
                e['index'] == origin and e['kind'] == kind and e['price'] == price
                and type(e.get('known_index')) is int and e['known_index'] <= known for e in ordinary)):
            return refuse('boundary_origin_not_current_native_ordinary')
        # A stale certificate must not release an additional owner at a later
        # formative endpoint. Crossing/path bars are not ordinary contacts.
        contact_proofs = []
        mirror = cert.get('native_mirror_witness')
        if mirror is not None:
            if (not isinstance(mirror, dict) or mirror.get('origin_index') != origin
                    or mirror.get('origin_kind') != kind or mirror.get('price') != price
                    or type(mirror.get('known_index')) is not int
                    or not origin <= mirror['known_index'] <= known
                    or mirror.get('known_at_ms') != bars[mirror['known_index']].open_time+DAY
                    or not isinstance(mirror.get('contacts'), list) or not mirror['contacts']):
                return refuse('invalid_native_mirror_witness')
            contact_proofs.extend(mirror['contacts'])
        qualification = cert.get('native_boundary_qualification')
        if qualification is not None:
            if (not isinstance(qualification, dict) or qualification.get('qualified') is not True
                    or not isinstance(qualification.get('evidence'), list)
                    or not qualification['evidence'] or not isinstance(qualification['evidence'][0], dict)):
                return refuse('invalid_native_boundary_qualification')
            chosen = qualification['evidence'][0]
            qknown = chosen.get('known_index')
            if (type(qknown) is not int or not 0 <= qknown <= known
                    or chosen.get('known_at_ms') != bars[qknown].open_time+DAY):
                return refuse('invalid_native_qualification_clock')
            if not isinstance(chosen.get('events', []), (list, tuple)):
                return refuse('invalid_boundary_contact_proof')
            contact_proofs.extend(chosen.get('events', []))
            if chosen.get('event') is not None:
                contact_proofs.append(chosen['event'])
        for contact in contact_proofs:
            if not isinstance(contact, dict):
                return refuse('invalid_boundary_contact_proof')
            ci, ck, cp, ready = (contact.get(k) for k in ('index', 'kind', 'price', 'known_index'))
            if (type(ci) is not int or type(ready) is not int or not 0 <= ci <= ready <= known
                    or ck not in ('H', 'L')
                    or cp != getattr(bars[ci], 'high' if ck == 'H' else 'low')
                    or (ci, ck) in forbidden
                    or not any(e['index'] == ci and e['kind'] == ck and e['price'] == cp
                               and type(e.get('known_index')) is int and e['known_index'] <= known
                               for e in ordinary)):
                return refuse('boundary_proof_contact_not_current_native_ordinary')
            if ('known_at_ms' in contact and contact['known_at_ms'] != bars[ready].open_time+DAY
                    or 'time' in contact and _stamp(contact['time']) != bars[ci].open_time):
                return refuse('boundary_contact_clock_mismatch')
        left, right = self._score(subject, frame), self._score(identity, frame)
        result.update(subject=left, boundary=right, proof_clock=dict(
            known_index=known, known_at_ms=cert['known_at_ms'], source_closed_count=count,
            verification_known_index=verified, proof_indices=list(indices)))
        if left['status'] != 'available' or right['status'] != 'available':
            return refuse('comparison_view_unavailable')
        if left['identity'] == right['identity']:
            return refuse('same_subject_and_boundary')
        supported = right['score'] > left['score']
        return dict(result, status='supported' if supported else 'unsupported', supported=supported,
                    reason='strictly_stronger_closed_boundary' if supported else 'boundary_not_strictly_stronger',
                    score_difference=right['score']-left['score'],
                    limitation='Necessary D1 priority only; native crossing/path/dependency proof remains required.')
