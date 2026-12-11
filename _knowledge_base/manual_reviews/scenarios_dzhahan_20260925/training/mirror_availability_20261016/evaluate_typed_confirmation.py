"""Assess the new typed relation separately from the old ordinary-contact test.

Author prices/dates are read here only after generic discovery. This evaluator
never supplies them to the candidate and never rewrites the supervised record.
"""
from datetime import datetime, timezone
from pathlib import Path
from prepare import ROOT, ROLES, read, sha

DAY = 86_400_000


def assess(snapshot_path, supervision_path=None):
    supervision_path = supervision_path or ROLES/'role_supervision.json'
    target = read(supervision_path)
    author_path = ROOT/target['source_binding']['path']
    if sha(author_path) != target['source_binding']['sha256']:
        raise ValueError('author_source_hash_mismatch')
    origin = target['origin']
    market_path = ROOT/origin['source_path']
    if sha(market_path) != origin['source_sha256']:
        raise ValueError('market_source_hash_mismatch')
    market = read(market_path)['bars']
    identities = [origin, *(x['identity'] for x in target['confirmations'])]
    for identity in identities:
        bar = market[identity['global_index']]
        if (identity['source_path'] != origin['source_path']
                or identity['source_sha256'] != origin['source_sha256']
                or bar['open_time_ms'] != identity['open_time_ms']
                or bar['high' if identity['wick'] == 'H' else 'low'] != identity['wick_price']
                or identity['actual_close_time_ms'] != identity['open_time_ms']+DAY):
            raise ValueError('exact_author_market_identity_mismatch')
    snapshot = read(snapshot_path)
    closed = [bar for bar in market if bar['open_time_ms']+DAY <= snapshot['as_of_ms']]
    if len(closed) != snapshot['closed_D1_count']:
        raise ValueError('snapshot_market_history_mismatch')
    cutoff = closed[-1]['open_time_ms']+DAY if closed else None
    metadata = snapshot.get('historical_mirror_observation', {})
    available = metadata.get('status') == 'observed'
    if available and (metadata.get('observed_closed_cutoff_ms') != cutoff
                      or metadata.get('index_coordinates') != 'original_supplied_bar_sequence'):
        raise ValueError('typed_observation_coordinates_or_cutoff_mismatch')
    eligibility = [x for x in metadata.get('eligibility', [])
                   if x['index'] == origin['global_index'] and x['price'] == target['level_price']
                   and x['kind'] == origin['wick']]
    if len(eligibility) > 1:
        raise ValueError('ambiguous_current_native_origin')
    confirmations = []
    for expected in target['confirmations']:
        identity = expected['identity']
        observed = [r for r in snapshot.get('historical_mirror_relations', [])
            if r.get('role') == 'historical_mirror_price_association'
            and r.get('old_index') == identity['global_index']
            and r.get('old_kind') == identity['wick'] and r.get('old_price') == identity['wick_price']
            and r.get('old_open_time_ms') == identity['open_time_ms']
            and r.get('origin_index') == origin['global_index']
            and r.get('origin_kind') == origin['wick']
            and r.get('quoted_price') == target['level_price']
            and r.get('origin_open_time_ms') == origin['open_time_ms']]
        if len(observed) > 1:
            raise ValueError('ambiguous_typed_historical_confirmation')
        for relation in observed:
            if (relation.get('accepted_relation') is not True
                    or not available or not eligibility or not eligibility[0]['eligible_later_foundation']
                    or not relation.get('raw_candidate_present')
                    or relation.get('known_at_ms') != cutoff
                    or relation.get('known_index') != len(closed)-1
                    or relation.get('constituent_foundation_known_at_ms', cutoff+1) > cutoff
                    or relation.get('availability_policy') != 'current_closed_asof_no_earliest_claim'
                    or relation.get('first_actual_full_engine_availability_known') is not False
                    or relation.get('ordinary_contact_at_quoted_price_granted') is not False
                    or relation.get('positive_LP_strength_granted') is not False
                    or relation.get('foundation_or_PN_admission_changed') is not False
                    or relation.get('entry_or_selection_changed') is not False
                    or relation.get('strength_bonus') != 0.0):
                raise ValueError('invalid_typed_observation_causal_or_effect_contract')
        confirmations.append(dict(identity=identity, author_expected_confirms_level=expected['confirms_level'],
            historical_mirror_confirmation_observed=bool(observed) if available else None,
            observed_relations=observed,
            assessment_scope='typed_historical_association_only_not_ordinary_same_quote_contact'))
    return dict(schema='typed_historical_mirror_confirmation_assessment_v1',
        exact_current_raw_candidate_present=bool(eligibility) if available else None,
        independently_eligible_native_origin=(eligibility[0]['eligible_later_foundation'] if eligibility else False) if available else None,
        historical_mirror_confirmation_observed=(all(x['historical_mirror_confirmation_observed'] is True
            for x in confirmations) if available else None),
        confirmations=confirmations,
        observed_closed_cutoff_UTC=datetime.fromtimestamp(cutoff/1000, timezone.utc).isoformat() if cutoff else None,
        earliest_actual_availability_claimed=False,
        ordinary_contact_assessment_replaced=False, old_author_roles_evaluator_changed=False,
        all_origin_type_and_ordinary_contact_requirements_assessed=False,
        author_labels_modified=False, source_prices_dates_supplied_to_detector=False,
        selection_strength_entry_or_profitability_claimed=False,
        input_bindings={p.relative_to(ROOT).as_posix():sha(p)
                        for p in (snapshot_path, supervision_path, author_path, market_path)})


def main():
    import argparse
    import json
    parser = argparse.ArgumentParser()
    parser.add_argument('--snapshot', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(assess(args.snapshot.resolve()), ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
