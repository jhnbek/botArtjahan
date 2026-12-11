"""Independent bounded review: frozen replay, exact deltas, sources and closed controls.

Never writes candidates, old reports or training/runtime state. Discovery was run
separately once for the April13 prefix; current full discovery is not repeated.
"""
from collections import Counter
from copy import deepcopy
from dataclasses import replace
from datetime import datetime, timezone
import hashlib
import importlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE = T/'author_reaction_priority_20261016'
ROLES = T/'author_97963_roles_20261015'
RAW = T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
C = OUT/'candidate_march'
DAY = 86_400_000


def read(path):return json.loads(path.read_text(encoding='utf-8-sig'))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def leaf_differences(a,b,path=''):
    if isinstance(a,dict) and isinstance(b,dict):
        result=[]
        for k in sorted(a.keys()|b.keys()):
            if k not in a or k not in b:
                result.append(dict(path=path+'/'+k,before=a.get(k),after=b.get(k),
                                   before_present=k in a,after_present=k in b))
            else:result.extend(leaf_differences(a[k],b[k],path+'/'+k))
        return result
    return [] if a==b else [dict(path=path,before=a,after=b)]


def assessment(script,*args):
    proc=subprocess.run([sys.executable,'-X','utf8','-B',str(script),*map(str,args)],
                        cwd=ROOT,capture_output=True,text=True,encoding='utf-8',check=True)
    return json.loads(proc.stdout)


