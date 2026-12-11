"""Bounded own-strength checks using archived frames; no PN or discovery run."""
from copy import deepcopy
from dataclasses import replace
import ast
import hashlib
import importlib
import importlib.util
import json
from pathlib import Path
import sys
from types import SimpleNamespace

OUT = Path(__file__).resolve().parent
STAGE = OUT.parent
T = STAGE.parent
ROOT = next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
DAY = 86_400_000
HASHES = {}


def read(path):
    data = path.read_bytes()
    HASHES[path.relative_to(ROOT).as_posix()] = hashlib.sha256(data).hexdigest()
    return json.loads(data.decode('utf-8-sig'))


def rebase(value, amount, key=''):
    if isinstance(value, dict):return {k:rebase(v, amount, k) for k,v in value.items()}
    if isinstance(value, list):return [rebase(v,amount,'index' if key.endswith('indices') else key)for v in value]
    return value+amount if type(value) is int and (key=='index' or key.endswith('_index')) else value


def setup():
    sys.path[:0] = [str(ROOT),str(T/'level_chop_context_20261014'),str(T/'level_causal_lineage_20261014')]
    name = '_own_strength_controls'
    spec = importlib.util.spec_from_file_location(name,STAGE/'candidate/__init__.py',submodule_search_locations=[str(STAGE/'candidate')])
    package = importlib.util.module_from_spec(spec);sys.modules[name]=package;spec.loader.exec_module(package)
    modules = {n:importlib.import_module(name+'.engine.'+n) for n in ('level_discovery','level_structure','independent_strength')}
    frame = read(STAGE/'selector_input.json')
    snap = read(T/'held_PN_catalog_20261030/result/snapshot.json')
    raw = read(T/'held_PN_catalog_20261030/result/preselection.json')
    market = read(T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')
    d = modules['level_discovery']
    bars = [d.Bar(b['open_time_ms'],b['open'],b['high'],b['low'],b['close'],0.) for b in market['bars'] if b['open_time_ms']+DAY<=frame['as_of_ms']][frame['working_offset']:]
    return modules, frame, snap, raw, bars


def level_from_archive(row, audit, offset):
    level = SimpleNamespace(**deepcopy(row))
    # The selector computes this validated own role before calling the strength
    # function; reproduce that seam without re-running the full selector.
    role = audit.get('own_current_leg_evidence') or audit.get('own_channel_origin_evidence')
    if role and audit['confirmed_inflection']:
        level.inflection_check = dict(rebase(role,-offset), scope='own_role_only_no_foreign_veto')
        level.basis_tags = list(level.basis_tags)+['inflection']
    return level


def raises(call):
    try:call()
    except ValueError:return True
    return False


def main():
    m,frame,snapshot,raw,bars=setup()
    d,g,q=(m[k]for k in ('level_discovery','level_structure','independent_strength'))
    p=d.DiscoveryParams(**frame['params']);calc=q.IndependentStrengthComparator();checks={};results={}
    offset=frame['working_offset'];atrs=g.atr_series(bars,p.atr_period);asof=frame['as_of_ms']
    for price in (74900.,76053.9,117896.7,116123.,111968.,111950.):
        row=next(r for r in raw if r['price']==price)
        audit=next(r for r in snapshot['selection_audit']if r['price']==price)
        lv=level_from_archive(row,audit,offset);before=deepcopy(vars(lv))
        value=calc.calculate(bars,lv,p,as_of_ms=asof,atrs=atrs);results[str(price)]=value
        checks[str(price)+'_source_level_unchanged']=before==vars(lv)
        checks[str(price)+'_no_admission_or_trade_permission']=not value['working_admission_authorized'] and not value['entry_permission']
        foreign_free=replace(p,automatic_origin_events=(),automatic_origin_exclusions=())
        checks[str(price)+'_invariant_to_foreign_masks']=value==calc.calculate(bars,lv,foreign_free,as_of_ms=asof,atrs=atrs)
        checks[str(price)+'_own_PN_only']=all(r['price']==price and r['index']==lv.bsu_index for r in value['own_PN_lineage_evidence'])
        checks[str(price)+'_future_asof_refused']=raises(lambda:calc.calculate(bars,lv,p,as_of_ms=bars[-1].open_time+DAY-1))
        checks[str(price)+'_contiguous_frame_required']=raises(lambda:calc.calculate(bars[:10]+bars[11:],lv,p,as_of_ms=asof))
        september=[e for e in value['profile']['events']if e['index'] in (693-offset,694-offset)]
        if price==74900:
            checks['74900_Sep15_16_both_ordinary']=set(e['index'] for e in september if e.get('confirms_level'))=={693-offset,694-offset}
            checks['74900_own_Mar17_LP_retained']=any(e.get('entry_context_only') and 511-offset in e.get('indices',[e['index']]) for e in value['profile']['events'])
            checks['74900_round_context_preserved']=value['profile']['round_price_context'] is True
            manual=replace(p,excluded_contacts=tuple(p.excluded_contacts)+((bars[693-offset].open_time,'L',bars[693-offset].low),))
            guarded=calc.calculate(bars,lv,manual,as_of_ms=asof,atrs=atrs)
            checks['manual_Sep15_exclusion_retained']=not any(e.get('confirms_level') and e['index']==693-offset for e in guarded['profile']['events'])
            checks['own_inflection_preserved']=value['confirmed_inflection']
            checks['74900_late_own_role_clock_retained']=value['own_channel_origin_evidence']['confirmation_index']==700-offset
            checks['74900_origin_stopping_context_not_retimed']=next(c for c in value['stopping_contexts']if c['index']==510-offset and c['kind']=='H')['known_index']==510-offset
            for full_count in (694,695):
                prefix=bars[:full_count-offset]
                current=calc.calculate(prefix,lv,p,as_of_ms=prefix[-1].open_time+DAY)
                checks['74900_prefix_'+str(full_count)+'_no_future_role']=not current['confirmed_inflection']
                checks['74900_prefix_'+str(full_count)+'_only_closed_reactions']=all(e['best']['known_index']<len(prefix)for e in current['reaction_episodes'])
                checks['74900_prefix_'+str(full_count)+'_only_observed_contacts']=all(e['index']<len(prefix) and e.get('known_index',e['index'])<len(prefix)for e in current['profile']['events']if e.get('confirms_level'))
                if full_count==695:
                    checks['74900_Sep15_16_known_at_actual_prefix']=set(e['index'] for e in current['profile']['events']if e.get('confirms_level') and e['index']>=693-offset)=={693-offset,694-offset}
            checks['74900_historical_Mar16_reaction_not_retimed_by_late_role']=any(e['best']['index']==510-offset and e['best']['known_index']==516-offset for e in value['reaction_episodes'])
            for field,bad in [('confirmation_time','2099-01-01T00:00:00+00:00'),('known_at_ms',asof+DAY),('price',price+1),('kind','L')]:
                forged=deepcopy(lv);forged.inflection_check[field]=bad
                checks['inflection_'+field+'_mismatch_refused']=not calc.calculate(bars,forged,p,as_of_ms=asof,atrs=atrs)['confirmed_inflection']
        elif price==76053.9:
            checks['76053_Sep15_16_not_ordinary']=not any(e.get('confirms_level') for e in september)
            checks['76053_Sep15_LP2_retained']=any(e.get('entry_context_only') and 693-offset in e.get('indices',[e['index']]) for e in value['profile']['events'])
            checks['76053_Sep16_own_chop_retained']=any(e.get('role')=='chop' and 694-offset in e.get('indices',[e['index']]) for e in value['profile']['events'])
    checks['74900_stronger_than_76053_without_new_weights']=results['74900.0']['score']>results['76053.9']['score']
    # Contract: the old score expression and new shared helper have equal AST.
    old=ast.parse((T/'held_PN_catalog_20261030/candidate/engine/level_selection.py').read_text(encoding='utf8'))
    expression=next(n.value for n in ast.walk(old)if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name)and t.id=='score'for t in n.targets)and {'quality','confluence'}<={x.id for x in ast.walk(n.value)if isinstance(x,ast.Name)})
    new=ast.parse((STAGE/'candidate/engine/independent_strength.py').read_text(encoding='utf8'))
    func=next(n for n in new.body if isinstance(n,ast.FunctionDef)and n.name=='strength_score')
    checks['original_score_formula_AST_exact']=ast.dump(expression)==ast.dump(next(n.value for n in ast.walk(func)if isinstance(n,ast.Return)))
    # Both directions use the same own-geometry producer, including manual guards.
    for side in ('H','L'):
        b=[]
        for i in range(36):
            o,h,l,c=1100.,1150.,1050.,1100.
            if i in (0,20,25):h=1200.
            if side=='L':o,h,l,c=2200-o,2200-l,2200-h,2200-c
            b.append(d.Bar(i*DAY,o,h,l,c,0.))
        price=1200. if side=='H' else 1000.
        lv=d.Level(price,0,'1970-01-01T00:00:00+00:00','resistance'if side=='H'else'support')
        v=calc.calculate(b,lv,d.DiscoveryParams(),as_of_ms=36*DAY)
        checks[side+'_ordinary_own_contacts_available']={20,25}<={e['index']for e in v['profile']['events']if e.get('confirms_level')}
        manual=replace(d.DiscoveryParams(),excluded_contacts=tuple((x.open_time,side,price)for x in b))
        no=calc.calculate(b,lv,manual,as_of_ms=36*DAY)
        checks[side+'_manual_ordinary_removed']=not any(e.get('confirms_level')for e in no['profile']['events'])
        own=dict(index=0,kind=side,price=price,time='1970-01-01T00:00:00+00:00',known_index=25,known_at_ms=26*DAY,PN={'confirmed':True})
        checks[side+'_valid_own_PN_clock_retained']=q._own_proof_closed(own,b,0,side,price,PN=True)
        for field,bad in [('known_at_ms',37*DAY),('time','1970-01-02T00:00:00+00:00'),('price',price+1),('known_index',36)]:
            altered=dict(own);altered[field]=bad
            checks[side+'_PN_'+field+'_mismatch_refused']=not q._own_proof_closed(altered,b,0,side,price,PN=True)
    checks['all_687_identity_valid']=all(type(r['bsu_index'])is int and 0<=r['bsu_index']<len(bars) and r['price']>0 for r in raw)
    exact=sum(g.exact_price(r['price'],bars[r['bsu_index']].high)or g.exact_price(r['price'],bars[r['bsu_index']].low)for r in raw)
    for path in [Path(__file__),STAGE/'candidate/engine/independent_strength.py',STAGE/'candidate/engine/level_selection.py',STAGE/'author_independent_strength.json']:
        HASHES[path.relative_to(ROOT).as_posix()]=hashlib.sha256(path.read_bytes()).hexdigest()
    report=dict(schema='independent_strength_bounded_controls_v1',checks=checks,all_checks_passed=all(checks.values()),source_hashes=HASHES,
        raw_count=len(raw),exact_origin_wick_count=exact,all_raw_origins_exact=exact==len(raw),full_PN_replayed=False,full_selector_replayed=False,
        scores={k:v['score']for k,v in results.items()},results=results)
    (OUT/'independent_strength_controls.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(dict(all_checks_passed=report['all_checks_passed'],checks=len(checks),failed=[k for k,v in checks.items()if not v],scores=report['scores'],exact_origins=exact),ensure_ascii=False))
    return 0 if report['all_checks_passed'] else 1


if __name__=='__main__':raise SystemExit(main())
