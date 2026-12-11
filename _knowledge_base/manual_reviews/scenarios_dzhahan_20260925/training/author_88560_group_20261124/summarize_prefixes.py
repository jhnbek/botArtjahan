"""Compare actual discovery outputs; do not substitute fixed-price probes for discovery."""
from common import *

def row_summary(snapshot, raw, params, price):
    offset=params['working_offset']
    audit=[r for r in snapshot['selection_audit'] if r['price']==price]
    candidates=[r for r in raw if r['price']==price]
    return dict(price=price,raw_count=len(candidates),audit_count=len(audit),
        audit=[dict(price=r['price'],bsu_index=r['bsu_index'],decision=r['decision'],
            reason=r.get('reason'),reasons=r.get('reasons'),
            qualified_index=r.get('independent_strength',{}).get('profile',{}).get('qualified_index'),
            stronger_price=r.get('stronger_price'),strength_score=r.get('strength_score')) for r in audit],
        native=[dict(price=r['price'],bsu_index=r['bsu_index']+offset,
            profile={k:r['structure'].get(k) for k in ('qualified_index','qualified_time','strong',
                'rejection_reasons','mirror_pair','independent_mirror_formation',
                'existence_known_index','existence_known_at_ms','later_ordinary_contact_certificates')}) for r in candidates])

frames=[];bindings={rel(Path(__file__)):sha(Path(__file__))};producer_checks=[]
for folder in sorted((OUT/'prefixes').iterdir()):
    verification=read(folder/'verification.json');validate(verification['source_hashes'])
    validate(read(folder/'manifest.json'))
    assert verification['all_checks_passed']
    producer_checks.append(dict(name=folder.name,closed_D1=verification['closed_D1'],
        all_events_available=verification['checks']['all_events_available'],
        no_teacher_inputs=verification['checks']['no_teacher_inputs']))
    snapshot=read(folder/'snapshot.json');raw=read(folder/'preselection.json');params=read(folder/'selection_params.json')
    previous=BASE/'public_result' if folder.name=='current' else PREV/'prefixes'/folder.name
    old_snapshot=read(previous/'snapshot.json');old_raw=read(previous/'preselection.json')
    old_params=dict(working_offset=152) if folder.name=='current' else read(previous/'selection_params.json')
    for base in (folder,previous):
        for filename in ('snapshot.json','preselection.json'):
            p=base/filename;bindings[rel(p)]=sha(p)
    frames.append(dict(name=folder.name,closed_D1=verification['closed_D1'],
        raw_count=verification['raw_count'],working_count=verification['working_count'],
        before=[row_summary(old_snapshot,old_raw,old_params,p) for p in (88560.1,89198.9)],
        after=[row_summary(snapshot,raw,params,p) for p in (88560.1,89198.9)]))
jan_index=min(o['index'] for o in read(OUT/'author_reply.json')['observations'] if o['date'].startswith('2026-01'))
checks=dict(all_producers_checked=all(p['all_events_available'] and p['no_teacher_inputs'] for p in producer_checks),
    source_hashes_unchanged=all(sha(ROOT/p)==h for p,h in bindings.items()),
    no_future_author_January_contacts_used_for_early_January_prefix=all(p['closed_D1']<=jan_index
        for p in producer_checks if p['name'] in ('2026-01-06','2026-01-14')))
save(OUT/'prefix_comparison.json',dict(schema='closed_native_LP2_group_comparison_v1',frames=frames,
    checks=checks,all_checks_passed=all(checks.values()),source_hashes=bindings,
    all_historical_constraints_passed_claimed=False,profitability_change_claimed=False))
for frame in frames:
    print(json.dumps(dict(name=frame['name'],raw=frame['raw_count'],working=frame['working_count'],
        targets=[{k:v for k,v in r.items() if k!='native'} for r in frame['after']]),ensure_ascii=False))
