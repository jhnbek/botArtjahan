"""Compare dated identities and clocks after fresh prefix discovery."""
from common import *
from datetime import datetime, timezone


def main():
    bars = read(MARKET)['bars']
    inventory = read(PREV/'next_group_review/report.json')
    validate(inventory['source_hashes'])
    frames = [('2025-12-17', T/'level_group_coverage_20261123/historical_availability/2025-12-17'),
              ('2025-12-25', T/'level_group_coverage_20261123/historical_availability/2025-12-25')]
    frames += [(p.name, p) for p in sorted((OUT/'prefixes').iterdir()) if (p/'verification.json').exists()]
    frames += [('saved_current', BASE/'public_result')]
    records, bindings = [], {rel(MARKET):sha(MARKET), rel(Path(__file__)):sha(Path(__file__)),
        rel(OUT/'common.py'):sha(OUT/'common.py'),
        rel(PREV/'next_group_review/report.json'):sha(PREV/'next_group_review/report.json')}
    checks = {}

    def available(index):
        return datetime.fromtimestamp((bars[index]['open_time_ms']+DAY)/1000, timezone.utc).isoformat()

    for name, folder in frames:
        s = read(folder/'snapshot.json')
        bindings[rel(folder/'snapshot.json')] = sha(folder/'snapshot.json')
        raw = read(folder/'preselection.json')
        bindings[rel(folder/'preselection.json')] = sha(folder/'preselection.json')
        raw_by_identity = {(r['price'], r['bsu_time']):r for r in raw}
        if folder.parent == OUT/'prefixes':
            validate(read(folder/'manifest.json'))
            v = read(folder/'verification.json'); validate(v['source_hashes'])
            assert v['all_checks_passed']
            bindings[rel(folder/'verification.json')] = sha(folder/'verification.json')
        rows = []
        for r in s['selection_audit']:
            p = r['independent_strength']['profile']
            ordinary = {(e['index'], e['kind'], e['price']) for e in p['events'] if e.get('confirms_level')}
            group = next((g for g in inventory['groups']
                          if p.get('mirror_pair') == [e['index'] for e in g['core']]
                          and {(e['index'],e['kind'],e['price']) for e in g['core']} <= ordinary), None)
            if not group and r['price'] not in (88560.1, 89198.9):
                continue
            qi = p.get('qualified_index')
            original = raw_by_identity[r['price'], r['bsu_time']]
            offset = r['bsu_index'] - original['bsu_index']
            native_qi = original.get('structure', {}).get('qualified_index')
            if native_qi is not None:
                native_qi += offset
            rows.append(dict(source_group=group['source_id'] if group else None,
                price=r['price'], origin_date=r['bsu_time'], origin_index=r['bsu_index'],
                decision=r['decision'], reasons=r['reasons'],
                mirror_pair=p.get('mirror_pair'), qualified_index=qi,
                qualification_scope='Independent own profile; not native admission',
                qualification_bar_close_utc=available(qi) if qi is not None else None,
                native_profile_qualified_index=native_qi,
                native_profile_qualification_bar_close_utc=available(native_qi) if native_qi is not None else None,
                clock_limitation='A reported proof clock in a later snapshot is not evidence that the native detector selected the line at that earlier time.',
                own_score=r['independent_strength']['score'],
                native_score=r.get('native_admission_strength_score'),
                native_episodes=[dict(start=e['index'], best_known=e['best']['known_index'],
                    available_utc=available(e['best']['known_index']),
                    distance_atr=e['best']['distance_atr'], quality=e['best']['quality'])
                    for e in r['reaction_episodes']],
                stopping_contacts=r.get('stopping_contacts'), origin_evidence=r.get('origin_evidence'),
                representative=r.get('representative_price'), stronger_price=r.get('stronger_price'),
                gap_percent=r.get('gap_percent'),
                negative_label_automatically_extended=False))
        records.append(dict(name=name, asof_ms=s['as_of_ms'], closed_D1=s['closed_D1_count'],
                            working_count=sum(r['decision']=='kept' for r in s['selection_audit']), rows=rows))
        checks[name+'_all_qualifications_closed'] = all(r['qualified_index'] is None or
            bars[r['qualified_index']]['open_time_ms']+DAY <= s['as_of_ms'] for r in rows)
        checks[name+'_all_native_best_reactions_closed'] = all(
            bars[e['best_known']]['open_time_ms']+DAY <= s['as_of_ms']
            for r in rows for e in r['native_episodes'])
        checks[name+'_all_native_profile_qualifications_closed'] = all(r['native_profile_qualified_index'] is None or
            bars[r['native_profile_qualified_index']]['open_time_ms']+DAY <= s['as_of_ms'] for r in rows)
    # Source statements are preserved, not converted to a numerical blacklist.
    sources = []
    for unit, lo, hi in [('source_unit-0001.md', 39, 87), ('source_unit-0002.md', 337, 405)]:
        p = ROOT/'knowledge/catalog/lectures/21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290'/unit
        sources.append(dict(path=rel(p), sha256=sha(p), lines=[lo,hi],
            context='\n'.join(p.read_text(encoding='utf-8').splitlines()[lo-1:hi])))
        bindings[rel(p)] = sha(p)
    save(OUT/'source_review.json', dict(
        direct_author_sources=[dict(id=g['source_id'], quote=g['source_note'], journal_row=g['journal_row'])
                               for g in inventory['groups']],
        primary_KB=sources,
        interpretation='Дополнительные касания усиливают линию, но сами по себе не гарантируют рабочий допуск. '
            'Слабая реакция и распил остаются известной причиной отказа; новое основание и поздняя реакция '
            'оцениваются только после появления. Геометрия соседней линии не наследует автоматически отказ.',
        new_rules_added=False, source_hashes={rel(PREV/'next_group_review/report.json'):sha(PREV/'next_group_review/report.json'),
                                            **{x['path']:x['sha256'] for x in sources}}))
    report = dict(schema='J0234_January_dated_transition_review_v1', frames=records,
        checks=checks, all_checks_passed=all(checks.values()), source_hashes=bindings,
        scope='Saved December/current frames and explicitly named fresh January cutoffs only',
        runtime_changed=False, historical_J0242_fixed=False, all_history_checked=False)
    save(OUT/'transition_report.json', report)
    for f in records:
        print(json.dumps(dict(name=f['name'], closed=f['closed_D1'],
            rows=[{k:r[k] for k in ('price','decision','reasons','qualified_index','stronger_price','native_episodes')}
                  for r in f['rows'] if r['price'] in (89198.9,88560.1,90945.,90958.5)])))
    assert report['all_checks_passed']


if __name__ == '__main__':
    main()
