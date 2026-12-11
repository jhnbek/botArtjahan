"""Guarded native contrasts and full boundary-search consumers; no701replay."""
from copy import deepcopy
from dataclasses import replace, asdict
import hashlib
import importlib
import importlib.util
import json
from pathlib import Path
import sys
import time
from types import SimpleNamespace

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
STAGE = OUT.parent
T = STAGE.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
BOUND = {}


def read(path):
    data = path.read_bytes(); BOUND[path.relative_to(ROOT).as_posix()] = hashlib.sha256(data).hexdigest()
    return json.loads(data.decode('utf-8-sig'))


def save(name, data):
    (OUT / name).write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def rebase(value, offset, key=''):
    if isinstance(value, dict):return {k:rebase(v, offset, k) for k,v in value.items()}
    if isinstance(value, list):return [rebase(v, offset, 'index' if key.endswith('indices') else key) for v in value]
    if type(value) is int and (key=='index' or key.endswith('_index')):return value+offset
    return value


def setup():
    sys.path[:0] = [str(ROOT), str(T/'level_chop_context_20261014'), str(T/'level_causal_lineage_20261014')]
    name = '_qualified_boundary_bounded'
    spec = importlib.util.spec_from_file_location(name, STAGE/'candidate/__init__.py', submodule_search_locations=[str(STAGE/'candidate')])
    package = importlib.util.module_from_spec(spec);sys.modules[name]=package;spec.loader.exec_module(package)
    m={n:importlib.import_module(name+'.engine.'+n) for n in ('level_discovery','level_structure','level_selection',
        'level_evidence_strength','late_contact_attribution','boundary_qualification')}
    baseline=read(T/'held_PN_catalog_20261030/result/snapshot.json')
    raw=read(T/'held_PN_catalog_20261030/result/preselection.json')
    market=read(T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')
    bars=[m['level_discovery'].Bar(b['open_time_ms'],b['open'],b['high'],b['low'],b['close'],0.)
          for b in market['bars'] if b['open_time_ms']+86400000<=baseline['as_of_ms']]
    return m,baseline,raw,bars


def synthetic_controls(m,p):
    checks={};details={}
    q=m['boundary_qualification'].qualify_boundary
    for side in ('H','L'):
        reflect=(lambda x:x) if side=='H' else (lambda x:2200-x)
        source=[]
        for i in range(36):
            o,h,l,c=1100.,1150.,1050.,1100.
            if i==0:h=1200.
            if i in (20,25):o,h,l,c=1150.,1200.,1110.,1150.
            if side=='L':o,h,l,c=reflect(o),reflect(l),reflect(h),reflect(c)
            source.append(m['level_discovery'].Bar(i*86400000,o,h,l,c,0.))
        price=reflect(1200.)
        proof=q(source,price,0,side,p,as_of_ms=len(source)*86400000)
        details[side]=proof
        checks[side+'_group_without_strong_origin']=proof['qualified'] and any(
            x['kind'] in ('dense_stopping_group','separated_stopping_group','clean_limit_group')
            and 0 not in x['indices'] for x in proof['evidence'])
        checks[side+'_no_attribution_or_selection']=proof['attribution_enabled'] is False and proof['selection_evaluated'] is False
        checks[side+'_all_proofs_closed']=all(x['known_index']<len(source) and x['known_at_ms']<=len(source)*86400000 for x in proof['evidence'])
        checks[side+'_unclosed_frame_refused']=not q(source,price,0,side,p,as_of_ms=len(source)*86400000-1)['qualified']
        checks[side+'_wrong_wick_refused']=not q(source,price+1,0,side,p,as_of_ms=len(source)*86400000)['qualified']
        checks[side+'_wrong_side_refused']=not q(source,price,0,'L' if side=='H' else 'H',p,as_of_ms=len(source)*86400000)['qualified']
        checks[side+'_future_seed_refused']=not q(source,price,len(source),side,p,as_of_ms=len(source)*86400000)['qualified']
        manual=replace(p,excluded_contacts=tuple((b.open_time,side,price) for b in source))
        checks[side+'_manual_constraints_not_unmasked']=not q(source,price,0,side,manual,as_of_ms=len(source)*86400000)['qualified']
        orphan=replace(p,automatic_origin_exclusions=((source[20].open_time,side,price),))
        checks[side+'_orphan_automatic_constraint_refused']=q(source,price,0,side,orphan,as_of_ms=len(source)*86400000)['reason']=='invalid_or_orphan_closed_prefix_guard'
        checks[side+'_explicit_boundary_price_refused']=not q(source,price,0,side,replace(p,excluded_level_prices=(price,)),as_of_ms=len(source)*86400000)['qualified']
        future=replace(p,research_PN_lineage_origins=({'index':0,'known_index':len(source)},))
        checks[side+'_future_PN_provenance_refused']=not q(source,price,0,side,future,as_of_ms=len(source)*86400000)['qualified']
        broken=list(source);broken[10]=replace(broken[10],open_time=broken[9].open_time)
        checks[side+'_noncontiguous_clock_refused']=not q(broken,price,0,side,p,as_of_ms=len(source)*86400000)['qualified']
    return checks,details


def main():
    started=time.perf_counter();m,baseline,raw,bars=setup();p=m['level_discovery'].DiscoveryParams()
    offset=baseline['breakout_attribution']['working_offset']
    owner=SimpleNamespace(full=bars,rows=[dict(open_time_ms=b.open_time,open=b.open,high=b.high,low=b.low,close=b.close) for b in bars],offset=offset,lookup={},refused={})
    late=m['late_contact_attribution'].LateContactAttribution(owner,p)
    owner.for_subject=late.for_subject
    # These are regression fixtures only. Runtime module has no price/date input.
    contrasts=[(180,21,'L',85150.),(331,305,'H',116998.),(694,544,'H',76211.8)]
    contrast_results=[]
    for cutoff,seed,kind,price in contrasts:
        print('Guarded contrast cutoff',cutoff,'boundary',price,flush=True)
        certs=late.certificates(cutoff,[(seed,kind,price)])
        proof=late.qualifications.get((cutoff,seed,kind,price))
        contrast_results.append(dict(cutoff=cutoff,seed=seed,kind=kind,price=price,certificates=certs,qualification=proof))
    save('contrast_evidence.json',contrast_results)
    checks,synthetic=synthetic_controls(m,p)
    checks.update(Apr85150_has_guarded_independent_evidence=bool(contrast_results[0]['certificates']),
        Sep116998_mirror_alone_refused=not contrast_results[1]['certificates'],
        no_unmasked_76211_group_admitted=not any(680 in x.get('indices',[]) for x in (contrast_results[2]['qualification'] or {}).get('evidence',[])))
    consumers=[]
    for price in (83774.3,67307.3,71805.2,74900.,90025.,117896.7):
        print('Actual full boundary search consumer',price,flush=True)
        row=next(r for r in raw if r['price']==price);audit=next(r for r in baseline['selection_audit']if r['price']==price)
        profile=deepcopy(row['structure'])
        contexts={(r['index']-offset,r['kind']):{k:rebase(v,-offset,k) for k,v in r.items()if k not in ('index','kind')}
                  for r in audit['stopping_contacts']}
        before=m['level_selection'].ordinary_departures(bars[offset:],price,profile['events'],p,contexts=contexts)
        after=m['level_selection'].ordinary_departures(bars[offset:],price,profile['events'],p,contexts=contexts,
            attribution=owner,subject_origin_index=row['bsu_index'])
        level=SimpleNamespace(**{k:row[k]for k in ('price','bsu_index','bsu_time','inflection_check')})
        evidence=m['level_evidence_strength'].origin_evidence(bars[offset:],level,profile,contexts,after,p,
            rebase(audit['interaction_chopping']['runs'],-offset),attribution=owner)
        checks[str(price)+'_baseline_fixture_matches_saved']=rebase(before,offset)==audit['reaction_episodes']
        checks[str(price)+'_roles_unchanged']=profile==row['structure']
        if price==83774.3:
            checks['Apr20_target_credit_removed']=not any(e['best']['index']+offset==180 for e in after)
            checks['Apr20_derived_body_removed']=not any(e['index']+offset==180 for e in evidence['body_strength_evidence'])
        consumers.append(dict(price=price,before=rebase(before,offset),after=rebase(after,offset),
            baseline_body=audit['origin_evidence']['body_strength_evidence'],trial_body=rebase(evidence['body_strength_evidence'],offset),
            episodes_unchanged=before==after))
    checks['all_qualification_evidence_precontact']=all(
        q['known_index'] is None or q['known_index']<q['closed_count'] for q in late.qualifications.values())
    save('guarded_frames.json',dict(schema='bounded_exact_precontact_guard_frames_v1',
        source_market_sha256=BOUND[(T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json').relative_to(ROOT).as_posix()],
        frames=[dict(closed_count=cutoff,params=asdict(params)) for cutoff,params in sorted(late.guarded_discovery_params.items())],
        scope='Test reuse only; no runtime reads of this file. All frames freshly recomputed in this run.'))
    read(OUT/'guarded_frames.json')
    source=read(T/'mirror_native_integration_20261023/author_independent_foundations.json')
    causal=read(T/'held_PN_catalog_20261030/causal_review/report.json')
    read(T/'late_contact_attribution_20261030/mechanism_review/regression_diagnosis.json')
    for path in [Path(__file__),*list((STAGE/'candidate').rglob('*.py'))]:
        BOUND[path.relative_to(ROOT).as_posix()]=hashlib.sha256(path.read_bytes()).hexdigest()
    checks['source_files_unchanged']=all(hashlib.sha256((ROOT/path).read_bytes()).hexdigest()==sha for path,sha in BOUND.items())
    report=dict(schema='qualified_boundary_controls_v1',all_checks_passed=all(checks.values()),checks=checks,source_hashes=BOUND,
        elapsed_seconds=round(time.perf_counter()-started,3),stats=late.stats,consumer_results=consumers,
        source_scope=source,primary_contexts=causal['primary_contexts'],promotion_authorized=False,
        scope='Independent ordinary departure or group is a causal-use qualification hypothesis, not mandatory formation or single-origin rule.',
        limitations=['Full701 was not run: this bounded trial is not accepted for promotion; changed reactions require causal review before another full replay.',
            'Proofs reuse exact precontact guards and existing numeric predicates; no selector or late attribution is called by boundary qualification.'])
    report['collateral_diagnostics']={str(r['price']):dict(
        has_remaining_native_reaction=bool(r['after']), episodes_unchanged=r['episodes_unchanged'],
        before_contact_indices=[x['best']['index'] for x in r['before']],
        after_contact_indices=[x['best']['index'] for x in r['after']])
        for r in consumers if r['price']!=83774.3}
    report['collateral_scope']='Diagnostic changes, not author labels. Native scores are not assumed correct. 67307.3/74900 are exact native controls without inferred author origin labels; 90025 is not a current mandatory positive. The author-confirmed Sep18 ordinary contact at117896.7 remains ordinary, while its strength episode disappears and needs causal review.'
    report['candidate_acceptable_for_promotion']=False
    save('consumer_evidence.json',dict(consumers=consumers,attribution=late.export(),synthetic_controls=synthetic))
    save('report.json',report)
    print(json.dumps(dict(all_checks_passed=report['all_checks_passed'],failed=[k for k,v in checks.items()if not v],
        unchanged_subjects=[r['price']for r in consumers if r['episodes_unchanged']],stats=late.stats),ensure_ascii=False),flush=True)
    return 0 if report['all_checks_passed'] else 1


if __name__=='__main__':raise SystemExit(main())
