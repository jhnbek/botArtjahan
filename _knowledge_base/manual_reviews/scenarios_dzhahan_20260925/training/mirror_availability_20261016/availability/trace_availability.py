"""Read-only Jan14 availability diagnosis; consumes actual prefix artifacts.

The ablation is a diagnostic function call only. No old artifact, candidate,
PN policy, native known time or runtime file is rewritten.
"""
from dataclasses import replace
from datetime import datetime, timezone
import hashlib
import importlib
import importlib.util
import json
from pathlib import Path
import sys

OUT = Path(__file__).resolve().parent
T = OUT.parent.parent
ROOT = next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE = T/'own_limit_scope_20261016'
C = BASE/'candidate'
RAW = T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
DAY = 86_400_000
sys.path[:0] = [str(ROOT), str(T/'level_chop_context_20261014')]
NAME = '_Jan14_native_availability_trace'
spec = importlib.util.spec_from_file_location(NAME,C/'__init__.py',submodule_search_locations=[str(C)])
package = importlib.util.module_from_spec(spec)
sys.modules[NAME] = package
spec.loader.exec_module(package)
d = importlib.import_module(NAME+'.engine.level_discovery')
s = importlib.import_module(NAME+'.engine.level_structure')
h = importlib.import_module(NAME+'.engine.level_history')


def read(p):
    return json.loads(p.read_text(encoding='utf-8-sig'))


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def bind(p):
    return {'path':p.relative_to(ROOT).as_posix(),'sha256':sha(p)}


def utc(ms):
    return datetime.fromtimestamp(ms/1000,timezone.utc).isoformat()


raw = read(RAW)
full_data = [d.Bar(r['open_time_ms'],r['open'],r['high'],r['low'],r['close'],0.) for r in raw['bars']]


def identity(index, kind=None):
    b = full_data[index]
    return {**bind(RAW),'json_pointer':f'/bars/{index}','global_index':index,
        'time':d.bar_time(b),'open_time_ms':b.open_time,'close_time_ms':b.open_time+DAY,
        'kind':kind,'price':getattr(b,'high' if kind=='H' else 'low') if kind else None,
        'OHLC':{k:getattr(b,k) for k in ['open','high','low','close']}}


def target_event(e):
    return any(c['timestamp']==full_data[449].open_time and c['kind']=='H'
               for c in e.get('suppressed_contacts',[]))


def mirror_source_event(e):
    return any(c['timestamp']==full_data[243].open_time and c['kind']=='L'
               for c in e.get('suppressed_contacts',[]))


def compact_event(e, offset):
    out = {k:e.get(k) for k in ['index','time','role','known_index','known_at_ms',
        'context_source','origin_index','origin_kind','origin_time','origin_price',
        'origin_known_index','origin_known_at_ms']}
    out.update(event_global_index=e['index']+offset,
               origin_global_index=e['origin_index']+offset)
    return out


def compact_profile(v):
    return {k:v.get(k) for k in ['price','bsu_index','bsu_time','kind','atr_at_bsu',
        'strong','rejection_reasons','basis_tags','qualified_index','qualified_time',
        'contact_count','mirror_pair','as_of_time']}


