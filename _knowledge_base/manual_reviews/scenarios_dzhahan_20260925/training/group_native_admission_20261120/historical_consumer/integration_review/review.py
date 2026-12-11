"""Read-only integration and cache-input-scope audit; no candidate mutation."""
from copy import deepcopy
import importlib,importlib.util,json
from pathlib import Path
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent;LOCAL=HERE.parent;STAGE=LOCAL.parent;T=STAGE.parent
spec=importlib.util.spec_from_file_location('_historical_integration_common',T/'native_start_priority_20261120/common.py')
common=importlib.util.module_from_spec(spec);spec.loader.exec_module(common)
read,save,sha,rel=common.read,common.save,common.sha,common.rel
modules=common.package(STAGE/'candidate_final','_historical_integration_scope')
d=modules['engine.level_discovery'];b=importlib.import_module('_historical_integration_scope.engine.breakout_attribution')
helper=importlib.import_module('_historical_integration_scope.engine.historical_second_crossing')
saved=read(LOCAL/'result_v2.json');contract=saved['prepared']['contract']
snapshot=read(T/'origin_group_quality_20261120/public_result/snapshot.json')
rows=[r for r in read(common.MARKET)['bars'] if r['open_time_ms']+common.DAY<=snapshot['as_of_ms']]
bars=[d.Bar(r['open_time_ms'],*(r[k] for k in ('open','high','low','close')),0.) for r in rows]
raw=read(T/'origin_group_quality_20261120/public_result/preselection.json')
level=d.Level(**deepcopy(next(r for r in raw if r['price']==contract['current_identity']['price'])))
offset=snapshot['breakout_attribution']['working_offset']
owner=b.BreakoutAttribution.__new__(b.BreakoutAttribution)
owner.full=bars;owner.rows=rows;owner.offset=offset;owner.lookup={};owner.refused={};owner.applied={};owner.report={}
owner.subject_levels={(level.bsu_index,level.price):level};owner.historical_subjects={};owner.reaction_bars=10
calls=[]
class Base:
    def __init__(self,origin,price,kind):
        self.origin_index=origin;self.price=price;self.origin_kind=kind
        self.owner=owner;self.lookup={};self.refused={};self.late=owner.late_contacts;self.return_value=None
    def prepare(self,event,context,price):calls.append(('prepare',event['index'],event['role']))
    def adjust(self,event,context,price,last,atr,excluded):
        calls.append(('adjust',event['index'],event['role']))
        return self.return_value
owner.late_contacts=SimpleNamespace(for_subject=lambda origin,price,kind=None:Base(origin,price,kind),export=lambda:{})
wrapped=owner.for_subject(level.bsu_index,level.price,'H')
same=owner.for_subject(level.bsu_index,level.price,'H')
other=owner.for_subject(level.bsu_index,level.price,'L')
unknown=owner.for_subject(level.bsu_index-1,level.price,'H')
event=helper._rebase(contract['event'],-offset);context=helper._rebase(contract['context'],-offset)
key=(event['index'],event['kind'],level.price)
wrapped.prepared[key]=deepcopy(saved['prepared'])
valid=wrapped.adjust(event,context,level.price,466-offset,event['atr'],{})
valid_calls=deepcopy(calls);calls.clear()
changed_event=deepcopy(event);changed_event.update(role='false_breakout',entry_context_only=True)
stale_event_result=wrapped.adjust(changed_event,context,level.price,466-offset,event['atr'],{})
stale_event_calls=deepcopy(calls);calls.clear()
changed_context=deepcopy(context);changed_context['known_index']+=1
stale_context_result=wrapped.adjust(event,changed_context,level.price,466-offset,event['atr'],{})
stale_context_calls=deepcopy(calls);calls.clear()
wrapped.base.return_value=dict(legacy_route_sentinel=True)
legacy=wrapped.adjust(event,context,level.price,466-offset,event['atr'],{})
legacy_calls=deepcopy(calls);wrapped.base.return_value=None
export=owner.export()
checks=dict(mapping_uses_exact_local_origin_and_price=owner.subject_levels[(level.bsu_index,level.price)] is level,
    wrapper_is_cached_for_same_kind=wrapped is same,
    another_kind_has_distinct_wrapper=other is not wrapped,
    unknown_origin_gets_base_not_historical_wrapper=isinstance(unknown,Base),
    existing_base_adjust_precedes_new_route=valid_calls[0][0]=='adjust',
    base_prepare_still_runs_on_cached_new_route=any(c[0]=='prepare' for c in valid_calls),
    old_route_result_keeps_precedence=legacy==dict(legacy_route_sentinel=True) and len(legacy_calls)==1,
    valid_ticket_applied=valid is not None and valid.get('applied') is True,
    current_evaluation_clock_stays700=valid['current_evaluation_known_index']==700,
    historical_transition_clock_stays464=valid['historical_transition_known_index']==464,
    export_origin_rebased_once=any(r['origin_index']==463 and r['price']==level.price for r in export['historical_mirror_second_crossing']),
    export_contains_prepared_and_applied=any(r['prepared'] and r['applied'] for r in export['historical_mirror_second_crossing']))
result=dict(schema='historical_consumer_integration_scope_review_v1',integration_checks=checks,
    all_integration_checks_passed=all(checks.values()),
    cache_scope_findings=dict(changed_event_reuses_old_ticket=stale_event_result is not None,
        changed_context_known_reuses_old_ticket=stale_context_result is not None,
        event_calls=stale_event_calls,context_calls=stale_context_calls,
        interpretation='Defensive input-binding gap in helper_v2, not demonstrated as an error in the running real selector. ordinary_departures independently filters LP and empty-basis contacts.'),
    native_candidate_modified=False,replay_results_inspected=False,
    source_hashes={rel(p):sha(p) for p in [Path(__file__),LOCAL/'result_v2.json',common.MARKET,
        T/'origin_group_quality_20261120/public_result/snapshot.json',T/'origin_group_quality_20261120/public_result/preselection.json',
        STAGE/'candidate_final/engine/breakout_attribution.py',STAGE/'candidate_final/engine/historical_second_crossing.py']})
save(HERE/'report.json',result)
print(json.dumps(dict(checks=checks,cache_scope=result['cache_scope_findings']),ensure_ascii=False))
