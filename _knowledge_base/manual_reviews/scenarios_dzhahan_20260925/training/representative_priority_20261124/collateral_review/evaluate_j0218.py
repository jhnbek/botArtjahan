"""Audit the saved J0218 group by dated source wicks, never by price radius.

This is a source regression check, not a runtime filter or a permanent negative
label. A changed ordinary signature is reported as unresolved, not blacklisted.
"""
import argparse
import hashlib
import json
from pathlib import Path


ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'AGENTS.md').is_file())
TRAINING = ROOT / '_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training'
JOURNAL = ROOT / '_knowledge_base/user_level_feedback.jsonl'
MARKET = TRAINING / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
BENCHMARK = TRAINING / 'level_revision_20261013/history/benchmark.json'


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def signature(event):
    return (event['time'][:10], event['kind'], event['price'])


def evaluate(audit_path):
    source = json.loads(JOURNAL.read_text(encoding='utf-8-sig').splitlines()[217])
    assert source['action'] == 'hide_robot_level'
    assert source['review_mode'] == 'manual_candidates'
    benchmark = next(r for r in read(BENCHMARK)['records'] if r['id'] == 'LEVEL-J0218')
    assert benchmark['kind'] == 'negative_robot_origin'
    assert benchmark['scope'] == 'line_origin' and not benchmark['superseded_by']
    source_core = {signature(m) for m in source['chart_markers']}
    source_origin = (source['bsu']['time'][:10], 'L', source['price'])
    bars = read(MARKET)['bars']
    market_identity = {}
    for index, bar in enumerate(bars):
        for kind, wick in [('H', 'high'), ('L', 'low')]:
            market_identity[(index, kind)] = (bar['open_time'][:10], kind, bar[wick])
    assert all(any(value == key for value in market_identity.values()) for key in source_core)
    audit = read(audit_path)
    matches, changed = [], []
    for row in audit:
        profile = row.get('independent_strength', {}).get('profile')
        if not profile:
            raise ValueError('Every audited row must retain its independent own profile')
        ordinary = {signature(e) for e in profile['events']
                    if e.get('confirms_level') and not e.get('entry_context_only')
                    and e.get('role') in ('touch', 'near_touch')}
        origin = (row['bsu_time'][:10], profile['kind'], row['price'])
        pair = profile.get('precise_mirror', {}).get('indices', []) if profile.get('precise_mirror') else []
        mirror = []
        for index in pair:
            candidates = [signature(e) for e in profile['events']
                          if e['index'] == index and signature(e) in source_core
                          and e.get('confirms_level') and not e.get('entry_context_only')]
            mirror.extend(candidates)
        same_core = ordinary == source_core
        source_mirror = len(pair) == 2 and len(mirror) == 2 and {m[1] for m in mirror} == {'H', 'L'}
        exact_origin = origin == source_origin
        same_reviewed_group = origin in source_core and source_origin in ordinary and same_core and source_mirror
        item = {
            'identity': origin, 'decision': row['decision'], 'reasons': row['reasons'],
            'own_score': row['strength_score'],
            'native_score': row.get('native_admission_strength_score'),
            'representative_price': row.get('representative_price'),
            'exact_source_origin': exact_origin,
            'ordinary_core_equals_all_saved_source_markers': same_core,
            'dated_source_mirror': mirror,
            'mirror_uses_source_core': source_mirror,
            'new_ordinary_wicks': sorted(ordinary - source_core),
            'missing_source_wicks': sorted(source_core - ordinary),
            'group_identity_proved': same_reviewed_group,
        }
        if exact_origin or same_reviewed_group:
            matches.append(item)
        elif origin in source_core and source_origin in ordinary:
            changed.append(item)
    conflicts = [r for r in matches if r['decision'] == 'kept']
    return {
        'schema': 'J0218_exact_dated_source_core_regression_v1',
        'audit_path': str(audit_path.relative_to(ROOT)).replace('\\', '/'),
        'audited_count': len(audit), 'status': 'FAIL' if conflicts else 'PASS',
        'source': {'journal_line': 218, 'scope': benchmark['scope'],
                   'kind': benchmark['kind'], 'superseded_by': benchmark['superseded_by'],
                   'note': source['note'], 'review_mode': source['review_mode'],
                   'origin': source_origin, 'dated_ordinary_core': sorted(source_core)},
        'matched_rows': matches, 'selected_conflicts': conflicts,
        'changed_core_rows_not_automatically_rejected': changed,
        'contract': {
            'exact_date_wick_price_match': True, 'price_radius_used': False,
            'dates_or_prices_used_as_detector_filter': False,
            'applied_to_all_audit_rows': True,
            'different_future_formations_automatically_rejected': False,
            'new_author_negative_labels_created': False,
            'scope': 'Saved current corpus with unchanged source ordinary group; not all historical times',
        },
        'source_hashes': {str(p.relative_to(ROOT)).replace('\\', '/'): hashlib.sha256(p.read_bytes()).hexdigest()
                          for p in [JOURNAL, MARKET, BENCHMARK, audit_path, Path(__file__)]},
    }


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--audit', required=True)
    parser.add_argument('--out', required=True)
    args = parser.parse_args()
    result = evaluate((ROOT / args.audit).resolve())
    output = (ROOT / args.out).resolve()
    allowed = Path(__file__).resolve().parent
    if output.parent != allowed:
        raise ValueError('Only this new audit directory may receive output')
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'status': result['status'], 'rows': result['audited_count'],
                      'conflicting_prices': [r['identity'][2] for r in result['selected_conflicts']],
                      'out': str(output)}, ensure_ascii=False))
