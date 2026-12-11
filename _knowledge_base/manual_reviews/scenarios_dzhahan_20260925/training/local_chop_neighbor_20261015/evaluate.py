"""Full BTC replay and causal/structural counterexamples for final pruning."""
from copy import deepcopy
from dataclasses import asdict
import importlib,importlib.util,sys
from prepare import OUT,T,ROOT,BASE,Q,read,sha,write

sys.path[:0]=[str(Q),str(ROOT)]
NAME='_local_chop_neighbor_candidate'
spec=importlib.util.spec_from_file_location(NAME,OUT/'candidate/__init__.py',submodule_search_locations=[str(OUT/'candidate')])
package=importlib.util.module_from_spec(spec);sys.modules[NAME]=package;spec.loader.exec_module(package)
snapshot=importlib.import_module(NAME+'.snapshot')
discovery=importlib.import_module(NAME+'.engine.level_discovery')
selector=importlib.import_module(NAME+'.engine.level_selection')
local=importlib.import_module(NAME+'.engine.local_chop_selection')

def main():
    checks={}
    def check(name,value):
        assert value,name
        checks[name]=True
    old_snapshot=read(BASE/'snapshot.json')
    source=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
    raw=read(source)['bars'];saved={}
    select=selector.select_working_levels;prune=selector.prune_local_chop_neighbors
    def capture(bars,levels,p,audit=None):
        disabled=[];selector.prune_local_chop_neighbors=lambda b,s,r:s
        try:select(bars,deepcopy(levels),p,audit=disabled)
        finally:selector.prune_local_chop_neighbors=prune
        saved.update(bars=bars,levels=deepcopy(levels),disabled=disabled)
        return select(bars,levels,p,audit=audit)
    selector.select_working_levels=capture
    try:actual=snapshot.discover_author_daily_levels(raw,old_snapshot['as_of_ms'])
    finally:selector.select_working_levels=select
    offset=next(i for i,b in enumerate(raw) if b['open_time_ms']==saved['bars'][0].open_time)
    check('disabled_pruning_exact_baseline_546',discovery.rebase_bar_indices(saved['disabled'],offset)==old_snapshot['selection_audit'])
    old={r['price']:r for r in old_snapshot['selection_audit']}
    new={r['price']:r for r in actual['selection_audit']}
    pre=[asdict(v) for v in saved['levels']]
    check('full_preselection_geometry_unchanged',
        [{k:v for k,v in r.items() if k!='selection'} for r in pre]==
        [{k:v for k,v in r.items() if k!='selection'} for r in read(BASE/'preselection.json')])
    changes=[dict(price=p,before=old[p],after=r) for p,r in new.items() if old[p]!=r]
    check('exactly_one_changed_record',len(changes)==1 and changes[0]['price']==119844.9)
    check('all_scores_and_foundations_preserved',all(
        {k:v for k,v in r.items() if k not in ['decision','reasons','local_chop_neighbor']}==
        {k:v for k,v in old[p].items() if k not in ['decision','reasons','local_chop_neighbor']} for p,r in new.items()))
    selected=lambda rows:{p for p,r in rows.items() if r['decision']=='kept'}
    check('monotone_selection_only_119844_removed',selected(new)==selected(old)-{119844.9})
    check('July10_preserved_and_120321_not_resurrected',117896.7 in selected(new) and 120321. not in selected(new))
    check('independent_strong_counterexamples_preserved',all(p in selected(new) for p in [123742.2,125849.7,94000.,81787.]))
    # Original local index scale is used here; snapshot rebasing is tested below.
    records={r['price']:r for r in saved['disabled']}
    levels={v.price:v for v in saved['levels']}
    bars=saved['bars'];child=levels[119844.9];parent=levels[117896.7]
    relation=local.local_chop_neighbor_relation(bars,child,parent,records)
    check('observed_relation_present',relation is not None)
    check('full_history_rebase_matches_runtime',discovery.rebase_bar_indices(relation,offset)==new[119844.9]['local_chop_neighbor'])
    check('score_asof_not_backdated_to_geometric_known',relation['known_index']==len(bars)-1 and relation['geometry_known_index']<relation['known_index'])
    def probe(mutator):
        c=deepcopy(child);p=deepcopy(parent);r=deepcopy(records)
        mutator(c,p,r)
        return local.local_chop_neighbor_relation(bars,c,p,r)
    check('unselected_parent_cannot_suppress',probe(lambda c,p,r:r[p.price].update(decision='rejected')) is None)
    check('weaker_parent_cannot_suppress',probe(lambda c,p,r:r[p.price].update(strength_score=r[c.price]['strength_score'])) is None)
    check('own_PN_child_protected',probe(lambda c,p,r:c.basis_tags.append('paranormal_bar')) is None)
    check('own_PN_route_child_protected',probe(lambda c,p,r:r[c.price]['origin_evidence'].update(confirmed_PN_research_route=True)) is None)
    check('confirmed_inflection_child_protected',probe(lambda c,p,r:r[c.price].update(confirmed_inflection=True)) is None)
    check('mirror_child_protected',probe(lambda c,p,r:c.structure.update(mirror_pair=[c.bsu_index,c.bsu_index+1])) is None)
    check('reinforced_round_child_protected',probe(lambda c,p,r:c.structure.update(reinforced_round_origin={'indices':[c.bsu_index]})) is None)
    check('higher_timeframe_child_protected',probe(lambda c,p,r:setattr(c,'higher_timeframe_confirmed',True)) is None)
    check('later_parent_cannot_claim_earlier_child',probe(lambda c,p,r:setattr(p,'bsu_index',c.bsu_index)) is None)
    check('PN_tag_without_independent_confirmation_insufficient',probe(lambda c,p,r:r[p.price]['origin_evidence'].update(confirmed_PN_research_route=False)) is None)
    check('unknown_parent_confirmation_not_used',probe(lambda c,p,r:r[p.price]['origin_evidence'].update(PN_route_known_index=None)) is None)
    check('future_parent_confirmation_not_used',probe(lambda c,p,r:r[p.price]['origin_evidence'].update(PN_route_known_index=len(bars))) is None)
    check('missing_parent_chop_not_inferred_from_channel',probe(lambda c,p,r:r[p.price]['interaction_chopping'].update(runs=[])) is None)
    check('missing_child_channel_not_inferred_from_chop',probe(lambda c,p,r:c.structure.update(channels=[])) is None)
    def move_origin_out_of_runs(c,p,r):
        for run in r[p.price]['interaction_chopping']['runs']:
            if c.bsu_index in run['indices']:run['indices'].remove(c.bsu_index)
    check('gap_between_chop_runs_not_bridged',probe(move_origin_out_of_runs) is None)
    def future_channels(c,p,r):
        for channel in c.structure.get('channels',[]):channel['known_time']='2099-01-01T00:00:00+00:00'
    check('future_channel_confirmation_not_used',probe(future_channels) is None)
    def earlier_windows(c,p,r):
        for channel in c.structure.get('channels',[]):channel['start_index']=p.bsu_index
    check('parent_not_before_window_is_insufficient',probe(earlier_windows) is None)
    # Verify H/L symmetry by reflecting only the geometry used by this relation.
    c=deepcopy(child);p=deepcopy(parent);r=deepcopy(records);axis=400000.
    old_c,old_p=c.price,p.price;c.price=axis-old_c;p.price=axis-old_p
    r[c.price]=r.pop(old_c);r[p.price]=r.pop(old_p)
    for lv in [c,p]:lv.structure['kind']='L'
    for channel in c.structure['channels']:
        channel['lower'],channel['upper']=axis-channel['upper'],axis-channel['lower']
    mirrored=local.local_chop_neighbor_relation(bars,c,p,r)
    check('mirrored_L_relation_matches_H',mirrored is not None and mirrored['geometry_known_index']==relation['geometry_known_index'])
    check('runtime_and_model_unchanged',all(sha(ROOT/p)==h for p,h in read(OUT/'runtime_before.json').items()))
    spec=importlib.util.spec_from_file_location('_neighbor_metric',T/'own_stop_selection_20261014/selection_ablation.py')
    metric=importlib.util.module_from_spec(spec);spec.loader.exec_module(metric)
    facts=read(T/'level_origin_learning_20261014/label_eligibility.json')['facts']
    metrics={k:metric.exact_evaluation(rows,rows,facts) for k,rows in [('baseline',old),('candidate',new)]}
    pairs=[]
    for pair in read(BASE/'source_preferences_v7.json')['preferences']:
        if not pair['exact_origin_learning_eligible']:continue
        out=dict(id=pair['id'])
        for side in ['preferred','disfavored']:
            identity=pair[side]['observed_OHLC_identity'];price=identity['observed_wick_price']
            exact=price in new and new[price]['bsu_time'][:10]==identity['bar_open_UTC'][:10]
            out[side]=dict(price=price,exact_candidate_present=exact,
                before=old[price]['decision'] if exact else None,after=new[price]['decision'] if exact else None)
        pairs.append(out)
    write('snapshot.json',actual);write('preselection.json',pre)
    write('all_changed_decisions.json',changes);write('exact_pair_evaluation.json',pairs)
    write('verification.json',dict(checks=checks,passed=len(checks),all_passed=True,index_offset=offset))
    write('result.json',dict(schema='local_chop_neighbor_working_selection_v1',candidate_count=len(new),
        selected_before=len(selected(old)),selected_after=len(selected(new)),selected_removed=sorted(selected(old)-selected(new)),
        selected_added=sorted(selected(new)-selected(old)),metrics=metrics,exact_author_pairs=len(pairs),
        focus_relation=new[119844.9]['local_chop_neighbor'],
        latest_author_withdrawal_119844_satisfied=True,legacy_negative66_does_not_include_this_new_label=True,
        weights_changed=False,spacing_threshold_changed=False,manual_price_veto=False,
        production_promoted=False,model_refitted=False,
        limitations=['Reviewed BTC subset, not blind generalization or profitability.',
            'A conservative structural subset; not every local level is prohibited.',
            'Relation is evaluated at current as-of; lower geometric known time is not an early discovery claim.']))
    print(__import__('json').dumps(dict(checks=len(checks),candidates=len(new),selected=len(selected(new)),
        removed=sorted(selected(old)-selected(new)),added=sorted(selected(new)-selected(old)),
        geometry_known_index=relation['geometry_known_index']+offset,
        metrics={k:{n:v[n] for n in ['retained_exact','rejected_exact']} for k,v in metrics.items()})),flush=True)

if __name__=='__main__':main()
