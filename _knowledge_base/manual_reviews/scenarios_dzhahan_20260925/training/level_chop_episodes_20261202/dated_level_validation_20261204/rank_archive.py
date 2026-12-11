"""Match every change in a BTC ranking experiment to archived decisions with the identical wick, price and role."""
from collections import defaultdict

from replay import HERE, read, save
from turn_comparison import CUTOFFS


def effect(label, old, new):
    kind=label['kind']
    if kind=='negative_robot_origin':
        return dict(observed_field='kept',desired=False,before=old['decision']=='kept',after=new['decision']=='kept')
    if kind in ('negative_type','positive_typed_origin') and len(label['types'])==1:
        tag=label['types'][0]
        return dict(observed_field=tag,desired=kind=='positive_typed_origin',before=tag in old['types'],after=tag in new['types'])
    return None


def run():
    archive=read(HERE.parent/'level_checks_100plus/author_cases.json')['cases']
    indexed=defaultdict(list)
    for row in archive:indexed[row['origin'],row['price']].append(row)
    dated=[]
    for date in CUTOFFS:
        trial=read(HERE/'ranking_replays'/(date+'.json'))
        matched=[]
        for row in trial['changes']:
            for label in indexed[row['day'],row['price']]:
                matched.append(dict(origin=row['day'],price=row['price'],kind=label['kind'],types=label['types'],
                    record_ids=[v['id'] for v in label['records']],sources=[v['source'] for v in label['records']],
                    evidence=effect(label,row['native'],row['trial'])))
        dated.append(dict(date=date,all_changes=len(trial['changes']),matches=matched))
    save(HERE/'rank_archive.json',dict(reviewed_distinct_archival_cases=len(archive),dated=dated,
        scope='Exact price and origin only. Repeated dates are not independent examples. A type rejection does not reject a level. '
              'Multiple historical labels or revised judgments are retained for interpretation and are not a promotion gate by themselves.'))
    print([(r['date'],r['all_changes'],len(r['matches'])) for r in dated])


if __name__=='__main__':run()
