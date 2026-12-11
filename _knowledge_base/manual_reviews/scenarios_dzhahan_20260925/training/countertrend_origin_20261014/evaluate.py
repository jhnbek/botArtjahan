"""Full-corpus paired replay, causality and origin-role regression checks."""
from copy import deepcopy
from dataclasses import asdict
from types import SimpleNamespace
import importlib
import importlib.util
import sys
from prepare import OUT, T, ROOT, BASE, Q, read, sha, write

sys.path[:0] = [str(Q), str(ROOT)]
NAME='_countertrend_origin_candidate'
spec=importlib.util.spec_from_file_location(NAME,OUT/'candidate/__init__.py',submodule_search_locations=[str(OUT/'candidate')])
package=importlib.util.module_from_spec(spec);sys.modules[NAME]=package;spec.loader.exec_module(package)
snapshot=importlib.import_module(NAME+'.snapshot')
discovery=importlib.import_module(NAME+'.engine.level_discovery')
selector=importlib.import_module(NAME+'.engine.level_selection')
pn=importlib.import_module(NAME+'.pn')

def main():
    checks={}
    def check(name, value):
        assert value, name
        checks[name]=True
    baseline=read(BASE/'snapshot.json')
    raw_path=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
    raw=read(raw_path)['bars']
    saved={}
    normalize=discovery.normalize_origin_classification
    select=selector.select_working_levels
    def normalize_capture(bars,levels,p,sp,atrs):
        saved.update(before=deepcopy(levels),sp=sp,atrs=atrs)
        normalize(bars,levels,p,sp,atrs)
    def select_capture(bars,levels,p,audit=None):
        disabled=[]
        select(bars,deepcopy(saved['before']),p,audit=disabled)
        saved.update(bars=bars,levels=deepcopy(levels),p=p,disabled=disabled)
        return select(bars,levels,p,audit=audit)
    discovery.normalize_origin_classification=normalize_capture
    selector.select_working_levels=select_capture
    try: actual=snapshot.discover_author_daily_levels(raw,baseline['as_of_ms'])
    finally:
        discovery.normalize_origin_classification=normalize
        selector.select_working_levels=select
    bars=saved['bars']; levels=saved['levels']; p=saved['p']; sp=saved['sp']; atrs=saved['atrs']
    offset=next(i for i,b in enumerate(raw) if b['open_time_ms']==bars[0].open_time)
    check('exact_disabled_replay_all_546',discovery.rebase_bar_indices(saved['disabled'],offset)==baseline['selection_audit'])
    old={r['price']:r for r in baseline['selection_audit']}; new={r['price']:r for r in actual['selection_audit']}
    check('all_origin_identities_unchanged',{(v['price'],v['bsu_time']) for v in old.values()}=={(v['price'],v['bsu_time']) for v in new.values()})
    before={v.price:v for v in saved['before']}
    changes=[]; additions=[]; removed_stops=[]
    for level in levels:
        prior=before[level.price]
        for key in asdict(level):
            if key!='basis_tags': assert asdict(prior)[key]==asdict(level)[key],(level.price,key)
        added=set(level.basis_tags)-set(prior.basis_tags)
        removed=set(prior.basis_tags)-set(level.basis_tags)
        assert added<= {'paranormal_bar'} and removed<= {'strong_movement_stop'}
        if added or removed:
            changes.append(dict(price=level.price,bsu_time=level.bsu_time,before=prior.basis_tags,after=level.basis_tags))
        if removed:removed_stops.append(level.price)
        if added:
            i=level.bsu_index; bar=bars[i]
            kind='H' if discovery.exact_price(bar.high,level.price) else 'L'
            assert discovery.exact_price(bar.high if kind=='H' else bar.low,level.price)
            assert not discovery.contact_is_excluded(bar,level.price,kind,atrs[i],sp)
            assert any(e['index']==i and e['kind']==kind and e.get('confirms_level') and not e.get('entry_context_only') for e in level.structure['events'])
            observed=pn.paranormal_observation(bars,i,interval_ms=86400000)
            assert observed['confirmed'] is True
            assert observed==pn.paranormal_observation(bars[:i+1],i,interval_ms=86400000)
            additions.append(dict(price=level.price,date=level.bsu_time,kind=kind,
                range_atr=(bar.high-bar.low)/observed['scale']['value'],observation=observed))
    check('only_own_PN_and_unsupported_stop_tags_changed',True)
    check('all_new_PN_exact_own_ordinary_nonexcluded_contacts',True)
    check('all_new_PN_same_prior_author_ATR_and_prefix_equal',True)
    check('all_geometry_exclusions_and_known_dates_preserved',True)
    check('no_span_only_stop_tags_survive',all('strong_movement_stop' not in v.basis_tags for v in levels))
    immutable_keys=['bsu_index','bsu_time','reaction_episodes','clean_contact_count','min_distance_percent',
        'confirmed_inflection','interaction_chopping','origin_evidence','stopping_contacts']
    # channel_context includes a score comparison with neighboring boundaries;
    # it is a selection consequence, unlike the unchanged observed channels.
    mismatches=[(price,k) for price,row in new.items() for k in immutable_keys if old[price].get(k)!=row.get(k)]
    if mismatches: print('Unexpected immutable field differences:',mismatches,flush=True)
    check('all_foundation_admission_reactions_LP_chop_unchanged',
        all(old[price].get(k)==row.get(k) for price,row in new.items() for k in immutable_keys))
    # Isolate withdrawal of the descriptive span-only stop tag from PN scoring.
    stop_only=deepcopy(saved['before'])
    for lv in stop_only:lv.basis_tags=[t for t in lv.basis_tags if t!='strong_movement_stop']
    stop_audit=[];select(bars,stop_only,p,audit=stop_audit)
    check('stop_tag_removal_alone_does_not_change_selection',discovery.rebase_bar_indices(stop_audit,offset)==baseline['selection_audit'])
    # Exercise the own-observation guard with both actual H and mirrored L.
    target=deepcopy(next(v for v in saved['before'] if v.price==117896.7))
    def normalized(lv, input_bars=bars, input_sp=sp, input_atrs=atrs):
        lv=deepcopy(lv);lv.basis_tags=[t for t in lv.basis_tags if t!='paranormal_bar']
        normalize(input_bars,[lv],p,input_sp,input_atrs)
        return 'paranormal_bar' in lv.basis_tags
    check('structural_own_H_gets_PN',normalized(target))
    foreign=deepcopy(target)
    foreign.structure['events']=[e for e in foreign.structure['events'] if e['index']!=foreign.bsu_index]
    check('foreign_PN_contact_cannot_replace_own_origin',not normalized(foreign))
    false_breakout=deepcopy(target)
    for e in false_breakout.structure['events']:
        if e['index']==false_breakout.bsu_index:e.update(confirms_level=False,entry_context_only=True)
    check('own_LP_not_used_as_new_PN_foundation',not normalized(false_breakout))
    missing_atrs=list(atrs);missing_atrs[target.bsu_index]=None
    check('missing_scale_not_filled_by_old_ATR',not normalized(target,input_atrs=missing_atrs))
    mirrored=[discovery.Bar(b.open_time,400000-b.open,400000-b.low,400000-b.high,400000-b.close,b.volume) for b in bars]
    low=deepcopy(target);low.price=400000-target.price
    low.structure={'events':[dict(index=low.bsu_index,kind='L',confirms_level=True,entry_context_only=False)]}
    empty_sp=discovery.structure_params(discovery.DiscoveryParams())
    check('mirrored_own_L_gets_same_PN',normalized(low,input_bars=mirrored,input_sp=empty_sp))
    check('actual_PN_unknown_without_prior_history',pn.paranormal_observation([bars[target.bsu_index]],0,interval_ms=86400000)['confirmed'] is None)
    check('July10_PN_added',any(a['price']==117896.7 for a in additions))
    check('July10_does_not_gain_invented_own_reversal',not new[117896.7]['origin_evidence']['own_reactions'] and not new[117896.7]['confirmed_inflection'])
    check('Aug22_still_not_main_movement_stop',not new[117374.5]['origin_evidence']['own_reactions'] and not new[117374.5]['confirmed_inflection'])
    check('Aug23_rejected_origin_stays_rejected',new[116998.]['decision']=='rejected' and not new[116998.]['reaction_episodes'])
    check('81787_later_confirmation_preserved',new[81787.]['decision']=='kept' and new[81787.]['reaction_episodes']==old[81787.]['reaction_episodes'])
    check('runtime_and_model_unchanged',all(sha(ROOT/path)==digest for path,digest in read(OUT/'runtime_before.json').items()))
    spec=importlib.util.spec_from_file_location('_countertrend_exact_eval',T/'own_stop_selection_20261014/selection_ablation.py')
    evaluator=importlib.util.module_from_spec(spec);spec.loader.exec_module(evaluator)
    labels=read(T/'level_origin_learning_20261014/label_eligibility.json')['facts']
    metrics={name:evaluator.exact_evaluation(records,records,labels) for name,records in [('baseline',old),('candidate',new)]}
    selected=lambda rows:{price for price,row in rows.items() if row['decision']=='kept'}
    pairs=[]
    for pair in read(OUT/'source_preferences_v4.json')['preferences']:
        if not pair['exact_origin_learning_eligible']:continue
        record={'id':pair['id']}
        for side in ['preferred','disfavored']:
            identity=pair[side]['observed_OHLC_identity'];price=identity['observed_wick_price'];date=identity['bar_open_UTC'][:10]
            exact=price in new and new[price]['bsu_time'][:10]==date
            record[side]=dict(price=price,date=date,exact_candidate_present=exact,
                before=old[price]['decision'] if exact else None,after=new[price]['decision'] if exact else None)
        pairs.append(record)
    write('snapshot.json',actual);write('preselection.json',[asdict(lv) for lv in levels])
    write('classification_changes.json',changes);write('new_PN_observations.json',additions)
    write('all_decision_changes.json',[dict(price=price,before=old[price],after=row) for price,row in new.items() if old[price]!=row])
    write('exact_pair_evaluation.json',pairs)
    write('verification.json',dict(checks=checks,passed=len(checks),all_passed=all(checks.values()),index_offset=offset))
    write('result.json',dict(schema='own_PN_class_and_stop_role_separation_v1',candidate_count=len(new),
        new_own_PN_tags=len(additions),span_only_stop_tags_removed=len(removed_stops),metrics=metrics,
        selected_added=sorted(selected(new)-selected(old)),selected_removed=sorted(selected(old)-selected(new)),
        comparison={str(price):dict(before=old[price],after=new[price]) for price in [117374.5,117896.7]},
        exact_author_pairs=len(pairs),fully_present_author_pairs=sum(all(r[s]['exact_candidate_present'] for s in ['preferred','disfavored']) for r in pairs),
        numeric_weights_changed=False,production_promoted=False,active_model_changed=False,model_refitted=False,
        broad_trend_detector_implemented=False,author_labels_are_detector_inputs=False,
        source_sha256={p.relative_to(ROOT).as_posix():sha(p) for p in [raw_path,BASE/'snapshot.json',OUT/'source_preferences_v4.json']},
        code_sha256={p.relative_to(ROOT).as_posix():sha(p) for p in [OUT/'prepare.py',OUT/'evaluate.py',*(OUT/'candidate').rglob('*.py')]},
        limitations=['Reviewed BTC corpus; not blind profitability.',
            'Removal of an unsupported stop tag is not a learned broad-trend detector.',
            'Own PN class does not grant admission or guarantee neighbor priority.']))
    print(__import__('json').dumps(dict(checks=len(checks),PN_added=len(additions),stop_tags_removed=len(removed_stops),
        added=sorted(selected(new)-selected(old)),removed=sorted(selected(old)-selected(new)),
        metrics={k:{n:v[n] for n in ['selected_count','retained_exact','rejected_exact']} for k,v in metrics.items()}),ensure_ascii=False),flush=True)

if __name__=='__main__': main()