def main():
    checks={}
    def check(name,value):checks[name]=bool(value); assert value,name
    old=read(BASE/'result/snapshot.json');new=read(OUT/'result/snapshot.json')
    old_rows={r['price']:r for r in old['selection_audit']}
    rows={r['price']:r for r in new['selection_audit']}
    pre=read(OUT/'result/preselection.json'); pre_rows={r['price']:r for r in pre}
    old_files={p.relative_to(BASE/'candidate').as_posix():sha(p) for p in (BASE/'candidate').rglob('*.py')}
    new_files={p.relative_to(C).as_posix():sha(p) for p in C.rglob('*.py')}
    changes=[p for p in old_files if old_files[p]!=new_files.get(p)]
    check('only_selector_modified_and_one_new_role_module',changes==['engine/level_selection.py']
          and new_files.keys()-old_files.keys()=={'engine/channel_origin_role.py'}
          and not old_files.keys()-new_files.keys())
    check('597_exact_candidate_identities_preserved',len(rows)==len(old_rows)==597
          and rows.keys()==old_rows.keys()
          and all((r['bsu_index'],r['bsu_time'])==(old_rows[p]['bsu_index'],old_rows[p]['bsu_time'])
                  for p,r in rows.items()))
    check('all597_preselection_geometry_byte_identical',len(pre)==597 and
          sha(OUT/'result/preselection.json')==sha(BASE/'result/preselection.json'))
    check('full_historical_PN_context_byte_identical',sha(OUT/'result/historical_PN_context.json')==
          sha(BASE/'result/historical_PN_context.json')=='1f0cc4ec33950ba41dd0f0ba3d423c584ed79d7bed50e184b0775c8f854a10fa')
    kept={p for p,r in rows.items() if r['decision']=='kept'}
    previous_kept={p for p,r in old_rows.items() if r['decision']=='kept'}
    check('all25_selected_identities_unchanged',kept==previous_kept and len(kept)==25)
    check('all597_decisions_and_reasons_unchanged',all(r['decision']==old_rows[p]['decision']
          and r['reasons']==old_rows[p]['reasons'] for p,r in rows.items()))
    check('all597_reaction_episodes_unchanged',all(r['reaction_episodes']==old_rows[p]['reaction_episodes'] for p,r in rows.items()))
    check('all597_origin_evidence_unchanged',all(r['origin_evidence']==old_rows[p]['origin_evidence'] for p,r in rows.items()))
    check('all597_existing_current_leg_roles_unchanged',all(r.get('own_current_leg_evidence')==old_rows[p].get('own_current_leg_evidence') for p,r in rows.items()))
    all_deltas=[dict(price=p,leaves=leaf_differences(old_rows[p],r)) for p,r in rows.items() if old_rows[p]!=r]
    check('three_changed_audit_rows_only',{x['price'] for x in all_deltas}=={74900.,73653.6,76200.9})
    for price in (73653.6,76200.9):
        leaves=next(x['leaves'] for x in all_deltas if x['price']==price)
        check('neighbor_'+str(price)+'_only_stronger_score_diagnostic_changes',len(leaves)==1 and
              leaves[0]['path']=='/neighbor_ATR_postfilter/stronger_strength_score')
    march=rows[74900.];w=march['own_channel_origin_evidence'];previous=old_rows[74900.]
    check('March_exact_own_High_identity',w['index']==march['bsu_index']==510 and w['price']==74900.
          and w['kind']=='H' and march['bsu_time']=='2026-03-16T00:00:00+00:00'
          and march['confirmed_inflection'] and not previous['confirmed_inflection'])
    check('March_score_increment4_plus_existing_confluence_half',abs(march['strength_score']-previous['strength_score']-4.5)<1e-12
          and march['type_confluence']['strength_bonus']-previous['type_confluence']['strength_bonus']==0.5
          and march['own_role_origin_strength_delta']==0)
    check('March_pre_role_evidence_and_score_preserved',march['origin_evidence_before_channel_role']==previous['origin_evidence']
          and march['ordinary_strength_before_channel_role']==previous['strength_score'])
    check('native_numeric_thresholds_unchanged',w['original_numeric_thresholds']==dict(incoming_ATR=2.5,
          ordinary_reversal_ATR=2.5,efficiency=0.55,reversal_window_bars=20))
    protected=[107432.6,123742.2,125849.7,94000.,81787.,117896.7,58042.6]
    check('seven_protected_complete_rows_unchanged',all(p in kept and rows[p]==old_rows[p] for p in protected))
    rejected=[119844.9,120321.,117374.5,116998.,76200.9,108955.5]
    check('six_rejected_neighbors_preserved',all(p not in kept for p in rejected))
    check('all_preexisting_channel_rejections_and_contexts_preserved',all(
        r.get('channel_context')==old_rows[p].get('channel_context') and
        r.get('channel_origin_attribution')==old_rows[p].get('channel_origin_attribution')
        for p,r in rows.items()))
    check('role_current_cutoff_after_every_dependency',w['confirmation_index']==new['closed_D1_count']-1
          and w['known_at_ms']==new['last_closed_D1_open']+DAY<=new['as_of_ms']
          and w['context']['channel_known_at_ms']<=w['known_at_ms']
          and w['ordinary_departure']['known_index']<=w['confirmation_index']
          and w['availability_policy']=='current_closed_asof_no_earliest_claim')
    check('positive_LP_gain_excluded_from_reversal',w['ordinary_departure']['LP_positive_gain_excluded']>990
          and w['ordinary_departure']['ordinary_reaction_atr']>=2.5)
    pairs=assessment(BASE/'evaluate_preferences.py','--snapshot',OUT/'result/snapshot.json')
    check('independent_pair_reassessment_identical',pairs==read(OUT/'result/author_pairs.json'))
    coverage=Counter(r['status'] for r in pairs['comparisons'])
    check('ten_constraints_six_represented_four_incomplete',coverage=={
        'represented_pair_matches_selection':6,'preferred_selected_other_origin_absent_not_a_complete_pair_test':4})
    check('all_ten_constraints_preserved',not pairs['selection_violations'] and not pairs['unresolved_preferred']
          and pairs['passes_author_selection_constraints'])
    old_roles=read(BASE/'result/author_roles.json');new_roles=read(OUT/'result/author_roles.json')
    check('author_role_evaluation_unchanged_except_actual_input_bindings',
          {k:v for k,v in old_roles.items() if k!='input_bindings'}==
          {k:v for k,v in new_roles.items() if k!='input_bindings'})
    check('author_role_actual_input_bindings_valid',all(sha(ROOT/path)==h for path,h in new_roles['input_bindings'].items()))
    check('independent_role_reassessment_identical',assessment(ROLES/'evaluate_roles.py',
          '--snapshot',OUT/'result/snapshot.json','--preselection',OUT/'result/preselection.json')==new_roles)
    pref=read(BASE/'source_preferences_v13.json')
    check('all52_source_preference_bindings_valid',len(pref['sources'])==52 and
          all(sha(ROOT/x['path'])==x['sha256'] for x in pref['sources'].values()))
    source=ROOT/'_knowledge_base/manual_reviews/spacing_and_rejections_20260924/review.json'
    claim=read(source)['levels'][5]
    check('author_summary_exact_March_role_binding',claim['price_approx']==74900 and
          claim['inflection_bsu_date']=='2026-03-16' and 'inflection' in claim['explicit_types'])
    check('primary_KB_context_bindings_valid',all(sha(ROOT/x['path'])==x['sha256'] for x in pref['primary_contexts'].values()))
    runtime=read(OUT/'runtime_before.json'); bindings=read(OUT/'source_bindings.json')
    check('191_runtime_bindings_unchanged',len(runtime)==191 and all(sha(ROOT/p)==h for p,h in runtime.items()))
    check('all_new_stage_source_bindings_unchanged',all(sha(ROOT/p)==h for p,h in bindings.items()))
    base_bindings=read(BASE/'source_bindings.json')
    check('all_BASE_source_bindings_unchanged',all(sha(ROOT/p)==h for p,h in base_bindings.items()))
    check('production_disconnected',not new['active_model_connected'] and not new['automatic_orders_allowed'])
    sys.path[:0]=[str(ROOT),str(T/'level_chop_context_20261014')]
    name='_independent_channel_role_controls'
    spec=importlib.util.spec_from_file_location(name,C/'__init__.py',submodule_search_locations=[str(C)])
    package=importlib.util.module_from_spec(spec);sys.modules[name]=package;spec.loader.exec_module(package)
    fn=importlib.import_module(name+'.engine.channel_origin_role').channel_origin_role
    d=importlib.import_module(name+'.engine.level_discovery');s=importlib.import_module(name+'.engine.level_structure')
    raw=read(RAW)['bars'];closed=[r for r in raw if r['open_time_ms']+DAY<=new['as_of_ms']]
    offset=march['bsu_index']-pre_rows[74900.]['bsu_index']
    check('consistent_preselection_rebase_all597',all(rows[p]['bsu_index']-r['bsu_index']==offset for p,r in pre_rows.items()))
    bars=[d.Bar(x['open_time_ms'],x['open'],x['high'],x['low'],x['close'],0) for x in closed[offset:]]
    check('independent_controls_all549_inputs_closed',len(bars)==549 and bars[-1].open_time==new['last_closed_D1_open'])
    p=d.DiscoveryParams();sp=s.StructureParams();atrs=s.atr_series(bars,p.atr_period)
    def calculate(row,profile=None,params=sp,observed=bars,discovery=p):
        return fn(observed,SimpleNamespace(price=row['price'],bsu_index=row['bsu_index']),
                  row['structure'] if profile is None else profile,discovery,params,atrs[:len(observed)])
    direct=[r['price'] for r in pre if calculate(r)]
    check('independent_function_sweep_only_March_and_native_Aug13',set(direct)=={74900.,123742.2})
    m=pre_rows[74900.];proof=calculate(m)
    check('independent_closed_proof_matches_full_replay_cutoff',proof['known_at_ms']==w['known_at_ms'])
    future=deepcopy(m['structure'])
    for c in future['channels']:c['known_time']='2099-01-01T00:00:00+00:00'
    check('future_channel_rejected',calculate(m,profile=future) is None)
    weak=deepcopy(m['structure']);weak['strong']=False
    check('missing_independent_structure_rejected',calculate(m,profile=weak) is None)
    wrong=deepcopy(m);wrong['bsu_index']+=1
    check('wrong_origin_index_rejected',calculate(wrong) is None)
    wrong_price=deepcopy(m);wrong_price['price']+=1
    check('wrong_exact_price_rejected',calculate(wrong_price) is None)
    excluded=replace(sp,excluded_contacts=((bars[m['bsu_index']].open_time,'H',74900.),))
    check('origin_exclusion_not_waived',calculate(m,params=excluded) is None)
    no_leg=deepcopy(m['structure'])
    for c in no_leg['channels']:c['visits']=[v for v in c['visits'] if v['side']=='H']
    check('missing_opposite_channel_visit_rejected',calculate(m,profile=no_leg) is None)
    check('unclosed_next_bar_not_used',calculate(m,observed=bars[:m['bsu_index']+1]) is None)
    check('existing_incoming_threshold_applied',calculate(m,discovery=replace(p,inflection_move_atr=99.)) is None)
    controls=[]
    for price in [64935.7,94550.,108955.5,119844.9]:
        controls.append(dict(price=price,represented=price in rows,
            bsu_time=rows.get(price,{}).get('bsu_time'),
            decision=rows.get(price,{}).get('decision'),
            direct_role=None if price not in pre_rows else bool(calculate(pre_rows[price])),
            exact_row_unchanged=None if price not in rows else rows[price]==old_rows[price]))
    check('all_present_named_rejections_unchanged_and_no_new_role',all(not x['direct_role'] and x['exact_row_unchanged']
          for x in controls if x['represented']))
    prefix=read(OUT/'independent_prefix_apr13.json')
    check('April_full_selector_probe_closed_and_bound',prefix['all_input_closed'] and prefix['actual_snapshot_called']
          and prefix['full_selector_called'] and all(sha(ROOT/path)==h for path,h in prefix['checked_bindings'].items()))
    checked=[*C.rglob('*.py'),OUT/'result/snapshot.json',OUT/'result/preselection.json',
        OUT/'result/historical_PN_context.json',OUT/'result/author_pairs.json',OUT/'result/author_roles.json',
        OUT/'result/audit_changes.json',OUT/'result/summary.json',OUT/'source_bindings.json',OUT/'runtime_before.json',
        OUT/'march_review/source_review.json',OUT/'march_review/causal_probe.json',
        OUT/'march_review/focused_checks.json',OUT/'march_review/closed_cutoff_correction.json',
        OUT/'independent_prefix_apr13.json',OUT/'independent_prefix_apr13.py',Path(__file__).resolve(),
        BASE/'result/snapshot.json',BASE/'result/preselection.json',BASE/'result/historical_PN_context.json',
        BASE/'source_preferences_v13.json',BASE/'source_bindings.json',RAW,source]
    checked.extend(ROOT/pref['primary_contexts'][k]['path'] for k in ['origin_quality','local_channel'])
    report=dict(schema='independent_channel_own_role_review_v1',reviewer='channel_role_independent_review',
        recorded_UTC=datetime.now(timezone.utc).isoformat(),all_checks_passed=all(checks.values()),checks=checks,
        research_selection_promotion_allowed=all(checks.values()),production_promotion_allowed=False,
        scope='BTC isolated research classification; frozen full replay compared independently, function controls rerun on correctly closed data, one independent earlier actual-selector snapshot.',
        source_code_changes=changes,new_source_modules=['engine/channel_origin_role.py'],
        all597_audit_differences=all_deltas,pair_coverage=dict(coverage),named_rejection_controls=controls,
        current_role_known_at_UTC=datetime.fromtimestamp(w['known_at_ms']/1000,timezone.utc).isoformat(),
        April_prefix_result={k:prefix[k] for k in ['cutoff_UTC','prefix_bars','candidate_count','selected_count',
            'march_selected','march_own_channel_role','all_input_closed','no_earliest_availability_claim']},
        root_of_claim=dict(path=source.relative_to(ROOT).as_posix(),json_pointer='/levels/5',
            source_kind='preserved_structured_author_review_summary_not_original_verbatim_chat',
            statement=claim['statement'],prior_review_constraint=claim['prior_review_constraint'],
            interpretation='Author labels the own March16 inflection. First channel visit, directional close extreme and leg-efficiency application are engineering choices; neither the saved summary nor the primary KB supplies that exact algorithm.'),
        code_review=dict(pre_role_reasons_unchanged=True,own_role_match_exact_index_kind_price=True,
            no_foreign_PN_graph_expansion=True,no_native_detector_change=True,
            channel_admission_uses_original_score_and_preserves_own_channel_rejection=True,
            ordinary_confirmation_rechecked_with_existing_origin_exclusions=True,
            only_verified_gain='One known author role now classified; no new selected line or profitability result.'),
        limitations=[
            'Only one historical chart was checked. Unchanged old numeric thresholds do not validate the new context rule generally.',
            'The saved March source is a structured author-review summary, not independently verified verbatim original chat.',
            'Current role availability is deliberately the latest closed input cutoff, September23 00UTC. Channel end April13 and channel-known July23 are different concepts and do not backdate this current choice.',
            'The earlier causal_probe.json evaluates structural profile and witness, not final selector. The separate independent April-prefix artifact is the actual-selector result; neither establishes the earliest possible detection date.',
            'The 94550 control is absent from the baseline597. Its absence is not a complete negative-classification test.',
            'Only six of ten exact comparisons have both endpoints represented; four are preferred-selection preservation checks.',
            'Nov13 historical contact and59081.4 remain unresolved by this change; existing unknown selections are not newly author-approved.',
            'The direct function controls use baseline profiles and ordinary StructureParams. Full PN/external constraints are covered by the replay and the independent actual April snapshot, not asserted for every direct control.',
            'Runtime, active model and model-training features remain unchanged. General deployment requires broader validation beyond this bounded role correction.'
        ],promotion_blockers_for_active_model=['Research-only scope and unvalidated generalization; no authorization or evidence for active trading-model replacement.'],
        bugs_found_in_candidate=[],diagnostic_issue='The March agent corrected an unclosed Sep23 bar in diagnostic trace/focused inputs; full snapshot replay already filtered it. See closed_cutoff_correction.json.',
        checked_hashes={p.relative_to(ROOT).as_posix():sha(p) for p in checked},
        reviewer_writes=['independent_checks.py','independent_review.json','independent_prefix_apr13.py','independent_prefix_apr13.json'])
    (OUT/'independent_review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(json.dumps(dict(all_checks_passed=all(checks.values()),check_count=len(checks),
        research_selection_promotion_allowed=report['research_selection_promotion_allowed'],
        production_promotion_allowed=False,April_prefix=report['April_prefix_result'],
        review_sha256=sha(OUT/'independent_review.json')),ensure_ascii=False,indent=2))


if __name__=='__main__':main()
