"""Read-only current-neighbor geometry and reaction provenance; no selector/PN replay."""
from pathlib import Path
from types import SimpleNamespace
from math import isclose
from copy import deepcopy
import hashlib
import importlib.util
import json
import sys

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
STAGE = OUT.parent
T = STAGE.parent
REPO = T.parents[3]
BASE = T / 'author_neighbor_chop_20261029'
sys.path[:0] = [str(REPO), str(T/'level_chop_context_20261014')]

def load(path): return json.loads(path.read_text(encoding='utf-8-sig'))
def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def rebase(value, offset, key=''):
    if isinstance(value,dict):return {k:rebase(v,offset,k) for k,v in value.items()}
    if isinstance(value,list):return [rebase(v,offset,key) for v in value]
    if type(value)is int and (key.endswith('_index') or key in ('index','indices','hold_indices')):return value+offset
    return value

spec=importlib.util.spec_from_file_location('neighbor_diagnostic',BASE/'candidate/__init__.py',submodule_search_locations=[str(BASE/'candidate')])
module=importlib.util.module_from_spec(spec);sys.modules[spec.name]=module;spec.loader.exec_module(module)
from neighbor_diagnostic.engine.level_selection import ordinary_departures
from neighbor_diagnostic.engine.level_structure import level_events, StructureParams

snapshot=load(BASE/'result/snapshot.json')
working=load(BASE/'result/working_selection.json')['selection']
raw=load(BASE/'result/preselection.json')
profiles={r['price']:rebase(r['structure'],152) for r in raw}
records={r['price']:r for r in snapshot['selection_audit']}
full_path=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
full=load(full_path)['bars']
bars=[SimpleNamespace(open_time=b['open_time_ms'],**{k:b[k] for k in ['open','high','low','close','volume']}) for b in full]
inputs_path=T/'author_71805_mirror_20261023/mirror_experiment/inputs.json'
inputs=load(inputs_path)
local_bars=[SimpleNamespace(**b) for b in inputs['bars']]
checks={}
def check(name,value):checks[name]=bool(value)

def own_chop_at(profile,index):
    # Descriptive native-role evidence. This is not a membership assertion in
    # interaction_chopping.runs, nor proof of historical parent admission.
    result=[]
    for event in profile.get('events',[]):
        if event.get('index')!=index or event.get('role')!='chop' or event.get('entry_context_only'):continue
        known=event.get('known_index')
        if type(known)is not int or not index<=known<len(bars):continue
        owners=[event[k] for k in ('origin_price','protected_origin_price') if k in event]
        if event.get('context_source') and not owners:continue
        if any(type(p)not in (int,float) or not isclose(p,profile['price'],rel_tol=1e-12,abs_tol=1e-9) for p in owners):continue
        result.append({k:event.get(k) for k in ['index','kind','role','known_index','context_source','origin_price','protected_origin_price']})
    return result

def protected(rec,profile):
    ev=rec['origin_evidence']
    return dict(confirmed_inflection=bool(rec.get('confirmed_inflection')),
                confirmed_PN=bool(ev.get('confirmed_PN_research_route')),
                own_mirror_witness=bool(ev.get('own_mirror_research_route')),
                independent_mirror_group=bool(ev.get('independent_mirror_group_admission')),
                reinforced_round=bool(profile.get('reinforced_round_origin')),
                higher_timeframe=bool(next(r for r in raw if r['price']==rec['price']).get('higher_timeframe_confirmed')))

inventory=[]
for child in sorted(working,key=lambda r:r['price']):
    lower=max((r for r in working if r['price']<child['price']),key=lambda r:r['price'],default=None)
    upper=min((r for r in working if r['price']>child['price']),key=lambda r:r['price'],default=None)
    guards=protected(child,profiles[child['price']])
    neighbors=[]
    for side,parent in [('lower',lower),('upper',upper)]:
        if parent is None:continue
        pro=profiles[parent['price']];ev=parent['origin_evidence']
        neighbors.append(dict(side=side,price=parent['price'],origin_index=parent['bsu_index'],origin_time=parent['bsu_time'],
            current_native_valid=ev['valid'],current_independent_protected_roles=protected(parent,pro),
            PN_known_index=ev.get('PN_route_known_index'),
            origin_precedes_child=parent['bsu_index']<child['bsu_index'],
            own_chop_at_child_origin=own_chop_at(pro,child['bsu_index']),
            interaction_run_contains_child_origin=any(child['bsu_index'] in r['indices'] for r in parent['interaction_chopping']['runs'])))
    two_older=len(neighbors)==2 and all(n['origin_precedes_child'] for n in neighbors)
    has_chop=any(n['origin_precedes_child'] and n['own_chop_at_child_origin'] for n in neighbors)
    hit=two_older and has_chop and not any(guards.values())
    inventory.append(dict(price=child['price'],origin_index=child['bsu_index'],origin_time=child['bsu_time'],
        protected_roles=guards,neighbors=neighbors,both_technical_origins_older=two_older,
        has_older_neighbor_own_chop_at_origin=has_chop,
        unprotected_current_local_relation_hypothesis=hit,
        positive_own_foundation_preserved=child['origin_evidence'].get('original_foundation_valid')))
