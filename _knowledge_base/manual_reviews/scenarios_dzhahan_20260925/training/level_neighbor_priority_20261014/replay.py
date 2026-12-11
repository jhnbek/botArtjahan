"""Frozen selection-stage replay; no author labels are supplied to ranking.

One predeclared ablation moves existing profile strength before precise mirror.
It neither learns weights nor changes foundation admission, LP, ATR or spacing.
This is an in-sample diagnostic, never a blind validation or runtime promotion.
"""
from collections import Counter
from copy import deepcopy
from pathlib import Path
import hashlib
import importlib
import json
import math
import sys

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
BASE = T / 'level_chop_context_20261014'
sys.path[:0] = [str(BASE), str(ROOT)]
geometry = importlib.import_module('candidate.engine.level_structure')


def read(path):
    return json.loads(path.read_text('utf8'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(name, value):
    path = OUT / name
    assert not path.exists(), path
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2,
                               allow_nan=False) + '\n', 'utf8')


def strength_before_mirror(profile):
    key = geometry.profile_priority(profile)
    # Exact-price, round-origin and held-limit priorities stay unchanged.
    # There is no fitted coefficient or newly inferred author threshold.
    assert len(key) == 10
    return key[:5] + (key[7],) + key[5:7] + key[8:]


def select(profiles, records, key):
    eligible = [p for p in profiles if p in records and (
        records[p]['decision'] == 'kept' or records[p]['reasons'] in
        [['same_area_qualified_origin'], ['too_close_to_stronger_level']])]
    representatives = []
    result = {}
    params = geometry.StructureParams()
    for price in sorted(eligible, key=lambda price: key(profiles[price])):
        winner = next((old for old in representatives if geometry.same_price_zone(
            profiles[price], profiles[old], params)), None)
        if winner is None:
            representatives.append(price)
        else:
            result[price] = dict(decision='rejected',
                reasons=['same_area_qualified_origin'], representative_price=winner)
    # Exact original downstream sorting and strict spacing boundary.
    kept = []
    for price in sorted(representatives, key=lambda price: (
            -records[price]['strength_score'], records[price]['bsu_index'], price)):
        conflict = None
        fraction = records[price]['min_distance_percent'] / 100
        for other in kept:
            gap = (max(price, other) - min(price, other)) / min(price, other)
            if gap < fraction and not math.isclose(gap, fraction, rel_tol=1e-12, abs_tol=1e-15):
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


def main():
    sources = [BASE / 'candidate_experiment/snapshot.json',
               BASE / 'candidate_experiment/preselection.json',
               T / 'level_origin_learning_20261014/label_eligibility.json',
               T / 'level_origin_learning_20261014/source_preferences.json']
    snapshot, candidates, labels, preferences = map(read, sources)
    profiles = {r['price']: r['structure'] for r in candidates if r['structure']}
    records = {r['price']: r for r in snapshot['selection_audit']}
    baseline = select(profiles, records, geometry.profile_priority)
    for price, replayed in baseline.items():
        assert all(records[price].get(k) == v for k, v in replayed.items()), (price, replayed)
    changed = select(profiles, records, strength_before_mirror)
    components = ['exact_price_contacts', 'round_origin', 'clean_limit_group',
                  'limit_group_size', 'limit_group_age', 'precise_mirror',
                  'mirror_known_date', 'profile_strength', 'origin_age', 'price']
    trace = []
    for price, record in records.items():
        if record['reasons'] != ['same_area_qualified_origin']:
            continue
        other = record['representative_price']
        own_key, other_key = map(geometry.profile_priority, (profiles[price], profiles[other]))
        decisive = next(i for i, (a, b) in enumerate(zip(own_key, other_key)) if a != b)
        assert other_key < own_key
        trace.append(dict(price=price, origin=record['bsu_time'], winner=other,
            winner_origin=records[other]['bsu_time'], decisive=components[decisive],
            own_profile_strength=profiles[price]['strength_score'],
            winner_profile_strength=profiles[other]['strength_score'],
            own_working_strength=record['strength_score'],
            winner_working_strength=records[other]['strength_score'],
            own_precise_mirror=profiles[price].get('precise_mirror'),
            winner_precise_mirror=profiles[other].get('precise_mirror'),
            ablation=changed[price]))
    write('suppression_trace.json', trace)

    facts = labels['facts']
    results = {}
    for name, decisions in [('baseline', baseline), ('strength_before_mirror', changed)]:
        selected = {p for p, r in decisions.items() if r['decision'] == 'kept'}
        hits = {0: [], 1: []}
        known = set()
        for fact in facts:
            identity = fact['identity']
            price = float(identity['wick_price'])
            if price not in records or records[price]['bsu_time'][:10] != identity['origin_date']:
                continue
            known.add(price)
            if price in selected:
                hits[int(fact['label'])].append(dict(id=fact['id'], identity=identity,
                    source_record_ids=fact['source_record_ids']))
        results[name] = dict(selected_count=len(selected),
            retained_exact=len(hits[1]), rejected_exact=len(hits[0]),
            selected_unknown=len(selected-known), retained=hits[1], rejected=hits[0])
    changed_rows = [dict(price=p, origin=records[p]['bsu_time'],
        before=baseline[p], after=changed[p]) for p in records if baseline[p] != changed[p]]
    write('ablation_decisions.json', {str(p): r for p, r in changed.items()})

    primary = []
    for key, context in preferences['primary_contexts'].items():
        path = ROOT / context['path']
        assert sha(path) == context['sha256']
        excerpt = '\n'.join(path.read_text('utf8').splitlines()[
            context['line_start']-1:context['line_end']])
        primary.append(dict(id=key, **context, verified_current_excerpt=excerpt))
    write('primary_contexts.json', primary)
    exact_preferences = []
    for pair in preferences['preferences']:
        if not pair['exact_origin_learning_eligible']:
            continue
        members = {}
        for side in ['preferred', 'disfavored']:
            member = pair[side]
            price = member['reference_price']
            date = member['observed_OHLC_identity']['bar_open_UTC'][:10]
            matched = price in records and records[price]['bsu_time'][:10] == date
            members[side] = dict(price=price, date=date, exact_binding_present=matched,
                baseline=baseline[price] if matched else None,
                ablation=changed[price] if matched else None)
        exact_preferences.append(dict(id=pair['id'], scope=pair['relation_scope'],
            constraints=pair['constraints'], members=members,
            author_source_ids=pair['author_source_ids']))
    write('exact_preferences.json', exact_preferences)
    result = dict(schema='BTC_neighbor_priority_ablation_v1',
        frozen_origin_count=len(records), baseline_replay_exact=True,
        decisive_counts=dict(Counter(r['decisive'] for r in trace)),
        results=results, changes=changed_rows, price_specific_rules=False,
        author_labels_used_at_inference=False, thresholds_fitted=False,
        foundations_LP_ATR_spacing_unchanged=True, production_promoted=False,
        in_sample_diagnostic_only=True, unknown_origins_are_not_negatives=True,
        source_sha256={p.relative_to(ROOT).as_posix():sha(p) for p in sources},
        code_sha256={p.relative_to(ROOT).as_posix():sha(p) for p in
                     [Path(__file__), Path(geometry.__file__)]})
    write('summary.json', result)
    print(json.dumps({k: v for k, v in result.items() if k in
        ['frozen_origin_count', 'baseline_replay_exact', 'decisive_counts']}, ensure_ascii=False))
    print(json.dumps({k:{f:v[f] for f in ['selected_count','retained_exact','rejected_exact']}
                      for k,v in results.items()}, ensure_ascii=False))


if __name__ == '__main__':
    main()
