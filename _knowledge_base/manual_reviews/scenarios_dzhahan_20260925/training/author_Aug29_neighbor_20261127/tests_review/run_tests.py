"""Exercise the actual new modules against saved evidence, without discovery."""
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
import ast
import hashlib
import importlib.util
import json
from math import isclose,isfinite

OUT=Path(__file__).resolve().parent
STAGE=OUT.parent;T=STAGE.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE=T/'J0242_quality_20261125'
DAY=86400000
helper_path=STAGE/'candidate/engine/confirmed_turn_neighbor.py'
spacing_path=STAGE/'candidate/engine/held_boundary_priority.py'
market_path=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
sources=[Path(__file__),helper_path,spacing_path,market_path,BASE/'candidate/engine/level_selection.py']
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
initial_hashes={str(p):sha(p) for p in (helper_path,spacing_path)}
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
helper=load('review_actual_confirmed_turn',helper_path)
spacing=load('review_actual_held_spacing',spacing_path)
tree=ast.parse((BASE/'candidate/engine/level_selection.py').read_text(encoding='utf8'))
fn=next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=='enforce_minimum_spacing')
env=dict(isfinite=isfinite,isclose=isclose)
exec(compile(ast.Module(body=[fn],type_ignores=[]),str(BASE/'candidate/engine/level_selection.py'),'exec'),env)
original=env['enforce_minimum_spacing']
market=read(market_path)['bars']
allbars=[dict(open_time=b['open_time_ms'],open=b['open'],high=b['high'],low=b['low'],close=b['close']) for b in market]
checks=[]
def check(name,passed,**facts):checks.append(dict(name=name,passed=bool(passed),**facts))
def level(r):return SimpleNamespace(price=r['price'],bsu_index=r['bsu_index'],bsu_time=r['bsu_time'])
def evaluate(rows,bars):
    rec={r['price']:r for r in rows};a,b=map(level,rows)
    return helper.prefer_confirmed_turn_group(a,b,rec,[SimpleNamespace(**x) for x in bars])

def recursive(value,*,price_scale=1,price_offset=0,mirror=False,index_offset=0,time_offset=0,key=''):
    if isinstance(value,dict):return {k:recursive(v,price_scale=price_scale,price_offset=price_offset,mirror=mirror,index_offset=index_offset,time_offset=time_offset,key=k) for k,v in value.items()}
    if isinstance(value,list):return [recursive(v,price_scale=price_scale,price_offset=price_offset,mirror=mirror,index_offset=index_offset,time_offset=time_offset,key=key if key=='indices' else '') for v in value]
    if mirror and key in ('kind','parent_kind','origin_kind') and value in ('H','L'):return 'L' if value=='H' else 'H'
    if isinstance(value,(int,float)) and not isinstance(value,bool):
        if key in ('price','parent_price','origin_close','next_close','wick_price','range_low','range_high'):
            return price_offset+(-price_scale if mirror else price_scale)*value
        if type(value) is int and (key.endswith('_index') or key=='index' or key=='indices') and value>=0:return value+index_offset
        if key.endswith('_ms') and value>100000000000:return value+time_offset
    if isinstance(value,str) and time_offset and 'T' in value and len(value)>=19:
        try:return datetime.fromtimestamp(datetime.fromisoformat(value.replace('Z','+00:00')).timestamp()+time_offset/1000,timezone.utc).isoformat()
        except ValueError:pass
    return value

def transform(rows,bars,**opts):
    changed=recursive(deepcopy(rows),**opts)
    scale=opts.get('price_scale',1);offset=opts.get('price_offset',0);mirror=opts.get('mirror',False)
    mapped=[]
    for b in bars:
        f=lambda x:offset+(-scale if mirror else scale)*x
        mapped.append(dict(open_time=b['open_time']+opts.get('time_offset',0),open=f(b['open']),close=f(b['close']),
            high=f(b['low'] if mirror else b['high']),low=f(b['high'] if mirror else b['low'])))
    # Padding timestamps must be contiguous and leave old physical times intact.
    pad=opts.get('index_offset',0)
    if pad:
        physical=mapped
        mapped=[{**physical[0],'open_time':physical[0]['open_time']-(pad-i)*DAY} for i in range(pad)]+physical
    return changed,mapped

