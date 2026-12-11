"""Validate cross-market ledgers, export one row per distinct price decision, and total each scope."""
from collections import Counter
import csv
from hashlib import sha256
from frames import HERE, TRAINING, read, save


def combine():
    fields=['Монета','Цена робота','Дата опоры робота UTC','Соседняя цена','Дата опоры соседа UTC',
            'Срезы UTC','Срезы с преимуществом соседа на общих касаниях',
            'Срезы с предложенной заменой при проверке всех касаний',
            'Выбранная автором цена WLD на 30.10.2024','Автор считает обе цены одним уровнем']
    keys=set()
    per_market=Counter()
    observations=0
    output=[]
    inputs=['author_cases.json','reviewed_marker_credit.json','context.json','author_decision_check.json',
            'WLD_working_2024-10-30.json','blue_working_levels.json']
    view=read(HERE/'WLD_working_2024-10-30.json')
    labelled={(r['native_price'],r['display_price']):r for r in view['reviewed_chart_levels'] if r['author_review']}
    for folder in (HERE,HERE/'transfer'):
        prices=read(folder/'price_comparisons.json')
        coverage=read(folder/'coverage.json')
        inputs.extend((folder/name).relative_to(HERE).as_posix() for name in ('price_comparisons.json','coverage.json'))
        allowed={f['frame']:{(m['native'],m['trial']) for m in f['moves']['contact_count']} for f in coverage['frames']}
        assert len(prices['comparisons'])==prices['unique_geometry_pairs']==coverage['cases']
        for c in prices['comparisons']:
            key=(c['market'],c['native'],c['native_origin'],c['candidate'],c['candidate_origin'])
            assert key not in keys and key[1]!=key[3]
            keys.add(key)
            per_market[c['market']]+=1
            observations+=len(c['observations'])
            for o in c['observations']:
                assert max(c['native_origin'],c['candidate_origin'])<o['at']
                assert all(day<o['at'] for day,_ in o['common_contacts']+o['common_rebounds'])
            dates=lambda items:', '.join(x['at'] for x in items)
            label=labelled.get((c['native'],c['candidate']),{}) if c['market']==view['market'] and any(
                o['at']==view['as_of_utc'][:10] for o in c['observations']) else {}
            output.append([*key,dates(c['observations']),dates(o for o in c['observations'] if o['preferred']==c['candidate']),
                dates(o for o in c['observations'] if (c['native'],c['candidate']) in allowed[o['frame']]),
                label.get('display_price',''),'да' if label.get('same_working_level_prices') else ''])
    with (HERE/'price_pairs.csv').open('w',encoding='utf-8-sig',newline='') as out:
        writer=csv.writer(out,delimiter=';')
        writer.writerow(fields)
        writer.writerows(output)
    counts=read(HERE/'author_cases.json')['counts']
    exact=sum(c['exact_identity_observed'] for c in counts.values())
    reviewed=read(HERE/'reviewed_marker_credit.json')
    assert sum(f['checked']-f['retained'] for f in reviewed['frames'])==len(reviewed['changes'])
    explicit=read(HERE/'price_comparisons.json')['independent_review_pairs']
    hashes={f:sha256((HERE/f).read_bytes()).hexdigest() for f in inputs+['price_pairs.csv']}
    data=dict(markets=dict(sorted(per_market.items())),unique_price_comparisons=len(keys),
        dated_observations=observations,price_decision_table='price_pairs.csv',
        archived_review_distinct_cases=sum(c['distinct_cases'] for c in counts.values()),
        archived_review_records=sum(c['original_rows'] for c in counts.values()),exact_identity_observed=exact,
        archived_review_by_scope=counts,strict_author_preferences=len(explicit),
        strict_preferences_with_both_origins=sum(bool(r['frames']) for r in explicit),
        decisive_strict_preference_comparisons=sum(o['preferred'] is not None for r in explicit for o in r['frames']),
        artifact_sha256=hashes,runtime_changed=False,level_selection_trained_or_promoted=False,
        knowledge_sources=['knowledge/catalog/lectures/21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0001.md#L47',
        'knowledge/catalog/lectures/0b41c9393e8bcccdc1a5964229472cab3c40de2c835ed8b41dda402de9d48f7b/source_unit-0001.md#L355',
        'knowledge/catalog/lectures/06ca3887841f9e2265955874739ec0eb31b333e5984d93298a019b65f5fba6ce/source_unit-0002.md#L219'],
        baseline_BTC_author_area_source='level_revision_20261013/history/benchmark.json#M04',
        previous_WLD_author_reference='../ten_checks/WLD_author.json',
        current_WLD_working_view='WLD_working_2024-10-30.json',author_blue_working_lines='blue_working_levels.json',
        latest_author_decision_check='author_decision_check.json')
    assert (len(keys),observations,exact)==(652,718,103)
    save(HERE/'report.json',data)
    print(len(keys),observations,exact,dict(per_market))


if __name__=='__main__':
    combine()
