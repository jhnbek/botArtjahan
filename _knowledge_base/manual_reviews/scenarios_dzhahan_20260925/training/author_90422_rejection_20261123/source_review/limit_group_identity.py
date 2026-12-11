"""Dated separated-limit-group coverage; no market prices/dates in the logic.

This is a review identity helper, not a foundation detector or runtime filter.
The witness is supplied by the existing producer; this helper never manufactures
a group from price proximity or imposes a new minimum number of market touches.
"""
from collections.abc import Mapping
import importlib.util
from pathlib import Path

ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'AGENTS.md').is_file())
FROZEN = ROOT / '_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training/author_90597_rejection_20261120/group_review/group_identity.py'
spec = importlib.util.spec_from_file_location('_frozen_wick_identity_for_limit_review', FROZEN)
g = importlib.util.module_from_spec(spec)
spec.loader.exec_module(g)
InvalidEvidence = g.InvalidEvidence


def ordinary(profile):
    if not isinstance(profile, Mapping) or not isinstance(profile.get('events'), list):
        raise InvalidEvidence('missing profile events')
    indexed, identities = {}, set()
    for event in profile['events']:
        if event.get('role') not in g.ORDINARY_ROLES or event.get('confirms_level') is not True:
            continue
        identity = g.wick_identity(event)
        index = event.get('index')
        if not isinstance(index, int) or isinstance(index, bool):
            raise InvalidEvidence('ordinary wick has no integer index')
        indexed.setdefault(index, set()).add(identity)
        identities.add(identity)
    return indexed, identities


def separated_signature(profile, witness):
    indexed, _ = ordinary(profile)
    if not isinstance(witness, Mapping):
        raise InvalidEvidence('missing separated group witness')
    if witness.get('holding_mode') != 'separated_ordinary_confirmations' or witness.get('independent_stopping_contexts_verified') is not True:
        raise InvalidEvidence('unverified separated group relation')
    indices = witness.get('indices')
    if not isinstance(indices, list) or len(indices) < 2 or len(set(indices)) != len(indices):
        raise InvalidEvidence('invalid producer group endpoints')
    endpoints = []
    for index in indices:
        possible = indexed.get(index, set())
        if len(possible) != 1:
            raise InvalidEvidence('group wick absent or ambiguous in ordinary evidence')
        endpoints.append(next(iter(possible)))
    if any(e[1] != witness.get('kind') for e in endpoints):
        raise InvalidEvidence('separated group does not have the declared same wick side')
    known = witness.get('known_index')
    if not isinstance(known, int) or isinstance(known, bool) or known < max(indices):
        raise InvalidEvidence('group known before its endpoints')
    return tuple(sorted(endpoints))


def compare(source_profile, source_witness, current_profile, current_witness,
            market, *, current_market=None):
    result = {'historical_group_match': False, 'reviewed_group_evidence_unresolved': False,
              'different_explicit_foundation': False, 'automatic_working_rejection': False,
              'material_new_support_evaluated': False}
    try:
        expected_market = g._market(market)
        actual_market = g._market(current_market or market)
        core = set(separated_signature(source_profile, source_witness))
        _, source_ordinary = ordinary(source_profile)
        _, actual = ordinary(current_profile)
    except InvalidEvidence as exc:
        return {**result, 'status': 'invalid_evidence', 'reason': str(exc)}
    if expected_market != actual_market:
        return {**result, 'status': 'different_market'}
    core_present = core.issubset(actual)
    result.update({'all_source_core_wicks_present': core_present,
                   'all_reviewed_ordinary_wicks_present': source_ordinary.issubset(actual),
                   'source_core_wicks': sorted(core),
                   'missing_core_wicks': sorted(core - actual)})
    if not core_present:
        return {**result, 'status': 'different_dated_group'}
    try:
        witness_core = set(separated_signature(current_profile, current_witness))
        result['current_group_wicks'] = sorted(witness_core)
        if core.issubset(witness_core):
            return {**result, 'historical_group_match': True,
                    'status': 'matched_historical_group' if witness_core == core
                    else 'matched_historical_core_in_extended_group'}
        # A different verified relation is not the reviewed group, even if some
        # physical bars also appear in it. Its quality is a separate question.
        return {**result, 'different_explicit_foundation': True,
                'status': 'overlapping_different_separated_group'}
    except InvalidEvidence as exc:
        result['unavailable_separated_witness_reason'] = str(exc)
    try:
        mirror = g.signature({'structure': current_profile}, market)
        result['alternative_mirror_wicks'] = list(mirror['mirror_pair'])
        return {**result, 'different_explicit_foundation': True,
                'status': 'overlapping_different_mirror_group'}
    except InvalidEvidence:
        pass
    # The same dated core cannot silently pass merely because its former
    # certificate was omitted. This is a coverage gap, not a rejection label.
    return {**result, 'reviewed_group_evidence_unresolved': True,
            'status': 'reviewed_core_without_verified_group_relation'}
