"""Engineering transfer of KB trade-room ATR to monotone level selection.

The source says less than one calculated daily ATR is close for trade room.
It does NOT explicitly prescribe this structural selection filter. Test that
transfer on frozen currently selected lines, with existing score/tie ordering.
Do not rerun admission, admit fallback lines or backdate the current score.
"""
from copy import deepcopy
import importlib
import math
from pathlib import Path
import selection_ablation as replay

OUT=Path(__file__).resolve().parent
T=replay.T
scale=importlib.import_module(replay.NAME+'.author_scale')

def prune(selected, score, atr):
    if not math.isfinite(atr) or atr <= 0:
        raise ValueError('ATR must be finite and positive')
    if any(not math.isfinite(v.price) or v.price <= 0 or not math.isfinite(score[v.price]) for v in selected):
        raise ValueError('Prices and strength scores must be finite; prices positive')
    kept=[];decisions=[]
    for lv in sorted(selected,key=lambda v:(-score[v.price],v.bsu_index,v.price)):
        conflict=next((old for old in kept if abs(lv.price-old.price)<atr
            and not math.isclose(abs(lv.price-old.price),atr,rel_tol=1e-12,abs_tol=1e-9)),None)
        if conflict is None:
            kept.append(lv)
        else:
            gap=abs(lv.price-conflict.price)
            decisions.append(dict(price=lv.price,decision='rejected',reasons=['nearby_stronger_level_within_snapshot_author_ATR'],
                stronger_price=conflict.price,gap_price=gap,gap_atr=gap/atr,
                gap_percent=gap/min(lv.price,conflict.price)*100,
                strength_score=score[lv.price],stronger_strength_score=score[conflict.price]))
    return kept,decisions

def main():
    atr=scale.author_atr_at(replay.bars[152:],len(replay.bars[152:])-1)
    checks=[]
    def check(name,ok):
        checks.append(dict(name=name,passed=bool(ok)))
        if not ok:raise AssertionError(name)
    check('shared_snapshot_prior_author_ATR',math.isclose(atr,1370.58,abs_tol=1e-8))
    toy=lambda price,index:replay.SimpleNamespace(price=price,bsu_index=index)
    a,b,c=toy(100,0),toy(110,1),toy(109.9,2)
    check('exact_1ATR_gap_is_not_suppressed',len(prune([a,b],{100:3,110:2},10)[0])==2)
    check('less_than_1ATR_suppresses_weaker',len(prune([a,c],{100:3,109.9:2},10)[0])==1)
    check('price_side_symmetric',prune([a,c],{100:2,109.9:3},10)[0][0].price==109.9)
    results=[]
    for name,folder in [('baseline546',T/'inflection_context_resume_20261015/own_origin'),
                        ('shadow641',T/'remaining_BTC_origins_20261015/shadow_removal')]:
        snap=replay.read(folder/'snapshot.json');pre=replay.read(folder/'preselection.json')
        original={r['price']:r for r in snap['selection_audit']}
        records=deepcopy(original)
        check(name+'_all_levels_same_snapshot_ATR',all(math.isclose(v['atr'],atr,abs_tol=1e-8) for v in pre))
        levels={v['price']:replay.SimpleNamespace(**replay.history.rebase_bar_indices(v,152)) for v in pre}
        eligible=[levels[p] for p,r in records.items() if r['decision']=='kept']
        before={lv.price for lv in eligible}
        selected,changes=prune(eligible,{p:r['strength_score'] for p,r in records.items()},atr)
        after={lv.price for lv in selected}
        for change in changes:records[change['price']].update(change)
        check(name+'_monotone_no_fallback',after<=before)
        check(name+'_seven_exact_protected_preserved',all(p in after for p in replay.protected))
        check(name+'_120321_not_reintroduced',120321. not in after)
        check(name+'_123742_and125849_both_preserved',{123742.2,125849.7}<=after)
        check(name+'_no_geometry_score_admission_mutation',all(
            all(records[p][key]==value for key,value in row.items() if key not in ('decision','reasons'))
            for p,row in original.items()))
        check(name+'_source_input_unchanged',original=={r['price']:r for r in replay.read(folder/'snapshot.json')['selection_audit']})
        pair_before=replay.pairs(original);pair_after=replay.pairs(records)
        check(name+'_preferred_selected_identity_unchanged',all(
            old['preferred']==new['preferred'] for old,new in zip(pair_before,pair_after)))
        result=dict(dataset=name,candidates=len(records),before=replay.metrics(original),after=replay.metrics(records),
            selected_before=len(before),selected_after=len(after),removed_selected=sorted(before-after),added_selected=[],
            changes=changes,exact_pairs_before=pair_before,exact_pairs_after=pair_after,
            protected_exact_origins=[dict(price=p,identity=replay.identity(records[p]),decision=records[p]['decision']) for p in replay.protected],
            all_candidate_decisions=[dict(before=replay.compact(original[p]),after=replay.compact(records[p])) for p in records],
            schema_note='Changes includes ATR gap detail omitted from compact all-candidate rows; origin basis and confirmations are unchanged.')
        replay.write(name+'_atr_postfilter_result.json',result);results.append(result)
    output=dict(scope='Isolated monotone post-selection sensitivity, existing1.5% selection retained before new filter.',
        rationale='KB trade-space notion <1calculated D1ATR transferred to neighbor pruning as explicit engineering hypothesis; author confirmed choose stronger qualitatively.',
        author_numeric_rule_claim=False,runtime_changed=False,manual_price_whitelist=False,
        current_strength_ranking_only_no_historical_backdating=True,
        ATR=dict(value=atr,definition='Existing frozen candidate prior/exclude-subject author ATR',
            subject_bar_open=replay.raw[700]['open_time'],latest_included_bar_open=replay.raw[699]['open_time'],
            actual_source_window_first_bar_open=replay.raw[690]['open_time'],
            computed_on_existing549_bar_window=True,formula_source='candidate_own/author_scale.py -> knowledge_bot.scenario_author_atr.closed_author_atr',
            as_of_ms=replay.cutoff),
        checks=checks,
        results=[{k:r[k] for k in ('dataset','candidates','selected_before','selected_after','removed_selected','added_selected','before','after','changes')} for r in results],
        focused_gaps=[dict(prices=[a,b],gap=abs(a-b),gap_ATR=abs(a-b)/atr,gap_percent=abs(a-b)/min(a,b)*100)
            for a,b in [(74900,76200.9),(123742.2,125849.7),(74900,73653.6)]],
        conclusion='No observed protected-selection regression in these two frozen sets; proceed only to isolated generic implementation/causal tests. Shadow provenance graph remains incomplete and unpromotable.',
        limitations=['Current ATR changes with volatility; this does not establish historical-prefix or multi-symbol performance.',
            'The prior/exclude-subject timing is inherited from frozen current geometry; a different current ATR timing is not silently substituted.',
            'Both exact foundation labels and active-set selections must remain separately traceable.',
            'Four comparison endpoints are absent from the candidate sets; unknown labels remain unknown.',
            'March16 own inflection is not fixed by changing selection.'],
        source_SHA256=[dict(path=p.relative_to(replay.ROOT).as_posix(),sha256=replay.sha(p)) for p in [
            Path(__file__),OUT/'selection_ablation.py',OUT/'primary_contexts.json',
            replay.CANDIDATE/'author_scale.py',replay.ROOT/'knowledge_bot/scenario_author_atr.py']])
    replay.write('atr_postfilter_result.json',output)
    print([(r['dataset'],r['selected_before'],r['selected_after'],r['removed_selected']) for r in results])

if __name__=='__main__':main()
