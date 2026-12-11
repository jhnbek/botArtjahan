"""Independent bounded native replay and focused semantic guards.

Only independent_review.json is written. No full PN graph, new candidate
discovery, live state edit or promotion is performed.
"""
from copy import deepcopy
from dataclasses import fields, replace
from hashlib import sha256
import importlib
import importlib.util
import json
from math import isclose
from pathlib import Path
from types import SimpleNamespace
import sys

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
ROOT=next(p for p in HERE.parents if (p/'knowledge_bot').is_dir())
T=HERE.parent
BASE=T/'author_90025_review_20261019'
hashes={};checks=[]

def bind(path):
    hashes[path.relative_to(ROOT).as_posix()]=sha256(path.read_bytes()).hexdigest()
    return path

def read(path):
    return json.loads(bind(path).read_text(encoding='utf-8-sig'))

def check(name,condition):
    checks.append(dict(name=name,passed=bool(condition)))

def verify(name,mapping):
    check(name,all(sha256((ROOT/p).read_bytes()).hexdigest()==h for p,h in mapping.items()))
    hashes.update(mapping)

def main():
    report=read(HERE/'final_mechanism_report.json')
    evaluation=read(HERE/'candidate_author_evaluation.json')
    changes=read(HERE/'selection_change_audit.json')
    collateral=read(HERE/'additional_removals.json')
    for name,item,key in [('mechanism',report,'source_hashes'),('evaluation',evaluation,'source_bindings')]:
        verify(name+'_sources_current',item[key])
    old=read(BASE/'result/snapshot.json')
    snap=read(HERE/'result/snapshot.json')
    work=read(HERE/'result/working_selection.json')
    raw=read(HERE/'result/preselection.json')
    lineage=read(HERE/'result/historical_PN_context.json')
    market=read(T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')['bars']
    for name in ('preselection.json','historical_PN_context.json'):
        check(name+'_byte_identical_to_active_BASE',(HERE/'result'/name).read_bytes()==(BASE/'result'/name).read_bytes())
    sys.path[:0]=[str(ROOT),str(T/'level_chop_context_20261014'),str(T/'level_causal_lineage_20261014')]
    package_name='_independent_confirmed_limit_candidate'
    spec=importlib.util.spec_from_file_location(package_name,HERE/'candidate/__init__.py',submodule_search_locations=[str(HERE/'candidate')])
    mod=importlib.util.module_from_spec(spec);sys.modules[package_name]=mod;spec.loader.exec_module(mod)
    d=importlib.import_module(package_name+'.engine.level_discovery')
    h=importlib.import_module(package_name+'.engine.level_history')
    selection=importlib.import_module(package_name+'.engine.level_selection')
    helper=importlib.import_module(package_name+'.engine.isolated_reaction_strength')
    full=[d.Bar(b['open_time_ms'],b['open'],b['high'],b['low'],b['close'],0.) for b in market if b['open_time_ms']+86400000<=snap['as_of_ms']]
    bars,history=h.daily_level_history(full,interval='1d',as_of_ms=snap['as_of_ms']);offset=history['start_index']
    capture={}
    class BeforeDiscovery(Exception):pass
    def stop(*args,**kwargs):
        capture['params']=sys._getframe(1).f_locals['p'];raise BeforeDiscovery()
    original=d.discover_strong_levels;d.discover_strong_levels=stop
    try:d._discover_levels_in_window(bars,d.DiscoveryParams(),historical_PN_context=lineage)
    except BeforeDiscovery:pass
    finally:d.discover_strong_levels=original
    p=capture['params'];attrs={f.name for f in fields(d.Level)}
    levels=[d.Level(**{k:deepcopy(v) for k,v in row.items() if k in attrs}) for row in raw]
    audit=[];selected=selection.select_working_levels(bars,levels,p,audit=audit)
    check('independent_native598_audit_exactly_reproduces_saved_result',len(audit)==598 and h.rebase_bar_indices(audit,offset)==snap['selection_audit'])
    check('native_full_context_wiring_is_complete_and_closed',p.working_full_PN_context==lineage['full_history_resolution'] and offset==152 and len(full)==701)
    check('all598_raw_profile_roles_unchanged_by_native_selector',all(level.structure==row['structure'] for level,row in zip(levels,raw)))
    before={x['price']:x for x in old['selection_audit']};after={x['price']:x for x in snap['selection_audit']}
    oldkept={x for x,row in before.items() if row['decision']=='kept'}
    kept={x for x,row in after.items() if row['decision']=='kept'}
    check('exact_25_to18_working_membership_and_saved_deltas',len(oldkept)==25 and len(kept)==len(selected)==18
          and sorted(oldkept-kept)==report['selected_removed'] and sorted(kept-oldkept)==[85211.1]
          and kept=={r['price'] for r in work['selection']})
    check('native_foundation_and_stopping_contacts_preserved_all598',all(
        before[price]['stopping_contacts']==row['stopping_contacts'] and all(
            before[price]['origin_evidence'][key]==row['origin_evidence'][key]
            for key in ('valid','original_foundation_valid','own_mirror_research_route','confirmed_PN_research_route','dense_group'))
        for price,row in after.items()))
    check('all598_effective_origin_strength_components_sum',all(isclose(row['origin_evidence']['strength_bonus'],
        row['origin_evidence']['stopped_movement_score']+row['origin_evidence']['density_score']+row['origin_evidence']['body_strength_score'],abs_tol=1e-10)
        for row in audit))
    check('every_applied_parent_origin_is_before_window',all(item['source']['origin_index']<offset
        for row in after.values() for item in row.get('full_history_isolated_reaction_strength',{}).get('matching_full_context',[])))
    check('known_positive_controls_unchanged',all(before[price]==after[price] for price in (97963.2,125849.7,117896.7)))
    check('held_limit_proof_preserved_while_spacing_restores85211',after[85211.1]['independent_held_limit_basis']==before[85211.1]['independent_held_limit_basis']
          and 85211.1 in kept and after[86099.]['reasons']==['nearby_independent_held_boundary'])
    check('Dec1_strength_removed_Apr5_Apr6_raw_preserved',not after[83755.3]['reaction_episodes']
          and all(price in after and price not in kept for price in (83774.3,84244.,83755.3)))
    check('v16_working_constraints_and_all_three_negative_controls_pass',evaluation['passes_all_author_constraints']
          and evaluation['exact_pairs_pass'] and evaluation['manual_working_targets_pass']
          and all(x['negative_control_passed'] for x in evaluation['negative_controls'].values()))
    check('manual85211_role_semantics_not_falsely_declared_evaluated',not evaluation['role_strength_annotations_evaluated']
          and not evaluation['manual_limit_reaffirmation_evaluated_as_new_exact_BSU'])
    # Test actual helper against actual Apr6 profile and complete saved source.
    target=next(level for level in levels if level.price==83774.3)
    native=h.rebase_bar_indices(before[target.price],-offset)
    full_context=lineage['full_history_resolution'];parents={(x['index'],x['kind'],x['price']):x for x in full_context['retained_origins']}
    events=[deepcopy(e) for e in full_context['events'] if e['index']==405 and e['role']=='false_breakout']
    def probe(events,parents=parents,profile=None,record=None):
        rec=deepcopy(native if record is None else record)
        prof=target.structure if profile is None else profile
        score,diag=helper.scoped_reaction_strength(bars,target,prof,rec,p,full_events=events,retained=parents,offset=offset,
            rebase=h.rebase_bar_indices,ordinary_departures=selection.ordinary_departures,origin_evidence=selection.origin_evidence)
        return score,diag,rec
    initial=deepcopy((target.structure,events,parents))
    actual=probe(events)
    check('actual_preknown_Dec1_LP_endpoint_strength_restricted',actual[1]['consumer_applied'] and actual[0]<native['strength_score'])
    check('actual_native_inputs_immutable',(target.structure,events,parents)==initial)
    check('orphan_parent_refused',probe(events,{})[1] is None)
    for name,mutate in (
        ('future_event_index',lambda e:e.update(known_index=len(full))),
        ('future_event_clock',lambda e:e.update(known_at_ms=bars[-1].open_time+2*86400000)),
        ('wrong_parent_clock',lambda e:e.update(origin_known_at_ms=e['origin_known_at_ms']+1)),
        ('wrong_endpoint_price',lambda e:e['suppressed_contacts'][0].update(price=e['suppressed_contacts'][0]['price']+1)),
        ('wrong_endpoint_time',lambda e:e['suppressed_contacts'][0].update(timestamp=e['suppressed_contacts'][0]['timestamp']+1))):
        changed=deepcopy(events)
        for event in changed:mutate(event)
        check(name+'_refused',probe(changed)[1] is None)
    changed=deepcopy(events);localparents={}
    for event in changed:
        oldparent=parents[event['origin_index'],event['origin_kind'],event['origin_price']]
        event['origin_index']=offset
        parent={**oldparent,'index':offset};localparents[offset,event['origin_kind'],event['origin_price']]=parent
    check('parent_exactly_at_window_boundary_not_reinterpreted',probe(changed,localparents)[1] is None)
    protected=deepcopy(native);protected['independent_held_limit_basis']={'known_index':len(bars)-1}
    check('independent_native_held_basis_protected',probe(events,record=protected)[0]==protected['strength_score'])
    # Counterfactual same-index H/L fixture exercises BOTH private view and
    # the real native ordinary_departures consumer, not merely source matching.
    q=d.DiscoveryParams();day=86400000;small_offset=2
    small=[d.Bar((j+small_offset)*day,100. if j<=1 else 98.-2*(j-2),
          101. if j<=1 else 99.-2*(j-2),99. if j<=1 else 97.-2*(j-2),100. if j<=1 else 98.-2*(j-2),0.) for j in range(6)]
    base_events=[dict(index=1,indices=[1],kind=k,price=(101. if k=='H' else 99.),atr=1.,known_index=1,
        role='touch',confirms_level=True,entry_context_only=False) for k in ('H','L')]
    contexts={(1,k):dict(basis='rejection_tail',known_index=1,formation_chop=[]) for k in ('H','L')}
    synthetic_profile=dict(events=base_events,clean_limit_group=None,reinforced_round_origin=None)
    evidence=dict(valid=True,original_foundation_valid=False,confirmed_PN_research_route=False,own_reactions=[],dense_group=None,
        stopped_movements=[],stopped_movement_score=0.,density_score=0.,arrival_strength_score=0.,body_strength_evidence=[],body_strength_score=0.,strength_bonus=0.)
    parent=dict(index=0,kind='L',price=102.,known_index=1,known_at_ms=2*day)
    source=dict(origin_index=0,origin_kind='L',origin_price=102.,origin_known_index=1,origin_known_at_ms=2*day,
        index=3,indices=[3],role='chop',kind='L',known_index=3,known_at_ms=4*day,
        suppressed_contacts=[dict(index=3,kind='L',price=99.,timestamp=3*day)])
    initial_episodes=selection.ordinary_departures(small,100.,base_events,q,contexts=contexts)
    check('adversarial_fixture_has_real_H_departure',any(e['best']['kind']=='H' for e in initial_episodes))
    def adversarial(mirror=False):
        bb=small;pr=deepcopy(synthetic_profile);ct=deepcopy(contexts);src=deepcopy(source);par=deepcopy(parent)
        if mirror:
            bb=[replace(b,open=200-b.open,high=200-b.low,low=200-b.high,close=200-b.close) for b in bb]
            for event in pr['events']:
                event['kind']='L' if event['kind']=='H' else 'H';event['price']=200-event['price']
            ct={(i,'L' if k=='H' else 'H'):v for (i,k),v in ct.items()}
            src.update(kind='H',origin_kind='H',origin_price=98.)
            src['suppressed_contacts'][0].update(kind='H',price=101.)
            par.update(kind='H',price=98.)
        oldepisodes=selection.ordinary_departures(bb,100.,pr['events'],q,contexts=ct)
        rec=dict(strength_score=10.,origin_evidence=deepcopy(evidence),confirmed_inflection=False,reasons=[],decision='eligible',
            reaction_episodes=deepcopy(oldepisodes),interaction_chopping={'runs':[]},
            stopping_contacts=[dict(index=i,kind=k,**v) for (i,k),v in ct.items()])
        capture={}
        def real_departures(bars,price,events,p,minimum,*,contexts):
            capture['events']=deepcopy(events)
            return selection.ordinary_departures(bars,price,events,p,minimum,contexts=contexts)
        _,diag=helper.scoped_reaction_strength(bb,SimpleNamespace(price=100.,bsu_index=0),pr,rec,q,
            full_events=[src],retained={(par['index'],par['kind'],par['price']):par},offset=small_offset,
            rebase=h.rebase_bar_indices,ordinary_departures=real_departures,origin_evidence=lambda *a,**kw:deepcopy(evidence))
        removed='H' if mirror else 'L';survives='L' if mirror else 'H'
        check('same_index_'+removed+'_restriction_preserves_'+survives+'_native_departure',diag['blocked_ordinary_endpoints']==[dict(index=1,kind=removed)]
            and any(e['index']==1 and e['kind']==survives and e['confirms_level'] for e in capture['events'])
            and not any(e.get('entry_context_only') for e in capture['events'])
            and rec['reaction_episodes']==oldepisodes and any(e['best']['kind']==survives for e in rec['reaction_episodes']))
    adversarial();adversarial(True)
    # Existing spacing guard: no fabricated far conflict, future proof or
    # independent-original competitor may create this preference edge.
    localrecords={row['price']:row for row in audit};profiles={row['price']:row['structure'] for row in raw}
    pair=[next(l for l in levels if l.price==price) for price in (85211.1,86099.)]
    edges=helper.holding_preference_edges(pair,localrecords,profiles,p,bars)
    check('actual_held_boundary_preference_edge_exists',any(e['preferred']==85211.1 and e['other']==86099. for e in edges))
    future=deepcopy(localrecords);future[85211.1]['independent_held_limit_basis']['known_index']=len(bars)
    check('future_held_basis_cannot_order_spacing',not helper.holding_preference_edges(pair,future,profiles,p,bars))
    independent=deepcopy(localrecords);independent[86099.]['origin_evidence']['original_foundation_valid']=True
    check('independent_competitor_not_overridden_by_held_preference',not helper.holding_preference_edges(pair,independent,profiles,p,bars))
    check('no_new_distance_threshold',not helper.holding_preference_edges(pair,localrecords,profiles,replace(p,min_level_distance_fraction=0.),bars))
    questions=read(HERE/'questions.json');quote=read(HERE/'author_reply.json')['exact_user_answer']
    bind(HERE/'close_answered_questions.py')
    resolved={r['id']:r for r in questions['resolved']}
    for key,stage in [('BTC_83774_April6_vs_author85211_origin_quality','author_local_strength_20261019'),
                      ('BTC_winter_90599_90589_working_level_and_origin','author_90025_review_20261019')]:
        check(key+'_correct_inherited_answer_source',resolved[key]['answer_source']==(T/stage/'author_reply.json').relative_to(ROOT).as_posix()
              and resolved[key]['answer_source_relative_to']=='repository_root')
    check('new_answers_exact_and_chart_paths_exist',all(resolved[key]['answer']==quote and (ROOT/resolved[key]['chart']).is_file()
        for key in ('BTC_84244_April5_origin_quality','BTC_Dec1_late_reaction_attribution')))
    check('Apr13_pending_unknown_not_answered_by_experiment',[r['id'] for r in questions['pending']]==['BTC_86099_April13_origin_quality']
          and questions['pending'][0]['answer'] is None and questions['new_questions_sent']==0 and changes['Apr13_remains_pending'])
    journal=bind(ROOT/'_knowledge_base/user_level_feedback.jsonl').read_text(encoding='utf-8-sig').splitlines()
    j237=json.loads(journal[236]);raw95700=next(r for r in raw if r['price']==95700.1)
    check('J237_is_exact_May3_L95700_working_rejection',j237['action']=='hide_robot_level' and j237['price']==95700.1
          and j237['bsu']['time']==raw95700['bsu_time'] and j237['structure']['kind']==raw95700['structure']['kind']=='L')
    unknown=[68839.,80092.3,88539.9,100688.,104203.9]
    check('five_additional_removals_remain_unassessed',report['unknown_removed_prices']==unknown
          and not any(json.loads(line).get('price') in unknown and json.loads(line).get('symbol')=='BTCUSDT' for line in journal)
          and collateral['all_checks_passed'])
    runtime=read(HERE/'runtime_before.json')
    check('all191_runtime_files_unchanged',len(runtime)==191 and all(sha256((ROOT/p).read_bytes()).hexdigest()==v for p,v in runtime.items()))
    modified=[];added=[]
    for path in (HERE/'candidate').rglob('*.py'):
        bind(path);previous=BASE/'candidate'/path.relative_to(HERE/'candidate')
        if not previous.exists():added.append(path.relative_to(HERE/'candidate').as_posix())
        elif previous.read_bytes()!=path.read_bytes():modified.append(path.relative_to(HERE/'candidate').as_posix())
    check('only_discovery_selection_wiring_and_consumer_changed',set(modified)=={'engine/level_discovery.py','engine/level_selection.py'}
          and added==['engine/isolated_reaction_strength.py'])
    check('proposal_and_native_helper_identical',(HERE/'proposal/isolated_reaction_strength.py').read_bytes()==(HERE/'candidate/engine/isolated_reaction_strength.py').read_bytes())
    prior_review=read(BASE/'independent_review.json')
    verify('active_BASE_candidate_still_unchanged',{p:v for p,v in prior_review['source_hashes'].items() if p.startswith(BASE.relative_to(ROOT).as_posix()+'/candidate/')})
    bind(Path(__file__))
    check('all_review_sources_still_match_freeze',all(sha256((ROOT/p).read_bytes()).hexdigest()==v for p,v in hashes.items()))
    result=dict(schema='independent_confirmed_limit_candidate_review_v1',all_checks_passed=all(x['passed'] for x in checks),
        checks=checks,source_hashes=hashes,approved_for_research_candidate=False,production_promotion_allowed=False,
        assessment='Retain as runnable unpromoted experiment. Preserve active author_90025 candidate; five additional working removals remain unresolved.',
        method='Independent native selector replay on saved598 profiles plus exact-side adversarial native-departure tests, causal source controls, provenance and source hashes. No full PN graph or candidate discovery rerun.',
        findings=[
            'The complete598 native audit is independently reproduced.18working lines replace25;85211.1 is restored,Apr6/Apr5/Dec1 working negatives and90025 plus old10 exact pairs pass.',
            'The revised private strength view suppresses confirms_level only for exact(index,kind). Same-bar H/L adversarial tests preserve the opposite native reaction in both reflected directions; no whole-bar entry mask is manufactured.',
            'Only parents originating before the configured native window participate. This fixes the potential double interpretation of local parent roles, but the same18 outcome remains; it does not settle the five unexplained removals.',
            'Effective density, arrival and body scores sum correctly. Original admission and dense-group identity remain separate from changed strength-consumer evidence.',
            'J237 directly rejects May3 Low95700.1. Five other collateral removals have no top-level price match in the scanned246-row journal and remain unassessed; this is not an exhaustive source search or a new negative label.',
            'Apr13 remains unanswered. Its working displacement by the held boundary is an engineering comparison, not author rejection of its existence or origin.',
            'The v16 working-label PASS excludes role-strength attribution and an exact BSU for manual85211. Those semantics require the separate source-bound diagnostics and do not justify automatic promotion.'
        ],
        required_corrections=[],
        promotion_blockers=[
            'The general zero-credit rule for unprotected ordinary endpoints matched to earlier foreignLP/chop still lacks resolved scope for five additional removed working lines.',
            'Passing the supervised region and old constraints is insufficient to accept these broader deletions. Keep historical roles visible and resolve strength ownership without manufacturing author negatives.'
        ],
        unresolved_removed_prices=unknown,raw_count=598,working_count=18,source_search_scope='246 direct journal records for additional removals; nested price occurrences not treated as labels',
        future_availability_claimed=False,candidate_or_runtime_modified_by_review=False)
    (HERE/'independent_review.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(dict(all_checks_passed=result['all_checks_passed'],checks=len(checks),source_hashes=len(hashes),
        approved_for_research_candidate=False,failed=[x['name'] for x in checks if not x['passed']])))
    return 0 if result['all_checks_passed'] else 1

if __name__=='__main__':
    raise SystemExit(main())