def equivalent(a,b):
    if isinstance(a,dict) and isinstance(b,dict):return a.keys()==b.keys() and all(equivalent(a[k],b[k]) for k in a)
    if isinstance(a,list) and isinstance(b,list):return len(a)==len(b) and all(equivalent(x,y) for x,y in zip(a,b))
    if isinstance(a,float) or isinstance(b,float):return isinstance(a,(int,float)) and isinstance(b,(int,float)) and isclose(a,b,rel_tol=1e-12,abs_tol=1e-12)
    return a==b

frames={}
for name,directory in [('2026-01-14',BASE/'replays/2026-01-14'),('2025-12-17_trial',BASE/'december_selection/2025-12-17/trial'),('current',BASE/'replays/current')]:
    ap=directory/'selection_audit.json';sp=directory/'snapshot.json';sources += [ap,sp]
    records=read(ap);snapshot=read(sp);bars=deepcopy(allbars[:snapshot['closed_D1_count']])
    pair=[next(r for r in records if r['price']==p) for p in (107432.6,108455.1)]
    before=json.dumps(pair,sort_keys=True)
    result=evaluate(pair,bars)
    check(name+':actual_positive',result is not None,result=result)
    check(name+':no_input_mutation',json.dumps(pair,sort_keys=True)==before)
    for title,options in [('scale',dict(price_scale=2.0)),('offset',dict(price_offset=20000.)),
        ('mirror_H',dict(price_offset=300000.,mirror=True)),('index_rebase',dict(index_offset=9)),
        ('time_translation',dict(time_offset=123*DAY))]:
        rows,changedbars=transform(pair,bars,**options)
        v=evaluate(rows,changedbars)
        check(name+':metamorphic_'+title,v is not None)

    def mutate(title,fn):
        rows,bs=deepcopy(pair),deepcopy(bars);fn(rows,bs)
        got=evaluate(rows,bs)
        check(name+':negative_'+title,got is None,unexpected_result=got)
    mutations=[
      ('missing_turn',lambda r,b:r[0].pop('own_current_leg_evidence')),
      ('turn_not_confirmed',lambda r,b:r[0]['own_current_leg_evidence'].update(status='pending')),
      ('native_no_inflection',lambda r,b:r[0].update(confirmed_inflection=False)),
      ('own_no_inflection',lambda r,b:r[0]['independent_strength'].update(confirmed_inflection=False)),
      ('native_admission_removed',lambda r,b:r[0]['origin_evidence'].update(valid=False)),
      ('own_admission_removed',lambda r,b:r[0]['independent_strength']['origin_strength_evidence'].update(valid=False)),
      ('native_foundation_removed',lambda r,b:r[0]['origin_evidence'].update(original_foundation_valid=False)),
      ('own_foundation_removed',lambda r,b:r[0]['independent_strength']['origin_strength_evidence'].update(original_foundation_valid=False)),
      ('manual_constraints_lost',lambda r,b:r[0]['independent_strength'].update(manual_constraints_retained=False)),
      ('manual_exclusion',lambda r,b:r[0]['independent_strength'].update(manual_level_exclusion_present=True)),
      ('record_date_changed',lambda r,b:r[0].update(bsu_time='2025-08-28T00:00:00+00:00')),
      ('same_quote_wrong_wick',lambda r,b:r[0]['own_current_leg_evidence'].update(kind='H')),
      ('turn_clock_future',lambda r,b:r[0]['own_current_leg_evidence'].update(confirmation_index=len(b))),
      ('turn_clock_mismatched',lambda r,b:r[0]['own_current_leg_evidence']['closed_ordinary_departure_validation'].update(known_at_ms=0)),
      ('turn_parent_future',lambda r,b:r[0]['own_current_leg_evidence']['context'].update(parent_index=len(b))),
      ('turn_parent_wrong_price',lambda r,b:r[0]['own_current_leg_evidence']['context'].update(parent_price=1.)),
      ('turn_parent_after_confirmation',lambda r,b:r[0]['own_current_leg_evidence']['context'].update(parent_index=r[0]['own_current_leg_evidence']['context']['parent_confirmation_index']+1)),
      ('origin_continues_lower',lambda r,b:b[r[0]['bsu_index']+1].update(close=b[r[0]['bsu_index']]['close']-1)),
      ('native_group_missing',lambda r,b:r[0]['origin_evidence'].pop('separated_stopping_group')),
      ('own_group_missing',lambda r,b:r[0]['independent_strength']['origin_strength_evidence'].pop('separated_stopping_group')),
      ('group_future',lambda r,b:r[0]['origin_evidence']['separated_stopping_group'].update(known_index=len(b))),
      ('group_wrong_side',lambda r,b:r[0]['origin_evidence']['separated_stopping_group'].update(kind='H')),
      ('group_continuous_rule',lambda r,b:r[0]['origin_evidence']['separated_stopping_group'].update(continuous_holding_required=True)),
      ('group_no_earlier',lambda r,b:r[0]['origin_evidence']['separated_stopping_group'].update(indices=[i for i in r[0]['origin_evidence']['separated_stopping_group']['indices'] if i>=r[0]['bsu_index']])),
      ('group_no_later',lambda r,b:r[0]['origin_evidence']['separated_stopping_group'].update(indices=[i for i in r[0]['origin_evidence']['separated_stopping_group']['indices'] if i<=r[0]['own_current_leg_evidence']['confirmation_index']])),
      ('forged_count',lambda r,b:r[0]['independent_strength']['touch_entry_evidence'].update(ordinary_contact_count=500)),
      ('duplicate_ordinary',lambda r,b:r[0]['independent_strength']['touch_entry_evidence']['ordinary_contacts'].__setitem__(1,deepcopy(r[0]['independent_strength']['touch_entry_evidence']['ordinary_contacts'][0]))),
      ('duplicate_LP',lambda r,b:r[0]['independent_strength']['touch_entry_evidence']['LP_confirmations'].__setitem__(1,deepcopy(r[0]['independent_strength']['touch_entry_evidence']['LP_confirmations'][0]))),
      ('LP_wrong_role',lambda r,b:r[0]['independent_strength']['touch_entry_evidence']['LP_confirmations'][0].update(role='chop')),
      ('LP_bad_clock',lambda r,b:r[0]['independent_strength']['touch_entry_evidence']['LP_confirmations'][0].update(known_at_ms=0)),
      ('opponent_foundation',lambda r,b:r[1]['origin_evidence'].update(original_foundation_valid=True)),
      ('opponent_own_foundation',lambda r,b:r[1]['independent_strength']['origin_strength_evidence'].update(original_foundation_valid=True)),
      ('opponent_PN',lambda r,b:r[1]['origin_evidence'].update(confirmed_PN_research_route=True)),
      ('opponent_turn',lambda r,b:r[1].update(confirmed_inflection=True)),
      ('opponent_held',lambda r,b:r[1].update(independent_held_limit_basis={'known_index':300})),
      ('opponent_witness_price',lambda r,b:r[1]['origin_evidence']['own_mirror_witness'].update(price=1.)),
      ('opponent_witness_scope',lambda r,b:r[1]['origin_evidence']['own_mirror_witness'].update(fresh_prefix_validated=False)),
      ('foreign_own_mask',lambda r,b:r[0]['independent_strength'].update(foreign_automatic_context_used=True)),
      ('native_source_stop_lost',lambda r,b:r[0]['stopping_contacts'].clear()),
      ('own_source_stop_lost',lambda r,b:r[0]['independent_strength']['stopping_contexts'].clear()),
      ('own_profile_ordinary_lost',lambda r,b:r[0]['independent_strength']['profile'].update(events=[])),
      ('own_context_basis_lost',lambda r,b:[e.update(basis=None) for e in r[0]['independent_strength']['stopping_contexts']]),
      ('native_context_basis_lost',lambda r,b:[e.update(basis=None) for e in r[0]['stopping_contacts']]),
      ('own_event_promoted_from_entry',lambda r,b:[e.update(entry_context_only=True) for e in r[0]['independent_strength']['profile']['events'] if e['index']==r[0]['bsu_index']]),
    ]
    for title,fn in mutations:mutate(title,fn)
    # Counts must describe genuine remaining patterns. Equal LP counts decline.
    def equal_LP(r,b):
        a,z=r[0]['independent_strength']['touch_entry_evidence'],r[1]['independent_strength']['touch_entry_evidence']
        a['LP_confirmations']=a['LP_confirmations'][:z['LP_pattern_count']];a['LP_pattern_count']=len(a['LP_confirmations'])
    mutate('no_more_LP',equal_LP)
    eligible=[r for r in records if r['decision']=='kept' or 'neighbor_ATR_postfilter' in r
        or 'local_chop_neighbor' in r or r['reasons'] in [['too_close_to_stronger_level'],['nearby_independent_held_boundary']]]
    edges=[r['held_boundary_comparison'] for r in eligible if r['reasons']==['nearby_independent_held_boundary']]
    levels=list(map(level,eligible));scores={r['price']:r['strength_score'] for r in records}
    rowsby={r['price']:r for r in records};bs=list(map(lambda b:SimpleNamespace(**b),bars))
    prior,pa=spacing.spacing_with_holding_preference(levels,.015,scores,edges=edges,original=original)
    exp={r['price'] for r in eligible if r['reasons'] not in [['too_close_to_stronger_level'],['nearby_independent_held_boundary']]}
    check(name+':actual_existing_spacing_baseline',set(x.price for x in prior)==exp)
    none,na=spacing.spacing_with_holding_preference(levels,.015,scores,edges=edges,original=original,direct_preference=lambda a,b:None)
    check(name+':declined_callback_preserves_baseline',equivalent(pa,na) and [x.price for x in prior]==[x.price for x in none])
    after,aa=spacing.spacing_with_holding_preference(levels,.015,scores,edges=edges,original=original,
        direct_preference=lambda a,b:helper.prefer_confirmed_turn_group(a,b,rowsby,bs))
    frames[name]=dict(eligible=len(eligible),added=sorted({x.price for x in after}-{x.price for x in prior}),
        removed=sorted({x.price for x in prior}-{x.price for x in after}),
        comparison_records=[r for r in aa if 'confirmed_turn_neighbor_comparison' in r],
        source_scores_unchanged=all(scores[r['price']]==r['strength_score'] for r in records),
        final_postfilters_run=False)

