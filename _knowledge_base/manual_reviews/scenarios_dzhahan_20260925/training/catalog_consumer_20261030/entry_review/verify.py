"""Source-bound readiness controls using a saved snapshot, no market replay."""
from copy import deepcopy
from pathlib import Path
import ast
import hashlib
import importlib.util
import json
import sys

sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent
T=OUT.parent.parent
REPO=next(p for p in T.parents if (p/'AGENTS.md').exists())
BASE=T/'formation_catalog_20261029'
MODULE=OUT/'readiness.py'
spec=importlib.util.spec_from_file_location('_catalog_readiness_controls',MODULE)
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(name,value):
    (OUT/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


snapshot_path=BASE/'result/snapshot.json'
s=read(snapshot_path)
snapshot_before=deepcopy(s)
asof=s['as_of_ms']
catalog=s['formation_catalog']
checks={}
observations={}


def check(name,value):
    checks[name]=bool(value)


def evaluate(name,snapshot,record,expected,at=asof):
    result=m.classify_catalog_entry_readiness(snapshot,record,as_of_ms=at)
    observations[name]=result
    check(name,result['status']==expected and result['entry_allowed'] is False
          and result['automatic_orders_allowed'] is False
          and result['strategy_validation_accepted'] is False)
    return result


projection=[]
for field,expected in [('native_working_records','pending_strategy_validation'),
                       ('proved_formation_records','wait_own_chop'),
                       ('pending_candidates','pending_formation')]:
    for row in catalog[field]:
        price=row.get('price',row.get('seed',{}).get('price'))
        result=evaluate('actual_'+str(price),s,row,expected)
        projection.append(dict(price=price,record_type=result['record_type'],readiness=result))
check('actual_population_19_1_3',len(catalog['native_working_records'])==19
      and len(catalog['proved_formation_records'])==1 and len(catalog['pending_candidates'])==3)
proof=catalog['proved_formation_records'][0]
native=catalog['native_working_records'][0]
evaluate('stale_snapshot_next_instant',s,proof,'unknown_stale_snapshot',asof+1)
evaluate('future_snapshot_not_backdated',s,proof,'blocked_future_evidence',asof-1)
evaluate('missing_snapshot_clock',dict(s,as_of_ms=None),proof,'unknown_invalid_evidence')
evaluate('bool_asof_not_integer_clock',s,proof,'unknown_invalid_evidence',True)
evaluate('record_missing',s,None,'unknown_invalid_evidence')
evaluate('snapshot_missing',None,proof,'unknown_invalid_evidence')
foreign_record=deepcopy(proof);foreign_record['price']+=1
evaluate('record_must_belong_exactly_to_snapshot',s,foreign_record,'unknown_invalid_evidence')


def proof_case(name,mutate,expected='unknown_invalid_evidence'):
    sample=deepcopy(s);row=sample['formation_catalog']['proved_formation_records'][0]
    mutate(sample,row,row['certificate'])
    return evaluate(name,sample,row,expected)


proof_case('missing_proof_clock',lambda ss,r,c:c.pop('known_at_ms'))
proof_case('future_known_index',lambda ss,r,c:c.update(known_index=s['closed_D1_count']),
           'blocked_future_evidence')
proof_case('future_known_close',lambda ss,r,c:c.update(known_at_ms=asof+m.DAY),
           'blocked_future_evidence')
proof_case('known_close_not_matching_real_D1_index',lambda ss,r,c:c.update(known_at_ms=c['known_at_ms']+m.DAY))
proof_case('group_unavailable_at_claimed_known',lambda ss,r,c:c.update(group_known_index=c['known_index']+1))
proof_case('global_index_local_count_no_double_rebase',lambda ss,r,c:c['prefix_checks'].update(closed_count=c['prefix_checks']['closed_count']+152))
proof_case('owner_closed_prefix_missing',lambda ss,r,c:c['prefix_checks'].update(authoritative_owner_closed_counts=[]))
proof_case('incomplete_owner_check',lambda ss,r,c:c['prefix_checks'].update(all_current_owners_checked=False))
proof_case('foreign_parent_future_known',lambda ss,r,c:c['foreign_context_evidence'][0].update(origin_known_index=s['closed_D1_count']),
           'blocked_future_evidence')
proof_case('foreign_event_time_index_mismatch',lambda ss,r,c:c['foreign_context_evidence'][0].update(time=c['ordinary_contacts'][0]['time']))
proof_case('stopping_context_future',lambda ss,r,c:c['stopping_contexts'][0].update(known_index=s['closed_D1_count']),
           'blocked_future_evidence')
proof_case('ordinary_contact_cannot_be_LP',lambda ss,r,c:c['ordinary_contacts'][0].update(role='false_breakout'))
proof_case('contact_time_requires_timezone',lambda ss,r,c:c['ordinary_contacts'][0].update(time='2026-02-01T00:00:00'))
proof_case('missing_own_chop_not_assumed_clean',lambda ss,r,c:r.pop('observed_current_chop'))
proof_case('clean_geometry_still_requires_working_quality',lambda ss,r,c:r.update(observed_current_chop=False),
           'pending_working_quality')
proof_case('forged_order_permission',lambda ss,r,c:r.update(automatic_orders_allowed=True))
proof_case('forged_entry_permission',lambda ss,r,c:r.update(entry_allowed=True))
proof_case('forged_certificate_working_permission',lambda ss,r,c:c.update(working_selection_authorized=True))
proof_case('unavailable_catalog_not_displayed_current',lambda ss,r,c:ss['formation_catalog'].update(status='unavailable_insufficient_discovery_history'))
proof_case('forged_strategy_pass_cannot_authorize',lambda ss,r,c:r.update(strategy_validation={'status':'pass','entry_allowed':True}),
           'wait_own_chop')
proof_case('forged_H1_and_scenario_booleans_cannot_authorize',lambda ss,r,c:r.update(H1_valid=True,daily_scenario_valid=True),
           'wait_own_chop')
proof_case('raw_mode_proof_keeps_same_wait',lambda ss,r,c:(ss.update(raw_candidates_requested=True),
           ss['formation_catalog'].update(native_selection_evaluated=False,native_working_records=[]),
           r.update(native_selected_same_price=None)),'wait_own_chop')

native_sample=deepcopy(s);native_row=native_sample['formation_catalog']['native_working_records'][0]
native_sample['raw_candidates_requested']=True
native_sample['formation_catalog']['native_selection_evaluated']=False
evaluate('raw_cannot_fabricate_native_selection',native_sample,native_row,'unknown_invalid_evidence')
native_sample=deepcopy(s);native_row=native_sample['formation_catalog']['native_working_records'][0]
native_sample['selection_audit']=[]
evaluate('native_selected_marker_needs_existing_audit',native_sample,native_row,'unknown_invalid_evidence')
native_sample=deepcopy(s);native_row=native_sample['formation_catalog']['native_working_records'][0]
native_row['strategy_validation']={'status':'pass'}
native_row['daily_scenario_valid']=True
native_row['H1_valid']=True
evaluate('native_marker_and_fake_scenario_never_pass',native_sample,native_row,'pending_strategy_validation')
check('actual_earlier_contact_later_group_availability_valid',
      observations['actual_79423.5']['evidence_clock']['evidence_known_at_ms']==proof['certificate']['known_at_ms']
      and proof['certificate']['technical_price_endpoint']['index']<proof['certificate']['known_index'])
check('known_clock_is_3May_close_global558',proof['certificate']['known_index']==558
      and proof['certificate']['known_at_ms']==1777852800000)
check('all_inputs_unchanged',s==snapshot_before)
check('no_positive_state_in_status_enumeration',all(not key.startswith(('ready','allowed')) for key in m.LABELS_RU))
check('no_strategy_input_is_silently_evaluated',all(not r['strategy_validator_connected'] for r in observations.values()))
check('H1_is_missing_context_not_new_universal_strategy_rule',all(
      r['execution_timeframe_policy']=='required_by_future_strategy_not_defined_by_catalog' for r in observations.values()))
tree=ast.parse(MODULE.read_text(encoding='utf-8-sig'))
imports=[node.module for node in ast.walk(tree) if isinstance(node,ast.ImportFrom)]
check('adapter_pure_stdlib_no_repo_or_runtime_import',set(imports)=={'datetime','math'}
      and not any(isinstance(node,ast.Import) for node in ast.walk(tree)))

kb_path=REPO/'knowledge/catalog/lectures/d2af887d151ae7ce0efdca090f3c9c1cdc71200e6afa760f64582f1b57e3fcdf/source_unit-0001.md'
kb_lines=kb_path.read_text(encoding='utf-8-sig').splitlines()
quotes=[dict(line=i,verbatim=kb_lines[i-1]) for i in (203,209,215,221)]
check('primary_existence_trade_distinction_preserved',
      '\u043d\u0435 \u0437\u043d\u0430\u0447\u0438\u0442, \u0447\u0442\u043e \u0443\u0440\u043e\u0432\u043d\u044f \u0442\u0430\u043c \u043d\u0435\u0442' in kb_lines[202]
      and '\u0443\u0440\u043e\u0432\u0435\u043d\u044c \u043c\u044b \u043d\u0435 \u043c\u043e\u0436\u0435\u043c \u0442\u043e\u0440\u0433\u043e\u0432\u0430\u0442\u044c' in kb_lines[214])
detector=BASE/'candidate/engine/detector_prototype.py'
consumer=T/'author_area_79423_20261029/consumer_review/report.json'
paths=[MODULE,Path(__file__),snapshot_path,kb_path,detector,consumer,
       BASE/'candidate/engine/formation_catalog.py',BASE/'candidate/snapshot.py']
write('projection.json',dict(schema='saved_catalog_readiness_projection_v1',as_of_ms=asof,
                           historical_snapshot=True,live_entry_claimed=False,records=projection))
write('observations.json',observations)
paths.extend([OUT/'projection.json',OUT/'observations.json'])
report=dict(schema='catalog_entry_readiness_source_and_controls_v1',
    all_checks_passed=all(checks.values()),checks=checks,
    source_hashes={p.relative_to(REPO).as_posix():sha(p) for p in paths},
    primary_source=dict(path=kb_path.relative_to(REPO).as_posix(),quotes=quotes,
        conclusion='An existing level can remain visible during chop while entry must wait; no automatic entry follows from a later confirmation alone.'),
    existing_gate_audit=[
        dict(path=detector.relative_to(REPO).as_posix(),lines=[719,720,724,725,727,729],
             finding='TBX requires daily scenario and logical stop; execution_aligned_with_daily defaults True. Catalog does not call or populate this evaluator.'),
        dict(path=detector.relative_to(REPO).as_posix(),lines=[1023,1026,1183,1186],
             finding='Breakout and LP accept omitted level_valid as True and omitted level_contaminated as False. Those permissive defaults must not be used to map catalog existence to entry readiness.'),
        dict(path=consumer.relative_to(REPO).as_posix(),
             finding='Formation, working quality and entry readiness are separate consumers; positive manual area supervision does not require current entry eligibility.')],
    api=dict(module='readiness.py',function='classify_catalog_entry_readiness(snapshot, record, *, as_of_ms)',
             status_labels_ru=m.LABELS_RU,entry_allow_path_implemented=False),
    conventions=dict(freshness='Exact requested evaluation instant equals snapshot.as_of_ms, with all completed D1 bars present; conservative consumer contract, not author-supplied trading TTL.',
                     archive_display='Pass saved snapshot.as_of_ms only for explicitly dated historical display; current evaluation must use its actual as-of and receives stale/unknown.',
                     validation='Validate full record membership, global indices, ISO times, closed-known clocks, prefix offset, native audit and proof completion markers. No hashes substitute for these checks.',
                     boundary='The trusted producer created OHLC formation proofs. This adapter does not rerun OHLC geometry or authenticate arbitrary externally forged snapshots.'),
    scope=dict(runtime_changed=False,candidate_changed=False,entry_router_connected=False,
               full_market_or_PN_replay=False,automatic_orders_allowed=False,new_trading_threshold=False),
    limitations=['Every output remains non-authorizing, even if caller supplies strategy pass/H1/scenario flags.',
                 'No typed strategy validator exists in this adapter; it is a display/API handoff only.',
                 'Native selected records have no independently supplied current entry/chop validation.',
                 'No PnL, retraining, stop/target calculation or execution action is performed.'])
write('report.json',report)
print(json.dumps(dict(all_checks_passed=report['all_checks_passed'],checks=len(checks),
    failed=[k for k,v in checks.items() if not v],report_sha256=sha(OUT/'report.json'),
    module_sha256=sha(MODULE)),ensure_ascii=False))
if not report['all_checks_passed']:
    raise SystemExit(1)
