"""Bounded frozen-evidence selection suffix, never a full PN/discovery replay.

The entire real selector tail is compiled from source, beginning at base_scores.
An exact baseline replay of all audit rows and complete selected objects is a
mandatory gate. No trial is executed after a failed baseline reconstruction.
"""
from pathlib import Path
from dataclasses import asdict, fields
from copy import deepcopy
import argparse, ast, hashlib, importlib, importlib.util, json, sys, time

OUT=Path(__file__).resolve().parent; STAGE=OUT.parent; T=STAGE.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE=T/'J0242_quality_20261125'; FROZEN=T/'author_88560_group_20261124'
DAY=86400000
EARLY={'no_confirmed_structural_basis','explicit_user_rejection','no_fast_strong_reaction',
       'weak_price_origin','insufficient_clean_confirmations','unresolved_chop'}
BANNED={'discover_levels','build_historical_PN_context','discover_snapshot',
        '_discover_from_full_history','discover_levels_from_snapshot'}
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(p):return p.resolve().relative_to(ROOT).as_posix()
def save(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def normalized(v):return json.loads(json.dumps(v))
def bind_tree(path):return {rel(p):sha(p) for p in sorted(path.rglob('*.py'))}
def differences(a,b,path='$',limit=40):
    out=[]
    def visit(a,b,path):
        if len(out)>=limit or a==b:return
        if isinstance(a,dict) and isinstance(b,dict):
            for key in sorted(a.keys()|b.keys()):
                if key not in a or key not in b:out.append({'path':path+'.'+key,'missing':'left' if key not in a else 'right'})
                else:visit(a[key],b[key],path+'.'+key)
        elif isinstance(a,list) and isinstance(b,list):
            if len(a)!=len(b):out.append({'path':path,'left_count':len(a),'right_count':len(b)})
            for n,(x,y) in enumerate(zip(a,b)):visit(x,y,f'{path}[{n}]')
        else:out.append({'path':path,'left':a,'right':b})
    visit(a,b,path);return out[:limit]
def tree(path):return ast.parse(path.read_text(encoding='utf-8-sig'))
def selector_nodes(path):
    function=next(n for n in tree(path).body if isinstance(n,ast.FunctionDef) and n.name=='select_working_levels')
    marker=next(i for i,n in enumerate(function.body) if isinstance(n,ast.Assign) and
                any(isinstance(k,ast.Name) and k.id=='base_scores' for k in n.targets))
    return function.body[:marker],function.body[marker:]
def initial_fields(prefix):
    loop=next(n for n in prefix if isinstance(n,ast.For) and isinstance(n.target,ast.Name) and n.target.id=='level')
    result=set()
    for n in ast.walk(loop):
        if isinstance(n,ast.Assign):
            for target in n.targets:
                if isinstance(target,ast.Name) and target.id=='details' and isinstance(n.value,ast.Dict):
                    result.update(k.value for k in n.value.keys if isinstance(k,ast.Constant))
                if isinstance(target,ast.Subscript) and isinstance(target.value,ast.Name) and target.value.id=='details' and isinstance(target.slice,ast.Constant):
                    result.add(target.slice.value)
    assert {'independent_strength','origin_evidence','native_admission_strength_score','reaction_episodes'}<=result
    return result

def frozen_suffix(candidate,case,bindings):
    """Use complete eligible pool; no calls to selector's evidence prefix."""
    source=candidate/'engine/level_selection.py';prefix,suffix=selector_nodes(source)
    original_prefix,_=selector_nodes(BASE/'candidate/engine/level_selection.py')
    assert ast.dump(ast.Module(body=prefix,type_ignores=[]))==ast.dump(ast.Module(body=original_prefix,type_ignores=[])), 'upstream selector changed; suffix reuse invalid'
    sys.path[:0]=[str(ROOT),str(T/'level_chop_context_20261014'),str(T/'level_causal_lineage_20261014')]
    name='_frozen_suffix_'+hashlib.sha256(str(candidate).encode()).hexdigest()[:10]
    spec=importlib.util.spec_from_file_location(name,candidate/'__init__.py',submodule_search_locations=[str(candidate)])
    package=importlib.util.module_from_spec(spec);sys.modules[name]=package;spec.loader.exec_module(package)
    d=importlib.import_module(name+'.engine.level_discovery')
    s=importlib.import_module(name+'.engine.level_selection')
    h=importlib.import_module(name+'.engine.level_history')
    raw=read(ROOT/case['raw']);config=read(ROOT/case['params']);offset=config['working_offset']
    folder=ROOT/case['frozen_output'];old=read(folder/'snapshot.json')
    audit=h.rebase_bar_indices(read(folder/'selection_audit.json'),-offset)
    assert len(raw)==len(audit) and len({r['price'] for r in raw})==len(raw)
    assert [(r['price'],r['bsu_time'],r['bsu_index']) for r in raw]==[(r['price'],r['bsu_time'],r['bsu_index']) for r in audit]
    market=read(ROOT/read(OUT/'plan.json')['market']) if 'market' in read(OUT/'plan.json') else read(T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')
    full=[d.Bar(x['open_time_ms'],x['open'],x['high'],x['low'],x['close'],0.) for x in market['bars'] if x['open_time_ms']+DAY<=old['as_of_ms']]
    bars=full[offset:]
    values=deepcopy(config['params'])
    for key in ('excluded_contacts','automatic_origin_exclusions'):values[key]=tuple(tuple(x) for x in values[key])
    p=d.DiscoveryParams(**values)
    names={f.name for f in fields(d.Level)}
    assert all(set(r)<=names for r in raw)
    levels=[d.Level(**deepcopy(r)) for r in raw]
    params=s.StructureParams(atr_period=p.atr_period,paranormal_lookback=p.paranormal_lookback,
        excluded_contacts=p.excluded_contacts,automatic_origin_exclusions=p.automatic_origin_exclusions,
        automatic_origin_events=p.automatic_origin_events,independent_confirmed_PN_origins=p.research_PN_lineage_origins)
    atrs=s.atr_series(bars,p.atr_period)
    upstream_fields=initial_fields(prefix)
    records={};profiles={};strength_profiles={};scores={};eligible=[];channel_views={};native_profile_fallbacks=[]
    clock=importlib.import_module(name+'.engine.independent_limit_clock')
    mirrorclock=importlib.import_module(name+'.engine.delayed_mirror_clock')
    for level,frozen in zip(levels,audit):
        profile=level.structure
        if not profile:
            # Original selector has the same deterministic geometry fallback.
            # No historical PN producer, native admission or own scoring is run.
            kind='H' if abs(bars[level.bsu_index].high-level.price)<=abs(bars[level.bsu_index].low-level.price) else 'L'
            profile=s.level_profile(bars,level.price,level.bsu_index,kind,params,atrs)
            native_profile_fallbacks.append(level.price)
        if profile.get('independent_limit_foundation') or any(e.get('independent_limit_reaction_clock') for e in profile.get('events',[])):
            profile=clock.prepare_recovered_limit_profile(profile,bars,params,atrs);level.structure=profile
        if profile.get('independent_mirror_formation',{}).get('schema')=='independent_delayed_mirror_after_foreign_LP2_v1' or any(e.get('delayed_mirror_reaction_clock') for e in profile.get('events',[])):
            profile=mirrorclock.prepare_profile(profile,bars,params,atrs);level.structure=profile
        profiles[level.price]=profile
        details={key:deepcopy(value) for key,value in frozen.items() if key in upstream_fields}
        details['reasons']=[r for r in frozen['reasons'] if r in EARLY]
        details['decision']='rejected' if details['reasons'] else 'eligible'
        own_role=details.get('own_current_leg_evidence') or details.get('own_channel_origin_evidence')
        if own_role and not details['reasons'] and not (level.inflection_check and level.inflection_check.get('status')=='confirmed'):
            level.inflection_check={**own_role,'scope':'own_role_only_no_foreign_veto'}
            level.basis_tags=[*level.basis_tags,'inflection']
        records[level.price]=details
        strength_profiles[level.price]=details['independent_strength']['profile']
        if not details['reasons']:
            eligible.append(level);scores[level.price]=details['independent_strength']['score']
        if 'channel_standalone_stop_quality' in frozen:
            view=deepcopy(frozen['channel_standalone_stop_quality'])
            assert view['excluded_stop_contacts']
            details['channel_standalone_stop_quality']=view
        else:
            score=details.get('ordinary_strength_before_current_leg',details.get('ordinary_strength_before_channel_role',details['native_admission_strength_score']))
            view=dict(reaction_episodes=details['reaction_episodes'],native_admission_score=score,
                excluded_stop_contacts=[],filtered_origin_evidence=details['origin_evidence'],stopping_contacts=details['stopping_contacts'])
        channel_views[level.price]=view
    channels={(v['lower'],v['upper'],v['start_index'],v['end_index']) for profile in profiles.values() for v in profile.get('channels',[])}
    new_audit=[]
    env=dict(s.__dict__)
    env.update(bars=bars,levels=levels,p=p,params=params,atrs=atrs,records=records,profiles=profiles,
        strength_profiles=strength_profiles,scores=scores,eligible=eligible,channels=channels,channel_views=channel_views,
        audit=new_audit,attribution=None,attribution_audit=None)
    env['channel_review_details']=importlib.import_module(name+'.engine.channel_stop_quality').channel_review_details
    fn=ast.FunctionDef(name='_run_suffix',args=ast.arguments(posonlyargs=[],args=[],kwonlyargs=[],kw_defaults=[],defaults=[]),body=deepcopy(suffix),decorator_list=[])
    module=ast.fix_missing_locations(ast.Module(body=[fn],type_ignores=[]))
    # A function assignment makes these names locals. Bind copies as arguments.
    args=['bars','levels','p','params','atrs','records','profiles','strength_profiles','scores','eligible','channels','channel_views','audit','attribution','attribution_audit']
    fn.args.args=[ast.arg(arg=n) for n in args]
    module=ast.fix_missing_locations(module)
    exec(compile(module,str(source),'exec'),env)
    initial_eligible=len(eligible)
    selected=env['_run_suffix'](*[env[n] for n in args])
    return dict(audit=normalized(h.rebase_bar_indices(new_audit,offset)),
        selected=normalized(h.rebase_bar_indices([asdict(x) for x in selected],offset)),
        initial_eligible=initial_eligible,raw_count=len(raw),closed_D1=len(full),offset=offset,
        upstream_fields=sorted(upstream_fields),frozen_as_of_ms=old['as_of_ms'],native_profile_fallbacks=native_profile_fallbacks)

def run_case(case_name,candidate,destination):
    case=read(OUT/'case_inputs_and_PN_coverage.json')[case_name]
    destination.mkdir(parents=True,exist_ok=False)
    folder=ROOT/case['frozen_output']
    inputs=[OUT/'run_suffix.py',OUT/'case_inputs_and_PN_coverage.json',ROOT/case['raw'],ROOT/case['params'],
        folder/'snapshot.json',folder/'selection_audit.json',folder/'selected_levels.json',
        T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json']
    bindings={rel(path):sha(path) for path in inputs}
    bindings.update(bind_tree(BASE/'candidate'));bindings.update(bind_tree(candidate))
    assert sha(ROOT/case['raw'])==case['raw_sha256'] and sha(ROOT/case['params'])==case['params_sha256']
    expected_audit=read(folder/'selection_audit.json');expected_selected=read(folder/'selected_levels.json')
    calls=[]
    def guard(frame,event,arg):
        if event=='call':
            filename=frame.f_code.co_filename.replace('\\','/')
            if frame.f_code.co_name in BANNED or ('historical_PN_context' in filename and frame.f_code.co_name.startswith('build_')):
                calls.append({'file':filename,'function':frame.f_code.co_name});raise RuntimeError('PN/discovery call forbidden in suffix')
        return guard
    started=time.monotonic();previous=sys.getprofile();sys.setprofile(guard)
    try:
        baseline=frozen_suffix(BASE/'candidate',case,bindings)
        checks={'complete_audit_exact':baseline['audit']==expected_audit,'complete_selected_objects_exact':baseline['selected']==expected_selected}
        save(destination/'baseline_exact.json',dict(checks=checks,all_checks_passed=all(checks.values()),
            audit_first_differences=differences(expected_audit,baseline['audit']),
            selected_first_differences=differences(expected_selected,baseline['selected']),
            full_raw_count=baseline['raw_count'],initial_eligible=baseline['initial_eligible'],selected_count=len(baseline['selected'])))
        save(destination/'baseline_audit.json',baseline['audit']);save(destination/'baseline_selected_levels.json',baseline['selected'])
        if not all(checks.values()):
            save(destination/'report.json',dict(status='BASELINE_RECONSTRUCTION_FAILED_TRIAL_NOT_RUN',scope='bounded_selection_suffix',PN_calls=calls,source_hashes=bindings));return
        trial=frozen_suffix(candidate,case,bindings)
    finally:sys.setprofile(previous)
    old={r['price']:r for r in baseline['audit']};new={r['price']:r for r in trial['audit']}
    immutable=baseline['upstream_fields']
    proof_fields=[k for k in immutable if k not in ('decision','reasons')]
    checks.update(complete_raw_identity_order=[(r['price'],r['bsu_index'],r['bsu_time']) for r in trial['audit']]==[(r['price'],r['bsu_index'],r['bsu_time']) for r in baseline['audit']],
        all_upstream_fields_exact=all({k:r.get(k) for k in proof_fields}=={k:old[price].get(k) for k in proof_fields} for price,r in new.items()),
        all_native_reactions_exact=all(r['reaction_episodes']==old[price]['reaction_episodes'] for price,r in new.items()),
        all_own_strength_exact=all(r['independent_strength']==old[price]['independent_strength'] for price,r in new.items()),
        all_sources_unchanged=all(sha(ROOT/path)==value for path,value in bindings.items()),no_PN_or_discovery_calls=not calls)
    changes=[dict(price=price,before=old[price]['decision'],after=r['decision'],before_reasons=old[price]['reasons'],after_reasons=r['reasons'],changed_fields=sorted(k for k in old[price].keys()|r.keys() if old[price].get(k)!=r.get(k))) for price,r in new.items() if old[price]!=r]
    identity=lambda x:(x['price'],x['bsu_time'],x['bsu_index'])
    before=[identity(r) for r in baseline['selected']];after=[identity(r) for r in trial['selected']]
    report=dict(schema='complete_frozen_evidence_selection_suffix_v1',status='PASS' if all(checks.values()) else 'FAIL',
        scope='complete bounded suffix; native/own upstream evidence reused; NOT full PN/discovery replay',case=case_name,
        baseline_candidate=rel(BASE/'candidate'),trial_candidate=rel(candidate),raw_count=trial['raw_count'],
        initial_eligible=trial['initial_eligible'],working_before=len(before),working_after=len(after),
        native_geometry_fallbacks=trial['native_profile_fallbacks'],native_geometry_fallback_scope='Missing raw.structure only: unchanged level_profile OHLC fallback, no historical PN prefix, no discovery, no admission/scoring recomputation',
        removed=[x for x in before if x not in after],added=[x for x in after if x not in before],
        selected_order_before=before,selected_order_after=after,changes=changes,checks=checks,
        all_checks_passed=all(checks.values()),PN_calls=calls,source_hashes=bindings,seconds=round(time.monotonic()-started,3))
    save(destination/'selection_audit.json',trial['audit']);save(destination/'selected_levels.json',trial['selected'])
    save(destination/'working_selection.json',dict(as_of_ms=trial['frozen_as_of_ms'],selection=[r for r in trial['audit'] if r['decision']=='kept'],selection_count=len(after)))
    save(destination/'report.json',report)
    save(destination/'manifest.json',{p.name:sha(p) for p in destination.iterdir() if p.is_file() and p.name!='manifest.json'})
    print(json.dumps({k:report[k] for k in ('status','case','working_before','working_after','removed','added','seconds')},ensure_ascii=False),flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--case',required=True,choices=['current','2026-01-14','2025-12-17']);parser.add_argument('--candidate',type=Path,default=STAGE/'candidate');parser.add_argument('--output',type=Path,required=True)
    a=parser.parse_args();candidate=a.candidate.resolve();destination=a.output.resolve()
    assert destination.is_relative_to(STAGE.resolve()) and destination!=STAGE.resolve(), 'new stage output only'
    run_case(a.case,candidate,destination)
