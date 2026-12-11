"""Full archived-input selector test of touch/LP comparison; no labels in code."""
from copy import deepcopy
import time
from common import *


def main():
    assert not (OUT/'result/snapshot.json').exists()
    frame_path=T/'own_strength_selection_20261120/selector_input.json'
    frame=read(frame_path)
    assert_bindings(frame['source_hashes'])
    before=read(PREV/'public_result/snapshot.json')
    modules=package(OUT/'candidate','_touch_entry_trial')
    d,s,h=(modules['engine.'+x] for x in ('level_discovery','level_selection','level_history'))
    rows=[b for b in read(MARKET)['bars'] if b['open_time_ms']+DAY<=before['as_of_ms']]
    full=[d.Bar(b['open_time_ms'],*(b[k] for k in ('open','high','low','close')),0.) for b in rows]
    offset=frame['working_offset']
    values=deepcopy(frame['params'])
    for name in ('excluded_level_prices','excluded_contacts','automatic_origin_exclusions'):
        values[name]=tuple(tuple(v) if isinstance(v,list) else v for v in values[name])
    for name in ('automatic_origin_events','research_PN_lineage_origins','own_current_leg_evidence'):
        values[name]=tuple(values[name])
    params=d.DiscoveryParams(**values)
    raw_path=PREV/'public_result/preselection.json'
    raw=[d.Level(**r) for r in read(raw_path)]
    audit=[]
    paths=[raw_path,frame_path,PREV/'public_result/snapshot.json',OUT/'source_preferences_v41.json',Path(__file__),*(OUT/'candidate').rglob('*.py')]
    bindings={rel(p):sha(p) for p in paths}
    print('Touch/LP comparison trial:687 candidates',flush=True)
    started=time.perf_counter()
    s.select_working_levels(full[offset:],raw,params,audit=audit,full_bars=full,working_offset=offset)
    audit=h.rebase_bar_indices(audit,offset)
    old={r['price']:r for r in before['selection_audit']}
    kept=[r for r in audit if r['decision']=='kept']
    original={p for p,r in old.items() if r['decision']=='kept'}
    prices={r['price'] for r in kept}
    checks=dict(all687=len(audit)==687,sources_unchanged=all(sha(ROOT/p)==v for p,v in bindings.items()))
    for name in ('reaction_episodes','stopping_contacts','clean_contact_count','origin_evidence','native_admission_strength_score'):
        checks['native_'+name+'_unchanged']=all(r.get(name)==old[r['price']].get(name) for r in audit)
    for name in ('profile','reaction_episodes','stopping_contexts','interaction_chopping','origin_strength_evidence','independent_held_limit_basis'):
        checks['own_'+name+'_unchanged']=all(r['independent_strength'].get(name)==old[r['price']]['independent_strength'].get(name) for r in audit)
    save(OUT/'result/snapshot.json',dict(schema='touch_entry_strength_trial_v1',as_of_ms=before['as_of_ms'],
        selection_audit=audit,levels=[],closed_D1_count=len(full),active_model_connected=False,
        automatic_orders_allowed=False,author_labels_supplied_to_algorithm=False,
        numerical_weight_is_unaccepted_engineering_hypothesis=True))
    save(OUT/'result/working_selection.json',dict(as_of_ms=before['as_of_ms'],selection=kept,selection_count=len(kept)))
    save(OUT/'result/verification.json',dict(all_checks_passed=all(checks.values()),checks=checks,
        source_hashes=bindings,elapsed_seconds=time.perf_counter()-started,added=sorted(prices-original),
        removed=sorted(original-prices),working_count=len(kept),full_PN_recomputed=False,
        author_quality_passed=None,promoted=False))
    print('Trial technical checks',checks,'kept',len(kept),'added',sorted(prices-original),'removed',sorted(original-prices),flush=True)
    assert all(checks.values()),checks


if __name__=='__main__':main()
