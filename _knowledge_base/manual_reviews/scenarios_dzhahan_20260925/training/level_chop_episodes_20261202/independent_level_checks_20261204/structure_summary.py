"""Compare the two independent structural trials to the same frozen native decision."""
from collections import Counter, defaultdict
from levels import HERE, OLD, get_frame, read, save
from panels import chart_bands


def main():
    plans = {p: read(folder / filename) for p, folder, filename in (
        ('original_203', OLD, 'combined_plan.json'), ('additional_201', HERE, 'plan.json'))}
    clocks, assignments = {}, defaultdict(list)
    for panel, plan in plans.items():
        for job in plan['jobs']:
            clocks[job['key']] = (panel, job)
        for row in plan['assignments']:
            assignments[row['key']].append(row)
    structural = read(HERE / 'structure_plan.json')['runs']
    group_keys = [job['key'] for job in read(HERE / 'group_plan.json')['jobs']]
    result = {}
    for folder, keys in [('structure', [r['job']['key'] for r in structural]), ('groups', group_keys)]:
        records, labelled, unique_proofs, price_changes = [], [], set(), []
        counts = Counter()
        matches = defaultdict(Counter)
        for key in keys:
            path = HERE / folder / (key + '.json')
            data = read(path)
            before, after = (set(data[k]) for k in ('baseline', 'trial'))
            market = key.split('_')[0]
            report = dict(clock=key, before=len(before), after=len(after),
                          added=sorted(after-before), removed=sorted(before-after))
            if key in clocks:
                panel, job = clocks[key]
                shared = panel == 'original_203' or key in plans['additional_201']['shared_keys']
                frame = get_frame(key, [key] if shared else [])
                assert set(frame['variants']['native']) == before and frame['job']['at'] == job['at']
                report['checked_against_frozen_native'] = True
                # Each dated chart assignment belongs to exactly one frozen clock.
                for line in chart_bands(frame, assignments[key]):
                    lo, hi = line['pixel_band']
                    old, new = [any(lo <= v <= hi for v in pool) for pool in (before, after)]
                    tf = line['timeframe']
                    matches[tf].update({'lines':1, 'native':int(old), 'trial':int(new)})
                    if line['matches_reference_entry_level']:
                        matches[tf]['reference_lines'] += 1
                        matches[tf]['native_reference'] += int(old)
                        matches[tf]['trial_reference'] += int(new)
                    if old != new:
                        price_changes.append(dict(clock=key, native=old, trial=new, **line))
            else:
                report['checked_against_frozen_native'] = False
                assert market == 'ADAUSDT' and folder == 'groups'
            if folder == 'structure':
                direct = [v for v in data['direct_spacing_comparisons'] if v['arm']=='native']
                counts['native_direct_calls'] += len(direct)
                counts['native_non_null_verdicts'] += sum(v['result'] is not None for v in direct)
                counts['changed_origin_records'] += len(data['changes'])
                counts['changed_turn_labels'] += sum(c['native']['turn'] != c['trial']['turn'] for c in data['changes'])
                labelled.extend(dict(clock=key, **v) for v in data['dated_author_turns'])
                report['changed_origin_roles'] = [dict(origin=c['origin'], price=c['price'],
                    native=c['native']['turn'], trial=c['trial']['turn'])
                    for c in data['changes'] if c['native']['turn'] != c['trial']['turn']]
            else:
                for r in data['qualified']:
                    unique_proofs.add((market, r['day'], r['price']))
                counts['eligible_origin_observations'] += len(data['qualified'])
                report['eligible'] = [dict(origin=r['day'], price=r['price'],
                    selected=r['price'] in after) for r in data['qualified']]
                if market=='ADAUSDT':
                    report['author_02681'] = dict(native=.2681 in before, trial=.2681 in after)
            counts['cutoffs'] += 1
            counts['cutoffs_with_published_changes'] += before != after
            counts['checked_frozen'] += report['checked_against_frozen_native']
            records.append(report)
        outcomes = Counter()
        for row in labelled:
            expected = row['author']['turn']
            outcomes['native_agrees'] += row['native']['turn'] == expected
            outcomes['trial_agrees'] += row['trial']['turn'] == expected
        result[folder] = dict(counts=counts, visual_reference=matches, changed_chart_lines=price_changes,
            dated_author_observations=labelled, dated_label_agreement=outcomes,
            unique_group_origin_count=len(unique_proofs), records=records)
    save(HERE / 'structural_validation.json', dict(results=result,
        scope='One prespecified date per market and extra chronological ADA controls. An observed match to a '
              'blue line uses its original one-pixel price band. A changed role without a dated human label '
              'is an unadjudicated research result. Keeping a price and recognising its origin type are separate.'))


if __name__ == '__main__':
    main()
