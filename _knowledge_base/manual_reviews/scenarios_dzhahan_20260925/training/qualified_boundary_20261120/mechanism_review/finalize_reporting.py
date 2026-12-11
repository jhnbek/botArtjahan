"""Finalize bounded trial reporting from saved evidence; never rerun discovery."""
import hashlib
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p / 'AGENTS.md').exists())


def read(path):
    return json.loads(path.read_text(encoding='utf8'))


def main():
    report = read(OUT / 'report.json')
    held = read(OUT / 'held_controls.json')
    evidence = read(OUT / 'consumer_evidence.json')
    consumers = evidence['consumers']
    report.pop('scoped_acceptance_checks', None)
    report.pop('all_scoped_acceptance_checks_passed', None)
    report['collateral_diagnostics'] = {
        str(r['price']): dict(
            has_remaining_native_reaction=bool(r['after']),
            episodes_unchanged=r['episodes_unchanged'],
            before_contact_indices=[x['best']['index'] for x in r['before']],
            after_contact_indices=[x['best']['index'] for x in r['after']])
        for r in consumers if r['price'] != 83774.3}
    report['collateral_scope'] = (
        'Diagnostic changes, not author labels. Native scores are not assumed correct. '
        '67307.3/74900 are exact native controls without inferred author origin labels; '
        '90025 is not a current mandatory positive. The author-confirmed Sep18 ordinary '
        'contact at117896.7 remains ordinary, while its strength episode disappears '
        'and needs causal review.')
    report['limitations'][0] = (
        'Full701 was not run: this bounded trial is not accepted for promotion; '
        'changed reactions require causal review before another full replay.')
    report['held_route_controls'] = held
    report['checks'].update({'held_route_' + k: v for k, v in held['checks'].items()})
    report['all_checks_passed'] = all(report['checks'].values())
    report['technical_check_count'] = len(report['checks'])
    report['trial_outcome'] = 'bounded_hypothesis_insufficient_not_promoted'
    report['candidate_acceptable_for_promotion'] = False
    report['full701_run'] = False
    report['affected_collateral_subjects'] = [
        r['price'] for r in consumers if r['price'] != 83774.3 and not r['episodes_unchanged']]
    report['boundary_choices'] = []
    seen = set()
    for path in evidence['attribution']['applied_paths']:
        key = (path['subject_price'], path['contact_index'])
        if key in seen:
            continue
        seen.add(key)
        b = path['boundary']
        report['boundary_choices'].append(dict(
            subject_price=key[0], contact_index=key[1], boundary_price=b['price'],
            boundary_origin_index=b['origin_index'], known_index=b['known_index'],
            currently_chopped=b['currently_chopped'],
            qualification=b['native_boundary_qualification']['evidence']))
    report['not_promoted_reason'] = (
        'The exact guarded native foundation screen fixes the April credit and refuses '
        'the simple116998 mirror, but alternative boundaries still remove strength '
        'episodes. In particular116288.2 derives its qualification from the pre-existing '
        'Aug10-13 clean-hold reaction, which coincides with a closed body cross of the '
        'already-known117896.7 PN boundary. This demonstrates unresolved causal '
        'independence; it does not establish that all old reactions must be preserved.')
    report['reporting_correction'] = (
        'The initial first_pass_report is preserved. Its bool(after) scoped acceptance '
        'fields were exploratory diagnostics, not source-bound author requirements. '
        'This final report separates technical correctness from unresolved trial validity.')
    for filename in (
        'verify.py', 'held_controls.py', 'held_controls.json', 'guarded_frames.json',
        'consumer_evidence.json', 'contrast_evidence.json', 'first_pass_report.json',
        'first_pass_consumer_evidence.json', 'first_pass_boundary_qualification.py',
        'finalize_reporting.py',
    ):
        path = OUT / filename
        report['source_hashes'][path.relative_to(ROOT).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    mismatches = [name for name, sha in report['source_hashes'].items()
                  if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != sha]
    if mismatches:
        raise RuntimeError('Source changes: ' + repr(mismatches))
    (OUT / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    print(json.dumps(dict(all_checks_passed=report['all_checks_passed'],
                         checks=report['technical_check_count'],
                         affected=report['affected_collateral_subjects'],
                         trial_outcome=report['trial_outcome'],
                         report_sha256=hashlib.sha256((OUT / 'report.json').read_bytes()).hexdigest())))
    return 0 if report['all_checks_passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
