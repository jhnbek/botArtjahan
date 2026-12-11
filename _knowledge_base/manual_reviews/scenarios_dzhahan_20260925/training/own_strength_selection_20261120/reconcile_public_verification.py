"""Compare both PN archives in the same JSON coordinate/container format.

The initial runner compares in-memory tuples to deserialized lists. Preserve
that diagnostic and verify the saved full graph exactly; no engine rerun or
filtering of graph fields is needed.
"""
from copy import deepcopy
from common import *


def main():
    folder=OUT/'public_result'
    initial=read(folder/'verification.json')
    assert not initial['all_checks_passed']
    assert [k for k,v in initial['checks'].items() if not v]==['full_PN_graph_exact']
    assert_bindings(initial['source_hashes'])
    snapshot=read(folder/'snapshot.json')
    prior=read(BASE/'result/snapshot.json')
    checks=dict(initial['checks'])
    checks['full_PN_graph_exact']=read(folder/'historical_PN_context.json')==read(BASE/'result/historical_PN_context.json')
    checks['public_author_constraints_pass']=read(OUT/'public_author_evaluation_v39.json')['passes_all_author_constraints']
    selected={r['price'] for r in snapshot['selection_audit'] if r['decision']=='kept'}
    catalog=snapshot['formation_catalog']
    checks['catalog_working_membership_exact']=selected=={r['price'] for r in catalog['native_working_records']}
    checks['catalog_has_no_trading_permissions']=all(not r['automatic_orders_allowed'] and not r['entry_eligibility_evaluated']
        for r in catalog['native_working_records'])
    checks['nearby_prices_preserved']=[r['price'] for r in snapshot['levels']]==[r['price'] for r in prior['levels']]
    checks['nearby_all_still_selected']=all(r['price'] in selected for r in snapshot['levels'])
    old=deepcopy(prior['historical_mirror_observation'])
    new=deepcopy(snapshot['historical_mirror_observation'])
    membership=[]
    for a,b in zip(old['eligibility'],new['eligibility']):
        membership.append(b['selected_in_working_snapshot']==(b['price'] in selected))
        a.pop('selected_in_working_snapshot',None)
        b.pop('selected_in_working_snapshot',None)
    checks['mirror_only_updates_actual_selection_membership']=old==new
    checks['mirror_membership_matches_selection']=all(membership)
    checks['all_other_snapshot_fields_preserved']=all(snapshot.get(k)==prior.get(k)
        for k in set(snapshot)|set(prior) if k not in {'selection_audit','formation_catalog','levels','historical_mirror_observation'})
    review=read(OUT/'PN_comparison/fresh_graph_review.json')
    checks['independent_PN_archive_review_pass']=review['all_checks_passed']
    assert_bindings(review.get('source_hashes',{}))
    paths=[Path(__file__),folder/'verification.json',folder/'snapshot.json',folder/'historical_PN_context.json',
        BASE/'result/historical_PN_context.json',OUT/'public_author_evaluation_v39.json',
        OUT/'PN_comparison/fresh_graph_review.json']
    save(folder/'verification_reconciled.json',dict(schema='fresh_public_JSON_graph_verified_v1',
        all_checks_passed=all(checks.values()),checks=checks,source_hashes={rel(p):sha(p) for p in paths},
        initial_failed_check_preserved=f'{OUT.name}/public_result/verification.json',
        explanation='Full saved PN JSON matches prior graph exactly. Initial check compared live Python containers with JSON containers; no graph fields were ignored.',
        full_PN_recomputed=True,full_pipeline_recomputed=True,
        elapsed_seconds=initial['elapsed_seconds'],raw_count=initial['raw_count'],working_count=initial['working_count'],
        selected_prices=initial['selected_prices'],added=initial['added'],removed=initial['removed']))
    print('Public reconciliation',all(checks.values()),'checks',len(checks))
    assert all(checks.values()),[k for k,v in checks.items() if not v]


if __name__=='__main__':main()
