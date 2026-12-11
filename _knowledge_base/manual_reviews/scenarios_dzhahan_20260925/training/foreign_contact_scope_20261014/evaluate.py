"""Full frozen-Q parity, one bounded candidate, exact identities and causality."""
from copy import deepcopy
from dataclasses import asdict, replace
from datetime import datetime, timezone
import importlib
import importlib.util
import json
from pathlib import Path
import sys
from prepare import OUT, T, ROOT, Q, read, write, sha

DAY=86_400_000
sys.path[:0]=[str(Q),str(ROOT)]
NAME='_foreign_confirmation_candidate'
spec=importlib.util.spec_from_file_location(NAME,OUT/'candidate/__init__.py',
    submodule_search_locations=[str(OUT/'candidate')])
package=importlib.util.module_from_spec(spec)
sys.modules[NAME]=package
spec.loader.exec_module(package)
snapshot=importlib.import_module(NAME+'.snapshot')
geometry=importlib.import_module(NAME+'.engine.level_structure')
selector=importlib.import_module(NAME+'.engine.level_selection')
discovery=importlib.import_module(NAME+'.engine.level_discovery')

def load_eval():
    spec=importlib.util.spec_from_file_location('_exact_evaluation',T/'own_stop_selection_20261014/selection_ablation.py')
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    return mod.exact_evaluation

def run(raw, cutoff):
    captured=[]
    original=selector.select_working_levels
    def capture(bars,levels,p,audit=None):
        captured.append((deepcopy(bars),deepcopy(levels),deepcopy(p)))
        return original(bars,levels,p,audit=audit)
    selector.select_working_levels=capture
    try: result=snapshot.discover_author_daily_levels(raw,cutoff)
    finally: selector.select_working_levels=original
    assert len(captured)==1
    return result,captured[0]

