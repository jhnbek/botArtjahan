"""Own-PN body support: archived bars and bounded controls, no PN/selector run."""
from copy import deepcopy
from dataclasses import replace
import hashlib
import importlib
import importlib.util
import json
from math import isclose
from pathlib import Path
import sys
from types import SimpleNamespace

OUT=Path(__file__).resolve().parent
STAGE=OUT.parent
T=STAGE.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE=T/'author_74900_quality_20261120'
DAY=86_400_000
HASHES={}


def read(path):
    data=path.read_bytes();HASHES[path.relative_to(ROOT).as_posix()]=hashlib.sha256(data).hexdigest()
    return json.loads(data.decode('utf-8-sig'))


def save(name,value):
    (OUT/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf8')


def setup():
    sys.path[:0]=[str(ROOT),str(T/'level_chop_context_20261014'),str(T/'level_causal_lineage_20261014')]
    name='_own_PN_body_review'
    spec=importlib.util.spec_from_file_location(name,STAGE/'candidate/__init__.py',submodule_search_locations=[str(STAGE/'candidate')])
    package=importlib.util.module_from_spec(spec);sys.modules[name]=package;spec.loader.exec_module(package)
    m={n:importlib.import_module(name+'.engine.'+n)for n in ('level_discovery','level_structure','level_evidence_strength','independent_strength')}
    frame=read(BASE/'selector_input.json');snapshot=read(BASE/'result/snapshot.json')
    raw=read(T/'held_PN_catalog_20261030/result/preselection.json')
    market=read(T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')
    full=[m['level_discovery'].Bar(b['open_time_ms'],b['open'],b['high'],b['low'],b['close'],0.)for b in market['bars']if b['open_time_ms']+DAY<=frame['as_of_ms']]
    return m,frame,snapshot,raw,full


def main():
    m,frame,snapshot,raw,full=setup();offset=frame['working_offset'];bars=full[offset:]
    d,g,e,q=(m[k]for k in ('level_discovery','level_structure','level_evidence_strength','independent_strength'))
    p=d.DiscoveryParams(**frame['params']);calc=q.IndependentStrengthComparator();checks={};cases=[]
    for price in (117896.7,118900.,116123.,114061.7):
        lv=SimpleNamespace(**deepcopy(next(r for r in raw if r['price']==price)))
        previous=next(r for r in snapshot['selection_audit']if r['price']==price)['independent_strength']
        before=deepcopy(vars(lv));after=calc.calculate(bars,lv,p,as_of_ms=frame['as_of_ms'])
        # The shared consumer defaults to the previous native behavior.
        own_p=replace(p,automatic_origin_events=(),automatic_origin_exclusions=(),
            research_PN_lineage_origins=tuple(after['own_PN_lineage_evidence']),
            own_current_leg_evidence=(),working_breakout_attribution=False)
        context={(r['index'],r['kind']):{k:v for k,v in r.items()if k not in ('index','kind')}for r in after['stopping_contexts']}
        legacy=e.origin_evidence(bars,lv,after['profile'],context,after['reaction_episodes'],own_p,after['interaction_chopping']['runs'])
        new=after['origin_strength_evidence']
        delta=new['body_strength_score']-legacy['body_strength_score']
        checks[str(price)+'_default_native_evidence_unchanged']=isclose(legacy['strength_bonus'],previous['origin_strength_evidence']['strength_bonus'],rel_tol=1e-12)
        checks[str(price)+'_only_body_weight_changes_strength']=isclose(after['score']-previous['score'],delta,rel_tol=1e-12,abs_tol=1e-12)
        checks[str(price)+'_no_input_mutation']=before==vars(lv)
        checks[str(price)+'_no_new_reaction_or_admission']=legacy['valid']==new['valid'] and legacy['own_reactions']==new['own_reactions'] and legacy['stopped_movements']==new['stopped_movements']
        if price!=117896.7:checks[str(price)+'_nonPN_score_unchanged']=isclose(after['score'],previous['score'],rel_tol=1e-12)
        cases.append(dict(price=price,origin_global=lv.bsu_index+offset,origin_time=lv.bsu_time,before=previous['score'],after=after['score'],delta=delta,independent_strength=after))
        if price==117896.7:
            fixture=(lv,after,context,legacy)
    lv,a,contexts,legacy=fixture;index=lv.bsu_index;profile=a['profile'];first=next(x for x in profile['events']if x['index']==index and x.get('confirms_level'))
    context=contexts[index,'H'];witness=a['own_PN_lineage_evidence'][0]
    call=lambda b=bars,l=lv,pr=profile,f=first,c=context,w=witness,forbidden=set():e._independent_PN_origin_body(b,l,pr,f,c,w,forbidden)
    proof=call();checks['actual_PN_without_ordinary_departure_supported']=proof is not None and not legacy['own_reactions']
    checks['original_PN_full_range_criterion_reused']=g.paranormal_bar(bars,index,first['atr'])
    checks['availability_is_actual_confirmation_close']=proof['known_index']==291-offset and proof['known_at_ms']==full[291].open_time+DAY
    checks['before_confirmation_refused']=call(b=bars[:291-offset])is None
    for field,bad in [('known_index',len(bars)),('known_at_ms',frame['as_of_ms']+DAY),('time','2025-07-11T00:00:00+00:00'),('price',118900.),('kind','L'),('index',index+1),('PN',{'confirmed':False})]:
        forged=deepcopy(witness);forged[field]=bad
        checks['PN_'+field+'_forgery_refused']=call(w=forged)is None
    no=deepcopy(first);no['confirms_level']=False
    checks['nonordinary_origin_refused']=call(f=no)is None
    no=deepcopy(first);no['entry_context_only']=True
    checks['own_LP_origin_refused']=call(f=no)is None
    no=deepcopy(first);no['role']='chop'
    checks['own_chop_origin_refused']=call(f=no)is None
    checks['forbidden_own_role_refused']=call(forbidden={(index,'H')})is None
    checks['missing_stopping_basis_refused']=call(c={**context,'basis':None})is None
    checks['future_stopping_context_refused']=call(c={**context,'known_index':len(bars)})is None
    checks['future_ordinary_context_refused']=call(f={**first,'known_index':len(bars)})is None
    short_bar=list(bars);short_bar[index]=replace(bars[index],open=lv.price-50,low=lv.price-100,close=lv.price-10)
    checks['false_PN_by_actual_scale_refused']=call(b=short_bar)is None
    delayed=call(c={**context,'known_index':292-offset})
    checks['delayed_context_availability_not_backdated']=delayed['known_index']==292-offset
    manual=replace(p,excluded_contacts=tuple(p.excluded_contacts)+((bars[index].open_time,'H',lv.price),))
    guarded=calc.calculate(bars,lv,manual,as_of_ms=frame['as_of_ms'])
    checks['manual_origin_exclusion_retained']=guarded['origin_strength_evidence']['independent_PN_origin_body']is None
    source=[(index,'confirmed_own_PN_origin',proof['known_index'])]*2
    dedup=e.body_strength_evidence(bars,[first],profile['events'],contexts,source)
    checks['PN_body_never_counted_twice']=len(dedup)==1 and dedup[0]['weight']==e.progressive_body_strength(proof['body_atr'])
    # A reflected level verifies the L route without inventing a numeric rule.
    ceiling=300000.
    reflected=[replace(b,open=ceiling-b.open,high=ceiling-b.low,low=ceiling-b.high,close=ceiling-b.close)for b in bars]
    low=SimpleNamespace(bsu_index=index,price=ceiling-lv.price)
    low_first={**first,'kind':'L','price':low.price};low_witness={**witness,'kind':'L','price':low.price}
    low_proof=call(b=reflected,l=low,pr={**profile,'kind':'L'},f=low_first,w=low_witness)
    checks['H_L_symmetric_PN_body']=low_proof is not None and isclose(low_proof['body_atr'],proof['body_atr'],rel_tol=1e-12)
    checks['L_LP_refused']=call(b=reflected,l=low,pr={**profile,'kind':'L'},f={**low_first,'entry_context_only':True},w=low_witness)is None
    evidence=dict(schema='own_PN_body_bounded_evidence_v1',working_offset=offset,index_scope='local_unless_explicit_global',as_of_ms=frame['as_of_ms'],cases=cases,actual_proof=proof,full_PN_replayed=False,selector_replayed=False)
    save('evidence.json',evidence)
    for path in [Path(__file__),STAGE/'candidate/engine/level_evidence_strength.py',STAGE/'candidate/engine/independent_strength.py',OUT/'evidence.json']:
        HASHES[path.relative_to(ROOT).as_posix()]=hashlib.sha256(path.read_bytes()).hexdigest()
    report=dict(schema='own_PN_body_controls_v1',all_checks_passed=all(checks.values()),checks=checks,source_hashes=HASHES,
        score_changes=[dict(price=c['price'],before=c['before'],after=c['after'],delta=c['delta'])for c in cases],
        scope='Optional independent-strength body support only; default shared native admission output unchanged.',full_PN_replayed=False,selector_replayed=False,promotion_authorized=False)
    save('controls.json',report)
    print(json.dumps(dict(all_checks_passed=report['all_checks_passed'],checks=len(checks),failed=[k for k,v in checks.items()if not v],scores=report['score_changes']),ensure_ascii=False))
    return 0 if report['all_checks_passed']else 1


if __name__=='__main__':raise SystemExit(main())
