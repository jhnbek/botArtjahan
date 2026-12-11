"""Read completed artifacts only; write this review directory only."""
from pathlib import Path
from datetime import datetime, timezone
from collections import Counter
import ast
import hashlib
import json
import math

HERE = Path(__file__).resolve().parent
STAGE = HERE.parent
TRAINING = STAGE.parent
ROOT = TRAINING.parents[3]
BASE = TRAINING / 'same_area_evidence_20261124'
DAY = 86_400_000
NEW_FIELD = 'chop_reinforcement_evidence'


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def binding(path):
    return {'path': path.relative_to(ROOT).as_posix(),
            'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}


def old_own(value):
    return {k: v for k, v in value.items() if k != NEW_FIELD}


def vector_functions(path):
    tree = ast.parse(path.read_text(encoding='utf-8'))
    tree.body = [n for n in tree.body if isinstance(n, ast.FunctionDef)
                 and n.name in ('evidence_vector', 'dominates')]
    namespace = {'isfinite': math.isfinite}
    exec(compile(tree, str(path), 'exec'), namespace)
    return namespace


candidate_files = ['engine/chop_reinforcement.py', 'engine/independent_strength.py',
                   'engine/own_evidence_preference.py']
changed = sorted(p.relative_to(STAGE / 'candidate').as_posix()
                 for p in (STAGE / 'candidate').rglob('*.py')
                 if not (BASE / 'candidate' / p.relative_to(STAGE / 'candidate')).exists()
                 or p.read_bytes() != (BASE / 'candidate' / p.relative_to(STAGE / 'candidate')).read_bytes())
sample = {'observed_closed_at_ms': 10, 'as_of_ms': 10,
          'foreign_automatic_context_used': False, 'foreign_reaction_attribution_used': False,
          'touch_entry_evidence': {'ordinary_contacts': [], 'LP_confirmations': [],
                                 'ordinary_contact_count': 3, 'LP_pattern_count': 1},
          'origin_strength_evidence': {'body_strength_score': 2., 'arrival_strength_score': 1.},
          'score': 8., 'confirmed_inflection': False, 'independent_held_limit_basis': None,
          'interaction_chopping': {'fraction': .2}, 'reaction_episodes': [{'best': {'quality': 2.}}]}
legacy = vector_functions(BASE / 'candidate/engine/own_evidence_preference.py')
current = vector_functions(STAGE / 'candidate/engine/own_evidence_preference.py')
left = legacy['evidence_vector'](sample, 10)
right = current['evidence_vector'](sample, 10)
zero = right['families'].pop('closed_close_wick_reinforcement')
checks = {'only_three_requested_python_files_changed': changed == sorted(candidate_files),
          'absent_field_is_legacy_vector_plus_zero': zero == 0 and left == right}
saved = {}
for filename in ['reinforcement_checks.json', 'preference_checks.json',
                 'clock_checks.json', 'chop_end_checks.json']:
    path = STAGE / filename
    data = read(path)
    saved[filename] = {**binding(path), 'checks': data['checks'],
                       'count': len(data['checks']), 'all_checks_passed': data['all_checks_passed']}
    checks['saved_' + filename] = data['all_checks_passed'] and all(data['checks'].values())

report = {
    'schema': 'independent_chop_reinforcement_code_and_outputs_review_v1',
    'recorded_utc': datetime.now(timezone.utc).isoformat(),
    'reviewer': 'representative_sources',
    'scope': 'Read-only review of frozen candidate and completed artifacts; no discovery/selection rerun.',
    'candidate_bindings': [binding(STAGE / 'candidate' / f) for f in candidate_files],
    'changed_python_files': changed,
    'source_review': binding(STAGE / 'source_review/report.json'),
    'source_conclusion': 'Existing-level protorgovka can reinforce while still chop. The closed close-wick route is supported as a bounded subset; no new ordinary/LP/held/reaction credit, new rebound requirement, or universal weight follows.',
    'code_findings': [],
    'code_checks': {
        'strict_prior_prefix': 'chop_reinforcement._prior_group receives bars[:i] and atrs[:i]. Pair and old reaction clocks include known_index; basis is strictly earlier than the event.',
        'no_new_reaction': 'Only the already confirmed ordinary-group reaction on the earlier prefix guards the route.',
        'symmetry': 'H/L use opposite signs for strict O/C side, their corresponding wick, and the existing symmetric piercing predicate.',
        'causal_distance': 'ATR is indexed by event; author_atr_at uses the preceding ten bars excluding the subject.',
        'no_double_credit': 'Only existing role=chop events qualify; ordinary/LP ledgers and strength_score are unchanged, and each (index,kind) is emitted once.',
        'legacy': 'Missing evidence field adds only a zero comparison family. Both legacy records preserve the earlier dominance result.',
        'rebase': 'Existing generic rebase_bar_indices handles index, all *_index keys and indices recursively; known_at_ms stays absolute.',
        'immutable_basis': 'The earliest proven basis is reused without subsequent mutation, preserving already closed facts.'},
    'saved_controls': saved,
    'checks': checks,
    'replays': {},
    'limitations': [
        'source_basis is an own-geometry clock, explicitly not a native-admission clock or foreign-certificate waiver.',
        'The ordinary-group plus prior-reaction guard is conservative coverage, not a mandatory author foundation law.',
        'The existing 0.08 ATR and 0.15 percent bands delimit this close-wick route; distant wicks and broader body consolidation are not declared worthless.',
        'A missing/false boolean means this route has no proven fact, not universal absence of protorgovka.',
        'The boolean direct-comparison family is an engineering hypothesis; these two replays cannot establish universal regression freedom.',
        'Discovery is frozen. Current historical PN guard frames are reused by the replay; this review does not claim fresh discovery or all-history coverage.',
        'Root documentation source_hashes are deliberately not validated while the parent is updating them.'],
}

market_path = TRAINING / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
market = read(market_path)['bars']
report['market_binding'] = binding(market_path)

for date in ['current', '2026-01-14']:
    folder = STAGE / 'replays' / date
    path = folder / 'report.json'
    if not path.exists():
        report['replays'][date] = {'status': 'pending_completed_report'}
        continue
    producer = read(path)
    audit = read(folder / 'selection_audit.json')
    old = read(BASE / 'replays' / date / 'selection_audit.json')
    config = read(TRAINING / 'author_88560_group_20261124/prefixes' / date / 'selection_params.json')
    offset = config['working_offset']
    old_by = {(x['price'], x['bsu_time']): x for x in old}
    new_by = {(x['price'], x['bsu_time']): x for x in audit}
    prior_kept = {key for key, x in old_by.items() if x['decision'] == 'kept'}
    next_kept = {key for key, x in new_by.items() if x['decision'] == 'kept'}
    errors, inherited_changes, changed_rows, decisions, reinforced = [], [], [], [], []
    direct_comparisons = []
    facts_total, kind_counts, date_counts = 0, Counter(), Counter()
    target = None

    def check(condition, tag, price, index=None):
        if not condition:
            errors.append({'check': tag, 'price': price, 'index': index})

    for key, row in new_by.items():
        previous = old_by[key]
        own = row['independent_strength']
        if old_own(own) != old_own(previous['independent_strength']):
            inherited_changes.append(key)
        fields = sorted(k for k in set(row) | set(previous) if row.get(k) != previous.get(k))
        if fields:
            changed_rows.append({'identity': key, 'fields': fields})
        if (row['decision'], row['reasons']) != (previous['decision'], previous['reasons']):
            decisions.append({'identity': key, 'before': previous['decision'], 'after': row['decision'],
                              'old_reasons': previous['reasons'], 'new_reasons': row['reasons']})
        comparison = row.get('own_evidence_representative_comparison')
        if comparison:
            baseline_comparison = previous.get('own_evidence_representative_comparison')
            cleaned = json.loads(json.dumps(comparison))
            bits = {}
            for side, price_key in [('preferred_evidence', 'preferred_price'), ('other_evidence', 'displaced_price')]:
                bit = cleaned[side]['families'].pop('closed_close_wick_reinforcement')
                bits[side] = bit
                other = next(x for x in audit if x['price'] == comparison[price_key])
                check(bit == int(bool(other['independent_strength'][NEW_FIELD]['facts'])),
                      'comparison_boolean_matches_profile_facts', row['price'])
            check(cleaned == baseline_comparison, 'direct_comparison_only_adds_boolean', row['price'])
            direct_comparisons.append({'preferred_price': comparison['preferred_price'],
                                       'displaced_price': comparison['displaced_price'],
                                       'reinforcement_bits': bits,
                                       'previous_comparison_unchanged_after_new_boolean_removed': cleaned == baseline_comparison})
        proof = own[NEW_FIELD]
        facts = proof['facts']
        cutoff = own['as_of_ms']
        check(proof['has_closed_close_wick_reinforcement'] == bool(facts), 'boolean_matches_facts', row['price'])
        check(proof['numeric_ranking_weight'] is None and not proof['entry_authorized'], 'no_score_or_entry', row['price'])
        if facts:
            reinforced.append({'price': row['price'], 'bsu_time': row['bsu_time'],
                               'decision': row['decision'], 'fact_count': len(facts)})
        seen = set()
        ordinary = own['touch_entry_evidence']['ordinary_contacts']
        lps = own['touch_entry_evidence']['LP_confirmations']
        events = own['profile']['events']
        for fact in facts:
            facts_total += 1
            i, known, kind = fact['index'], fact['known_index'], fact['kind']
            basis = fact['source_basis']
            bar = market[i]
            stamp = datetime.fromtimestamp(bar['open_time_ms'] / 1000, timezone.utc).isoformat()
            kind_counts[kind] += 1
            date_counts[stamp[:10]] += 1
            check((i, kind) not in seen, 'unique_fact_identity', row['price'], i)
            seen.add((i, kind))
            check(offset <= i <= known < producer['closed_D1'], 'rebased_fact_index_range', row['price'], i)
            check(fact['time'] == stamp and fact['indices'] == [i], 'rebased_event_time_and_indices', row['price'], i)
            check(fact['known_at_ms'] == market[known]['open_time_ms'] + DAY <= cutoff, 'closed_fact_clock', row['price'], i)
            check(offset <= basis['known_index'] < i, 'strict_prior_basis_index', row['price'], i)
            check(basis['known_at_ms'] == market[basis['known_index']]['open_time_ms'] + DAY,
                  'rebased_basis_clock', row['price'], i)
            check(basis['known_at_ms'] <= basis['prefix_closed_at_ms'] <= bar['open_time_ms'],
                  'prior_prefix_closed_before_event', row['price'], i)
            basis_indices = basis['indices'] + [basis['origin_index'], basis['reaction_index'], basis['reaction_confirmation_index']]
            check(all(offset <= x <= basis['known_index'] for x in basis_indices), 'rebased_basis_indices', row['price'], i)
            check(basis['native_admission_clock'] is False, 'not_native_admission_clock', row['price'], i)
            match = [e for e in events if (e['index'], e['kind']) == (i, kind)]
            check(len(match) == 1 and match[0]['role'] == 'chop' and match[0]['known_index'] == known,
                  'producer_role_and_clock_preserved', row['price'], i)
            sign = 1 if kind == 'H' else -1
            wick = bar['high'] if kind == 'H' else bar['low']
            check(sign * (bar['open'] - row['price']) < 0 and sign * (bar['close'] - row['price']) < 0
                  and sign * (wick - row['price']) > 0 and fact['wick_price'] == wick,
                  'strict_same_side_body_and_actual_wick', row['price'], i)
            check(all(not fact[k] for k in ['ordinary_contact', 'LP_pattern', 'reaction_credit', 'entry_authorized', 'ends_chop']),
                  'no_other_credit_or_chop_end', row['price'], i)
            check(not any(e['kind'] == kind and i in e['indices'] for e in ordinary + lps),
                  'not_in_ordinary_or_LP_ledger', row['price'], i)
        if row['price'] == 88560.1:
            target = {'decision': row['decision'], 'all_reinforcement_facts': facts,
                      'ordinary_count': own['touch_entry_evidence']['ordinary_contact_count'],
                      'LP_count': own['touch_entry_evidence']['LP_pattern_count'],
                      'named_January_fact_count': sum(f['index'] in (457, 458) for f in facts),
                      'legacy_own_unchanged': old_own(own) == old_own(previous['independent_strength'])}

    replay_checks = {'producer_checks_passed': producer['all_checks_passed'],
                     'three_frozen_code_hashes_match_producer': all(producer['source_hashes'].get(x['path']) == x['sha256'] for x in report['candidate_bindings']),
                     'same_candidate_identities': set(old_by) == set(new_by),
                     'all_legacy_own_fields_unchanged': not inherited_changes,
                     'all_fact_identity_clock_rebase_role_checks_passed': not errors,
                     'Jan22_23_expected_fact_count': target is not None and target['named_January_fact_count'] == (2 if date == 'current' else 0)}
    report['checks']['replay_' + date] = all(replay_checks.values())
    report['replays'][date] = {
        'status': 'completed_reviewed', 'bindings': [binding(folder / x) for x in ['report.json', 'selection_audit.json', 'selected_levels.json']],
        'closed_D1': producer['closed_D1'], 'working_offset': offset, 'candidate_count': len(audit),
        'selection_changes': {'before': len(prior_kept), 'after': len(next_kept),
                              'added': sorted(next_kept - prior_kept), 'removed': sorted(prior_kept - next_kept),
                              'decision_or_reason_changes': decisions, 'changed_rows': changed_rows,
                              'actual_direct_comparisons': direct_comparisons},
        'reinforcement_aggregates': {'profiles': len(reinforced), 'kept_profiles': sum(x['decision'] == 'kept' for x in reinforced),
                                     'facts': facts_total, 'kinds': dict(kind_counts), 'fact_dates': dict(sorted(date_counts.items())),
                                     'profiles_detail': reinforced},
        'checks': replay_checks, 'fact_check_errors': errors, 'legacy_own_changes': inherited_changes,
        'target_88560': target,
    }

report['outputs_complete'] = all(v['status'] == 'completed_reviewed' for v in report['replays'].values())
report['all_checks_passed'] = all(report['checks'].values())
report['verdict'] = ('accept_for_bounded_scope' if report['outputs_complete'] and report['all_checks_passed']
                     else 'pending_outputs' if not report['outputs_complete'] else 'investigate_failed_checks')
(HERE / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(json.dumps({'verdict': report['verdict'], 'checks': report['checks'],
                  'outputs': {k: v['status'] for k, v in report['replays'].items()}}, ensure_ascii=False))
