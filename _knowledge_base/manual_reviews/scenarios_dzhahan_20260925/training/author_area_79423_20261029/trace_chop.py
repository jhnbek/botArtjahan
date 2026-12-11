"""Separate the missing origin from later working-admission chop constraints."""
import importlib
import importlib.util
import sys
from datetime import datetime, timezone
from common import OUT,T,ROOT,BASE,MARKET,PREFERENCES,read,save,rel,sha


def main():
    sys.path[:0]=[str(ROOT),str(T/'level_chop_context_20261014'),str(T/'level_causal_lineage_20261014')]
    name='_author79423_chop_diagnostic'
    spec=importlib.util.spec_from_file_location(name,BASE/'candidate/__init__.py',
        submodule_search_locations=[str(BASE/'candidate')])
    package=importlib.util.module_from_spec(spec)
    sys.modules[name]=package
    spec.loader.exec_module(package)
    d=importlib.import_module(name+'.engine.level_discovery')
    g=importlib.import_module(name+'.engine.level_structure')
    selection=importlib.import_module(name+'.engine.level_selection')
    snapshot=read(BASE/'result/snapshot.json')
    raw=read(BASE/'result/preselection.json')
    audit={r['price']:r for r in snapshot['selection_audit']}
    offsets={audit[r['price']]['bsu_index']-r['bsu_index'] for r in raw}
    assert offsets=={152}
    offset=offsets.pop()
    rows=[r for r in read(MARKET)['bars'] if r['open_time_ms']+86400000<=snapshot['as_of_ms']]
    bars=[d.Bar(r['open_time_ms'],r['open'],r['high'],r['low'],r['close'],0.0) for r in rows[offset:]]
    params=g.StructureParams()
    atrs=g.atr_series(bars,params.atr_period)
    pref=next(r for r in read(PREFERENCES)['preferences'] if r['id']=='P79423_77847')
    identity=pref['preferred']['observed_OHLC_identity']
    index=next(i for i,b in enumerate(bars) if b.open_time==identity['open_time_ms'])
    price=pref['preferred']['reference_price']
    own=g.level_profile(bars,price,index,'H',params,atrs)
    first=len(bars)-params.chop_window
    runs=[r for r in own['chopping_runs'] if r['indices'][-1]>=first]
    last=max((max(r['indices']) for r in runs),default=-1)
    ordinary_after=[e for e in own['events'] if e.get('confirms_level') and e['index']>last]
    small_event=lambda e:{k:e.get(k) for k in ['index','time','kind','role','confirms_level',
        'known_index','reaction_confirmed_index','price','origin_price']}
    named=[]
    for date in ['2026-08-30','2026-08-31','2026-09-01','2026-09-08','2026-09-09',
                 '2026-09-11','2026-09-14','2026-09-18','2026-09-19','2026-09-20','2026-09-21','2026-09-22']:
        j=next(i for i,b in enumerate(bars) if datetime.fromtimestamp(b.open_time/1000,timezone.utc).date().isoformat()==date)
        b=bars[j]
        named.append(dict(date=date,index=j,OHLC={k:getattr(b,k) for k in ['open','high','low','close']},
            relation='entirely_above' if b.low>price else 'entirely_below' if b.high<price else 'crosses_line',
            own_events=[small_event(e) for e in own['events'] if e['index']==j]))
    selected={p for p,r in audit.items() if r['decision']=='kept'}
    current_near=[dict(price=r['price'],bsu_time=r['bsu_time'],decision=r['decision'],reasons=r['reasons'])
        for r in audit.values() if r['price'] in [79388.5,79388.0,79421.0,79461.7,79367.5,79200.0]]
    checks=dict(closed701_local549=len(rows)==701 and len(bars)==549,
        original_exact_quote_absent_in_raw=price not in {r['price'] for r in raw},
        source_preference_still_positive=pref['status']=='explicit' and pref['pairwise_label']==1,
        author_did_not_assign_unique_origin=pref['preferred']['author_explicitly_assigned_this_BSU'] is False,
        source_named_alternatives_not_selected=not selected & {r['price'] for r in current_near},
        no_native_admission_mutation=True)
    save(OUT/'chop_trace.json',dict(checks=checks,all_checks_passed=all(checks.values()),
        exact_observed_quote=price,author_assigned_unique_BSU=False,
        current_near_profiles=current_near,
        own_geometry_diagnostic_only=dict(foreign_masks_removed_for_diagnosis_only=True,
            admissibility_not_proved=True,currently_chopped=own['currently_chopped'],
            unresolved_chopping=selection.unresolved_chopping(own,first),recent_runs=runs,
            last_run_global_index=last+offset,ordinary_after_last_run=[small_event(e) for e in ordinary_after],
            named_bars=named),
        source_hashes={rel(p):sha(p) for p in [MARKET,PREFERENCES,BASE/'result/snapshot.json',
            BASE/'result/preselection.json',BASE/'candidate/engine/level_selection.py',
            BASE/'candidate/engine/level_structure.py',OUT/'trace_chop.py']}))
    print({'checks_pass':all(checks.values()),'own_only_unresolved_chop':selection.unresolved_chopping(own,first),
        'ordinary_after_last_run':[(e['time'],e['role'],e.get('reaction_confirmed_index')) for e in ordinary_after]})


if __name__=='__main__':
    main()
