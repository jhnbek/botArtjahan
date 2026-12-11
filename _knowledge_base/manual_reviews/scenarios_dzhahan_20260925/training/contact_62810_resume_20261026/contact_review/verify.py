"""Read-only bounded profile inventory and proposal controls; no selector/PN."""
from copy import deepcopy
from dataclasses import asdict, replace
import hashlib
import importlib
import importlib.util
import json
from pathlib import Path
import sys
import time

sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
T=ROOT/'_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training'
BASE=T/'limit_group_quality_20261023'
HASHES={}
def bind(path):
    HASHES[path.relative_to(ROOT).as_posix()]=hashlib.sha256(path.read_bytes()).hexdigest()
    return path
def read(path):return json.loads(bind(path).read_text(encoding='utf-8-sig'))
def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path,
        submodule_search_locations=[str(path.parent)] if path.name=='__init__.py' else None)
    value=importlib.util.module_from_spec(spec);sys.modules[name]=value;spec.loader.exec_module(value);return value

def main():
    started=time.perf_counter()
    sys.path[:0]=[str(ROOT),str(T/'level_chop_context_20261014'),str(T/'level_causal_lineage_20261014')]
    package='_late_limit_contact_review'
    module(package,BASE/'candidate/__init__.py')
    d=importlib.import_module(package+'.engine.level_discovery')
    g=importlib.import_module(package+'.engine.level_structure')
    h=importlib.import_module(package+'.engine.level_history')
    helper=module(package+'.engine.late_limit_confirmation',bind(OUT/'late_limit_confirmation.py'))
    inputs=read(T/'author_71805_mirror_20261023/mirror_experiment/inputs.json')
    raw=read(BASE/'result/preselection.json');snapshot=read(BASE/'result/snapshot.json')
    pn=read(BASE/'result/historical_PN_context.json')
    prefs=read(T/'author_one_ATR_spacing_20261026/source_preferences_v33.json')
    answer=read(T/'author_one_ATR_spacing_20261026/author_confirmation.json')
    old=read(BASE/'contact_62810/report.json');saved=read(BASE/'contact_62810/evidence.json')
    bars=[d.Bar(**b) for b in inputs['bars']];atrs=inputs['atrs'];offset=inputs['global_offset']
    saved_params=g.StructureParams(**inputs['structure_params']);dp=d.DiscoveryParams()
    # Reproduce only the native pre-PN owner producer. Saved full PN is read,
    # not recomputed. This is the actual native merge seam, not a subset-only
    # comparison or reliance on a historically captured final profile.
    initial=d.structure_params(dp)
    anchors=d.inflection_anchors(bars,replace(dp,current_leg_inflection=False))
    origins=d.pending_reversal_origins(bars,dp,initial,
        lambda i,k,a:d.inflection_context(bars,i,k,a,dp),
        lambda i,k,a:d.historical_mirror_confirmation(bars,i,k,a,dp),anchors,atrs)
    native_constraints,native_events=d.prior_origin_false_breakouts(bars,origins,initial,atrs)
    actual_dp=replace(dp,automatic_origin_exclusions=tuple(sorted(set(native_constraints)|set(map(tuple,pn['constraints'])))),
        automatic_origin_events=tuple([*native_events,*pn['events']]),
        research_PN_lineage_origins=tuple(pn['retained_origins']))
    params=d.structure_params(actual_dp)
    target=next(r['structure'] for r in raw if r['price']==62810)
    contact=saved['local_probe']['known_index'];source=saved['local_probe']['foreign_sources'][0]
    cert,reason=helper.certificate_for_contact(bars,target,params,atrs,dp,contact)
    assert cert is not None,reason
    prepared,audit=helper.rebuild_profile(bars,target,params,atrs,dp)
    native_next=[e for e in prepared['events'] if e['index']==contact+1]
    def refuses(pp, bb=bars, aa=atrs, profile=target, i=contact):
        c,r=helper.certificate_for_contact(bb,profile,pp,aa,dp,i)
        return c is None,r
    tests={
        'old62810_report_all_checks_passed':old['all_checks_passed'],
        'active62810_raw_profile_equals_prior_diagnostic':next(r for r in raw if r['price']==62810)==saved['native_before'],
        'all687_raw_count_preserved_as_input':len(raw)==687,
        'fresh_native_owner_producer_and_saved_PN_merge_exact':json.loads(json.dumps(asdict(params)))==json.loads(json.dumps(asdict(saved_params))),
        'v33_exact_rule_acknowledged':answer['rule']['threshold_ATR']==1.0 and answer['selection_decision']['working_selection'] is False,
        'target_contact_certified_at_close':cert['known_index']==contact and cert['known_at_ms']==bars[contact].open_time+helper.DAY,
        'prior_native_limit_qualification_precedes_contact':cert['prior_limit_qualification']['known_index']<contact,
        'group_not_backdated':cert['same_side_group']['known_index']==contact and not cert['same_side_group_existed_before_contact'],
        'target_origin_nonPN':not g.paranormal_bar(bars,target['bsu_index'],atrs[target['bsu_index']]),
        'underreach_not_piercing':bars[contact].low>target['price'] and not g.wick_is_piercing(bars,contact,target['price'],'L',atrs[contact],params,atrs),
        'own_next_LP_stays_nonordinary':bool(native_next) and all(not e.get('confirms_level') for e in native_next),
        'foreign_source_input_unchanged':source in params.automatic_origin_events,
        'no_new_price_or_bonus':prepared['price']==target['price'] and cert['numerical_strength_bonus']==0 and not cert['creates_new_price_or_author_origin'],
    }
    controls={}
    controls['manual_current_contact']=replace(params,excluded_contacts=(*params.excluded_contacts,(bars[contact].open_time,'L',bars[contact].low)))
    origin=target['bsu_index']
    controls['manual_origin']=replace(params,excluded_contacts=(*params.excluded_contacts,(bars[origin].open_time,'L',bars[origin].low)))
    controls['orphan_constraint']=replace(params,automatic_origin_events=tuple(e for e in params.automatic_origin_events if e!=source))
    bad=deepcopy(source);bad['role']='false_breakout_two_bar'
    controls['foreign_LP2']=replace(params,automatic_origin_events=tuple(bad if e==source else e for e in params.automatic_origin_events))
    future=deepcopy(source);future['known_index']=contact+1;future['known_at_ms']=bars[contact+1].open_time+helper.DAY
    controls['additional_future_owner']=replace(params,automatic_origin_events=(*params.automatic_origin_events,future))
    bad=deepcopy(source);bad['origin_known_index']=contact;bad['origin_known_at_ms']=bars[contact].open_time+helper.DAY
    controls['parent_known_only_at_contact']=replace(params,automatic_origin_events=tuple(bad if e==source else e for e in params.automatic_origin_events))
    bad=deepcopy(source);bad['known_at_ms']=bars[contact].open_time
    controls['inconsistent_close_clock']=replace(params,automatic_origin_events=tuple(bad if e==source else e for e in params.automatic_origin_events))
    prior=cert['prior_limit_qualification']['ordinary_indices']
    constraints=tuple((bars[i].open_time,'L',bars[i].low) for i in prior if i!=origin)
    controls['no_independent_prior_limit']=replace(params,excluded_contacts=(*params.excluded_contacts,*constraints))
    refusal_results={}
    for name,pp in controls.items():
        denied,why=refuses(pp);tests[name+'_refused']=denied;refusal_results[name]=why
    denied,why=refuses(params,bars[:contact],atrs[:contact]);tests['contact_before_close_refused']=denied;refusal_results['before_close']=why
    # Reuse full own-LP next bar: an own LP must never become a late ordinary vote.
    denied,why=refuses(params,i=contact+1);tests['own_LP_refused']=denied;refusal_results['own_LP']=why
    # A forged final qualification cannot rescue the prior-prefix negative.
    forged=deepcopy(target);forged.update(strong=True,qualified_index=origin)
    denied,_=refuses(controls['no_independent_prior_limit'],profile=forged)
    tests['final_profile_qualification_not_borrowed']=denied
    # Reflection uses the same threshold/role logic, with no price/date condition.
    pivot=200000.0
    def reflect(x):
        if isinstance(x,list):return [reflect(v) for v in x]
        if isinstance(x,tuple):return tuple(reflect(v) for v in x)
        if not isinstance(x,dict):return x
        out={}
        for k,v in x.items():
            if (k=='kind' or k.endswith('_kind')) and v in ('H','L'):out[k]='H' if v=='L' else 'L'
            elif (k=='price' or k.endswith('_price')) and isinstance(v,(int,float)):out[k]=pivot-v
            else:out[k]=reflect(v)
        return out
    mirrored=[replace(b,open=pivot-b.open,high=pivot-b.low,low=pivot-b.high,close=pivot-b.close) for b in bars]
    mp=replace(params,
        automatic_origin_events=tuple(reflect(e) for e in params.automatic_origin_events),
        independent_confirmed_PN_origins=tuple(reflect(e) for e in params.independent_confirmed_PN_origins),
        automatic_origin_exclusions=tuple((t,'H' if k=='L' else 'L',pivot-v) for t,k,v in params.automatic_origin_exclusions),
        excluded_contacts=tuple((t,'H' if k=='L' else 'L',pivot-v) for t,k,v in params.excluded_contacts))
    mirror,why=helper.certificate_for_contact(mirrored,reflect(target),mp,atrs,dp,contact)
    tests['H_L_symmetric_certificate']=mirror is not None and mirror['same_side_group']['indices']==cert['same_side_group']['indices']
    refusal_results['H_L_if_refused']=why
    # Full source chronology already proved by the old report; current input
    # params and original contextual events must be bound to the fresh PN result.
    tests['projected_PN_events_exact_within_merged_native_context']=[e for e in params.automatic_origin_events if e.get('context_source')=='research_causally_retained_PN_subset']==pn['events']
    tests['projected_PN_constraints_retained_in_merged_context']=set(map(tuple,pn['constraints'])) <= set(map(tuple,params.automatic_origin_exclusions))
    tests['projected_PN_retained_parent_identities_exact']=list(params.independent_confirmed_PN_origins)==pn['retained_origins']
    native_constraints={(c['timestamp'],c['kind'],c['price']) for e in params.automatic_origin_events for c in e.get('suppressed_contacts',[])}
    tests['every_merged_constraint_has_actual_source_owner']=native_constraints==set(map(tuple,params.automatic_origin_exclusions))
    inventory=[];screened=0;refusals=[]
    for row in raw:
        result=helper.certify_later_limit_contacts(bars,row.get('structure',{}),params,atrs,dp)
        screened+=len(result['screened_contacts'])
        if result['certificates']:
            inventory.append(dict(price=row['price'],technical_origin_index=row['bsu_index'],
                technical_origin_date=bars[row['bsu_index']].open_time,
                certificates=result['certificates']))
        if result['refusals']:refusals.append(dict(price=row['price'],refusals=result['refusals']))
    tests['target_present_in_general_inventory']=any(r['price']==target['price'] for r in inventory)
    tests['all_inventory_quotes_already_raw']=all(r['price'] in {v['price'] for v in raw} for r in inventory)
    tests['all_certificate_availability_causal']=all(c['prior_limit_qualification']['known_index']<c['known_index'] and c['known_at_ms']==bars[c['known_index']].open_time+helper.DAY for r in inventory for c in r['certificates'])
    selected={r['price'] for r in snapshot['selection_audit'] if r['decision']=='kept'}
    for row in inventory:row['currently_selected']=row['price'] in selected
    inv=dict(global_offset=offset,profile_count=len(raw),screened_quote_contacts=screened,
        affected_quote_count=len(inventory),certificate_count=sum(len(r['certificates'])for r in inventory),
        records=inventory,refusals=refusals,selection_replayed=False,
        scope='Current native window and retained PN associations only; no full-PN recompute or exhaustive all-foundation owner coverage.')
    (OUT/'inventory.json').write_text(json.dumps(inv,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');bind(OUT/'inventory.json')
    for name in ['level_structure','level_evidence_strength','level_selection','level_discovery','independent_mirror_certificate','mirror_group_admission','continuation_context','independent_limit_clock','reaction_credit_context']:
        bind(BASE/f'candidate/engine/{name}.py')
    for key,digest in old['source_hashes'].items():
        if key.startswith('knowledge/catalog/lectures/'):
            path=ROOT/key;bind(path);tests['primary_hash_'+path.parent.name[:8]]=HASHES[key]==digest
    bind(Path(__file__))
    report=dict(schema='bounded_existing_limit_late_ordinary_confirmation_proposal_v1',
        all_checks_passed=all(tests.values()),checks=tests,source_hashes=HASHES,
        proposal_only=True,active_candidate_modified=False,selector_or_PN_replayed=False,
        primary_scope='A foreign LP on another quote does not erase independently ordinary same-line confirmation. Separated limit contacts need no mandatory PN or continuous holding. Existence/roles do not establish ownership of the full later growth.',
        target_certificate=cert,target_certificate_global=h.rebase_bar_indices(cert,offset),
        refusal_controls=refusal_results,
        inventory_summary={k:v for k,v in inv.items() if k not in ('records','refusals')},
        affected_existing_quotes=[dict(price=r['price'],currently_selected=r['currently_selected'],contacts=[c['contact']['index']+offset for c in r['certificates']])for r in inventory],
        integration_contract={
            'producer':'engine/level_discovery.py before independent limit/mirror extension (1209–1216): apply rebuild_profile only to the existing discover_strong_levels profile population; add no price.',
            'parameter_consumers':'Compose this params_for_profile after existing mirror_group_admission.params_for_profile in normalize_origin_classification(831–832) and select_working_levels(393–394). Revalidate certificates on fresh original params before trusting stored metadata.',
            'channel_context':'If any profile changed, strip old channel bonus only from unchanged original profiles (rebuilt native profiles already omit it), clear all channels, rerun attach_channels on exactly the original discover_strong_levels population before adding independent limit/mirror profiles. This preserves the old channel population. rebuild_profile itself retains old channels only as explicitly marked audit, not a fresh channel recomputation.',
            'events':'Recovered contact availability is its own closed bar; prior native qualification precedes it. Same-side stopping pair completes then. Do not retime older ordinary contacts or claim the pair existed earlier.',
            'scope':'Exact endpoint/kind and all current owners only; manual/orphan/future/foreignLP2/current ownLP remain refusals. Full retained history is an audit control; do not silently expand native window.',
            'no_strength_authorization':'No numerical bonus. Restoring ordinary role changes input to existing formulas, whose Aug13–21 gain attribution is still unresolved. Whole working promotion requires separate attribution review and v33/collateral replay.'},
        known_risks=['Target ordinary episode Aug13–21 may gain13.92058ATR under native formulas and crosses own chop Aug16–17; current proposal certifies the contact, not ownership of that entire growth.','Other already-raw quotes may acquire contacts; input labels and negative controls must be checked without price blacklist.','This bounded route intentionally requires pre-contact native limit qualification; it does not recover every possible first limit formation or excluded origin.'],
        question_needed_for_contact_rule=False,
        source_v33_scope='One D1 ATR is now directly confirmed;59081 working exclusion is current. No repeated spacing question or restoration of3.5%.',
        elapsed_seconds=time.perf_counter()-started)
    (OUT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'all_checks_passed':report['all_checks_passed'],'checks':len(tests),'failed':[k for k,v in tests.items() if not v],'inventory':report['affected_existing_quotes'],'seconds':report['elapsed_seconds']},ensure_ascii=False))

if __name__=='__main__':main()
