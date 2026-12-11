"""Independent helper/consumer tests and saved-public-result review; no replay."""
import ast
from copy import deepcopy
import hashlib
import importlib
import importlib.util
import json
from pathlib import Path
import sys

sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent
STAGE=OUT.parent
T=STAGE.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
DAY=86400000
HASHES={}


def bind(p):
    HASHES[p.relative_to(ROOT).as_posix()]=hashlib.sha256(p.read_bytes()).hexdigest()
    return p
def read(p):return json.loads(bind(p).read_text(encoding='utf-8-sig'))
def bindings(report):return all(hashlib.sha256((ROOT/f).read_bytes()).hexdigest()==h for f,h in report['source_hashes'].items())


def main():
    public=read(STAGE/'public_report.json')
    snapshot=read(STAGE/'result/snapshot.json')
    old=read(T/'limit_group_quality_20261023/result/snapshot.json')
    raw=read(STAGE/'result/preselection.json')
    oldraw=read(T/'limit_group_quality_20261023/result/preselection.json')
    evaluation=read(STAGE/'result/author_evaluation.json')
    source=read(T/'author_62810_accumulation_20261026/author_reply.json')
    prior=read(T/'author_62810_accumulation_20261026/reaction_scope_review/review.json')
    data=read(T/'author_71805_mirror_20261023/mirror_experiment/inputs.json')
    scoped=read(T/'limit_group_quality_20261023/contact_62810/evidence.json')
    sys.path[:0]=[str(ROOT),str(T/'level_chop_context_20261014'),str(T/'level_causal_lineage_20261014')]
    name='_phase_independent_review'
    spec=importlib.util.spec_from_file_location(name,STAGE/'candidate/__init__.py',submodule_search_locations=[str(STAGE/'candidate')])
    pkg=importlib.util.module_from_spec(spec);sys.modules[name]=pkg;spec.loader.exec_module(pkg)
    mods={n:importlib.import_module(name+'.engine.'+n) for n in ['reaction_phase','level_selection','level_discovery','level_structure','level_history','independent_mirror_certificate']}
    phase,s,d,g,h,c=(mods[n] for n in ['reaction_phase','level_selection','level_discovery','level_structure','level_history','independent_mirror_certificate'])
    params=d.DiscoveryParams()
    bars=[d.Bar(**x) for x in data['bars']]
    # Execute the unchanged old ordinary consumer in its original global/import namespace.
    oldpath=bind(T/'limit_group_quality_20261023/candidate/engine/level_selection.py')
    fn=next(n for n in ast.parse(oldpath.read_text(encoding='utf-8-sig')).body if isinstance(n,ast.FunctionDef) and n.name=='ordinary_departures')
    ns=dict(s.__dict__)
    exec(compile(ast.fix_missing_locations(ast.Module(body=[fn],type_ignores=[])),'<old-consumer-exact-AST>','exec'),ns)
    ordinary_old=ns['ordinary_departures']
    tests={}
    def check(name,value):tests[name]=bool(value)
    def chop(index=3,known=4,**extra):return dict(index=index,indices=[index],known_index=known,role='chop',**extra)
    small=[d.Bar(1700000000000+i*DAY,100,121,99,float(close),0.) for i,close in enumerate([100,102,103,102,120,103,104])]
    before=deepcopy(small)
    event=chop()
    cap=phase.next_own_chop(small,100,1,[event])
    check('own_chop_start_and_proof_separate',cap['start_index']==3 and cap['known_index']==4 and cap['known_at_ms']==small[4].open_time+DAY)
    check('future_known_index_ignored',phase.next_own_chop(small[:4],100,1,[event]) is None)
    check('at_proof_close_becomes_available',phase.next_own_chop(small[:5],100,1,[event]) is not None)
    check('foreign_origin_price_ignored',phase.next_own_chop(small,100,1,[chop(origin_price=110)]) is None)
    check('foreign_protected_origin_price_ignored',phase.next_own_chop(small,100,1,[chop(protected_origin_price=110)]) is None)
    check('own_explicit_origin_retained',phase.next_own_chop(small,100,1,[chop(origin_price=100)]) is not None)
    check('single_LP_not_chop',phase.next_own_chop(small,100,1,[dict(event,role='false_breakout')]) is None)
    check('LP2_not_chop',phase.next_own_chop(small,100,1,[dict(event,role='false_breakout_two_bar')]) is None)
    check('ordinary_touch_not_chop',phase.next_own_chop(small,100,1,[dict(event,role='touch')]) is None)
    check('fresh_contact_after_run_allowed',phase.next_own_chop(small,100,5,[event,chop(4,4)]) is None)
    check('contact_at_chop_start_not_misclassified_as_preceding',phase.next_own_chop(small,100,3,[event]) is None)
    check('invalid_known_timestamp_refused',phase.next_own_chop(small,100,1,[dict(event,known_at_ms=small[4].open_time)]) is None)
    check('clockless_event_refused',phase.next_own_chop(small,100,1,[dict(event,known_index=None)]) is None)
    check('bool_known_index_refused',phase.next_own_chop(small,100,1,[dict(event,known_index=True)]) is None)
    check('invalid_membership_clock_refused',phase.next_own_chop(small,100,1,[dict(event,indices=[5])]) is None)
    check('earliest_physical_boundary_chosen',phase.next_own_chop(small,100,1,[chop(5,5),event])['start_index']==3)
    check('same_start_earlier_valid_proof_chosen',phase.next_own_chop(small,100,1,[chop(3,5),event])['known_index']==4)
    check('no_input_mutation',small==before and event==chop())
    for kind in ['L','H']:
        cb=small if kind=='L' else [d.Bar(b.open_time,200-b.open,200-b.low,200-b.high,200-b.close,0.) for b in small]
        touch={'index':1,'indices':[1],'known_index':1,'kind':kind,'role':'touch','confirms_level':True,'entry_context_only':False,'atr':1.}
        context={(1,kind):{'basis':'rejection_tail','known_index':1}}
        events=[touch,dict(chop(),kind=kind),dict(chop(4,4),kind=kind)]
        a=ordinary_old(cb,100,events,params,contexts=context)
        b=s.ordinary_departures(cb,100,events,params,contexts=context)
        check(f'{kind}_best_before_chop_preserved',len(b)==1 and b[0]['best']['known_index']==2 and b[0]['best']['distance_atr']==3.)
        check(f'{kind}_later_extension_removed',a[0]['best']['known_index']>b[0]['best']['known_index'])
        check(f'{kind}_boundary_clock_does_not_retime_physical_best',b[0]['best']['known_index']==2 and b[0]['best']['reaction_phase_boundary']['known_index']==4)
        fresh=dict(touch,index=5,indices=[5],known_index=5)
        two=s.ordinary_departures(cb,100,[*events,fresh],params,contexts={**context,(5,kind):{'basis':'rejection_tail','known_index':5}})
        check(f'{kind}_fresh_stop_forms_separate_episode',len(two)==2 and two[0]['end_index']<3 and two[1]['index']==5)
        rebased=h.rebase_bar_indices(b,152)
        check(f'{kind}_nested_boundary_and_end_rebased_once',rebased[0]['best']['known_index']==154 and rebased[0]['best']['reaction_phase_boundary']['start_index']==155 and rebased[0]['best']['reaction_phase_boundary']['known_index']==156 and rebased[0]['best']['reaction_phase_boundary']['known_at_ms']==cap['known_at_ms'])

    profile=scoped['local_probe']['scoped_current_profile'];gp=g.StructureParams(**data['structure_params'])
    interaction=s.interaction_chopping(bars,62810.,profile['events'],data['atrs'],params)
    context=s.stopping_contexts(bars,62810.,profile['events'],params,interaction['runs'],origin_index=446)
    a=ordinary_old(bars,62810.,profile['events'],params,contexts=context)
    b=s.ordinary_departures(bars,62810.,profile['events'],params,contexts=context)
    check('scoped62810_old_13_92_episode_reproduced',a==scoped['local_probe']['native_ordinary_reaction_episodes'])
    check('scoped62810_old_episode_capped',bool(a) and not b)
    prefix=[]
    for end in range(508,517):
        bs=bars[:end+1]
        prof=g.level_profile(bs,62810.,446,'L',c.closed_params(c.own_geometry_params(gp),end+1),data['atrs'][:end+1])
        ci=s.interaction_chopping(bs,62810.,prof['events'],data['atrs'][:end+1],params)
        cx=s.stopping_contexts(bs,62810.,prof['events'],params,ci['runs'],origin_index=446)
        old_ep=ordinary_old(bs,62810.,prof['events'],params,contexts=cx)
        new_ep=s.ordinary_departures(bs,62810.,prof['events'],params,contexts=cx)
        pick=lambda eps:[e for e in eps if e['index']<=508<=e['end_index']]
        prefix.append({'closed_through_global':end+152,'old':pick(old_ep),'new':pick(new_ep),
            'boundary':h.rebase_bar_indices(phase.next_own_chop(bs,62810.,508,prof['events']),152)})
    check('prefix_no_premature_chop_boundary',all(x['boundary'] is None for x in prefix[:4]))
    check('prefix_known_Aug17_caps_first_sweep_Aug16',all(x['boundary']['start_index']==663 and x['boundary']['known_index']==664 for x in prefix[4:]))
    check('prefix_LP_to_chop_does_not_resurrect_old_episode',all(not x['new'] for x in prefix) and all(x['old'] for x in prefix[6:]))
    current={r['price']:r for r in snapshot['selection_audit']};baseline={r['price']:r for r in old['selection_audit']}
    check('59081_physical_end_and_delayed_availability_preserved',current[59081.4]['reaction_episodes']==baseline[59081.4]['reaction_episodes'] and current[59081.4]['reaction_episodes'][0]['best']['reaction_end_index']==601 and current[59081.4]['reaction_episodes'][0]['best']['known_index']==610)
    check('94000_loss_matches_bounded_prediction',not current[94000.]['reaction_episodes'] and current[94000.]['reasons']==['no_fast_strong_reaction'])
    check('100688_earlier_reaction_preserved',current[100688.]['reaction_episodes'][0]==baseline[100688.]['reaction_episodes'][0])
    check('117896_reaction_and_score_unchanged',current[117896.7]['reaction_episodes']==baseline[117896.7]['reaction_episodes'] and current[117896.7]['strength_score']==baseline[117896.7]['strength_score'])
    check('raw687_profiles_unchanged',raw==oldraw and len(raw)==687)
    check('public_source_bindings_current',bindings(public))
    check('author_source_does_not_claim_generic_reset_rule',source['interpretation']['specific_episode_reset_implementation_author_confirmed'] is False)
    # Provenance edge is intentionally separate: current native population has no
    # ambiguous null-primary/non-null-fallback owner, but the helper accepts it.
    ambiguous=chop(origin_price=None,protected_origin_price=110.)
    edge=phase.next_own_chop(small,100.,1,[ambiguous])
    native_ambiguous=[]
    for row in raw:
        for e in row['structure'].get('events',[]):
            if e.get('role')=='chop' and 'origin_price' in e and e['origin_price'] is None and e.get('protected_origin_price') not in (None,row['price']):native_ambiguous.append({'price':row['price'],'event':e})
    helper_tree=ast.parse(bind(Path(phase.__file__)).read_text(encoding='utf-8-sig'))
    literals=[n.value for n in ast.walk(helper_tree) if isinstance(n,ast.Constant) and isinstance(n.value,(int,float)) and not isinstance(n.value,bool)]
    check('no_hardcoded_price_date_or_new_threshold',all(v in [0,86400000] for v in literals))
    for mod in mods.values():bind(Path(mod.__file__))
    bind(Path(__file__))
    legacy=evaluation['legacy_evaluation']
    failed={k:v for k,v in legacy.items() if k.startswith('failed_')}
    failed['failed_selection_override_ids']=evaluation['selection_overrides_evaluation']['failed_selection_override_ids']
    report={'all_checks_passed':False,'implementation_controls_passed':all(tests.values()),'implementation_checks':tests,
        'implementation_check_count':len(tests),'source_hashes':HASHES,
        'scope':'Independent native helper/consumer controls and read-only saved fresh public result. No full pipeline replay, no candidate edits.',
        'closed_prefix62810':prefix,'scoped62810_before':a,'scoped62810_after':b,
        'public_result':{k:v for k,v in public.items() if k!='source_hashes'},'failed_author_constraint_ids':failed,
        'current_working_findings':{str(p):{'decision':current[p]['decision'],'reasons':current[p]['reasons'],'strength_score':current[p]['strength_score'],'reaction_episodes':current[p]['reaction_episodes']} for p in [94000.,100688.,65770.,59081.4,62810.,90025.,117896.7]},
        'provenance_edge':{'input':ambiguous,'unexpected_boundary':edge,'foreign_protected_owner_is_ignored_when_origin_price_present_null':edge is not None,
            'observed_current_native_ambiguous_count':len(native_ambiguous),
            'severity':'Defensive generalization gap; not the cause of current observed working regressions.',
            'suggestion':'If reused, prefer a non-null explicit owner field and reject contradictory/foreign owner metadata; do not interpret explicit null as overriding a supplied protected owner.'},
        'clock_assessment':{'closed_input_contract':'Helper receives already closed native Bar objects; feed/snapshot caller establishes asof. It does not independently compare wall-clock time or filter unclosed candles.',
            'known_chop_required':True,'physical_cap_start_distinct_from_proof_known':True,
            'old_completed_best_kept_with_its_old_market_clock':True,
            'boundary_metadata_has_separate_known_index_and_close_ms':True,
            'nested_indices_rebase_once_timestamp_unchanged':True,
            'fresh_contacts_form_separate_episodes_in_synthetic_H_L_controls':True,
            'limitation':'Consumers must respect reaction_phase_boundary.known_index/known_at_ms when interpreting the new cap decision; an earlier best.known_index proves only the retained historical reaction, not prior knowledge of the future boundary.'},
        'semantic_limits':['Implementation uses actual event role=chop; profile.chopping_runs is not read directly. All24 observed crossing cases have qualifying actual own events, so this does not miss the diagnosed population.','A single ownLP/LP2 or foreign-owner chop does not reset; current closed-prefix chronology is verified.','No generic reset algorithm or numeric threshold was supplied by the author. The exact62810 strong-set rejection is now known, but this broad change requires collateral conformity.','Active62810 remains masked/rejected; successful scoped fixture is not a combined contact-recovery integration test.'],
        'activation_advice':{'promote':False,'verdict':'REJECT_CURRENT_EXPERIMENT_FOR_ACTIVATION',
            'reason':'Public full replay fails v34 and returns explicit rejected levels. Working20→21, adds92775.6/101333/117050.1/119844.9 and removes94000/100688/117896.7. Valid helper mechanics do not override these regressions.',
            'preserve_active_baseline':True,'no_price_exceptions_or_new_numeric_penalty_recommended':True},
        'overall_training_complete':False}
    (OUT/'review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'implementation_controls_passed':report['implementation_controls_passed'],'checks':len(tests),'failed_controls':[k for k,v in tests.items() if not v],'all_checks_passed':False,'bindings':len(HASHES),'public_v34_pass':evaluation['passes_all_author_constraints'],'provenance_edge_native_count':len(native_ambiguous),'sha256':hashlib.sha256((OUT/'review.json').read_bytes()).hexdigest()},ensure_ascii=False))


if __name__=='__main__':main()
