"""Check completed A/B runs, including every working level and rejected neighbor."""
import hashlib
import json
import math
from replay_clock import OUT, T, ROOT, PUBLIC, SUFFIX, DAY, read


def main():
    frames, bound_files = {}, {}
    for day in sorted(PUBLIC | SUFFIX):
        versions = {v:read(OUT/f'{day}_{v}.json') for v in ('before','after','spacing_last')}
        for run in versions.values():
            for path, signature in run['sources'].items():
                if path not in bound_files:
                    bound_files[path] = hashlib.sha256((ROOT/path).read_bytes()).hexdigest()
                assert bound_files[path] == signature, path
        for field in ('raw_identity_hash','own_evidence_hash','as_of_ms','closed_D1','raw_count'):
            assert len({v[field] for v in versions.values()}) == 1, (day,field)
        recovered = [[(g['price'],g['known_at_ms']) for g in v['catalog']['groups']] for v in versions.values()]
        assert recovered[0] == recovered[1] == recovered[2]
        before, after, final = versions.values()
        assert after['atr_known_at_ms'] == before['atr_known_at_ms']+DAY == final['atr_known_at_ms']
        assert after['atr'] == final['atr']
        if day != '2025-12-18':
            assert before['archived_baseline_exact'] is True
        baseline = set(before['catalog']['native_working'])
        out = {}
        for version, run in versions.items():
            selected = set(run['catalog']['native_working'])
            catalog = set(run['catalog']['experimental_working'])
            orphans = [r for r in run['decisions'] if r['reasons']==['nearby_stronger_level_within_snapshot_author_ATR']
                       and r['stronger_price'] not in selected]
            if version == 'spacing_last':
                assert not orphans
            out[version] = dict(ATR=run['atr'], native_count=len(selected), removed=sorted(baseline-selected),
                                added=sorted(selected-baseline), excluded_by_later_rejected_neighbor=orphans,
                                catalog_replaced=sorted(selected-catalog), catalog_added=sorted(catalog-selected))
        frames[day] = dict(mode=final['mode'], raw_count=final['raw_count'],
                           closed_D1=final['closed_D1'], versions=out)
    review = read(T/'author_C02_both_Dec25_20261130/reviewed_selection.json')
    final_dec = read(OUT/'2025-12-25_spacing_last.json')['catalog']
    chart = set(final_dec['experimental_working'])
    lower_alias = next(r for r in review['reviewed_chart_levels'] if r['display_price']==81787)
    assert lower_alias['observations'][0]['observed_price'] == 82055.6
    december_pair_present = 82055.6 in chart and 85211.1 in chart and 86113.6 not in chart
    assert math.isclose(frames['2025-12-25']['versions']['spacing_last']['ATR'],review['author_daily_ATR'])
    author = read(OUT/'september_author_checks.json')['versions']
    data = dict(frames=frames, December_both_boundaries_after_catalog_and_confirmed_display_alias=december_pair_present,
                September_accepted_May5_origin_gate={k:v['accepted_origin']['passes_identity_selection_contract']
                                                     for k,v in author.items()},
                September_rejected_group_J0218={k:v['J0218'] for k,v in author.items()},
                status='research_only_pending_author_neighbor_comparison',
                native_source_identities_and_own_evidence_match_on_each_frame=True,
                final_spacing_exclusions_have_surviving_stronger_neighbors_on_all_frames=True,
                historical_all_author_constraints_verified=False,
                existing_active_selection_replaced=False)
    (OUT/'report.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    for day,f in frames.items():
        print(day, [v['native_count'] for v in f['versions'].values()], f['versions']['spacing_last']['catalog_added'])
    print('December channel:',december_pair_present,'; September J106:',data['September_accepted_May5_origin_gate'])


if __name__ == '__main__':
    main()