def diagnose(label,path):
    snapshot = read(path/'snapshot.json')
    cached = read(path/'historical_PN_context.json')
    preselection = read(path/'preselection.json')
    asof = snapshot['as_of_ms']
    full = [b for b in full_data if b.open_time+DAY<=asof]
    bars,history = h.daily_level_history(full,interval='1d',as_of_ms=asof)
    offset = history['start_index']
    i = 449-offset
    p = replace(d.DiscoveryParams(),current_leg_inflection=False)
    structural = d.structure_params(p)
    atrs = d.atr_series(bars,p.atr_period)
    anchors = d.inflection_anchors(bars,p)
    native = anchors.get((i,'H'))
    pending = d.pending_reversal_origins(bars,p,structural,
        lambda j,k,a:d.inflection_context(bars,j,k,a,p),
        lambda j,k,a:d.historical_mirror_confirmation(bars,j,k,a,p),anchors,atrs)
    constraints,events = d.prior_origin_false_breakouts(bars,pending,structural,atrs)
    automatic = tuple(sorted(set(constraints)|set(map(tuple,cached['constraints']))))
    combined_events = [*events,*cached['events']]
    effective = d.structure_params(replace(p,automatic_origin_exclusions=automatic,
        automatic_origin_events=tuple(combined_events),
        research_PN_lineage_origins=tuple(cached['retained_origins'])))
    masked = s.contact_is_excluded(bars[i],bars[i].high,'H',atrs[i],effective)
    profile = s.level_profile(bars,bars[i].high,i,'H',effective,atrs)
    # Remove only this target wick's mask, solely to isolate the causal gate.
    ablated_constraints = tuple(c for c in automatic if not(c[0]==bars[i].open_time and c[1]=='H'))
    ablated_events = tuple(e for e in combined_events if not target_event(e))
    ablated = replace(effective,automatic_origin_exclusions=ablated_constraints,
                       automatic_origin_events=ablated_events)
    ablated_profile = s.level_profile(bars,bars[i].high,i,'H',ablated,atrs)
    resolution = cached['full_history_resolution']
    native_PN_node = next(n for n in resolution['nodes'] if n['origin']['index']==449 and n['origin']['kind']=='H')
    native_closed_ms = bars[native['confirmation_index']].open_time+DAY if native else None
    matches = [r for r in preselection if r['price']==bars[i].high]
    audit = [r for r in snapshot['selection_audit'] if r['price']==bars[i].high]
    full_masks = [e for e in resolution['events'] if target_event(e)]
    parents = []
    for e in full_masks:
        node = next(n for n in resolution['nodes'] if n['origin']['index']==e['origin_index']
                    and n['origin']['kind']==e['origin_kind'])
        retained = next(n for n in resolution['retained_origins'] if n['index']==e['origin_index']
                        and n['kind']==e['origin_kind'])
        parents.append({'node_id':node['id'],'identity':identity(e['origin_index'],e['origin_kind']),
            'retained_full':True,'projected_local':any(n['index']+offset==e['origin_index'] and
                n['kind']==e['origin_kind'] for n in cached['retained_origins']),
            'admission_history':node['admission_history'],'attempts':node['attempts'],
            'retained_admission_evidence':retained['evidence'],
            'state_ledger':[x for x in resolution['causal_state_ledger'] if x['node_id']==node['id']],
            'late_withdrawals':[x for x in resolution['resolved_late_role_withdrawals'] if x['node_id']==node['id']]})
    row = dict(label=label,source=path.relative_to(ROOT).as_posix(),as_of_ms=asof,as_of_UTC=utc(asof),
        full_closed_count=len(full),history=history,origin_local_index=i,
        native_unmasked_anchor=native,native_confirmation_close_ms=native_closed_ms,
        native_confirmation_close_UTC=utc(native_closed_ms) if native_closed_ms else None,
        effective_origin_masked=masked,native_anchor_survives_effective_mask=bool(native and not masked),
        profile_under_actual_context=compact_profile(profile),
        target_mask_only_ablation_profile=compact_profile(ablated_profile),
        target_mask_only_ablation_origin_masked=s.contact_is_excluded(bars[i],bars[i].high,'H',atrs[i],ablated),
        ablation_does_not_change_candidate_or_output=True,
        local_foreign_events=[compact_event(e,offset) for e in combined_events if target_event(e)],
        full_foreign_events=[compact_event(e,0) for e in full_masks],
        native_external_foreign_events=[compact_event(e,offset) for e in events if target_event(e)],
        full_external_foreign_events=[compact_event(e,0) for e in cached['external_origin_events'] if target_event(e)],
        full_PN_target_node={k:native_PN_node.get(k) for k in ['id','status','reason','active_parent',
            'accepted_known_index','suppression_known_index','suppression_known_at_ms','admission_history']},
        native_mirror_source_under_actual_context={
            'identity':identity(243,'L'),
            'local_masks':[compact_event(e,offset) for e in combined_events if mirror_source_event(e)],
            'full_PN_masks':[compact_event(e,0) for e in resolution['events'] if mirror_source_event(e)],
            'ordinary_contact':s.confirming_contact(bars[:i],243-offset,bars[i].high,'L',effective,atrs[:i]),
            'native_inner_mirror_computed_before_automatic_masks':True,
            'proof_time_not_effective_contact_admission':True},
        parent_states=parents,actual_raw_candidates=matches,actual_selection_audit=audit,
        artifact_bindings=[bind(path/f) for f in ['snapshot.json','preselection.json','historical_PN_context.json','summary.json']])
    print(json.dumps({'label':label,'asof':row['as_of_UTC'],'offset':offset,
        'masked':masked,'native':bool(native),'candidate':bool(matches),
        'selected':[r.get('decision') for r in audit],
        'local_masks':[e['origin_price'] for e in row['local_foreign_events']]},ensure_ascii=False),flush=True)
    return row


