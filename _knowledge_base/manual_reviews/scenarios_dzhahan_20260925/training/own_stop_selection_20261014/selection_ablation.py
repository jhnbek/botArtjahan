"""One frozen, predeclared own-held-departure selection ablation.

Research only: give observed own-held-departure evidence a first sorting bucket
at representative selection AND final spacing; preserve all previous comparators
inside each bucket. No foundation/admission/LP/ATR change and no runtime import.
This strong priority is an engineering hypothesis, NOT an author's global rule.
Missing evidence is not an author rejection or an invalid foundation.
"""
from collections import Counter
from copy import deepcopy
from datetime import datetime
import hashlib
import importlib.util
import json
import math
from pathlib import Path


OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
BASE = T / 'level_chop_context_20261014'
AUTHOR = T / 'author_origin_stop_20261014'
REPLAY = T / 'level_neighbor_priority_20261014/replay.py'


def read(path):
    return json.loads(path.read_text('utf8'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(name, value):
    path = OUT / name
    if path.exists():
        raise FileExistsError(path)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2,
                               allow_nan=False) + '\n', 'utf8')


def load_replay():
    spec = importlib.util.spec_from_file_location('_own_stop_frozen_replay', REPLAY)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def eligible_prices(profiles, records):
    return [price for price in profiles if price in records and (
        records[price]['decision'] == 'kept' or records[price]['reasons'] in
        [['same_area_qualified_origin'], ['too_close_to_stronger_level']])]


def select(profiles, records, observed, geometry):
    """Observed bucket only; never remove an otherwise eligible candidate."""
    eligible = eligible_prices(profiles, records)
    representatives, result = [], {}
    params = geometry.StructureParams()
    for price in sorted(eligible, key=lambda p: (
            0 if p in observed else 1, *geometry.profile_priority(profiles[p]))):
        winner = next((old for old in representatives if geometry.same_price_zone(
            profiles[price], profiles[old], params)), None)
        if winner is None:
            representatives.append(price)
        else:
            result[price] = dict(decision='rejected',
                reasons=['same_area_qualified_origin'], representative_price=winner)
    kept = []
    for price in sorted(representatives, key=lambda p: (
            0 if p in observed else 1, -records[p]['strength_score'],
            records[p]['bsu_index'], p)):
        conflict = None
        fraction = records[price]['min_distance_percent'] / 100
        for other in kept:
            gap = (max(price, other) - min(price, other)) / min(price, other)
            if gap < fraction and not math.isclose(
                    gap, fraction, rel_tol=1e-12, abs_tol=1e-15):
                conflict = other
                break
        if conflict is None:
            kept.append(price)
            result[price] = dict(decision='kept', reasons=[])
        else:
            result[price] = dict(decision='rejected',
                reasons=['too_close_to_stronger_level'], stronger_price=conflict)
    for price, record in records.items():
        if price not in result:
            result[price] = {k: record[k] for k in ('decision', 'reasons')}
    return result


def chain(price, decisions, records, features):
    result, seen = [], set()
    while True:
        if price in seen:
            raise AssertionError('cyclic_suppression_chain')
        seen.add(price)
        row = decisions[price]
        result.append(dict(price=price, origin=records[price]['bsu_time'],
            feature_status=features[price]['research_feature']['status'], **row))
        following = row.get('representative_price', row.get('stronger_price'))
        if following is None:
            return result
        price = following


def exact_evaluation(decisions, records, facts):
    selected = {p for p, r in decisions.items() if r['decision'] == 'kept'}
    hits, missing, matched = {0: [], 1: []}, [], {0: [], 1: []}
    known = set()
    for fact in facts:
        identity, label = fact['identity'], int(fact['label'])
        price = float(identity['wick_price'])
        item = dict(id=fact['id'], identity=identity,
                    source_record_ids=fact['source_record_ids'])
        if price not in records or records[price]['bsu_time'][:10] != identity['origin_date']:
            missing.append(item)
            continue
        known.add(price)
        matched[label].append(item)
        if price in selected:
            hits[label].append(item)
    return dict(selected_count=len(selected), retained_exact=len(hits[1]),
        rejected_exact=len(hits[0]), retained=hits[1], rejected=hits[0],
        positive_fact_total=sum(f['label'] == 1 for f in facts),
        negative_fact_total=sum(f['label'] == 0 for f in facts),
        matched_positive=len(matched[1]), matched_negative=len(matched[0]),
        unmatched_exact_facts=missing, selected_unknown=len(selected-known))


