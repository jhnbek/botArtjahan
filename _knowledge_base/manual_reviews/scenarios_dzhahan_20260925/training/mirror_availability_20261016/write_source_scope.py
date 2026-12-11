"""Bind the narrow later-confirmation interpretation to primary passages."""
from prepare import ROOT, ROLES, OUT, read, write, sha


def main():
    sources = [
        ('5acffb0221301ca34485e8864a41661db8fda1964de2e242c9d72e5f691b0515', 1, 93, 99),
        ('59bd9099ece6a803e2f1460c815f6c98c1efb10611fa54e0dbfb7dd89a368ed4', 2, 275, 287),
        ('c61484c519b74cfad7c64cf72cbb222abf04b08471e1d585495271b6ac5af9e1', 1, 557, 563),
        ('70ed711006c5d8f5a994be9450227b5e47ba37417760d0a24e7be5c841b35777', 1, 599, 633),
    ]
    bindings = []
    for lecture, unit, start, end in sources:
        path = ROOT/f'knowledge/catalog/lectures/{lecture}/source_unit-{unit:04d}.md'
        bindings.append(dict(path=path.relative_to(ROOT).as_posix(), sha256=sha(path),
            lines=[start, end], exact_context='\n'.join(path.read_text(encoding='utf-8').splitlines()[start-1:end])))
    write('engineering/former_LP1_source_scope.json', dict(
        primary_passages=bindings,
        primary_meaning='A false-breakout wick cannot establish a line by itself; a subsequent new confirming touch may later support a line at that wick.',
        engineering_scope=[
            'Observation only: typed historical association attached after native discovery and selection.',
            'Actual supplied full-PN-ledger LP1, verified retained parent and exact OHLC/time identity.',
            'One participating bar; actual event known at that old bar close, strictly before later origin.',
            'Foreign parent line outside the unchanged own contact zone.',
            'Later independently admitted native own inflection with separately validated ordinary departure.',
            'Opposite-side wick/body geometry and existing precision/overlap/separation parameters.',
            'Manual/orphan exclusions, own-zone conflicts, LP2 and future/circular evidence still refuse.',
            'Known time is current supplied closed cutoff; constituent confirmation does not claim earliest candidate availability.'
        ],
        engineering_not_author_quote='The primary passages authorize later confirmation. Restricting this consumer to proved native origins and full-provenance LP1 is a conservative research implementation, not a newly attributed universal author rule.',
        unchanged=['0.03_percent_piercing', 'ordinary_contact', 'LP_geometry_and_entry_role',
            'native_PN_graph', 'native_admission', 'geometry', 'strength', 'selection', 'author_labels'],
        later_author_limits='Positive LP strength remains prohibited. The old LP event is retained and contributes zero; the new evidence is an independently admitted later native ordinary foundation.',
        actual_full_event_gap='before_full_event_coverage contains superseded outputs that omitted an actual full-PN endpoint LP; those are not final current results.',
        strict_guard_diagnostic='engineering/strict_full_event_observation.json records the intermediate blanket-LP refusal before the primary later-confirmation permission was applied.',
        author_positive_binding=dict(path=(ROLES/'role_supervision.json').relative_to(ROOT).as_posix(),
            sha256=sha(ROLES/'role_supervision.json')),
        source_prices_dates_used_by_detector=False, active_model_changed=False))


if __name__ == '__main__':
    main()
