"""Evaluate preserved manual areas, independently of the narrower v38 checks.

This is source-bound evaluation data, never a discovery input. A rounded area
does not require the exact drawing coordinate or an unassigned unique BSU.
Reviewed source-to-native mappings may establish coverage. Proximity alone,
mere raw existence and a successful older evaluator cannot establish it.
Current snapshots have no separate formation catalogue, so this version checks
their working output. Author area coverage must NOT be read as a requirement
to allow an entry now. A future separate catalogue needs its own reviewed map.
"""
import argparse
from pathlib import Path
from common import OUT, BASE, ROOT, PREFERENCES, read, save, sha, rel, assert_bindings

WITHDRAWN = {'working_selection_withdrawn', 'mandatory_author_target_superseded'}
REPRESENTED = 'represented_by_source_named_origin_or_group'


def evaluate(source, snapshot):
    audit = snapshot['selection_audit']
    inventory = source['historical_manual_rows']
    assert len(inventory) == 19 and len({r['id'] for r in inventory}) == 19
    rows = []
    for original in inventory:
        status = original['current_status']
        row = dict(id=original['id'], author_area_approx=original['price'],
                   source_event_id=original['source_event_id'], source_status=status,
                   exact_drawing_coordinate_required=False,
                   new_unique_author_BSU_assigned=False)
        if status in WITHDRAWN:
            row.update(required=False, covered=None, status='superseded_requirement',
                       source=original['source'], reason=original['reason'])
        elif status == REPRESENTED:
            # The mapping was reviewed against named source bars/groups. Do not
            # substitute a nearby number or silently reuse it for another BSU.
            matches = [r for r in audit if r['price'] == original['native_quote']
                       and r['bsu_time'] == original['native_origin_time']]
            covered = len(matches) == 1 and matches[0]['decision'] == 'kept'
            row.update(required=True, covered=covered,
                       status='source_group_represented' if covered else 'source_mapping_not_selected',
                       reviewed_quote=original['native_quote'],
                       reviewed_origin_time=original['native_origin_time'],
                       mapping_basis=original['mapping_basis'],
                       observed_decision=matches[0]['decision'] if len(matches) == 1 else None)
        else:
            # A new candidate needs a source/geometry mapping review. In
            # particular an author's accepted area is not a new exact label at
            # its closest wick, nor an instruction to bypass working filters.
            row.update(required=True, covered=False, status='source_group_mapping_and_selection_pending',
                       reason='Accepted historical area lacks a verified selected group mapping.')
        rows.append(row)
    required = [r for r in rows if r['required']]
    missing = [r['id'] for r in required if not r['covered']]
    return dict(schema='source_bound_historical_manual_area_coverage_v1',
                evaluation_valid=True, historical_area_count=len(rows),
                current_required_area_count=len(required),
                represented_area_count=sum(bool(r['covered']) for r in required),
                superseded_area_count=len(rows)-len(required),
                missing_area_ids=missing, all_author_areas_covered=not missing, rows=rows,
                evaluated_output='existing_working_selection_no_separate_formation_catalogue',
                author_area_acceptance_requires_immediate_entry_eligibility=False,
                future_catalogue_may_cover_area_separately_from_entry=True,
                validates_all_other_rejection_records=False,
                validates_trade_entry_or_profitability=False,
                uses_manual_prices_in_discovery=False,
                unreviewed_nearby_price_cannot_complete_coverage=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--snapshot', type=Path, default=BASE/'result/snapshot.json')
    parser.add_argument('--output', type=Path, default=OUT/'historical_coverage.json')
    args = parser.parse_args()
    source_path = OUT/'source_review/report.json'
    source = read(source_path)
    assert source['all_checks_passed']
    assert_bindings(source['source_hashes'])
    report = evaluate(source, read(args.snapshot))
    report.update(source_review=rel(source_path), evaluated_snapshot=rel(args.snapshot.resolve()),
                  author_preference_version=rel(PREFERENCES),
                  source_hashes={rel(p.resolve()):sha(p) for p in
                      [source_path, args.snapshot, PREFERENCES, Path(__file__), OUT/'common.py']})
    save(args.output, report)
    print({'evaluation_valid': True, 'covered': report['represented_area_count'],
           'required': report['current_required_area_count'], 'missing': report['missing_area_ids']})
    return 0 if report['all_author_areas_covered'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
