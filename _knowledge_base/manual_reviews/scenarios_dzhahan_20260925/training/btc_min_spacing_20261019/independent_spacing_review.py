"""Independent bounded review; writes only independent_spacing_review.json.

Uses saved raw598 and cached PN context. Does not run discovery or PN graph.
Technical floor correctness and unresolved author-quality choices are separate.
"""
from copy import deepcopy
from itertools import permutations, combinations
import hashlib
import importlib
import importlib.util
import json
from math import isclose
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import patch

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
ROOT=next(p for p in HERE.parents if (p/'knowledge_bot').is_dir())
T=HERE.parent
BASE=T/'author_90025_review_20261019'
bindings={}
checks={}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def bind(p):bindings[p.relative_to(ROOT).as_posix()]=sha(p)
def read(p):bind(p);return json.loads(p.read_text(encoding='utf-8-sig'))
def module(name,p):
    bind(p)
    spec=importlib.util.spec_from_file_location(name,p)
    m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m
def check(name,passed):checks[name]=bool(passed)
def f(items):
    return ([SimpleNamespace(price=p,bsu_index=i,bsu_time=str(i)) for p,s,i in items],
            {p:dict(price=p,strength_score=s,decision='kept',reasons=[]) for p,s,i in items})

def main():
    implementation=read(HERE/'spacing_review.json')
    saved=read(HERE/'result/snapshot.json')
    savedrows=read(HERE/'result/preselection.json')
    savedworking=read(HERE/'result/working_selection.json')
    prefs=read(HERE/'source_preferences_v18.json')
    instruction=read(HERE/'author_instruction.json')
    primary=read(HERE/'kb_alignment.json')
    atr=read(HERE/'atr_conversion.json')
    bind(HERE/'atr_conversion.py')
    mismatches=[]
    for report in (implementation,primary,atr):
        for rel,expected in report.get('source_hashes',{}).items():
            p=ROOT/rel
            if not p.exists() or sha(p)!=expected:mismatches.append(rel)
            if p.exists():bind(p)
    check('frozen_implementation_KB_ATR_source_bindings_match',not mismatches)
    check('implementation_tests_and_saved_replays_pass',implementation['all_checks_passed'])
    check('ATR_20_causal_checks_pass',atr['all_checks_passed'] and len(atr['checks'])==20)
    cases={r['id']:r for r in atr['results']}
    check('May12_separate_exact_base_100688',all([v['reference_price'] for v in cases[k]['conversions']]==[100688.] for k in ('second_May12_at_open','second_May12_after_close')))
    check('May15_primary_does_not_use_August_ATR',atr['main_period']=='2025-05-15' and isclose(cases['main_May15_at_open']['author_ATR_USD'],2938.28))

    harness=module('_independent_spacing_fixture',T/'confirmed_limit_strength_20261019/mechanism_experiment.py')
    c=harness.fixture(HERE/'candidate')
    bindings.update(c['bindings'])
    selection=c['selection']
    helper=importlib.import_module(selection.__package__+'.btc_spacing')
    discovery=c['d']
    snapshot=importlib.import_module(selection.__package__.split('.')[0]+'.snapshot')
    pn=importlib.import_module(selection.__package__+'.historical_PN_context')
    def apply(items,symbol='BTCUSDT',interval='1d'):
        levels,records=f(items)
        out=helper.prune_btc_working_spacing(levels,records,symbol=symbol,interval=interval)
        return [x.price for x in out],records

    noops=[]
    for symbol,interval in [(None,'1d'),('ETHUSDT','1d'),('WBTCUSDT','1d'),('ETHBTC','1d'),('BTCDOMUSDT','1d'),('BTCUSDT','1h'),('BTCUSDT','1w'),('BTCUSDT',None)]:
        levels,records=f([(100.,9.,0),(102.,5.,1)]);before=deepcopy(records)
        out=helper.prune_btc_working_spacing(levels,records,symbol=symbol,interval=interval)
        noops.append(out==levels and before==records)
    check('nonBTC_missing_symbol_nonD1_are_exact_noops',all(noops))
    check('BTC_aliases_enable_D1_only',all(apply([(100.,9.,0),(102.,5.,1)],symbol=s)[0]==[100.] for s in ['BTC','BTCUSDT','BTCUSD','BTCUSDC','btc/usdt','BTC-USD']))
    check('raw_policy_disabled',not helper.btc_spacing_policy('BTCUSDT',interval='1d',working_selection=False)['enabled'])
    check('strict_below_exact_equal_above_boundary',apply([(100.,9.,0),(103.49999,5.,1)])[0]==[100.] and apply([(100.,9.,0),(103.5,5.,1)])[0]==[100.,103.5] and apply([(100.,9.,0),(103.50001,5.,1)])[0]==[100.,103.50001])
    check('symmetric_min_price_denominator',apply([(103.5,9.,0),(100.,5.,1)])[0]==[103.5,100.])
    orderchecks=[]
    for perm in permutations([(100.,3.,0),(102.,9.,1),(106.,2.,2)]):
        out,records=apply(perm)
        orderchecks.append(out==[p for p,s,i in perm if p in (102.,106.)] and all(records[p]['strength_score']==s for p,s,i in perm))
    check('higher_score_wins_input_permutations_survivor_order_and_scores_preserved',all(orderchecks))
    out,records=apply([(102.,5.,2),(100.,5.,1)])
    check('equal_score_earlier_origin_tie_is_not_claimed_stronger',out==[100.] and records[102.]['stronger_price'] is None and records[102.]['BTC_working_spacing']['comparison']=='equal_strength_tie_break')
    check('equal_score_equal_origin_lower_price_deterministic',apply([(102.,5.,1),(100.,5.,1)])[0]==[100.])
    check('already_removed_middle_neighbor_cannot_suppress_far_survivor',set(apply([(100.,30.,1),(102.,20.,2),(105.,10.,3)])[0])=={100.,105.})
    levels,records=f([(100.,9.,0),(104.,5.,1)])
    records[102.]={'price':102.,'strength_score':100.,'decision':'rejected','reasons':['old_rejection']}
    before=deepcopy(records[102.]);out=helper.prune_btc_working_spacing(levels,records,symbol='BTCUSDT',interval='1d')
    check('stronger_rejected_raw_neighbor_cannot_resurrect_or_suppress',out==levels and records[102.]==before)
    invalid=[]
    for items,mutate in [([(100.,float('nan'),0)],None),([(100.,2.,0),(100.,1.,1)],None),([(-100.,2.,0)],None),([(100.,2.,0)],'rejected')]:
        levels,records=f(items)
        if mutate:records[100.]['decision']=mutate
        try:helper.prune_btc_working_spacing(levels,records,symbol='BTCUSDT',interval='1d')
        except ValueError:invalid.append(True)
        else:invalid.append(False)
    check('invalid_inputs_fail_closed',all(invalid))

    wrapperchecks=[]
    for raw in (False,True):
        with patch.object(discovery,'discover_levels',return_value=[]) as call:
            output=snapshot.discover_author_daily_levels([dict(open_time_ms=0,open=100.,high=110.,low=90.,close=105.)],86400000,raw=raw,symbol='BTCUSDT')
        args,kwargs=call.call_args
        wrapperchecks.append(kwargs['symbol']=='BTCUSDT' and kwargs['interval']=='1d' and args[1].working_selection is (not raw) and output['working_spacing_policy']['enabled'] is (not raw))
    check('snapshot_forwards_symbol_D1_and_raw_bypass',all(wrapperchecks))
    api=[]
    for interval,step in [('1d',86400000),('1w',7*86400000)]:
        bars=[discovery.Bar(i*step,100.,110.,90.,105.,0.) for i in range(3)]
        with patch.object(pn,'build_historical_PN_context',return_value={'diagnostics':{}}),patch.object(discovery,'_discover_levels_in_window',return_value=[]) as call:
            discovery.discover_levels(bars,discovery.DiscoveryParams(),symbol='BTCUSDT',interval=interval)
        api.append(call.call_args.kwargs['symbol']=='BTCUSDT' and call.call_args.kwargs['interval']==interval)
    check('public_discovery_passes_actual_daily_or_weekly_scope_without_PN',all(api))

    # Two bounded selector runs over identical saved598, no fresh discovery.
    def replay(symbol):
        def fn(bars,levels,p,audit):return selection.select_working_levels(bars,levels,p,audit=audit,symbol=symbol,interval='1d')
        levels,kept,audit=harness.replay(c,fn)
        return levels,kept,c['h'].rebase_bar_indices(audit,c['offset'])
    legacy_levels,legacy_selected,legacy=replay(None)
    new_levels,new_selected,new=replay('BTCUSDT')
    oldprices={x.price for x in legacy_selected};newprices={x.price for x in new_selected}
    before={x['price']:x for x in legacy};after={x['price']:x for x in new}
    check('legacy_saved598_audit_exact_BASE',len(legacy)==598 and legacy==c['snap']['selection_audit'])
    check('BTC_saved598_audit_exact_frozen_result',len(new)==598 and new==saved['selection_audit'])
    check('raw598_exact_BASE_no_origin_or_role_changes',savedrows==c['rows'] and all(a.structure==b.structure for a,b in zip(legacy_levels,new_levels)))
    check('all598_scores_foundation_episodes_preserved',all(all(before[p].get(k)==after[p].get(k) for k in ('strength_score','origin_evidence','reaction_episodes','profile')) for p in before))
    check('all_previously_rejected598_rows_identical',all(before[p]==after[p] for p in before if p not in oldprices))
    check('final_monotone_25_to15_no_new_admissions',len(oldprices)==25 and len(newprices)==15 and newprices<oldprices)
    pairgaps=[dict(lower=min(a,b),upper=max(a,b),gap_percent=100*abs(a-b)/min(a,b)) for a,b in combinations(sorted(newprices),2)]
    check('all105_selected_pairs_meet_3_5percent_inclusive',len(pairgaps)==105 and all(p['gap_percent']>=3.5-1e-12 for p in pairgaps))
    check('result_working_selection_exact_replay',savedworking['selection']==[r for r in new if r['decision']=='kept'])
    removals=[]
    for p in sorted(oldprices-newprices):
        item=after[p]['BTC_working_spacing'];q=item['winner_price']
        removals.append(dict(removed=p,removed_date=after[p]['bsu_time'][:10],removed_score=after[p]['strength_score'],winner=q,winner_date=after[q]['bsu_time'][:10],winner_score=after[q]['strength_score'],gap_percent=100*abs(p-q)/min(p,q)))
    check('every_removed_has_retained_higher_score_causal_policy_winner',all(x['winner'] in newprices and x['winner_score']>x['removed_score'] and x['gap_percent']<3.5 for x in removals))
    old10=[]
    for pref in prefs['preferences']:
        if not pref.get('exact_origin_learning_eligible'):continue
        a=pref['preferred']['reference_price'];b=pref['disfavored']['reference_price']
        old10.append(dict(id=pref['id'],preferred=a,disfavored=b,preferred_selected=a in newprices,disfavored_selected=b in newprices,preferred_raw_present=a in before,disfavored_raw_present=b in before,unchanged_numeric_scores=all(before.get(p,{}).get('strength_score')==after.get(p,{}).get('strength_score') for p in (a,b)),removal=next((r for r in removals if r['removed']==a),None)))
    check('old10_disfavored_never_selected_and_exact_scores_unchanged',len(old10)==10 and all(not r['disfavored_selected'] and r['unchanged_numeric_scores'] for r in old10))
    oldprefs=read(T/'collateral_level_review_20261019/source_preferences_v17.json')
    check('all_old_preferences_verbatim_preserved_in_v18',prefs['preferences']==oldprefs['preferences'])
    check('explicit_weak_Apr6_quality_blocker_exposed_not_hidden',83774.3 in newprices and 81787. not in newprices and after[81787.]['BTC_working_spacing']['winner_price']==83774.3)
    check('manual90025_unknown_neighbor_priority_exposed',90025. not in newprices and after[90025.]['BTC_working_spacing']['winner_price']==88539.9)
    check('both_old_positive_125849_123742_coexistence_change_exposed',125849.7 not in newprices and after[125849.7]['BTC_working_spacing']['winner_price']==123742.2)
    check('117896_survives_no_resurrected114710',117896.7 in newprices and 114710. not in newprices)
    changes=[]
    for p in sorted((HERE/'candidate').rglob('*.py')):
        bind(p)
        old=BASE/'candidate'/p.relative_to(HERE/'candidate')
        if not old.exists() or sha(p)!=sha(old):changes.append(p.relative_to(HERE/'candidate').as_posix())
    check('candidate_changes_only_symbol_wiring_and_new_spacing_helper',set(changes)=={'snapshot.py','engine/level_discovery.py','engine/level_selection.py','engine/btc_spacing.py'})
    # Match unchanged source around the final policy hook, no hidden score edits.
    source=(HERE/'candidate/engine/level_selection.py').read_text(encoding='utf8')
    oldsource=(BASE/'candidate/engine/level_selection.py').read_text(encoding='utf8')
    reverted=source.replace('from .btc_spacing import prune_btc_working_spacing\n','').replace('def select_working_levels(bars, levels, p, audit=None, *, symbol=None, interval=None):','def select_working_levels(bars, levels, p, audit=None):')
    # Ignore only added policy comments and the helper invocation after the old filters.
    stripped='\n'.join(line for line in reverted.splitlines() if not line.strip().startswith('#') and 'selected=prune_btc_working_spacing' not in line)
    oldstripped='\n'.join(line for line in oldsource.splitlines() if not line.strip().startswith('#'))
    check('selector_executable_source_unchanged_except_final_hook',stripped==oldstripped)
    bind(Path(__file__))
    report=dict(schema='independent_BTC_D1_spacing_review_v1',all_checks_passed=all(checks.values()),technical_all_checks_passed=all(checks.values()),checks=checks,
        counts=dict(checks=len(checks),raw598=len(new),baseline_selected=len(oldprices),candidate_selected=len(newprices)),
        floor_compliance=dict(candidate_meets_3_5percent=all(p['gap_percent']>=3.5-1e-12 for p in pairgaps),baseline_meets_3_5percent=all(abs(a-b)/min(a,b)>=.035-1e-14 for a,b in combinations(oldprices,2)),closest_candidate_pair=min(pairgaps,key=lambda x:x['gap_percent']),formula='100*abs(a-b)/min(a,b)',denominator_is_existing_engineering_convention_not_new_author_formula=True),
        removals=removals,selected_added=sorted(newprices-oldprices),old10=old10,old10_previous_presence_pass=sum(x['preferred_selected'] and not x['disfavored_selected'] for x in old10),
        author_quality_blockers=[dict(level=83774.3,origin='2025-04-06 H',status='explicit_author_weak_working_negative_remains_selected',effect='Displaces author-preferred81787 by unchanged native score; percentage arithmetic is not the cause of this preexisting strength error.'),dict(level=90025.,status='confirmed_manual_working_boundary_displaced',winner=88539.9,effect='The winning neighbor has no confirmed comparative author priority; unknown is not author approval.')],
        coexistence_changes_not_relabelled=[dict(pair=[125849.7,123742.2],interpretation='New3.5% prevents joint selection. Existing positive existence labels remain; this does not establish comparative strength.'),dict(pair=[104203.9,107432.6],interpretation='Optional104203.9 is removed by the new floor; its raw existence and optional author acceptance are not negated.')],
        source_semantics='Explicit latest author instruction supplies BTC3.5%; KB supplies relative-strength/trade-room rationale, not this universal numerical floor. Original exact preferences and raw existence are unchanged.',
        validation_scope='Two saved598 selector replays with cached effective parameters; synthetic helper and API forwarding controls. No PN graph, full native rediscovery, KB/display replay, historical early availability or profitability claim.',
        changed_candidate_files=changes,source_binding_mismatches=mismatches,source_hashes=bindings,
        implementation_review_passed=all(checks.values()),diagnostic_publication_allowed=all(checks.values()),full_selection_promotion_allowed=False,research_candidate_update_allowed=False,production_promotion_allowed=False,
        remaining_work='Correct existing strength attribution and resolve disputed neighbor priorities before promoting the full selection. Active25 baseline is diagnostic and does not satisfy the new BTC floor.')
    (HERE/'independent_spacing_review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(dict(all_checks_passed=report['all_checks_passed'],checks=len(checks),failed=[k for k,v in checks.items() if not v],counts=report['counts'],sha256=sha(HERE/'independent_spacing_review.json'))))

if __name__=='__main__':main()