check('inventory_covers_exact19_current_kept',len(inventory)==19 and len(working)==19)
check('only114710_in_descriptive_relation_subset',[r['price'] for r in inventory if r['unprotected_current_local_relation_hypothesis']]==[114710.0])
check('107432_inflection_is_real_counterexample_to_unprotected_rule',next(r for r in inventory if r['price']==107432.6)['has_older_neighbor_own_chop_at_origin']
      and next(r for r in inventory if r['price']==107432.6)['protected_roles']['confirmed_inflection'])
for price in [100688,71805.2]:
    rec=next(r for r in inventory if r['price']==price)
    check(f'{price}_future_neighbor_not_parent',not rec['unprotected_current_local_relation_hypothesis'] and any(n['own_chop_at_child_origin'] and not n['origin_precedes_child'] for n in rec['neighbors']))
check('90025_between_older_neighbors_is_not_itself_veto',next(r for r in inventory if r['price']==90025)['both_technical_origins_older']
      and not next(r for r in inventory if r['price']==90025)['has_older_neighbor_own_chop_at_origin'])

# Reproduce the exact two reaction-consumer thresholds on the actual profile.
target=records[114710.0]
target_local=next(r['structure'] for r in raw if r['price']==114710)
contexts={(c['index']-152,c['kind']):rebase({k:v for k,v in c.items() if k not in ('index','kind')},-152) for c in target['stopping_contacts']}
p=SimpleNamespace(working_min_reaction_atr=2.0,working_reaction_bars=10,working_min_reaction_efficiency=.55,
                  working_reaction_start_atr=.5,working_reaction_start_bars=3)
frozen=deepcopy(target_local)
whole=ordinary_departures(local_bars,114710,target_local['events'],p,1.5,contexts=contexts)
own=[e for e in target_local['events'] if (e.get('confirms_level') and e['index']==124) or e.get('entry_context_only')]
origin=ordinary_departures(local_bars,114710,own,p,contexts=contexts,role_events=target_local['events'])
check('native_reaction_exactly_reproduced',rebase(whole,152)==target['reaction_episodes'])
check('empty_own_reactions_explained_by_existing2_vs1p5_contract',origin==target['origin_evidence']['own_reactions']==[])
check('no_later_contact_is_given_the_July_reaction',len(whole)==1 and whole[0]['index']==124 and all(e['best']['index']<173 for e in whole))
check('profile_not_modified_by_diagnostic',target_local==frozen)

# Independently classify only the closed own-geometry prefix. Formation of a
# later confirmed PN boundary remains a different clock from its own bar role.
prefix_observations=[]
for subject,parent in [(114710,117896.7),(107432.6,111968),(100688,104203.9),(71805.2,74900)]:
    child=records[subject];i=child['bsu_index']-152
    events=level_events(local_bars[:i+1],parent,StructureParams(),inputs['atrs'][:i+1])
    at=[e for e in events if e['index']==i]
    prefix_observations.append(dict(subject=subject,parent=parent,closed_count=i+1,full_closed_count=i+153,
        prefix_own_roles=[{k:e[k] for k in ['index','kind','role','known_index']} for e in at],
        scope='own_geometry_only; no claim parent was a confirmed working level then'))