# The actual spacing wrapper must not invoke a direct preference for two
# simultaneous conflicts; the artificial prices here test geometry only.
synthetic=[SimpleNamespace(price=p,bsu_index=i,bsu_time='synthetic') for i,p in enumerate((100.,102.9,101.4))]
scores={100.:3.,102.9:2.,101.4:1.};calls=[]
selected,audit=spacing.spacing_with_holding_preference(synthetic,.015,scores,edges=[],original=original,
    direct_preference=lambda a,b:calls.append((a.price,b.price)) or {'bad':'must_not_be_used'})
check('actual_spacing:multiple_conflicts_callback_not_invoked',calls==[] and [x.price for x in selected]==[100.,102.9])
check('actual_modules_unchanged_during_test',all(sha(Path(p))==h for p,h in initial_hashes.items()))
result=dict(schema='actual_confirmed_turn_neighbor_review_v1',all_checks_passed=all(c['passed'] for c in checks),
    checks=checks,frames=frames,failed=[c['name'] for c in checks if not c['passed']],
    engine_changed_by_reviewer=False,full_pipeline_run=False,
    source_hashes={p.relative_to(ROOT).as_posix():sha(p) for p in sources})
(OUT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps(dict(all_checks_passed=result['all_checks_passed'],checks=len(checks),failed=result['failed'],frames=frames)))
