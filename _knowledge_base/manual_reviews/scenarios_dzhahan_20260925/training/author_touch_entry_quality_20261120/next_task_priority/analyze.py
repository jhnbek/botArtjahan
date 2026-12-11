"""Two pre-growth contrasts; pure current own comparator, no PN/selector replay."""
from pathlib import Path
from copy import deepcopy
from dataclasses import replace
import hashlib,importlib,importlib.util,json,sys,time

OUT=Path(__file__).resolve().parent;T=OUT.parents[1]
ROOT=next(p for p in OUT.parents if(p/'knowledge_bot').is_dir())
BASE=T/'own_reaction_quality_20261120';INPUT=T/'own_strength_selection_20261120';DAY=86400000
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(p):return p.relative_to(ROOT).as_posix()
def save(name,v):(OUT/name).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

def main():
    assert not(OUT/'evidence.json').exists(),'Do not overwrite completed evidence'
    started=time.perf_counter();sys.path.insert(0,str(INPUT))
    spec=importlib.util.spec_from_file_location('_priority_loader',INPUT/'replay_selection.py')
    loader=importlib.util.module_from_spec(spec);spec.loader.exec_module(loader)
    m=loader.package(BASE/'candidate','_closed_priority_own')
    d=m['engine.level_discovery'];g=importlib.import_module('_closed_priority_own.engine.level_structure')
    own=importlib.import_module('_closed_priority_own.engine.independent_strength')
    mirror=importlib.import_module('_closed_priority_own.engine.independent_mirror_certificate')
    market=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
    rows=read(market)['bars'];full=[d.Bar(r['open_time_ms'],*(r[k]for k in('open','high','low','close')),0.)for r in rows]
    captured=read(INPUT/'selector_input.json');values=deepcopy(captured['params'])
    for name in('excluded_level_prices','excluded_contacts','automatic_origin_exclusions'):
        values[name]=tuple(tuple(v)if isinstance(v,list)else v for v in values[name])
    for name in('automatic_origin_events','research_PN_lineage_origins','own_current_leg_evidence'):
        values[name]=tuple(values[name])
    p=d.DiscoveryParams(**values)
    frames=read(T/'qualified_boundary_20261120/mechanism_review/guarded_frames.json')
    april_frame=next(f for f in frames['frames']if f['closed_count']==180)
    aug_trace=read(T/'qualified_boundary_20261120/eligibility_review/substitute116288.json')
    upper_PN=aug_trace['fresh_pre_Aug10_parent']
    historical=read(T/'held_PN_catalog_20261030/causal_review/report.json')['selected_boundary']
    raw=read(BASE/'public_result/preselection.json');checks={};results=[]
    checks['market_matches_frozen_guarded_frames']=sha(market)==frames['source_market_sha256']
    checks['AugPN_fresh_prefix292_exact']=upper_PN['index']==261 and upper_PN['price']==117896.7 and upper_PN['known_index']==291 and upper_PN['known_at_ms']==full[291].open_time+DAY and any(x['closed_count']==292 for x in upper_PN['evidence']['prefix_checks'])
    checks['April_historical_boundary_known_before_contact']=historical['origin_index']==21 and historical['known_index']<180 and historical['source_closed_count']==180
    checks['no_current_inflection_or_HTF_for_four_current_subjects']=all(not r['inflection_check'] and not r['higher_timeframe_confirmed']for r in raw if r['price']in(83774.3,85211.1,116288.2,117896.7))
    # Full coordinates. Precontact PN records are reused only for the exact subject.
    experiments=[
      ('April_before_contact',180,[(83774.3,166,'H'),(85150.,21,'L'),(85211.1,398,'L')]),
      ('April_after_contact_before_growth',181,[(83774.3,166,'H'),(85150.,21,'L'),(85211.1,398,'L')]),
      ('August_before_lower_origin_close',291,[(116288.2,291,'L'),(117896.7,261,'H')]),
      ('August_after_lower_origin_before_growth',292,[(116288.2,291,'L'),(117896.7,261,'H')])]
    for label,count,subjects in experiments:
        bars=full[:count];atrs=g.atr_series(bars,p.atr_period);asof=bars[-1].open_time+DAY
        saved_PN=(april_frame['params']['research_PN_lineage_origins']if count<=181 else [upper_PN])
        for price,origin,kind in subjects:
            identity=dict(price=price,origin_index=origin,origin_date=rows[origin]['open_time'][:10],kind=kind)
            if origin>=count:
                results.append(dict(experiment=label,closed_count=count,last_closed_date=rows[count-1]['open_time'][:10],as_of_ms=asof,identity=identity,
                    available=False,score=None,reason='quoted_origin_not_yet_closed_or_not_yet_occurred',future_identity_not_reassigned=True))
                continue
            subject_PN=tuple(deepcopy(r)for r in saved_PN if r['index']==origin and r['price']==price and r['kind']==kind and r['known_index']<count and r['known_at_ms']<=asof)
            # All coefficients/manual constraints come from current captured params.
            # Foreign contexts are intentionally absent in this independent layer;
            # only exact previously closed own PN witnesses are added back.
            own_p=replace(p,automatic_origin_events=(),automatic_origin_exclusions=(),research_PN_lineage_origins=subject_PN,own_current_leg_evidence=())
            geometry=mirror.own_geometry_params(d.structure_params(own_p))
            profile=g.level_profile(bars,price,origin,kind,geometry,atrs)
            tags=list(profile['basis_tags'])
            PN_geometries=[e['index']for e in profile['events']if e.get('confirms_level') and e.get('atr',0)>0 and g.paranormal_bar(bars,e['index'],e['atr'])]
            if PN_geometries:tags.append('paranormal_bar')
            level=d.Level(price=price,bsu_index=origin,bsu_time=g.time_of(bars[origin]),side='resistance'if kind=='H'else'support',basis_tags=tags,
                higher_timeframe_confirmed=False,inflection_check={},structure=profile)
            v=own.IndependentStrengthComparator().calculate(bars,level,own_p,as_of_ms=asof,atrs=atrs)
            ev=v['origin_strength_evidence'];qp=sorted((e['best']['quality']for e in v['reaction_episodes']),reverse=True)
            components=dict(reaction_quality_top2=sum(qp[:2]),episode_count=.4*min(len(qp),4),precise_count=.35*min(v['profile']['precise_contact_count'],4),
              mirror=1. if v['profile']['mirror_pair']else 0.,clean_limit=1. if v['profile']['clean_limit_group']else 0.,reinforced_round=1. if v['profile']['reinforced_round_origin']else 0.,
              round_price=.5 if v['profile']['round_price_context']else 0.,arrival=ev['arrival_strength_score'],density=ev['density_score'],body=ev['body_strength_score'],
              type_confluence=v['type_confluence']['strength_bonus'],interaction_penalty=-p.working_interaction_chop_penalty*v['interaction_chopping']['fraction'])
            item=dict(experiment=label,closed_count=count,last_closed_date=rows[count-1]['open_time'][:10],as_of_ms=asof,identity=identity,available=True,
                score=v['score'],score_components=components,own_closed_PN_input=list(subject_PN),PN_geometry_indices=PN_geometries,
                current_own_comparison=v,fullhistory_diagnostic_not_historical_working_selection=True,
                reconstruction='Fresh Level identity and prefix-produced own tags; no current snapshot tags, inflection, held groups, episodes, future PN or HTF evidence transplanted.')
            results.append(item)
            checks[f'{label}_{price}_future_reaction_not_used']=all(e['best']['known_index']<count and e['end_index']<count for e in v['reaction_episodes'])
            checks[f'{label}_{price}_ownPN_input_closed']=all(r['known_index']<count and r['known_at_ms']<=asof for r in v['own_PN_lineage_evidence'])
            checks[f'{label}_{price}_no_foreign_comparison']=v['foreign_automatic_context_used'] is False and v['foreign_reaction_attribution_used'] is False
    lower=next(x for x in results if x['experiment']=='August_after_lower_origin_before_growth'and x['identity']['price']==116288.2)
    checks['August_lower_future_hold_and_growth_absent']=lower['current_own_comparison']['profile']['clean_limit_group'] is None and not lower['current_own_comparison']['reaction_episodes'] and all(292 not in c.get('hold_indices',[])for c in lower['current_own_comparison']['stopping_contexts'])
    checks['November85211_not_backdated_to_April']=all(x['score'] is None and not x['available']for x in results if x['identity']['price']==85211.1)
    paths=[Path(__file__),market,INPUT/'selector_input.json',INPUT/'replay_selection.py',BASE/'public_result/preselection.json',
      T/'qualified_boundary_20261120/mechanism_review/guarded_frames.json',T/'qualified_boundary_20261120/eligibility_review/substitute116288.json',T/'held_PN_catalog_20261030/causal_review/report.json',
      *[BASE/'candidate/engine'/name for name in('independent_strength.py','level_selection.py','level_structure.py','level_evidence_strength.py','reaction_minimum_clock.py','independent_mirror_certificate.py','continuation_context.py','reaction_credit_context.py')],
      BASE/'candidate/author_scale.py',BASE/'candidate/pn.py']
    out=dict(schema='two_closed_pre_growth_own_strength_contrasts_v1',all_checks_passed=all(checks.values()),checks=checks,results=results,
      full_PN_or_selector_run=False,old_saved_guard_frames_reused=True,comparison_rule_changed=False,causality_proven=False,
      current_independent_comparator=rel(BASE/'candidate/engine/independent_strength.py'),elapsed_seconds=time.perf_counter()-started,
      caveats=['85150 is a distinct actually available historical boundary; it is not author85211 or its substituted origin.',
        'Full-prefix own geometry is a diagnostic using actual supplied past bars, not a claim that native18month discovery selected these quotes on that date.',
        'ForApr20close, priorApr19 PN witnesses are reused conservatively; no newApr20 PN resolver run or future current PN evidence is imported.',
        'No HTF or inflection proof is invented; current four subjects have neither. Exact own PN input is retained only if its closed index and timestamp fit.',
        'A numeric ordering is an engineering priority hypothesis; it does not establish exclusive causal ownership of the next move.'],
      source_hashes={rel(x):sha(x)for x in paths})
    save('evidence.json',out)
    print(json.dumps(dict(all_checks_passed=out['all_checks_passed'],checks=len(checks),seconds=out['elapsed_seconds'],
      rows=[dict(experiment=x['experiment'],price=x['identity']['price'],available=x['available'],score=x['score'],
        origin_valid=x.get('current_own_comparison',{}).get('origin_strength_evidence',{}).get('valid'),
        PN=x.get('current_own_comparison',{}).get('origin_strength_evidence',{}).get('confirmed_PN_research_route'))for x in results]),indent=2))
    assert out['all_checks_passed']
if __name__=='__main__':main()
