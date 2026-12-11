"""Independent source, artifact, scope and negative-control verification."""
import ast
import hashlib
import importlib
import importlib.util
import json
import sys
from copy import deepcopy
from dataclasses import make_dataclass, replace
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[4]
T = OUT.parent
BASE = T / 'remaining_roles_resume_20261016'
RAW = T / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(T / 'level_chop_context_20261014'))
checks = {}
hashes = {}


def sha(path):
    value = hashlib.sha256(path.read_bytes()).hexdigest()
    hashes[path.relative_to(ROOT).as_posix()] = value
    return value


def read(path):
    sha(path)
    return json.loads(path.read_text(encoding='utf-8-sig'))


def check(name, value):
    checks[name] = bool(value)


old = read(BASE / 'result/snapshot.json')
new = read(OUT / 'result/snapshot.json')
oldraw = read(BASE / 'result/preselection.json')
newraw = read(OUT / 'result/preselection.json')
oa, na = [{r['price']: r for r in x['selection_audit']} for x in [old, new]]
ob, nb = [{r['price']: r for r in x} for x in [oldraw, newraw]]
kept = lambda rows: {p for p, row in rows.items() if row['decision'] == 'kept'}
check('all_597_original_raw_candidates_byte_equivalent_as_JSON', len(ob) == 597 and all(nb.get(p) == row for p, row in ob.items()))
check('all_597_original_selection_audit_rows_unchanged', len(oa) == 597 and all(na.get(p) == row for p, row in oa.items()))
check('only_new_raw_and_audit_price_is_59081_4', set(nb) - set(ob) == set(na) - set(oa) == {59081.4} and len(nb) == len(na) == 598)
check('same_25_final_selections', kept(oa) == kept(na) and len(kept(na)) == 25)
check('historical_PN_context_bytes_identical', sha(BASE/'result/historical_PN_context.json') == sha(OUT/'result/historical_PN_context.json'))

focus = nb[59081.4]['structure']
proof = focus['independent_limit_foundation']
check('own_original_June5_identity', focus['bsu_time'].startswith('2026-06-05') and focus['kind'] == 'L' and focus['price'] == 59081.4)
check('limit_PN_not_inflection', set(nb[59081.4]['basis_tags']) == {'limit_level', 'paranormal_bar'} and not proof['proves_inflection'] and not na[59081.4]['confirmed_inflection'])
check('role_first_available_after_June24_close', proof['known_at_ms'] == 1782345600000 and proof['known_index'] == proof['confirmation_index'])
check('new_working_rejection_reason_is_no_fast_reaction', na[59081.4]['decision'] == 'rejected' and na[59081.4]['reasons'] == ['no_fast_strong_reaction'])
check('no_spacing_cause_invented_for_target', 'neighbor_ATR_postfilter' not in na[59081.4] or na[59081.4]['neighbor_ATR_postfilter'].get('removed') is not True)
check('foreign_crossings_kept_in_own_proof', sorted(e['origin_price'] for e in proof['foreign_events_retained']) == [62250.,63833.])
check('no_June6_distant_confirmation', not any(e['time'].startswith('2026-06-06') and e['confirms_level'] for e in focus['events']))
check('June28_to_July1_own_chop_preserved', all(any(e['time'].startswith(d) and e['role'] == 'chop' and not e['confirms_level'] for e in focus['events']) for d in ['2026-06-28','2026-06-29','2026-06-30','2026-07-01']))
check('recovered_contacts_not_backdated', all(e['known_index'] >= proof['known_index'] for e in focus['events'] if e.get('consumer_scope')))

protected = [107432.6,123742.2,125849.7,94000.,81787.,117896.7,58042.6,74900.,97963.2]
check('nine_protected_origins_identical_and_kept', all(p in kept(na) and na[p] == oa[p] for p in protected))
rejected = [119844.9,120321.,117374.5,116998.,76200.9,108955.5,64935.7,94550.]
check('eight_known_reject_controls_not_selected', all(p not in kept(na) for p in rejected))

pairs = read(OUT/'result/author_pairs.json')
check('all_10_author_constraints_pass', len(pairs['comparisons']) == 10 and pairs['passes_author_selection_constraints'] and not pairs['selection_violations'] and not pairs['unresolved_preferred'])
represented = [r for r in pairs['comparisons'] if r['preferred']['candidate_present'] and r['disfavored']['candidate_present']]
check('seven_fully_represented_pairs_not_ten', len(represented) == 7)
check('absent_endpoints_not_negative_labels', pairs['absent_endpoint_is_not_a_negative_training_label'])
roles = read(OUT/'result/author_roles.json')
check('Jan14_origin_roles_preserved', roles['all_required_types_observed'] and roles['own_origin_inflection_observed'])
check('Nov13_contact_still_reported_unresolved', not roles['matches_all_reviewed_roles'] and any(not x['observed_confirms_level'] for x in roles['confirmations']))