def checks(bars, p, profiles):
    results={}
    def check(name,condition):
        assert condition,name
        results[name]=True
    price=117896.7
    params=discovery.structure_params(p)
    atrs=geometry.atr_series(bars,params.atr_period)
    event=next(s for s in params.automatic_origin_events if s['time'].startswith('2025-09-18')
               and s['origin_price']==117374.5 and s['kind']=='H')
    i=event['index']
    own=next(o for o in params.independent_confirmed_PN_origins
             if o['price']==price and o['kind']=='H')
    witness=geometry.independent_foreign_confirmation(bars,price,event,params,atrs)
    check('preknown_exact_own_foundation',witness is not None and witness['own_known_index']<i)
    check('raw_origin_veto_unchanged',geometry.contact_is_excluded(bars[i],bars[i].high,'H',atrs[i],params))
    check('own_confirmation_not_excluded',not geometry.confirmation_contact_is_excluded(bars,i,price,'H',params,atrs))
    own_event=next(e for e in profiles[price]['events'] if e['index']==i and e['kind']=='H')
    check('own_contact_restored',own_event['confirms_level'] and not own_event['entry_context_only'])
    check('ordinary_contact_known_at_actual_close',own_event['known_index']==i)
    # At the close of Sep18 this is LP1. Sep19 adds another crossing, so the
    # existing full-chart classifier later calls the pair chop. Do not erase
    # that existing temporal distinction merely to satisfy the diagnostic.
    from own_mirror_foundation import _prefix_params
    local=_prefix_params(params,i+1)
    other_events=geometry.level_events(bars[:i+1],event['origin_price'],local,atrs[:i+1])
    check('foreign_line_LP_preserved_at_event_close',any(e['index']==i and e['kind']=='H'
        and e['role']=='false_breakout' and e['entry_context_only'] for e in other_events))
    other_events=geometry.level_events(bars,event['origin_price'],params,atrs)
    check('foreign_line_later_chop_preserved',any(e['index']==i and e['kind']=='H'
        and e['role']=='chop' and not e['confirms_level'] for e in other_events))
    check('no_new_foundation_at_false_breakout_wick',geometry.confirming_contact(
        bars,i,bars[i].high,'H',params,atrs) is None)
    check('no_own_foundation_no_exception',geometry.independent_foreign_confirmation(
        bars,price,event,replace(params,independent_confirmed_PN_origins=()),atrs) is None)
    for label,updates in [('known_on_contact',dict(known_index=i)),('known_after_contact',dict(known_index=i+1)),
                          ('wrong_origin_index',dict(index=own['index']+1)),('wrong_origin_kind',dict(kind='L')),
                          ('wrong_origin_price',dict(price=price+1)),('future_origin',dict(index=len(bars),known_index=len(bars)))]:
        bad={**own,**updates}
        check(label,geometry.independent_foreign_confirmation(bars,price,event,
              replace(params,independent_confirmed_PN_origins=(bad,)),atrs) is None)
    for role in ['false_breakout_two_bar','chop']:
        check(role+'_not_exempt',geometry.independent_foreign_confirmation(
            bars,price,{**event,'role':role},params,atrs) is None)
    check('future_foreign_event_not_exempt',geometry.independent_foreign_confirmation(
        bars,price,{**event,'known_index':len(bars)},params,atrs) is None)
    explicit=replace(params,excluded_contacts=((bars[i].open_time,'H',price),))
    check('explicit_author_exclusion_preserved',geometry.confirmation_contact_is_excluded(
        bars,i,price,'H',explicit,atrs))
    blocked=replace(params,automatic_origin_events=(*params.automatic_origin_events,{**event,'role':'chop'}))
    check('another_uncovered_constraint_still_blocks',geometry.confirmation_contact_is_excluded(
        bars,i,price,'H',blocked,atrs))
    for label,changes in [('own_piercing',dict(high=price*1.001)),
                           ('own_close_beyond',dict(high=price*1.001,close=price*1.0001)),
                           ('too_large_underreach',dict(high=price-0.2*atrs[i]))]:
        changed=deepcopy(bars)
        for key,val in changes.items():setattr(changed[i],key,val)
        check(label+'_not_exempt',geometry.independent_foreign_confirmation(changed,price,event,params,atrs) is None)
    # Fixed-price reflection preserves the own level and all absolute ranges.
    mirror=deepcopy(bars)
    for b,old in zip(mirror,bars):
        b.open,b.high,b.low,b.close=2*price-old.open,2*price-old.low,2*price-old.high,2*price-old.close
    def flip(s):
        s=deepcopy(s)
        s['kind']='L' if s['kind']=='H' else 'H'
        if 'price' in s:s['price']=2*price-s['price']
        if 'origin_price' in s:s['origin_price']=2*price-s['origin_price']
        if 'origin_kind' in s:s['origin_kind']='L' if s['origin_kind']=='H' else 'H'
        if 'suppressed_contacts' in s:
            for c in s['suppressed_contacts']:
                c['kind']='L' if c['kind']=='H' else 'H';c['price']=2*price-c['price']
        return s
    mirrored=replace(params,independent_confirmed_PN_origins=(flip(own),),
        automatic_origin_events=tuple(flip(s) for s in params.automatic_origin_events),
        automatic_origin_exclusions=tuple((t,'L' if k=='H' else 'H',2*price-v)
                                         for t,k,v in params.automatic_origin_exclusions))
    check('mirrored_low_confirmation',geometry.confirming_contact(mirror,i,price,'L',mirrored,atrs) is not None)
    check('mirrored_raw_origin_veto',geometry.contact_is_excluded(mirror[i],mirror[i].low,'L',atrs[i],mirrored))
    # Re-evaluate the existing contact only on each actual closed prefix. Later
    # reaction values may grow; the observed contact and date may not move back.
    prefix_records=[]
    for length in [i,i+1,i+2,i+6,len(bars)]:
        local=_prefix_params(params,length)
        local=replace(local,independent_confirmed_PN_origins=tuple(o for o in
            params.independent_confirmed_PN_origins if o['known_index']<length))
        events=geometry.level_events(bars[:length],price,local,atrs[:length])
        matching=[e for e in events if e['index']==i and e['kind']=='H']
        check('prefix_'+str(length),not matching if length<=i else
              len(matching)==1 and matching[0]['confirms_level'] and matching[0]['known_index']==i)
        prefix_records.append(dict(closed_count=length,contact=matching))
    return results,witness,prefix_records

