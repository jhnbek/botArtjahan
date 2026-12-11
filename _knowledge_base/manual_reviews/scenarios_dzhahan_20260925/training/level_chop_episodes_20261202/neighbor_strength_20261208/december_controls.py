"""Verify the proposed D1 package against the four frozen full December author-review inputs."""
import argparse
from pathlib import Path
from december_selection import algorithm
from candidate_validation import HERE,TRAIN,read,save,digest,compact

PREVIOUS=TRAIN/'contact_LP_credit_20261202'
MARKET=TRAIN/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
PRICES=(58042.6,59081.4,65769.3,71805.2,74900.,79388.5,81787.,85211.1,86113.6,86148.4,88560.1,
        90597.,91151.,92001.6,94000.,97963.2,100688.,104203.9,107432.6,108455.1,111968.,114710.,117896.7)

def check(day,arm):
    published=read(PREVIOUS/'report.json')['cases'][day]
    source=TRAIN/published['files']['all_contacts']
    old=read(source)
    raw=[r for r in read(MARKET)['bars'] if r['open_time_ms']+86400000<=old['as_of_ms']]
    assert digest(source)==published['sha256']['all_contacts'] and digest(MARKET)==old['market_sha256']
    assert len(raw)==old['closed_D1']==published['closed_D1'] and old['no_teacher_inputs']
    public,version,_=algorithm(arm)
    dest=HERE/'december_frozen'/arm
    dest.mkdir(parents=True,exist_ok=True)
    file=dest/(day+'.json')
    config=dict(day=day,arm=arm,version=version,cutoff=old['as_of_ms'],bars=len(raw),market=digest(MARKET),
                reference=digest(source),test=digest(Path(__file__)))
    if file.exists() and read(file)['configuration']==config:return day,arm,'cached'
    snap=public(raw,old['as_of_ms'])
    assert snap['no_teacher_inputs'] and snap['closed_D1_count']==len(raw)
    audit=snap['selection_audit']
    assert len(audit)==old['raw']==published['candidates']
    now_ids={(r['price'],r['bsu_index'],r['bsu_time']) for r in audit}
    old_ids={(r['price'],r['index'],r['origin']) for r in old['audit']}
    assert now_ids==old_ids and len(now_ids)==len(audit)
    old_prices={r['price'] for r in old['audit'] if r['decision']=='kept'}
    assert old_prices==set(published['selected'])
    picked={r['price'] for r in audit if r['decision']=='kept'}
    display={r['price'] for r in snap['levels']}
    assert display<=picked
    last=next((r for r in audit if r.get('neighbor_ATR_postfilter')),None)
    stop=last['neighbor_ATR_postfilter'] if last else {}
    trace=[dict(price=r['price'],day=r['bsu_time'][:10],reasons=r['reasons'],
                changes=[k for k in ('corroborated_origin_departure','independent_departure_representative',
                                     'independent_departure_spacing','established_PN_retest_comparison') if r.get(k)])
           for r in audit if any(r.get(k) for k in ('corroborated_origin_departure','independent_departure_representative',
                                                    'independent_departure_spacing','established_PN_retest_comparison'))]
    report=dict(configuration=config,source_market=MARKET.relative_to(TRAIN).as_posix(),selected=sorted(picked),
                raw_identities_reproduced=len(now_ids),selected_added=sorted(picked-old_prices),selected_removed=sorted(old_prices-picked),
                baseline=sorted(old_prices),public=sorted(display),named=compact(audit,PRICES,display),feature_evidence=trace,
                last_closed_ATR_rule=stop.get('rule'),scale=snap['scale'],entry_model_connected=snap['active_model_connected'])
    save(file,report)
    return day,arm,sorted(picked-old_prices),sorted(old_prices-picked)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('days',nargs='*')
    p.add_argument('--arm',choices=('trial','base'),default='trial')
    opts=p.parse_args()
    for day in opts.days or ['2025-12-17','2025-12-25','2026-01-14','2026-09-23']:
        print(check(day,opts.arm),flush=True)