def main():
    paths = [(name,BASE/name) for name in ['prefix_mirror_foundation','prefix_before','prefix_after','result']]
    paths += [(name,OUT/name) for name in ['prefix_before_window','prefix_after_window'] if (OUT/name/'summary.json').exists()]
    rows = [diagnose(name,path) for name,path in paths]
    index = {r['label']:r for r in rows}
    latest = index['result']
    first = index['prefix_mirror_foundation']
    checks = [
        {'name':'no_more_than_701_closed_bars_used_from_702_source_rows','passed':len(full_data)==702 and
            max(r['full_closed_count'] for r in rows)==701},
        {'name':'same_three_full_PN_chop_sources_at_all_observed_cutoffs','passed':all(
            sorted((e['origin_global_index'],e['origin_kind'],e['origin_price']) for e in r['full_foreign_events'])==
            [(58,'L',95640.5),(77,'L',96113.4),(83,'H',95954.8)] for r in rows)},
        {'name':'native_Jan19_witness_exists_before_current_admission','passed':all(r['native_confirmation_close_ms']==1768867200000 for r in rows)},
        {'name':'none_of_three_parents_withdrawn_or_readmitted_later','passed':all(
            len(p['admission_history'])==1 and p['admission_history'][0]['valid_until_at_ms'] is None and
            not p['late_withdrawals'] for r in rows for p in r['parent_states'])},
        {'name':'Jan14_stays_suppressed_in_full_PN_graph_even_when_native_raw_candidate_appears','passed':all(
            r['full_PN_target_node']['status']=='suppressed' and
            not r['full_PN_target_node']['admission_history'] for r in rows)},
        {'name':'Jan20_full_actual_has_no_target_candidate','passed':not first['actual_raw_candidates'] and first['effective_origin_masked']},
        {'name':'June24_and_June25_full_actual_still_masked','passed':all(
            index[k]['effective_origin_masked'] and not index[k]['actual_raw_candidates'] for k in ['prefix_before','prefix_after'])},
        {'name':'Sep23_full_PN_preserves_three_sources_while_projection_omits_them','passed':
            len(latest['full_foreign_events'])==3 and not latest['local_foreign_events'] and
            not any(p['projected_local'] for p in latest['parent_states'])},
        {'name':'target_mask_only_ablation_unmasks_native_origin_without_claiming_ordinary_mirror','passed':all(
            not r['target_mask_only_ablation_origin_masked'] and
            r['target_mask_only_ablation_profile']['strong'] for r in rows)},
        {'name':'native_mirror_witness_precedes_effective_ordinary_mirror_availability','passed':
            first['native_mirror_source_under_actual_context']['ordinary_contact'] is None and
            latest['native_mirror_source_under_actual_context']['ordinary_contact'] is not None},
    ]
    adjacent = None
    if 'prefix_before_window' in index and 'prefix_after_window' in index:
        before,after = index['prefix_before_window'],index['prefix_after_window']
        old_audit = {r['price']:r for r in read(OUT/'prefix_before_window/snapshot.json')['selection_audit']}
        new_audit = {r['price']:r for r in read(OUT/'prefix_after_window/snapshot.json')['selection_audit']}
        kept = lambda audit:{p for p,r in audit.items() if r['decision']=='kept'}
        controls = [dict(price=p,before={k:old_audit.get(p,{}).get(k) for k in ['decision','bsu_time']},
            after={k:new_audit.get(p,{}).get(k) for k in ['decision','bsu_time']}) for p in
            [107432.6,123742.2,125849.7,94000.,81787.,117896.7,58042.6,74900.,59081.4]]
        adjacent = {'before_asof':before['as_of_UTC'],'after_asof':after['as_of_UTC'],
            'before_last_close':'2026-07-12','after_last_close':'2026-07-13',
            'first_in_tested_adjacent_pair_only':True,'earliest_ever_established':False,
            'daily_complete_availability_scan_performed':False,'monotonic_availability_assumed':False,
            'candidate_counts':[len(old_audit),len(new_audit)],'selected_counts':[len(kept(old_audit)),len(kept(new_audit))],
            'raw_added_prices':sorted(new_audit.keys()-old_audit.keys()),
            'raw_removed_prices':sorted(old_audit.keys()-new_audit.keys()),
            'selected_added_prices':sorted(kept(new_audit)-kept(old_audit)),
            'selected_removed_prices':sorted(kept(old_audit)-kept(new_audit)),
            'controls':controls,
            'comparison_scope':'Different closed cutoffs under the same baseline code; not a candidate mutation comparison. Other changes are retained and reported, not claimed absent.'}
        checks += [
            {'name':'actual_adjacent_full_prefixes_recomputed','passed':all(read(OUT/k/'summary.json')['full_historical_graph_recomputed'] for k in ['prefix_before_window','prefix_after_window'])},
            {'name':'last_projected_parent_Jan13_drops_at_Jul14_cutoff','passed':
                [e['origin_price'] for e in before['local_foreign_events']]==[95954.8] and not after['local_foreign_events']},
            {'name':'target_absent_before_and_present_after_window_boundary','passed':
                not before['actual_raw_candidates'] and len(after['actual_raw_candidates'])==1},
            {'name':'newly_available_July_candidate_still_rejected_by_working_selection','passed':
                after['actual_selection_audit'][0]['decision']=='rejected' and
                after['actual_selection_audit'][0]['reasons']==['same_area_qualified_origin'] and
                after['actual_selection_audit'][0]['representative_price']==98089.1},
            {'name':'native_proof_identical_after_rebasing_adjacent_windows','passed':
                h.rebase_bar_indices(before['native_unmasked_anchor'],before['history']['start_index'])==
                h.rebase_bar_indices(after['native_unmasked_anchor'],after['history']['start_index'])},
            {'name':'nine_control_origin_identities_and_decisions_stable_across_adjacent_pair','passed':
                all(r['before']==r['after'] for r in controls)},
        ]
    report = dict(schema='Jan14_actual_availability_window_diagnosis_v1',recorded_UTC=datetime.now(timezone.utc).isoformat(),
        conclusion='Configured 18-calendar-month parent projection removes three still-retained foreign chop sources; native Jan14 witness is unchanged. Full-history PN preservation does not preserve out-of-window parents as local vetoes by design.',
        causality='Jan19 native confirmation is witness time, not actual as-of candidate availability. No future OHLC was consumed by closed-prefix recomputations. Projected policy permits later retrospective admission; old native provenance must remain unchanged, and an observation must carry its actual prefix cutoff separately.',
        native_mirror_caveat='The unmasked native mirror exception from June22 is computed before automatic context. At Jan20 and Jul14 that June22 ordinary contact is still masked. The July raw candidate therefore has inflection and limit tags, and remains rejected by same_area_qualified_origin in favor of Feb12 98089.1. September native mirror, ordinary profile mirror and working selection are separate observed facts.',
        unresolved='This diagnoses current configured policy, not author correctness of foreign chop suppression or a proposal to retain old vetoes forever. No policy change is made.',
        source_origin=identity(449,'H'),native_confirmation_bar=identity(454),november_bar=identity(387,'L'),
        ordinary_mirror_source_bar=identity(243,'L'),observations=rows,adjacent_boundary=adjacent,
        checks=checks,all_checks_passed=all(c['passed'] for c in checks),
        candidate_changed=False,PN_policy_changed=False,runtime_changed=False,old_artifacts_changed=False,
        source_bindings=[bind(RAW),bind(BASE/'run_research.py'),
            *[bind(C/'engine'/f) for f in ['level_discovery.py','level_structure.py','level_history.py','historical_PN_context.py']],
            bind(T/'PN_history_resume_20261016/origin_role_review/own_origin_diagnosis.json')])
    (OUT/'availability_trace.json').write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    brief = dict(schema='Jan14_availability_diagnosis_summary_v1',all_checks_passed=report['all_checks_passed'],
        checks_passed=sum(c['passed'] for c in checks),checks_total=len(checks),
        conclusion=report['conclusion'],causality=report['causality'],native_mirror_caveat=report['native_mirror_caveat'],
        observations=[dict(label=r['label'],as_of_UTC=r['as_of_UTC'],full_closed_count=r['full_closed_count'],
            window_start_index=r['history']['start_index'],window_cutoff_date=r['history']['cutoff_date'],
            native_witness_close=r['native_confirmation_close_UTC'],masked=r['effective_origin_masked'],
            foreign_parent_prices=[e['origin_price'] for e in r['local_foreign_events']],
            candidate_present=bool(r['actual_raw_candidates']),
            candidate_basis_tags=r['actual_raw_candidates'][0]['basis_tags'] if r['actual_raw_candidates'] else [],
            selection=[{k:a.get(k) for k in ['decision','reasons','representative_price','representative_bsu_time']} for a in r['actual_selection_audit']]) for r in rows],
        adjacent_boundary=adjacent,report_binding=bind(OUT/'availability_trace.json'))
    (OUT/'summary.json').write_text(json.dumps(brief,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(json.dumps({'all_checks_passed':report['all_checks_passed'],'checks':checks,'adjacent_boundary':adjacent},indent=2),flush=True)


if __name__=='__main__':
    main()