prefix_details = {}
for folder, asof, present in [('prefix_before',1782259200000,False),('prefix_after',1782345600000,True)]:
    snap = read(OUT/folder/'snapshot.json')
    rows = read(OUT/folder/'preselection.json')
    summary = read(OUT/folder/'summary.json')
    target = next((r for r in rows if r['price'] == 59081.4),None)
    check(folder+'_actual_closed_prefix', snap['as_of_ms'] == asof and summary['full_historical_graph_recomputed'] and not snap['source_close_field_used'])
    check(folder+'_target_presence', bool(target) == present)
    if target:
        check(folder+'_same_origin_and_witness_time', target['bsu_time'].startswith('2026-06-05') and target['structure']['independent_limit_foundation']['known_at_ms'] == 1782345600000)
    prefix_details[folder] = dict(as_of_ms=asof,closed_D1_count=snap['closed_D1_count'],target_exists=bool(target),selected=any(r['price']==59081.4 and r['decision']=='kept' for r in snap['selection_audit']))

focused = read(OUT/'engineering/focused_checks.json')
check('focused_22_existing_checks_pass', focused['all_checks_passed'] and len(focused['checks']) == 22 and all(focused['checks'].values()))
check('focused_source_hashes_current', all(sha(ROOT/r['path']) == r['sha256'] for r in focused['source_bindings']))
source = read(OUT/'source_review/source_review.json')
check('all_author_KB_sources_match_read_hashes', all(sha(ROOT/p) == value for p,value in source['source_sha256'].items()))
check('nine_source_controls_include_requested_seven', len(source['negative_and_scope_controls']) == 9)
raw = read(RAW)
identities = [source['positive_case']['origin'],source['positive_case']['confirmation']] + [r['identity'] for r in source['negative_and_scope_controls']] + source['context_bar_identities']
check('raw_bar_identity_hashes_valid', all(hashlib.sha256(json.dumps(raw['bars'][r['global_index']],ensure_ascii=False,sort_keys=True,separators=(',',':')).encode('utf-8')).hexdigest() == r['raw_bar_canonical_sha256'] for r in identities))
runtime = read(OUT/'runtime_before.json')
check('all_runtime_and_active_model_hashes_unchanged', all(sha(ROOT/p) == value for p,value in runtime.items()))
check('snapshot_disallows_orders_and_active_model', not new['automatic_orders_allowed'] and not new['active_model_connected'])

code_changes = []
for file in (OUT/'candidate').rglob('*.py'):
    sha(file)
    prior = BASE/'candidate_march'/file.relative_to(OUT/'candidate')
    if not prior.exists() or sha(prior) != sha(file):
        code_changes.append(file.relative_to(OUT/'candidate').as_posix())
check('only_three_intended_candidate_files_changed', set(code_changes) == {'engine/level_discovery.py','engine/level_selection.py','engine/independent_limit_foundation.py'})
module_path = OUT/'candidate/engine/independent_limit_foundation.py'
constants = [n.value for n in ast.walk(ast.parse(module_path.read_text(encoding='utf-8-sig'))) if isinstance(n,ast.Constant)]
check('new_route_contains_no_teacher_price_date_symbol_literals', not any(v in constants for v in [59081.4,59065.8,63833.,62250.,'BTCUSDT','2026-06-05','2026-06-24']))

# Independent behavioral guards use real source-event fixtures and original bars,
# then alter one scope condition at a time. This does not rerun the entire selector.
name = '_own_limit_independent_audit'
spec = importlib.util.spec_from_file_location(name,OUT/'candidate/__init__.py',submodule_search_locations=[str(OUT/'candidate')])
pkg = importlib.util.module_from_spec(spec);sys.modules[name]=pkg;spec.loader.exec_module(pkg)
mod = importlib.import_module(name+'.engine.independent_limit_foundation')
events = deepcopy(proof['foreign_events_retained'])
constraints = tuple(mod.constraint_key(c) for e in events for c in e['suppressed_contacts'])
P = make_dataclass('AuditParams',[('excluded_contacts',tuple),('automatic_origin_exclusions',tuple),('automatic_origin_events',tuple),('merge_atr',float)])
params = P((),constraints,tuple(events),0.08)
offset = next(i for i,b in enumerate(raw['bars']) if b['open_time'].startswith('2026-06-05')) - proof['index']
bars = [SimpleNamespace(open_time=b['open_time_ms'],open=b['open'],close=b['close'],high=b['high'],low=b['low']) for b in raw['bars'][offset:offset+549]]
atrs = [1.] * len(bars)
for e in focus['events']:
    atrs[e['index']] = e['atr']
