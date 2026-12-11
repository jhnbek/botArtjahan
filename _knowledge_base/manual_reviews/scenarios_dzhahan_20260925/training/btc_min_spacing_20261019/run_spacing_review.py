"""Bounded saved-profile replay of the explicit BTC D1 percentage floor.

No complete discovery, PN graph, author labels or old artifacts are changed.
The result is a working-selection snapshot, not a rerun of nearest-display/KB.
"""
from copy import deepcopy
from dataclasses import asdict
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
ROOT=next(p for p in HERE.parents if (p/'AGENTS.md').exists())
T=HERE.parent
BASE=T/'author_90025_review_20261019'
bindings={}
def rel(p):return p.relative_to(ROOT).as_posix()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):
    bindings[rel(p)]=sha(p);return json.loads(p.read_text(encoding='utf-8-sig'))
def write(p,value):
    p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

p=T/'confirmed_limit_strength_20261019/mechanism_experiment.py'
bindings[rel(p)]=sha(p)
spec=importlib.util.spec_from_file_location('_BTC_saved_profile_harness',p)
harness=importlib.util.module_from_spec(spec);spec.loader.exec_module(harness)
c=harness.fixture(HERE/'candidate')

def replay(symbol,interval):
    def select(bars,levels,p,audit):
        return c['selection'].select_working_levels(bars,levels,p,audit=audit,symbol=symbol,interval=interval)
    levels,selected,audit=harness.replay(c,select)
    return levels,selected,c['h'].rebase_bar_indices(audit,c['offset'])

legacy_levels,legacy_selected,legacy=replay(None,'1d')
btc_levels,btc_selected,btc=replay('BTCUSDT','1d')
eth_levels,eth_selected,eth=replay('ETHUSDT','1d')
weekly_levels,weekly_selected,weekly=replay('BTCUSDT','1w')
before={x['price']:x for x in legacy};after={x['price']:x for x in btc}
old_kept={x.price for x in legacy_selected};kept={x.price for x in btc_selected}
def displayed_kind(price):
    row=next(x for x in c['rows'] if x['price']==price)
    kind=row.get('structure',{}).get('kind')
    if kind is not None:return kind
    bar=c['bars'][row['bsu_index']]
    return 'H' if price==bar.high else 'L' if price==bar.low else None
changes=[]
for price in sorted(old_kept-kept):
    row=after[price];winner=row['BTC_working_spacing']['winner_price']
    changes.append({'removed':{'price':price,'date_UTC':row['bsu_time'][:10],'kind':displayed_kind(price),'score':row['strength_score']},
        'winner':{'price':winner,'date_UTC':after[winner]['bsu_time'][:10],'kind':displayed_kind(winner),'score':after[winner]['strength_score']},
        'gap_fraction':row['BTC_working_spacing']['gap_fraction'],'gap_percent':row['gap_percent'],
        'comparison':row['BTC_working_spacing']['comparison'],'reason':row['reasons'][0]})
prefs=read(HERE/'source_preferences_v18.json')
old10=[]
for pref in prefs['preferences']:
    if not pref.get('exact_origin_learning_eligible'):continue
    x=pref['preferred']['reference_price'];y=pref['disfavored']['reference_price']
    old10.append({'id':pref['id'],'preferred_price':x,'preferred_selected':x in kept,
        'disfavored_price':y,'disfavored_selected':y in kept,
        'previous_presence_assertion_passes':x in kept and y not in kept,
        'disfavored_resurrected':y in kept and y not in old_kept,
        'preferred_removal':next((v for v in changes if v['removed']['price']==x),None),
        'interpretation':'New floor supersedes unconditional coexistence; retained exact comparative author priorities still matter.'})
observations={}
for price in (81787.,83774.3,84244.,83755.3,85211.1,90025.,104203.9,107432.6,117896.7,114710.,123742.2,125849.7,95700.1):
    row=after.get(price)
    observations[str(price)]={'raw_exists':row is not None,'previous_selected':price in old_kept,'selected':price in kept,
        'date_UTC':row['bsu_time'][:10] if row else None,'strength_score':row['strength_score'] if row else None,
        'reasons':row['reasons'] if row else [],'new_spacing':row.get('BTC_working_spacing') if row else None}

test=subprocess.run([sys.executable,'-X','utf8','-B',str(HERE/'test_spacing.py')],cwd=ROOT,capture_output=True,text=True,encoding='utf-8')
checks={
    'legacy_symbol_None_all598_audits_exact_BASE':len(legacy)==598 and legacy==c['snap']['selection_audit'],
    'ETH_all598_audits_exact_BASE':eth==legacy,
    'BTC_weekly_all598_audits_exact_BASE':weekly==legacy,
    'BTC_raw598_prices_origins_unchanged':len(btc)==598 and [(x['price'],x['bsu_index'],x['bsu_time']) for x in btc]==[(x['price'],x['bsu_index'],x['bsu_time']) for x in legacy],
    'all598_strength_scores_unchanged':all(before[p]['strength_score']==after[p]['strength_score'] for p in before),
    'all598_native_structures_and_roles_unchanged':all(x.structure==y.structure for x,y in zip(legacy_levels,btc_levels)),
    'all598_foundation_evidence_unchanged':all(before[p]['origin_evidence']==after[p]['origin_evidence'] for p in before),
    'final_subset_no_resurrection':kept<=old_kept and all(after[p]==before[p] for p in before if p not in old_kept),
    'every_final_pair_at_least_3_5_percent':all(abs(a-b)/min(a,b)>=.035-1e-14 for a in kept for b in kept if a!=b),
    'baseline25_to15_only_removal':len(old_kept)==25 and len(kept)==15,
    'all_original_disfavored_stay_excluded':all(not x['disfavored_selected'] for x in old10),
    'meaningful_unit_and_API_checks_pass':test.returncode==0,
}
result=HERE/'result'
write(result/'preselection.json',c['rows'])
write(result/'working_selection.json',{'schema':'bounded_BTC_D1_final_spacing_selection_v1','symbol':'BTCUSDT','interval':'1d','as_of_ms':c['snap']['as_of_ms'],
    'selection':[x for x in btc if x['decision']=='kept'],'source':'saved598_profile_reselection_not_full_native_discovery',
    'policy_min_fraction':.035,'baseline_working_count':25,'new_working_count':len(kept),'selection_promotion_allowed':False})