def main():
    replay = load_replay()
    geometry = replay.geometry
    sources = [BASE / 'candidate_experiment/snapshot.json',
        BASE / 'candidate_experiment/preselection.json',
        AUTHOR / 'own_stop_corpus.json', AUTHOR / 'source_preferences_v2.json',
        T / 'level_origin_learning_20261014/label_eligibility.json',
        AUTHOR / 'author_instruction.json', AUTHOR / 'primary_contexts.json',
        AUTHOR / 'own_stop_verification.json', AUTHOR / 'own_stop_feature.py', REPLAY]
    original_hashes = {p.relative_to(ROOT).as_posix(): sha(p) for p in sources}
    snapshot, candidates, corpus, preferences, labels = map(read, sources[:5])
    profiles = {r['price']: r['structure'] for r in candidates if r['structure']}
    records = {r['price']: r for r in snapshot['selection_audit']}
    features = {r['price']: r for r in corpus['rows']}
    assert len(records) == len(features) == len(corpus['rows']) == 546
    assert set(records) == set(features)
    assert labels['deduplicated_fact_counts'] == {'negative': 66, 'positive': 9}
    before_inputs = deepcopy((profiles, records, features))
    for binding in corpus['source_bindings']:
        assert sha(ROOT / binding['path']) == binding['sha256']
    for context in read(AUTHOR / 'primary_contexts.json'):
        path = ROOT / context['path']
        assert sha(path) == context['sha256']
        lines = path.read_text('utf8').splitlines()
        assert '\n'.join(lines[context['line_start']-1:context['line_end']]) == context['exact_context']
    observed = set()
    for price, row in features.items():
        assert row['bsu_time'] == records[price]['bsu_time']
        assert row['Q_decision'] == records[price]['decision']
        assert row['Q_reasons'] == records[price]['reasons']
        assert row['Q_strength_score_unchanged'] == records[price]['strength_score']
        feature = row['research_feature']
        assert feature['price'] == price
        assert feature['kind'] == row['kind']
        assert feature['origin_time_UTC'] == row['bsu_time']
        if feature['status'] == 'observed':
            witness = feature['witness']
            assert witness['known_at_ms'] <= corpus['as_of_ms']
            assert witness['known_at_ms'] > feature['origin_time_ms']
            assert witness['origin_is_participant']
            assert witness['LP_positive_gain_counted'] is False
            observed.add(price)
        else:
            assert feature['status'] == 'not_observed_in_existing_engineering_horizon'
            assert feature['witness'] is None
            assert feature['author_rejection_inferred'] is False
    assert len(observed) == 267
    baseline = replay.select(profiles, records, geometry.profile_priority)
    for price, replayed in baseline.items():
        assert all(records[price].get(k) == v for k, v in replayed.items()), (price, replayed)
    # Identical feature buckets recover the exact historical selection, proving
    # the feature is a comparator and not a new admission gate.
    assert select(profiles, records, set(), geometry) == baseline
    assert select(profiles, records, set(records), geometry) == baseline
    ablation = select(profiles, records, observed, geometry)
    assert set(ablation) == set(records)
    eligible = set(eligible_prices(profiles, records))
    assert all(ablation[p] == baseline[p] for p in records if p not in eligible)
    assert (profiles, records, features) == before_inputs
    assert original_hashes == {p.relative_to(ROOT).as_posix(): sha(p) for p in sources}
    evaluations = {name: exact_evaluation(decisions, records, labels['facts'])
        for name, decisions in [('baseline', baseline), ('own_stop_first_bucket', ablation)]}
    pairs = []
    for pair in preferences['preferences']:
        if not pair['exact_origin_learning_eligible']:
            continue
        members = {}
        for side in ('preferred', 'disfavored'):
            member = pair[side]
            price = member['reference_price']
            identity = member['observed_OHLC_identity']
            date = identity['bar_open_UTC'][:10]
            exact = price in records and records[price]['bsu_time'][:10] == date
            members[side] = dict(price=price, date=date, exact_binding_present=exact,
                selection_eligible=exact and price in eligible,
                feature_status=features[price]['research_feature']['status'] if exact else None,
                baseline=baseline[price] if exact else None,
                ablation=ablation[price] if exact else None,
                baseline_chain=chain(price, baseline, records, features) if exact else None,
                ablation_chain=chain(price, ablation, records, features) if exact else None)
        both = all(m['exact_binding_present'] for m in members.values())
        comparisons = None
        if both:
            good, bad = (members[s]['price'] for s in ('preferred', 'disfavored'))
            comparisons = dict(
                both_selection_eligible=good in eligible and bad in eligible,
                same_price_zone=geometry.same_price_zone(profiles[good], profiles[bad], geometry.StructureParams()),
                baseline_preferred_key_better=geometry.profile_priority(profiles[good]) < geometry.profile_priority(profiles[bad]),
                ablation_preferred_key_better=((0 if good in observed else 1), *geometry.profile_priority(profiles[good])) < ((0 if bad in observed else 1), *geometry.profile_priority(profiles[bad])),
                baseline_preferred_selected=baseline[good]['decision'] == 'kept',
                ablation_preferred_selected=ablation[good]['decision'] == 'kept',
                baseline_disfavored_selected=baseline[bad]['decision'] == 'kept',
                ablation_disfavored_selected=ablation[bad]['decision'] == 'kept')
        pairs.append(dict(id=pair['id'], scope=pair['relation_scope'],
            author_source_ids=pair['author_source_ids'], constraints=pair['constraints'],
            members=members, context_comparison=comparisons))
    assert len(pairs) == 6
    changes = [dict(price=p, origin=records[p]['bsu_time'],
        feature_status=features[p]['research_feature']['status'],
        before=baseline[p], after=ablation[p]) for p in records if baseline[p] != ablation[p]]
    area_chains = [dict(price=p, origin=records[p]['bsu_time'],
        baseline=chain(p, baseline, records, features),
        ablation=chain(p, ablation, records, features)) for p in sorted(records)
        if 105000 <= p <= 110000]
    write('selection_decisions.json', {str(p): dict(origin=records[p]['bsu_time'],
        feature_status=features[p]['research_feature']['status'],
        baseline=baseline[p], ablation=ablation[p]) for p in records})
    write('pair_context_evaluation.json', pairs)
    write('area_107_suppression_chains.json', area_chains)
    result = dict(schema='own_stop_first_bucket_frozen_selection_ablation_v1',
        hypothesis='Observed own-held-departure first at both merge and final spacing; preserve old order within buckets.',
        predeclared_single_variant=True, author_absolute_priority_rule=False,
        research_engineering_hypothesis=True, foundation_admission_unchanged=True,
        scores_LP_ATR_spacing_thresholds_unchanged=True,
        missing_feature_not_author_negative=True, author_labels_used_for_inference=False,
        price_specific_rule=False, production_promoted=False, trained_model=False,
        in_sample_single_BTC_snapshot=True, blind_quality_or_profit_claim=False,
        as_of_UTC=corpus['as_of_UTC'], frozen_origins=len(records),
        eligible_origins=len(eligible), feature_status_counts=dict(Counter(
            r['research_feature']['status'] for r in features.values())),
        baseline_replay_exact=True, identical_bucket_replay_exact=True,
        nonselection_rejections_unchanged=True, input_objects_unchanged=True,
        source_hashes_unchanged=True, results=evaluations,
        exact_pairs_total=len(pairs), exact_pairs_both_present=sum(
            all(m['exact_binding_present'] for m in p['members'].values()) for p in pairs),
        exact_pairs_both_selection_eligible=sum(
            all(m['selection_eligible'] for m in p['members'].values()) for p in pairs),
        changes=changes, changed_decision_records=len(changes),
        changed_selected_set=sum((baseline[p]['decision'] == 'kept') !=
            (ablation[p]['decision'] == 'kept') for p in records),
        source_sha256=original_hashes,
        code_sha256={Path(__file__).relative_to(ROOT).as_posix(): sha(Path(__file__)),
                     Path(geometry.__file__).relative_to(ROOT).as_posix(): sha(Path(geometry.__file__))},
        limitations=['The feature still uses frozen engineering15bars/1.5authorATR; no new author threshold.',
            'Known time gates belong to the feature corpus; this replay does not rebuild the full origin graph on each historical prefix.',
            'The preferred May19/Aug29 pair is contextual supervision, not a global negative label for May19.',
            'Six source-bound pairs include different relation scopes and are not six exchangeable independent trading outcomes.',
            'Unknown and unbound observations are never counted as negatives.'])
    write('result.json', result)
    print(json.dumps({name: {k: row[k] for k in ('selected_count','retained_exact','rejected_exact','selected_unknown')}
        for name, row in evaluations.items()}, ensure_ascii=False))
    print(json.dumps({k: result[k] for k in ('frozen_origins','eligible_origins','changed_decision_records',
        'changed_selected_set','exact_pairs_total','exact_pairs_both_present','exact_pairs_both_selection_eligible')}, ensure_ascii=False))
    print(json.dumps(next(p for p in pairs if p['id'] == 'P107_MAY19'), ensure_ascii=False))


if __name__ == '__main__':
    main()