i=proof['index']; price=proof['price'];kind=proof['kind']
origin_event = next(e for e in events if e['index'] == i)
check('independent_real_foreign_origin_is_scopable', bool(mod.foreign_crossing_sources(bars,i,price,kind,params,atrs)))
bad = deepcopy(origin_event); bad['participating_indices']=[i,i+1]
q=replace(params,automatic_origin_events=(bad,events[1]))
check('multibar_participation_keeps_veto', mod.foreign_crossing_sources(bars,i,price,kind,q,atrs) is None)
bad=deepcopy(origin_event);extra=deepcopy(bad['suppressed_contacts'][0]);extra['index']=i+1;bad['suppressed_contacts'].append(extra)
q=replace(params,automatic_origin_events=(bad,events[1]))
check('unrelated_suppressed_contact_keeps_veto', mod.foreign_crossing_sources(bars,i,price,kind,q,atrs) is None)
for role in ['false_breakout','false_breakout_two_bar']:
    bad=deepcopy(origin_event);bad['role']=role
    q=replace(params,automatic_origin_events=params.automatic_origin_events+(bad,))
    check(role+'_shared_owner_veto', mod.foreign_crossing_sources(bars,i,price,kind,q,atrs) is None)
before=deepcopy(params)
scoped=mod.scoped_params(params,events)
check('scoped_copy_preserves_original_foreign_events', params == before and scoped.automatic_origin_events == () and scoped.automatic_origin_exclusions == ())
check('wrong_price_profile_cannot_scope', mod.params_for_profile(params,{**focus,'price':price+1.},bars) is params)
check('wrong_origin_profile_cannot_scope', mod.params_for_profile(params,{**focus,'bsu_index':i+1},bars) is params)
check('unavailable_proof_cannot_scope', mod.params_for_profile(params,focus,bars[:proof['known_index']]) is params)
check('available_exact_profile_scopes_only_fixture_sources', mod.params_for_profile(params,focus,bars).automatic_origin_events == ())
from_module=importlib.import_module(name+'.engine.level_history')
shifted=from_module.rebase_bar_indices(origin_event,offset)
check('source_identity_stable_under_bar_index_rebase', mod.source_key(origin_event) == mod.source_key(shifted))

sha(Path(__file__))
report = dict(schema='own_limit_independent_source_and_replay_review_v1',recorded_UTC=datetime.now(timezone.utc).isoformat(),
    checks=checks,all_checks_passed=all(checks.values()),research_selection_promotion_allowed=all(checks.values()),
    production_promotion_allowed=False,checked_hashes=hashes,code_changes=code_changes,prefix_details=prefix_details,
    observed_result=dict(original_raw=597,current_raw=598,working_lines=25,added_raw=[59081.4],added_selected=[],removed_selected=[],
        target_working_reasons=na[59081.4]['reasons'],complete_author_pairs=len(represented),author_constraints=len(pairs['comparisons'])),
    limits=['Research promotion only: current snapshot and two genuine prefixes, not every asset or every earliest-time possibility.',
        '59081.4 is an existing weak limit. Existing no_fast_strong_reaction rejects its working inclusion; this is not proof the neighbor-spacing filter caused exclusion.',
        'Ordinary historical Jan14/Nov13 confirmation remains unresolved in the accepted candidate. Any November prototype is separate and not admitted by this review.',
        'PN, strong-move, ordinary departure and single foreign-crossing gates are conservative engineering eligibility, not new universal author conditions.',
        'Historical rejection scopes and unknown labels stay distinct from foundation existence; all selected unknown lines are not newly approved.',
        'The two checked prefixes show absence before theJune24 contact and presence at its close; no unrelated later role is backdated.'])
(OUT/'independent_review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(dict(check_count=len(checks),all_checks_passed=report['all_checks_passed'],failed=[k for k,v in checks.items() if not v],research_selection_promotion_allowed=report['research_selection_promotion_allowed'],production_promotion_allowed=False),ensure_ascii=False))
if not report['all_checks_passed']:
    raise SystemExit(1)