global_levels=c['h'].rebase_bar_indices([asdict(x) for x in btc_selected],c['offset'])
write(result/'snapshot.json',{'schema':'bounded_saved_profile_working_snapshot_BTC_spacing_v1','symbol':'BTCUSDT','interval':'1d',
    'as_of_ms':c['snap']['as_of_ms'],'levels':global_levels,'selection_audit':btc,
    'raw_count':598,'working_count':len(kept),'nearest_display_filter_applied':False,
    'full_native_discovery_rerun':False,'KB_postprocessing_rerun':False,
    'scope':'all working levels after selector; preserves saved native geometry, not a newly rediscovered full snapshot',
    'active_model_connected':False,'automatic_orders_allowed':False})
write(result/'historical_PN_context.json',c['lineage'])
bindings.update(c['bindings'])
changed_files=[]
for p in (HERE/'candidate').rglob('*.py'):
    bindings[rel(p)]=sha(p)
    base=BASE/'candidate'/p.relative_to(HERE/'candidate')
    if not base.exists() or sha(base)!=sha(p):changed_files.append(p.relative_to(HERE/'candidate').as_posix())
for p in [Path(__file__),HERE/'test_spacing.py',HERE/'author_instruction.json',*result.glob('*.json')]:bindings[rel(p)]=sha(p)
report={'schema':'BTC_D1_author_minimum_spacing_review_v1','implementation_verified':all(checks.values()),'all_checks_passed':all(checks.values()),'checks':checks,
    'counts':{'raw':598,'BASE_selected':len(old_kept),'BTC_D1_selected':len(kept),'removed':len(old_kept-kept),'added':len(kept-old_kept)},
    'policy':{'scope':'explicit BTC working D1','fraction':.035,'formula':'abs(price_a-price_b)/min(price_a,price_b) >= 0.035',
        'equality_allowed':True,'ATR_changed':False,'ATR_equivalence_claimed':False,'strength_changed':False,
        'position':'final monotone subset after unchanged 1.5percent, local-chop and 1ATR selection filters; before nearest-display subset',
        'equal_strength_rule':'earlier BSU index then lower price; explicit tie audit does not claim a strictly stronger winner'},
    'changes':changes,'old10_checks':old10,'observations':observations,
    'historical_presence_check_summary':{'old10_previous_presence_pass':sum(x['previous_presence_assertion_passes'] for x in old10),'old10_count':len(old10),
        'new_floor_supersedes_unconditional_coexistence':True,'no_author_labels_rewritten':True},
    'quality_blockers':[{'pair':[81787.,83774.3],'reason':'Known preferred May5 origin is displaced by already explicitly weak Apr6; this is an unresolved strength error, not a failure of the percentage formula.'},
        {'pair':[90025.,88539.9],'reason':'Confirmed manual working boundary loses to an unassessed December mirror; relative priority not author-resolved.'}],
    'other_priority_questions':[{'pair':[125849.7,123742.2],'reason':'Both previously positive origins cannot coexist under3.5%; new floor supersedes coexistence, their exact comparative strength remains separate.'}],
    'known_existing_limits':['Manual85211 remains absent because the monotone filter cannot resurrect a previously rejected line.','Apr6 remains selected; existing strength quality is not repaired by spacing.','Optional104203.9 is correctly removed next to higher-scored107432.6; this does not change its permitted raw existence.'],
    'selection_promotion_allowed':False,'production_promotion_allowed':False,
    'symbol_API':{'supported_call':"candidate.snapshot.discover_author_daily_levels(daily, as_of_ms, symbol='BTCUSDT')",'raw_call':"candidate.snapshot.discover_author_daily_levels(daily, as_of_ms, symbol='BTCUSDT', raw=True)",
        'legacy_fallback':'symbol=None preserves history and does not claim to fulfill current BTC instruction',
        'direct_discovery':"discover_levels(bars, params, symbol='BTCUSDT', interval='1d')",
        'direct_selector':"select_working_levels(bars, saved_levels, params, symbol='BTCUSDT', interval='1d')",
        'propagation':'snapshot -> public discovery -> private window discovery -> working selector -> final monotone floor; CLI passes actual interval separately for primary and higher timeframe',
        'validation_scope':'Snapshot/public forwarding seams tested without full PN; actual private window selection forwarding tested on30 synthetic bars; full598 saved-profile selector replay tested; rawTrue bypass tested.'},
    'test_output':test.stdout+test.stderr,'changed_candidate_files':sorted(changed_files),
    'display_kind_scope':'Missing raw structure.kind is displayed from exact origin OHLC only; the14 empty native structures remain unchanged.',
    'full_PN_recomputed':False,'full_native_discovery_rerun':False,'native_ATR_or_thresholds_modified':False,
    'source_hashes':bindings}
write(HERE/'spacing_review.json',report)
print(json.dumps({'counts':report['counts'],'implementation_verified':report['implementation_verified'],'failed_checks':[k for k,v in checks.items() if not v],
    'old10_previous_presence_pass':report['historical_presence_check_summary']['old10_previous_presence_pass'],'sha256':sha(HERE/'spacing_review.json')}))
if test.returncode:print(test.stdout+test.stderr)
