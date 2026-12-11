"""Native public pipeline with identical saved PN context; no saved new seeds.

Control disables only the additive admission function in this harness. The
production candidate has no flag or fixture path. Prefix PN contexts used by
existing attribution are still recomputed, cached only within this run.
"""
from copy import deepcopy
from dataclasses import asdict
import hashlib
import importlib
import importlib.util
import json
from pathlib import Path
import sys
import time
sys.dont_write_bytecode = True
OUT=Path(__file__).resolve().parent
STAGE=OUT.parent
T=STAGE.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE=T/'reaction_credit_scope_20261023'
SOURCE=T/'author_71805_mirror_20261023'
PREFS=T/'author_mar2_noise_20261023/source_preferences_v32.json'
HASHES={}

def bind(p):
    HASHES[p.relative_to(ROOT).as_posix()]=hashlib.sha256(p.read_bytes()).hexdigest()
    return p
def read(p): return json.loads(bind(p).read_text(encoding='utf-8-sig'))
def save(p,obj):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def module(name,p,package=False):
    spec=importlib.util.spec_from_file_location(name,bind(p),submodule_search_locations=[str(p.parent)] if package else None)
    m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m

def main():
    start=time.perf_counter()
    sys.path[:0]=[str(ROOT),str(T/'level_chop_context_20261014'),str(T/'level_causal_lineage_20261014')]
    expected=read(BASE/'result/snapshot.json');oldraw=read(BASE/'result/preselection.json')
    lineage=read(BASE/'result/historical_PN_context.json')
    market=read(T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')['bars']
    closed=[b for b in market if b['open_time_ms']+86400000<=expected['as_of_ms']]
    module('_native_mirror_integration',STAGE/'candidate/__init__.py',True)
    api=importlib.import_module('_native_mirror_integration.snapshot')
    d=importlib.import_module('_native_mirror_integration.engine.level_discovery')
    selection=importlib.import_module('_native_mirror_integration.engine.level_selection')
    h=importlib.import_module('_native_mirror_integration.engine.level_history')
    pn=importlib.import_module('_native_mirror_integration.engine.historical_PN_context')
    admission=importlib.import_module('_native_mirror_integration.engine.mirror_group_admission')
    attribution=importlib.import_module('_native_mirror_integration.engine.breakout_attribution')
    realpn=pn.build_historical_PN_context
    full_identity=[(b['open_time_ms'],b['open'],b['high'],b['low'],b['close']) for b in closed]
    def cached_top(full,recent,history,params):
        identity=[(b.open_time,b.open,b.high,b.low,b.close) for b in full]
        if identity==full_identity and history.get('start_index')==152:
            assert len(recent)==549
            return deepcopy(lineage)
        return realpn(full,recent,history,params)
    pn.build_historical_PN_context=cached_top
    original_certificate=attribution.boundary_certificates;cache={}
    def cached_prefix(prefix,params):
        key=tuple((b.open_time,b.open,b.high,b.low,b.close) for b in prefix)
        if key not in cache:cache[key]=original_certificate(prefix,params)
        return deepcopy(cache[key])
    attribution.boundary_certificates=cached_prefix
    original_select=selection.select_working_levels
    current={}
    def capture(bars,levels,params,audit=None,**kwargs):
        current['rows']=[asdict(lv) for lv in levels]
        current['bars']=bars;current['params']=params
        return original_select(bars,levels,params,audit=audit,**kwargs)
    selection.select_working_levels=capture
    discover=admission.discover_mirror_groups
    outcomes={}
    for mode in ('control','candidate'):
        admission.discover_mirror_groups=(lambda *a,**k:[]) if mode=='control' else discover
        moment=time.perf_counter()
        snap=api.discover_author_daily_levels(market,expected['as_of_ms'])
        rows=current['rows']
        outcomes[mode]=dict(snapshot=snap,rows=deepcopy(rows))
        folder=OUT/mode
        save(folder/'snapshot.json',snap);save(folder/'preselection.json',rows)
        kept=[a for a in snap['selection_audit'] if a['decision']=='kept']
        save(folder/'working_selection.json',dict(as_of_ms=snap['as_of_ms'],selection=kept,selection_count=len(kept)))
        save(folder/'historical_PN_context.json',lineage)
        print(dict(mode=mode,seconds=round(time.perf_counter()-moment,2),raw=len(rows),working=len(kept)),flush=True)
        if mode=='control':
            assert snap['selection_audit']==expected['selection_audit'],'control audit mismatch'
            assert rows==oldraw,'control raw mismatch'
    admission.discover_mirror_groups=discover
    selection.select_working_levels=original_select
    before={r['price']:r for r in oldraw};rows=outcomes['candidate']['rows']
    raw={r['price']:r for r in rows};snap=outcomes['candidate']['snapshot']
    b={r['price']:r for r in expected['selection_audit']};a={r['price']:r for r in snap['selection_audit']}
    oldkept={p for p in b if b[p]['decision']=='kept'};kept={p for p in a if a[p]['decision']=='kept'}
    addedraw=sorted(set(raw)-set(before))
    original_inventory=read(SOURCE/'mirror_experiment/mirror_inventory.json')
    original_prices={c['price'] for c in original_inventory['certificates']}
    control=outcomes['control']
    checks=dict(control598_raw_exact=control['rows']==oldraw,
        control598_audit_exact=control['snapshot']['selection_audit']==expected['selection_audit'],
        all598_profiles_byte_equivalent=all(raw[p]==before[p] for p in before),
        all598_base_scores_unchanged=all(a[p]['strength_score']==b[p]['strength_score'] for p in before),
        all89_certificates_admitted=set(addedraw)==original_prices and len(addedraw)==89,
        no_baseline_prices_removed=set(before)<=set(raw),
        closed_701_and_local549=len(closed)==701 and len(current['bars'])==549,
        metadata_asof_consistent=all(read(OUT/m/'working_selection.json')['as_of_ms']==outcomes[m]['snapshot']['as_of_ms'] for m in outcomes),
        group_is_typed_not_unique_BSU=all(raw[p]['structure']['technical_price_endpoint_is_not_unique_author_BSU'] for p in addedraw),
        certificate_does_not_add_body_credit=all(a[p]['origin_evidence'].get('mirror_group_supplies_body_credit') is False for p in addedraw),
        typed_confirmation_has_no_scalar_bonus=all(raw[p]['structure']['postformation_confirmations']['numeric_strength_bonus'] is None for p in addedraw),
        recovered_contacts_not_backdated=all(e['known_index']>=r['structure']['existence_known_index'] for r in rows if r['price'] in addedraw for e in r['structure']['events'] if e.get('consumer_scope')),
        no_recovered_own_LP_strength=all(not e.get('confirms_level') for r in rows if r['price'] in addedraw for e in r['structure']['events'] if e.get('entry_context_only')),
        original_group_provenance_preserved=all(raw[c['price']]['structure']['independent_mirror_formation']==c for c in original_inventory['certificates']))
    # Required existing evaluators remain untouched; output paths are isolated.
    evaluator=module('_mirror_native_evaluate',T/'sept20_breakout_attribution_20261021/shadow/run_replay.py')
    evaluator.PREFS=PREFS;evaluator.OUT=OUT/'candidate'
    evaluation=evaluator.evaluate(OUT/'candidate/snapshot.json',OUT/'candidate/working_selection.json',OUT/'candidate/author_evaluation.json')
    save(OUT/'candidate/failed_constraints.json',evaluator.failed_constraints(evaluation))
    # Source supervision is evaluation-only; never a detector input.
    supervision=read(SOURCE/'group_supervision.json')
    price=supervision['computational_reference_price'];local=raw[price]['structure']
    certificate=importlib.import_module('_native_mirror_integration.engine.independent_mirror_certificate')
    g=importlib.import_module('_native_mirror_integration.engine.level_structure')
    members=supervision['formation_members'];offset=152
    named,reason=certificate.certify_mirror_pair(current['bars'],members[0]['global_index']-offset,members[0]['kind'],
        members[1]['global_index']-offset,d.structure_params(current['params']),g.atr_series(current['bars'],current['params'].atr_period),geometry=g)
    global_named=h.rebase_bar_indices(named,offset) if named else None
    later=h.rebase_bar_indices(local['postformation_confirmations'],offset)
    groupchecks=dict(named_pair_passes=named is not None,
        named_pair_clock=bool(named and named['formation_group']['known_at_ms']==supervision['earliest_closed_pair_clock_ms']),
        native_raw_group_present=price in raw,
        native_audit_group_present='independent_mirror_formation' in a[price])
    for x in supervision['confirmations']:
        ident=x['identity'];typ='ordinary_confirmation' if x['role']=='ordinary_level_reinforcement' else 'existing_level_false_breakout_validation'
        groupchecks[ident['date_UTC']]=any(e['index']==ident['global_index'] and e['kind']==ident['kind'] and e['type']==typ and e['known_at_ms']==ident['actual_close_time_ms'] for e in later['evidence'])
    save(OUT/'group_assessment.json',dict(checks=groupchecks,all_checks_passed=all(groupchecks.values()),
        native_raw_present=True,native_working_selected=price in kept,default_certificate_global=h.rebase_bar_indices(local['independent_mirror_formation'],offset),
        author_named_certificate_global=global_named,refusal=reason,postformation_confirmations_global=later,
        current_decision=a[price],formation_price_endpoint_is_not_author_BSU=True))
    for path in [Path(__file__),STAGE/'build_candidate.py',OUT/'mirror_group_admission.py',*sorted((STAGE/'candidate').rglob('*.py')),
                 OUT/'candidate/author_evaluation.json',OUT/'group_assessment.json',
                 OUT/'candidate/snapshot.json',OUT/'candidate/working_selection.json',OUT/'candidate/preselection.json']:
        bind(path)
    report=dict(schema='native_additive_mirror_integration_v1',checks=checks,all_checks_passed=all(checks.values()),
        seconds=round(time.perf_counter()-start,2),raw_before=len(before),raw_after=len(raw),working_before=len(oldkept),working_after=len(kept),
        added_raw=addedraw,removed_working=sorted(oldkept-kept),added_working=sorted(kept-oldkept),
        baseline_changed_audits=[p for p in b if a[p]!=b[p]],baseline_changed_scores=[p for p in b if a[p]['strength_score']!=b[p]['strength_score']],
        passes_all_author_constraints=evaluation['passes_all_author_constraints'],failed_author_constraints=evaluator.failed_constraints(evaluation),
        group_assessment_passes=all(groupchecks.values()),target_native_raw=True,target_native_selected=price in kept,
        target_working_reasons=a[price]['reasons'],source_hashes=HASHES,
        full_public_API_invoked=True,top_level_PN_reused_with_identical_OHLC_and_cutoff=True,top_level_PN_recomputed=False,
        prefix_PN_attribution_recomputed=len(cache),no_source_labels_used_by_detector=True,
        research_promotion_allowed=False,production_promotion_allowed=False,
        new_candidates=[dict(price=p,bsu_index=a[p]['bsu_index'],bsu_time=a[p]['bsu_time'],decision=a[p]['decision'],
            reasons=a[p]['reasons'],strength_score=a[p]['strength_score'],
            later_ordinary_contacts=[dict(index=e['known_index'],kind=e['contact']['kind']) for e in a[p]['later_ordinary_contact_certificates']],
            current_pair_available=a[p]['origin_evidence']['mirror_group_current_pair_available']) for p in addedraw],
        limitations=['New existence does not imply working quality.','Diagnostic own profiles only feed qualitative confirmations; ordinary strength additionally requires individually closed proofs and current owner guards.','Full graph top-level reused; no earliest historical discovery claim.'])
    save(OUT/'report.json',report)
    print({k:report[k] for k in ('all_checks_passed','raw_after','working_after','removed_working','added_working','baseline_changed_scores','passes_all_author_constraints','target_native_selected','target_working_reasons')},flush=True)

if __name__=='__main__':main()