check('Jul25_own_parent_chop_reproduces_without_future_bars',any(e['role']=='chop' and e['known_index']==124 for e in prefix_observations[0]['prefix_own_roles']))
check('Jul25_not_misrepresented_as_native_interaction_run',not any(276 in r['indices'] for r in records[117896.7]['interaction_chopping']['runs']))
check('parent_PN_confirmation_is_later_than_origin',records[117896.7]['origin_evidence']['PN_route_known_index']==291 and 291>276)
check('late_contact_bars_wholly_inside_both_neighbors',all(111968<full[i]['low']<full[i]['high']<117896.7 for i in [325,329,330]))
check('late_contact_bars_not_parent_chop',all(not own_chop_at(profiles[117896.7],i) for i in [329,330]))
check('native_parent_channel_starts_after_subject_origin',all(c['start_index']>276 for c in profiles[117896.7]['channels']))

features=target['origin_evidence'];reaction=target['reaction_episodes'][0]['best'];pro=profiles[114710]
score_terms=dict(reaction_quality=reaction['quality'],reaction_count_bonus=.4,
    precise_contact_bonus=.35*min(pro['precise_contact_count'],4),mirror_bonus=1.0,clean_limit_bonus=1.0,
    stopped_movement=features['arrival_strength_score'],density=features['density_score'],body=features['body_strength_score'],
    type_confluence=target['type_confluence']['strength_bonus'],chop_penalty=-4*target['interaction_chopping']['fraction'])
check('score_terms_sum_exactly',isclose(sum(score_terms.values()),target['strength_score'],abs_tol=1e-12))
question_path=T/'bar_quality_review_20261027/questions.json'
question=next(q for q in load(question_path)['pending'] if q['price']==114710)
check('late_contacts_were_already_in_answered_author_question',all(x in question['question'] for x in ['16','17','сентября','20 августа']))
source_report=load(STAGE/'source_review/report.json')
source_paths=[BASE/'result'/n for n in ['snapshot.json','preselection.json','working_selection.json']]
source_paths += [full_path,inputs_path,question_path,STAGE/'source_review/report.json',
    T/'author_neighbor_rejections_20261028/author_reply.json',T/'author_neighbor_rejections_20261028/author_114710_both_neighbors.json',
    T/'author_one_ATR_spacing_20261026/author_confirmation.json',T/'separated_holding_rule_20261022/author_reply.json',
    T/'mirror_native_integration_20261023/author_independent_foundations.json',Path(__file__)]
source_paths += [BASE/'candidate/engine'/n for n in ['level_selection.py','level_evidence_strength.py','level_structure.py','level_discovery.py','local_chop_selection.py','neighbor_spacing.py','origin_salience.py']]
passages=[]
for source in source_report['primary_contexts']:
    if source['path'].split('/')[3] in ['21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290','0b41c9393e8bcccdc1a5964229472cab3c40de2c835ed8b41dda402de9d48f7b','96180da1ae560589d922c160c6bd048495cbec1fd19913ec44e499d688896d90']:
        path=REPO/source['path'];lines=path.read_text(encoding='utf-8-sig').splitlines()
        passages.append(dict(source,exact_context='\n'.join(lines[source['line_start']-1:source['line_end']])))
        source_paths.append(path)
