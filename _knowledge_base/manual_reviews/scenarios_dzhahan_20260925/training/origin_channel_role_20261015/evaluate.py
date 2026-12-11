"""Paired full-corpus replay: only causal PN/channel attribution may change."""
from copy import deepcopy
from dataclasses import asdict
from types import SimpleNamespace
import importlib
import importlib.util
import sys
from prepare import OUT, T, ROOT, BASE, Q, read, sha, write

sys.path[:0] = [str(Q), str(ROOT)]
NAME = '_origin_channel_role_candidate'
spec = importlib.util.spec_from_file_location(NAME, OUT/'candidate/__init__.py',
    submodule_search_locations=[str(OUT/'candidate')])
package = importlib.util.module_from_spec(spec)
sys.modules[NAME] = package
spec.loader.exec_module(package)
snapshot = importlib.import_module(NAME+'.snapshot')
discovery = importlib.import_module(NAME+'.engine.level_discovery')
selector = importlib.import_module(NAME+'.engine.level_selection')

def main():
    checks = {}
    def check(name, value):
        assert value, name
        checks[name] = True
    baseline = read(BASE/'snapshot.json')
    source = T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
    raw = read(source)['bars']
    saved = {}
    select = selector.select_working_levels
    guard = selector.prior_confirmed_PN_foundation
    def capture(bars, levels, p, audit=None):
        disabled = []
        selector.prior_confirmed_PN_foundation = lambda *args: False
        try: select(bars, deepcopy(levels), p, audit=disabled)
        finally: selector.prior_confirmed_PN_foundation = guard
        saved.update(bars=bars, levels=deepcopy(levels), disabled=disabled)
        return select(bars, levels, p, audit=audit)
    selector.select_working_levels = capture
    try: actual = snapshot.discover_author_daily_levels(raw, baseline['as_of_ms'])
    finally: selector.select_working_levels = select
    offset = next(i for i,b in enumerate(raw) if b['open_time_ms']==saved['bars'][0].open_time)
    check('disabled_guard_exact_baseline_replay_546',
        discovery.rebase_bar_indices(saved['disabled'],offset)==baseline['selection_audit'])
    before = {r['price']:r for r in baseline['selection_audit']}
    after = {r['price']:r for r in actual['selection_audit']}
    pre = [asdict(lv) for lv in saved['levels']]
    old_pre = read(BASE/'preselection.json')
    # The baseline selector stores its audit back on the objects; preselection
    # here was captured before selection. All observed geometry is invariant.
    check('all_preselection_geometry_unchanged',
        [{k:v for k,v in r.items() if k!='selection'} for r in pre] ==
        [{k:v for k,v in r.items() if k!='selection'} for r in old_pre])
    immutable = ['bsu_index','bsu_time','reaction_episodes','clean_contact_count',
        'min_distance_percent','confirmed_inflection','interaction_chopping',
        'origin_evidence','stopping_contacts','type_confluence']
    check('all_foundations_reactions_LP_ATR_PN_unchanged',
        len(after)==546 and before.keys()==after.keys() and
        all(before[p].get(k)==r.get(k) for p,r in after.items() for k in immutable))
    affected = []
    for price, row in after.items():
        if 'later_channel_confirmation_context' not in row: continue
        prior = before[price]
        for channel in row['later_channel_confirmation_context']:
            check('guard_%s_%s' % (price,channel['start_index']),
                guard(SimpleNamespace(bsu_index=row['bsu_index']),row,channel))
            assert channel in prior.get('channel_context',[])
        affected.append(dict(price=price,bsu_time=row['bsu_time'],
            before_score=prior['strength_score'],after_score=row['strength_score'],
            before_decision=prior['decision'],after_decision=row['decision'],
            PN_known_index=row['origin_evidence']['PN_route_known_index'],
            later_context=row['later_channel_confirmation_context'],
            remaining_penalty_context=row.get('channel_context',[])))
    check('only_guarded_origins_change_score', all(
        p in {r['price'] for r in affected} or before[p]['strength_score']==r['strength_score']
        for p,r in after.items()))
    check('July10_scores_above_July28',after[117896.7]['strength_score']>after[119844.9]['strength_score'])
    check('July28_score_not_manually_lowered',before[119844.9]['strength_score']==after[119844.9]['strength_score'])
    check('July10_no_invented_own_reversal',not after[117896.7]['origin_evidence']['own_reactions'])
    target = deepcopy(after[117896.7])
    level = SimpleNamespace(bsu_index=target['bsu_index'])
    channel = target['later_channel_confirmation_context'][0]
    known = target['origin_evidence']['PN_route_known_index']
    def variant(mutator):
        d = deepcopy(target); l = deepcopy(level); c = deepcopy(channel)
        mutator(d,l,c)
        return guard(l,d,c)
    check('PN_tag_without_confirmed_own_route_not_exempt',not variant(
        lambda d,l,c:d['origin_evidence'].update(confirmed_PN_research_route=False)))
    check('unknown_PN_time_not_exempt',not variant(
        lambda d,l,c:d['origin_evidence'].update(PN_route_known_index=None)))
    check('PN_confirmation_during_reaction_not_backdated',not variant(
        lambda d,l,c:d['origin_evidence'].update(PN_route_known_index=d['reaction_episodes'][0]['best']['known_index'])))
    check('same_contact_bar_confirmation_not_known_at_open',not variant(
        lambda d,l,c:d['origin_evidence'].update(PN_route_known_index=d['reaction_episodes'][0]['best']['index'])))
    check('origin_at_window_start_not_exempt',not variant(lambda d,l,c:c.update(start_index=l.bsu_index)))
    check('origin_inside_window_not_exempt',not variant(lambda d,l,c:c.update(start_index=l.bsu_index-1)))
    check('empty_contacts_not_exempt',not variant(lambda d,l,c:d.update(reaction_episodes=[])))
    check('one_contact_before_PN_known_blocks_exemption',not variant(
        lambda d,l,c:d['reaction_episodes'].append(dict(best=dict(index=known-1,known_index=known+5)))))
    check('impossible_PN_time_before_origin_not_exempt',not variant(
        lambda d,l,c:d['origin_evidence'].update(PN_route_known_index=l.bsu_index-1)))
    # Symmetric H/L attribution: no price, side, symbol or date is read.
    check('guard_is_translation_invariant_for_history_slice',
        guard(SimpleNamespace(bsu_index=level.bsu_index-offset),
            discovery.rebase_bar_indices(target,-offset),discovery.rebase_bar_indices(channel,-offset)))
    check('runtime_and_model_unchanged',all(sha(ROOT/p)==h for p,h in read(OUT/'runtime_before.json').items()))
    spec = importlib.util.spec_from_file_location('_channel_metric',T/'own_stop_selection_20261014/selection_ablation.py')
    metric = importlib.util.module_from_spec(spec);spec.loader.exec_module(metric)
    facts = read(T/'level_origin_learning_20261014/label_eligibility.json')['facts']
    metrics = {key:metric.exact_evaluation(rows,rows,facts) for key,rows in [('baseline',before),('candidate',after)]}
    selected = lambda rows:{p for p,r in rows.items() if r['decision']=='kept'}
    pairs = []
    for pair in read(OUT/'source_preferences_v7.json')['preferences']:
        if not pair['exact_origin_learning_eligible']: continue
        output = dict(id=pair['id'])
        for side in ['preferred','disfavored']:
            identity = pair[side]['observed_OHLC_identity']
            price = identity['observed_wick_price'];date=identity['bar_open_UTC'][:10]
            exact = price in after and after[price]['bsu_time'][:10]==date
            output[side] = dict(price=price,date=date,exact_candidate_present=exact,
                before=before[price]['decision'] if exact else None,after=after[price]['decision'] if exact else None,
                before_score=before[price]['strength_score'] if exact else None,
                after_score=after[price]['strength_score'] if exact else None)
        pairs.append(output)
    write('snapshot.json',actual)
    write('preselection.json',pre)
    write('affected_origins.json',affected)
    write('all_changed_decisions.json',[dict(price=p,before=before[p],after=r) for p,r in after.items() if before[p]!=r])
    write('exact_pair_evaluation.json',pairs)
    write('verification.json',dict(checks=checks,all_passed=True,passed=len(checks),index_offset=offset))
    result = dict(schema='prior_PN_foundation_later_channel_attribution_v1',candidate_count=len(after),
        affected_count=len(affected),metrics=metrics,selected_added=sorted(selected(after)-selected(before)),
        selected_removed=sorted(selected(before)-selected(after)),exact_author_pairs=len(pairs),
        focus={str(p):dict(before=before[p],after=after[p]) for p in [117896.7,119844.9,120321.]},
        numerical_weights_changed=False,spacing_threshold_changed=False,production_promoted=False,
        model_refitted=False,local_chop_origin_detector_implemented=False,author_labels_are_detector_inputs=False,
        source_bindings={p.relative_to(ROOT).as_posix():sha(p) for p in [source,BASE/'snapshot.json',OUT/'source_preferences_v7.json']},
        limitations=['Historical reviewed BTC corpus, not blind validation or profitability.',
            'Observed channel windows do not identify the original birth of a chop.',
            'General automatic removal of a local neighbor still requires origin/parent-chop recognition.'])
    write('result.json',result)
    print(__import__('json').dumps(dict(checks=len(checks),affected=len(affected),added=result['selected_added'],
        removed=result['selected_removed'],focus={str(p):after[p]['strength_score'] for p in [117896.7,119844.9]},
        metrics={k:{n:v[n] for n in ['selected_count','retained_exact','rejected_exact']} for k,v in metrics.items()})),flush=True)

if __name__ == '__main__': main()
