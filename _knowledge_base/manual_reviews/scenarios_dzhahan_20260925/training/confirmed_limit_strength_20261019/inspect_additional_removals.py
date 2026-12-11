"""Record collateral removals separately from confirmed author negatives."""
from prepare_context import OUT, ROOT, BASE, read, write, sha
import json
from pathlib import Path


def main():
    experiment = read(OUT / 'experiment_combined.json')
    snapshot = read(BASE / 'result/snapshot.json')
    raw = read(BASE / 'result/preselection.json')
    journal = ROOT / '_knowledge_base/user_level_feedback.jsonl'
    feedback = [(i, json.loads(line)) for i, line in enumerate(
        journal.read_text(encoding='utf-8-sig').splitlines(), 1) if line.strip()]
    records = []
    for price in experiment['selected_removed']:
        if price in (83774.3, 86099.):
            continue  # Current Apr6 answer and prior unanswered Apr13 are tracked separately.
        before = next(r for r in snapshot['selection_audit'] if r['price'] == price)
        profile = next(r for r in raw if r['price'] == price)
        identity = dict(price=price, date_UTC=before['bsu_time'][:10],
                        kind=profile['structure']['kind'])
        matches = []
        for line, record in feedback:
            if record.get('symbol') != 'BTCUSDT' or record.get('price') != price:
                continue
            origin = record.get('structure', {})
            exact = (origin.get('bsu_time', '')[:10] == identity['date_UTC']
                     and origin.get('kind') == identity['kind'])
            matches.append(dict(line=line, exact_origin_match=exact, action=record.get('action'),
                                note=record.get('note'), reason_labels=record.get('reason_labels'),
                                source_origin_date=origin.get('bsu_time'), source_kind=origin.get('kind')))
        diagnostic = experiment['full_diagnostics_local_indices'][str(float(price))]
        context = []
        for item in diagnostic['matching_full_context']:
            event = item['source']
            context.append(dict(role=event['role'], date_UTC=event['time'][:10],
                kind=event['kind'], parent_price=event['origin_price'],
                parent_date_UTC=event['origin_time'][:10], parent_index_local=event['origin_index'],
                parent_known_at_ms=event['origin_known_at_ms'], endpoints_local=item['endpoints']))
        confirmed = any(m['exact_origin_match'] and m['action'] == 'hide_robot_level' for m in matches)
        records.append(dict(identity=identity, baseline_strength=before['strength_score'],
            status='previous_exact_author_rejection_found' if confirmed else 'unresolved_in_scanned_direct_feedback',
            direct_feedback_matches=matches, experiment_historical_context=context,
            author_negative_label_created=False))
    checks = dict(six_collateral_removals=len(records) == 6,
        exact_95700_rejection_found=any(r['identity']['price'] == 95700.1 and
            r['status'] == 'previous_exact_author_rejection_found' for r in records),
        five_not_labeled_negative=sum(r['status'] == 'unresolved_in_scanned_direct_feedback' for r in records) == 5,
        historical_parents_before_window=all(c['parent_index_local'] < 0
            for r in records for c in r['experiment_historical_context']))
    assert all(checks.values())
    paths = [OUT / 'experiment_combined.json', BASE / 'result/snapshot.json',
             BASE / 'result/preselection.json', journal, Path(__file__)]
    write('additional_removals.json', dict(schema='collateral_selection_scope_v1', checks=checks,
        all_checks_passed=True, records=records, new_author_labels_created=False,
        scope='Exact top-level BTC price/date/wick in all 246 direct journal records. This is not an exhaustive search of every historical author document.',
        source_hashes={Path(p).relative_to(ROOT).as_posix():sha(Path(p)) for p in paths}))
    print({'confirmed_prior_rejection': 1, 'unresolved_in_direct_journal': 5, 'checks': len(checks)})


if __name__ == '__main__':
    main()
