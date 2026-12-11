"""Read-only population/prefix diagnostic for a proposed own-chop phase boundary.

The hypothesis is executed only in an AST copy in this review process. No engine
file is changed and no complete selection or historical PN replay is performed.
"""
import ast
from copy import deepcopy
from datetime import datetime,timezone
import hashlib
import importlib
import importlib.util
import json
from pathlib import Path
import sys

sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent
T=OUT.parent.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE=T/'limit_group_quality_20261023'
HASHES={}
DAY=86400000


def bind(p):
    HASHES[p.relative_to(ROOT).as_posix()]=hashlib.sha256(p.read_bytes()).hexdigest()
    return p
def read(p):return json.loads(bind(p).read_text(encoding='utf-8-sig'))
def save(name,obj):(OUT/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def date(b):return datetime.fromtimestamp(b.open_time/1000,timezone.utc).isoformat()


def own_barrier(events,contact_index,closed_count,price,runs=()):
    """Hypothesis, not a new author rule: bound only a PRE-existing contact."""
    starts=[]
    for e in events:
        if e.get('role')!='chop':continue
        owner=e.get('origin_price',e.get('protected_origin_price',price))
        if owner is not None and owner!=price:continue
        known=e.get('known_index')
        indices=e.get('indices',[e.get('index')])
        if (type(known) is not int or not 0<=known<closed_count or not indices
                or any(type(i) is not int or not 0<=i<=known for i in indices)):continue
        first=min(indices)
        if contact_index<first:starts.append(first)
    for run in runs:
        indices=run.get('indices',[])
        if (not indices or any(type(i) is not int or not 0<=i<closed_count for i in indices)):
            continue
        known=run.get('known_index',max(indices))
        if type(known) is not int or not max(indices)<=known<closed_count:continue
        if contact_index<min(indices):starts.append(min(indices))
    return min(starts,default=closed_count)


def main():
    reply=read(OUT.parent/'author_reply.json')
    snapshot=read(BASE/'result/snapshot.json')
    raw=read(BASE/'result/preselection.json')
    inputs=read(T/'author_71805_mirror_20261023/mirror_experiment/inputs.json')
    old62810=read(T/'limit_group_quality_20261023/contact_62810/evidence.json')
    previous_review=read(T/'contact_62810_resume_20261026/reaction_review/review.json')
    holding=read(T/'separated_holding_rule_20261022/author_reply.json')
    read(T/'author_one_ATR_spacing_20261026/author_confirmation.json')
    sys.path[:0]=[str(ROOT),str(T/'level_chop_context_20261014'),str(T/'level_causal_lineage_20261014')]
    package='_own_chop_scope_diagnostic'
    spec=importlib.util.spec_from_file_location(package,BASE/'candidate/__init__.py',submodule_search_locations=[str(BASE/'candidate')])
    m=importlib.util.module_from_spec(spec);sys.modules[package]=m;spec.loader.exec_module(m)
    mods={n:importlib.import_module(package+'.engine.'+n) for n in ['level_discovery','level_structure','level_selection','level_history','independent_mirror_certificate']}
    d,g,s,h,c=(mods[k] for k in ['level_discovery','level_structure','level_selection','level_history','independent_mirror_certificate'])
    bars=[d.Bar(**x) for x in inputs['bars']];atrs=inputs['atrs'];offset=inputs['global_offset'];p=d.DiscoveryParams()
    gp=g.StructureParams(**inputs['structure_params'])
    # Exact old consumer plus one in-memory early-end branch, no score changes.
    source=bind(Path(s.__file__)).read_text(encoding='utf-8-sig')
    tree=ast.parse(source)
    fn=deepcopy(next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='ordinary_departures'))
    inner=next(n for n in ast.walk(fn) if isinstance(n,ast.For) and isinstance(n.target,ast.Name) and n.target.id=='i')
    inner.body.insert(0,ast.parse("if i >= _own_barrier(events, event['index'], len(bars), price, _profile_runs):\n    break").body[0])
    ns=dict(s.__dict__,_own_barrier=own_barrier,_profile_runs=[])
    exec(compile(ast.fix_missing_locations(ast.Module(body=[fn],type_ignores=[])),'<own-chop-scope-only>','exec'),ns)
    bounded=ns['ordinary_departures']
    byprice={r['price']:r for r in raw}
    intersection=[];later=[];actual_all=[]
    for row in snapshot['selection_audit']:
        price=row['price'];profile=byprice[price]['structure']
        global_profile=h.rebase_bar_indices(profile,offset)
        own=[e for e in global_profile.get('events',[]) if e.get('role')=='chop'
             and e.get('origin_price',e.get('protected_origin_price',price)) in (None,price)]
        for episode in row['reaction_episodes']:
            best=episode['best'];start=best['index'];end=best.get('reaction_end_index',best['known_index'])
            runs=[r for r in row['interaction_chopping']['runs'] if start<max(r['indices'])<=end]
            witnesses=[e for e in own if start<min(e.get('indices',[e['index']]))<=end and e['known_index']<=end]
            older=[e for e in own if e['known_index']<start]
            info={'price':price,'current_decision':row['decision'],'contact_global':start,'actual_reaction_end_global':end,
                'available_global':best['known_index'],'kind':best['kind'],'distance_ATR':best['distance_atr'],
                'interaction_runs':runs,'actual_own_chop_witnesses':witnesses,
                'basis':best.get('stopping_context',{}).get('basis')}
            if runs:intersection.append(info)
            if witnesses:actual_all.append(info)
            if older:
                later.append({k:v for k,v in info.items() if k not in ['interaction_runs','actual_own_chop_witnesses']}|{'last_prior_actual_chop':max(older,key=lambda e:e['known_index'])})

    prefix=[]
    for end in range(508,517):
        bs=bars[:end+1]
        prof=g.level_profile(bs,62810.,446,'L',c.closed_params(c.own_geometry_params(gp),end+1),atrs[:end+1])
        chop=s.interaction_chopping(bs,62810.,prof['events'],atrs[:end+1],p)
        contexts=s.stopping_contexts(bs,62810.,prof['events'],p,chop['runs'],origin_index=446)
        ns['_profile_runs']=prof.get('chopping_runs',[])
        before=s.ordinary_departures(bs,62810.,prof['events'],p,contexts=contexts)
        after=bounded(bs,62810.,prof['events'],p,contexts=contexts)
        pick=lambda rows:[e for e in rows if e['index']<=508<=e['end_index']]
        prefix.append({'through_global':end+offset,'date_UTC':date(bars[end]),'available_at_ms':bars[end].open_time+DAY,
            'own_roles':[{'index_global':e['index']+offset,'known_global':e['known_index']+offset,'role':e['role']} for e in prof['events'] if e['index']>=508],
            'baseline_Aug13_episode_local':pick(before),'hypothesis_Aug13_episode_local':pick(after),
            'phase_boundary_for_Aug13_global':own_barrier(prof['events'],508,len(bs),62810.,prof.get('chopping_runs',[]))+offset,
            'no_barrier_if_value_equals_closed_count_plus_offset':True,'own_geometry_only_not_new_all_owner_admission':True})

    # Recompute only selected exact saved contact inputs for counterexamples.
    # Control must first reproduce the saved best to avoid overclaiming profile fidelity.
    examples=[]
    example_prices=sorted({x['price'] for x in intersection}|{59081.4,90025.,117896.7})
    for price in example_prices:
        row=next(r for r in snapshot['selection_audit'] if r['price']==price)
        profile=byprice[price]['structure']
        localctx={(e['index']-offset,e['kind']):h.rebase_bar_indices({k:v for k,v in e.items() if k not in ['index','kind']},-offset) for e in row['stopping_contacts']}
        events=profile.get('events',[])
        minimum=1.5 if profile.get('clean_limit_group') or profile.get('reinforced_round_origin') else p.working_min_reaction_atr
        control=s.ordinary_departures(bars,price,events,p,minimum,contexts=localctx)
        ns['_profile_runs']=profile.get('chopping_runs',[])
        trial=bounded(bars,price,events,p,minimum,contexts=localctx)
        expected=h.rebase_bar_indices(row['reaction_episodes'],-offset)
        reproduce=control==expected
        examples.append({'price':price,'current_decision':row['decision'],'exact_episode_control_reproduced':reproduce,
            'before':h.rebase_bar_indices(control,offset),'hypothesis_after':h.rebase_bar_indices(trial,offset),
            'hypothesis_conclusion_asof_ms':snapshot['as_of_ms'],
            'own_cap_evidence_global':h.rebase_bar_indices([{'start_index':min(e.get('indices',[e['index']])),
                'known_index':e['known_index'],'known_at_ms':bars[e['known_index']].open_time+DAY,
                'source_role':'own_chop'} for e in events if e.get('role')=='chop'
                and e.get('origin_price',e.get('protected_origin_price',price)) in (None,price)],offset),
            'author_label_inferred':False,'full_selection_or_score_recomputed':False,
            'limitation':None if reproduce else 'Saved raw profile/contexts are not an exact whole-consumer fixture; only descriptive, no change claimed.'})
    prof=old62810['local_probe']['scoped_current_profile']
    chop=s.interaction_chopping(bars,62810.,prof['events'],atrs,p)
    ctx=s.stopping_contexts(bars,62810.,prof['events'],p,chop['runs'],origin_index=446)
    ns['_profile_runs']=prof.get('chopping_runs',[])
    control=s.ordinary_departures(bars,62810.,prof['events'],p,contexts=ctx)
    trial=bounded(bars,62810.,prof['events'],p,contexts=ctx)
    examples.append({'price':62810.,'current_decision':'active_native_rejected; this fixture scopes the known own contact restoration',
        'exact_episode_control_reproduced':control==old62810['local_probe']['native_ordinary_reaction_episodes'],
        'before':h.rebase_bar_indices(control,offset),'hypothesis_after':h.rebase_bar_indices(trial,offset),
        'hypothesis_conclusion_asof_ms':snapshot['as_of_ms'],'author_label_inferred':False,
        'full_selection_or_score_recomputed':False,'source':'frozen scoped contact fixture, not active native raw profile'})

    synthetic={
        'foreign_chop_does_not_end_own_phase':own_barrier([{'index':4,'known_index':5,'role':'chop','origin_price':102}],2,8,100)==8,
        'known_future_chop_not_used':own_barrier([{'index':4,'known_index':8,'role':'chop'}],2,8,100)==8,
        'own_confirmed_chop_ends_preceding_contact':own_barrier([{'index':4,'known_index':5,'role':'chop'}],2,8,100)==4,
        'fresh_contact_after_chop_not_permanently_banned':own_barrier([{'index':4,'known_index':5,'role':'chop'}],6,8,100)==8,
        'single_own_LP_not_chop':own_barrier([{'index':4,'known_index':4,'role':'false_breakout'}],2,8,100)==8,
        'H_L_symmetric_barrier':all(own_barrier([{'index':4,'known_index':5,'role':'chop','kind':k}],2,8,100)==4 for k in ['H','L']),
        'run_future_proof_not_used':own_barrier([],2,5,100,[{'indices':[4,5]}])==5,
        'actual_end_before_later_chop_not_invalidated':own_barrier([{'index':611,'known_index':612,'role':'chop'}],591,701,59081.4)>601,
    }
    checks={**synthetic,
        'all687_active_records_scanned':len(snapshot['selection_audit'])==len(raw)==687,
        '24_interaction_intersections_all_actual_own_chop':len(intersection)==24 and all(x['actual_own_chop_witnesses'] for x in intersection),
        'prefix_old_Aug13_credit_removed_after_chop_without_future_use':all(not x['hypothesis_Aug13_episode_local'] for x in prefix) and all(not x['baseline_Aug13_episode_local'] for x in prefix[:6]) and all(x['baseline_Aug13_episode_local'] for x in prefix[6:]),
        'Aug16_is_LP_Aug17_reclassifies_known_chop':any(e['index_global']==663 and e['role']=='false_breakout' for e in prefix[3]['own_roles']) and all(any(e['index_global']==i and e['role']=='chop' and e['known_global']==664 for e in prefix[4]['own_roles']) for i in [663,664]),
        'source_rejects_strength_not_contact_existence':reply['interpretation']['working_strong_set_selection_label']==0 and reply['interpretation']['raw_level_existence_rejected'] is False,
        'author_did_not_supply_reset_algorithm':reply['interpretation']['specific_episode_reset_implementation_author_confirmed'] is False,
        'all28_native_counterexample_controls_exact':len(examples)==28 and all(e['exact_episode_control_reproduced'] for e in examples),
        'scoped62810_old_episode_no_longer_credited':bool(examples[-1]['before']) and not examples[-1]['hypothesis_after'],
        'completed59081_and_new90025_117896_episodes_preserved':all(e['before']==e['hypothesis_after'] for e in examples if e['price'] in [59081.4,90025.,117896.7]),
    }
    for mod in mods.values():bind(Path(mod.__file__))
    for mod in ['reaction_credit_context.py','breakout_attribution.py','independent_limit_clock.py']:bind(BASE/'candidate/engine'/mod)
    bind(Path(__file__))
    result={'all_checks_passed':all(checks.values()),'checks':checks,'source_hashes':HASHES,
        'scope':'Nonmutating population scan and AST-only hypothesis; no score/selection recompute, no activation.',
        'author_reply':reply,'revoked_continuous_holding_source':holding,
        'supersedes_old_question_status_only':'The old frozen reaction review remains historical; its unknown strength/pending question is answered by the new direct reply. Its OHLC and native-counter arithmetic remain valid.',
        'counts':{'active_candidates':687,'interaction_crossing_best_episodes':len(intersection),'all24_have_actual_own_role':all(x['actual_own_chop_witnesses'] for x in intersection),
            'best_episodes_crossing_any_actual_own_chop':len(actual_all),'actual_crossing_current_working_prices':sorted({x['price'] for x in actual_all if x['current_decision']=='kept'}),
            'episodes_starting_after_prior_actual_own_chop':len(later),
            'ordinary_consumer_fixtures':len(examples),'exact_fixture_controls':sum(e['exact_episode_control_reproduced'] for e in examples)},
        '24_interaction_intersections':intersection,'all_actual_chop_intersections':actual_all,
        'later_contact_counterexamples':later,'closed_prefix_diff_62810':prefix,'native_consumer_counterexamples':examples,
        'recommended_engineering_scope':[
            'Use own quote geometry: actual own event role=chop or native profile.chopping_runs. Do not use every near-level interaction tag, foreign-owner chop, LP-only entry or an entire accumulation interval as a blanket veto.',
            'Only a contact physically before the start of a subsequently confirmed own chop run loses later extension. Once the run is known, bound that OLD contact search before the run start. Keep any independently valid best reaction completed earlier.',
            'Use separate start_index and known_index. Do not expose a run or change a historical prefix before its proof closes. LP16-to-chop16/17 reclassification must not reopen the original Aug13 episode after confirmation.',
            'A later own ordinary stopping contact can start a fresh episode. It must retain its own LP/chop, continuation, all-current-owner and independent stopping checks. Mere whole-bar separation does not manufacture an ordinary contact or reaction.',
            'A reset is a boundary between reaction phases, not a permanent rejection of the level and not mandatory uninterrupted holding between separated foundational contacts.',
            'Market reaction_end_index controls whether the actual movement precedes the chop. Later known_index/complete-proof availability does not move that historical reaction through a subsequent chop; preserve59081 reaction591-601 with availability610 and later chop611+.',
            'The new cap/reassessment is known only when its own chop proof closes. Preserve that conclusion clock in audit separately from the earlier physical cap start; never backdate the changed current judgement to the first sweep or old contact.',
            'Keep clustering separated across phase boundaries, or at minimum ensure an old contact cannot receive a later new-contact best through cluster attribution. Preserve actual supporting contact identity.',
            'No hardcoded prices/dates, new ATR or percentage penalty, arbitrary duration, direction assumption, or automatic credit to either accumulation boundary.' ],
        'material_counterexamples':[
            'The24 first-pass intersections include current working100688,94000,65770. A generic reset may lower their reaction evidence; do not infer author rejection or force preservation without full source-aware replay.',
            'Current working90025 and117896.7 have valid native later-contact reactions after older chop. They are explicit controls against a permanent post-chop ban.',
            '65770 has additional ordinary episodes outside the interrupted March chain; dropping its entire reaction list because one episode crosses chop would be wrong.',
            '59081 has a delayed proof clock but a physically completed reaction before the later chop; comparing only known_index or clustered end would conflate distinct clocks.',
            'Aug18 is wholly above62810, so primaryKB permits future reconsideration. Its low64007.6 is not a new own62810 stopping contact. That permission does not revive the Aug13 strength episode or prove the strong-set label.' ],
        'recommendation':'Proceed only as an isolated general episode-boundary experiment with complete collateral controls. The specific62810 answer is settled; the proposed generic reset remains an engineering hypothesis. Do not reactivate the broader contact/priority experiments merely because this target is corrected.',
        'activation_authorized':False,'overall_training_complete':False}
    save('review.json',result)
    print(json.dumps({'all_checks_passed':result['all_checks_passed'],'checks':len(checks),'bindings':len(HASHES),'counts':result['counts'],'fixtures':[(e['price'],e['exact_episode_control_reproduced']) for e in examples],'sha256':hashlib.sha256((OUT/'review.json').read_bytes()).hexdigest()},ensure_ascii=False))


if __name__=='__main__':main()