def main():
    raw_path=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
    baseline_path=Q/'candidate_experiment/snapshot.json'
    label_path=T/'level_origin_learning_20261014/label_eligibility.json'
    baseline,raw=read(baseline_path),read(raw_path)['bars']
    source_paths=[raw_path,baseline_path,label_path,Q/'pn_causal_lineage.py',Q/'automatic_PN_origins.py']
    before={p.relative_to(ROOT).as_posix():sha(p) for p in source_paths}
    original=geometry.independent_foreign_confirmation
    geometry.independent_foreign_confirmation=lambda *a,**k:None
    try: disabled,_=run(raw,baseline['as_of_ms'])
    finally:geometry.independent_foreign_confirmation=original
    assert disabled==baseline,'disabled_candidate_not_exact_Q'
    print('Disabled candidate reproduces all546 Q decisions exactly.',flush=True)
    actual,(bars,levels,p)=run(raw,baseline['as_of_ms'])
    # Retain expensive full-regeneration output before assertions, so a test
    # harness failure never discards the audit needed to diagnose it.
    import pickle
    cache=OUT/'calculation_cache.pickle'
    if cache.exists():raise FileExistsError(cache)
    cache.write_bytes(pickle.dumps((actual,bars,levels,p),protocol=5))
    write('calculation_cache_binding.json',dict(sha256=sha(cache),disabled_full_Q_exact=True,
        source_sha256=before,candidate_code_sha256={p.relative_to(ROOT).as_posix():sha(p)
            for p in (OUT/'candidate').rglob('*.py')}))
    profiles={lv.price:lv.structure for lv in levels}
    verification,witness,prefix_records=checks(bars,p,profiles)
    write('snapshot.json',actual)
    write('preselection.json',[asdict(lv) for lv in levels])
    old={v['price']:v for v in baseline['selection_audit']}
    new={v['price']:v for v in actual['selection_audit']}
    evaluate=load_eval();facts=read(label_path)['facts']
    metrics={name:evaluate(records,records,facts) for name,records in [('baseline',old),('candidate',new)]}
    differences=[]
    for price in sorted(set(old)|set(new)):
        if old.get(price)!=new.get(price):
            differences.append(dict(price=price,before=old.get(price),after=new.get(price)))
    write('all_decision_changes.json',differences)
    exceptions=[]
    params=discovery.structure_params(p);atrs=geometry.atr_series(bars,params.atr_period)
    for price,profile in profiles.items():
        for source in params.automatic_origin_events:
            witness_at=geometry.independent_foreign_confirmation(bars,price,source,params,atrs)
            if witness_at is not None:
                exceptions.append(dict(**witness_at,
                    own_origin_time=geometry.time_of(bars[witness_at['own_origin_index']]),
                    confirmation_time=geometry.time_of(bars[witness_at['confirmation_index']]),
                    foreign_role=source['role']))
    write('scope_exceptions.json',exceptions)
    write('verification.json',dict(checks=verification,passed=len(verification),
        disabled_full_Q_exact=True,witness=witness,prefix_records=prefix_records,
        LP_ATR_and_origin_veto_unchanged=True,
        runtime_unchanged=all(sha(ROOT/rel)==digest for rel,digest in read(OUT/'runtime_before.json').items())))
    assert all(sha(ROOT/rel)==digest for rel,digest in before.items())
    selected_old={p for p,r in old.items() if r['decision']=='kept'}
    selected_new={p for p,r in new.items() if r['decision']=='kept'}
    write('result.json',dict(schema='bounded_foreign_LP1_confirmation_scope_v1',
        full_disabled_Q_parity=True,full_regeneration=True,metrics=metrics,
        baseline_candidate_count=len(old),candidate_count=len(new),
        baseline_eligible_count=sum(r['decision']=='kept' or r['reasons'] in
            [['same_area_qualified_origin'],['too_close_to_stronger_level']] for r in old.values()),
        scope_exceptions=len(exceptions),changed_records=len(differences),
        selected_added=sorted(selected_new-selected_old),selected_removed=sorted(selected_old-selected_new),
        confirmed_author_case=dict(price=117896.7,before=old[117896.7],after=new[117896.7],witness=witness),
        source_sha256=before,code_sha256={p.relative_to(ROOT).as_posix():sha(p) for p in
            [Path(__file__),*(OUT/'candidate').rglob('*.py')]},
        production_promoted=False,active_model_changed=False,profitability_claim=False,
        new_general_author_rule_claim=False,
        limitations=['One reviewed BTC snapshot, not blind generalization.',
                     'Only preknown independently confirmed PN origins and foreign LP1 are covered.',
                     'Original numeric proximity thresholds remain engineering assumptions.',
                     'Foundation, ordinary confirmation and final neighbor selection remain separate.',
                     'Future bar handling in unchanged snapshot wrapper; prefixes checked for this contact.']))
    print(json.dumps(dict(checks_passed=len(verification),metrics={k:{n:v[n] for n in
        ['selected_count','retained_exact','rejected_exact']} for k,v in metrics.items()},
        candidate_count=len(new),scope_exceptions=len(exceptions),
        own_case_after={k:new[117896.7][k] for k in ['decision','reasons','strength_score']}),ensure_ascii=False),flush=True)

if __name__=='__main__':main()