report=dict(schema='current_neighbor_structure_mechanism_diagnostic_v1',all_checks_passed=all(checks.values()),checks=checks,
    source_hashes={p.relative_to(REPO).as_posix():digest(p) for p in source_paths},
    candidate_or_state_changed=False,full_pipeline_run=False,selection_or_scores_recomputed=False,proposal_activated=False,
    conclusion='114710 has real native ordinary contacts and a later independent group. Its only credited reaction is July25–27; no later rise is falsely assigned to September contacts. The unresolved mismatch is current working quality between both independently proved neighbors, not a demonstrated arithmetic/attribution error.',
    author_scope=dict(original_question=question['question'],reply=load(T/'author_neighbor_rejections_20261028/author_reply.json')['verbatim'],
        both_neighbors=load(T/'author_neighbor_rejections_20261028/author_114710_both_neighbors.json')['verbatim'],
        repeat_question_required=False,reason='The answered question explicitly included all late contacts. Existence and role relabeling were not rejected.'),
    primary_source_contexts=passages,
    target=dict(native_record=target,score_terms=score_terms,ordinary_contacts=[e for e in pro['events'] if e.get('confirms_level')],
        origin_reaction=dict(start_index=276,end_index=278,origin_low=114710.0,origin_close=full[276]['close'],end_close=full[278]['close'],
            full_displacement=full[278]['close']-114710,upper_boundary=117896.7,
            end_close_beyond_upper=full[278]['close']-117896.7,
            interpretation='Descriptive price geometry only: neither a numeric penalty nor evidence assigning the displacement to117896.7.'),
        prior_parent_phase=dict(parent_origin=261,subject_origin=276,pre_subject_extremes=dict(low=min(b['low'] for b in full[261:276]),high=max(b['high'] for b in full[261:276])),
            parent_PN_known_index=291,child_separated_group_known_index=330,current_relation_evaluated_at_index=700,
            historical_earliest_working_admission_claimed=False),
        later_group=dict(indices=[329,330],known_index=330,bars_inside_named_neighbors=True,own_parent_chop=False,
            later_parent_stop=dict(index=331,date=full[331]['open_time'],high=full[331]['high'],reaction_known_index=336),
            fabricated_reaction_from_later_group=False),
        why_retained=['original_foundation_valid from separated ordinary stops Jul25/Sep17',
            'dense Sep16/Sep17 body and contact bonuses are genuine native score inputs',
            'existing held-group consumer permits the physical July reaction to be available with later complete group proof',
            '1ATR postfilter sees gaps2.00061 and2.32507ATR; it supplies no exclusion here',
            'old local_chop filter requires pure limit,same kind,stronger PN parent,channel-run membership:114710 meets none of that exact conjunction',
            'last held-salience fix applies only to fragile mirror-only foundations;114710 has independent original group']),
    all19_current_neighbor_inventory=inventory,prefix_own_geometry_checks=prefix_observations,
    OHLC=[dict(global_ordinal=i,**full[i]) for i in list(range(261,279))+list(range(324,337))],
    proposed_relation_hypothesis=dict(scope='current closed-asof working subset only; keep existence/events/reactions/score/ATR unchanged',
        observations=['Both nearest currently selected neighboring prices bracket subject and have independently proved foundations.',
            'Both parent price-origin bars precede subject origin; a later-created price cannot become its historical parent.',
            'At least one older neighbor has an actual own native chop role on subject origin bar, with exact profile identity and closed role clock.',
            'Subject has no independently confirmed inflection/PN/validated mirror-group or other independently authorized role that defeats local-only classification.',
            'Late held contacts are retained as real ordinary confirmations; their whole bars fit inside the named boundaries, and no decisive role is silently invented.'],
        current_subset=[r['price'] for r in inventory if r['unprotected_current_local_relation_hypothesis']],
        quantitative_thresholds_added=False,score_order_replaced_by_universal_PN_priority=False,
        review_before_implementation=['Do not equate one own chop event with membership of interaction_chopping.runs.',
            'Parent PN confirmation291 comes after child276; joint relation is available only at current asof, never at Jul25.',
            'No named111968/117896 channel is proved at Jul25 by the stored channel object:its lowerquote110781.5 and startJul27 differ.',
            'Use all simultaneously retained neighbors; protect against deletion cascades or resurrection of previously rejected lines.',
            'Future independent support can change subject classification; a permanent price ban is unsupported.',
            'This19-line result is bounded evidence, not a universal equivalence between this conjunction and author rejection.']),
    control_expectations=['100688/May12 must survive:104203.9/May15 is a future origin despite raw own chop at May12.',
        '71805/Feb4 must survive:74900/Mar16 is a future origin and independent mirror group exists.',
        '107432.6/Aug29 must survive:own chop at older111968 is real,but own confirmed inflection is independent.',
        '90025/Nov27 must survive:both older neighboring origins alone do not imply local inferiority;native fresh retest Jan12 remains.',
        '85211/Nov24 must survive even without a scored reaction episode;valid held group is sufficient existence evidence.',
        '65770,62216,94000,97963 remain controls;no global chop/no-ownreaction requirement.'],
    next_question=dict(required_for_114710=False,reason='Working exclusion, both exact neighbors and late-contact scope are already answered.',
        fallback='If broader relation candidates remain ambiguous, ask about those new exact bars; do not ask again whether114710 withSep16/17contacts should be kept.'))
OUT.mkdir(parents=True,exist_ok=True)
(OUT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(dict(all_checks_passed=report['all_checks_passed'],checks=len(checks),failed=[k for k,v in checks.items() if not v],bindings=len(report['source_hashes']),relation_subset=report['proposed_relation_hypothesis']['current_subset'])))
if not report['all_checks_passed']:raise SystemExit(1)
