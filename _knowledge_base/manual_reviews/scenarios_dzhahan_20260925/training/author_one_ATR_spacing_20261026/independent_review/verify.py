"""Cheap independent tests of unchanged selected-level ATR postfilter."""
from pathlib import Path
from types import SimpleNamespace
from copy import deepcopy
import hashlib
import importlib.util
import json
import math
import sys

sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent
T=OUT.parent.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE=T/'limit_group_quality_20261023'
hashes={};checks=[]
def bind(p):hashes[p.relative_to(ROOT).as_posix()]=hashlib.sha256(p.read_bytes()).hexdigest();return p
def read(p):return json.loads(bind(p).read_text(encoding='utf-8-sig'))
def check(name,value,details=None):checks.append(dict(name=name,passed=bool(value),details=details))
module_path=bind(BASE/'candidate/engine/neighbor_spacing.py')
spec=importlib.util.spec_from_file_location('_peer_one_ATR',module_path)
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
DAY=86400000
bars=[SimpleNamespace(open_time=i*DAY) for i in range(3)]
def run(prices,scores,atr=10.,kinds=None):
    kinds=kinds or ['L']*len(prices)
    selected=[SimpleNamespace(price=p,bsu_index=i,bsu_time=str(i),kind=kinds[i]) for i,p in enumerate(prices)]
    records={p:dict(price=p,decision='kept',reasons=[],strength_score=scores[i]) for i,p in enumerate(prices)}
    before=deepcopy(selected)
    result=module.prune_nearby_selected_levels(bars,selected,records,atr)
    return [x.price for x in result],records,selected==before

for kinds in [['L','L'],['H','H'],['H','L'],['L','H']]:
    suffix='_'.join(kinds)
    kept,records,unchanged=run([100.,109.],[2.,1.],kinds=kinds)
    check('weaker_above_stronger_'+suffix,kept==[100.] and records[109.]['decision']=='rejected' and unchanged)
    kept,records,unchanged=run([100.,109.],[1.,2.],kinds=kinds)
    check('weaker_below_stronger_'+suffix,kept==[109.] and records[100.]['decision']=='rejected' and unchanged)
    kept,records,_=run([109.,100.],[1.,2.],kinds=kinds)
    check('input_order_does_not_change_winner_'+suffix,kept==[100.])

for name,gap,expected in [('clearly_below',9.999,[100.]),('equal',10.,[100.,110.]),('above',10.001,[100.,110.001])]:
    kept,records,_=run([100.,100.+gap],[2.,1.])
    check('one_ATR_boundary_'+name,kept==expected,dict(gap=gap,ATR=10.,kept=kept))
kept,records,_=run([100.,109.],[2.,2.])
check('equal_scores_are_not_deleted',kept==[100.,109.])
kept,records,_=run([100.,109.],[2.,2.+1e-12])
check('strictly_greater_score_even_small_difference_wins',kept==[109.])
kept,records,_=run([100.,109.],[2.,1.])
check('scores_not_modified',records[100.]['strength_score']==2. and records[109.]['strength_score']==1.)
check('correct_rejection_provenance',records[109.]['reasons']==['nearby_stronger_level_within_snapshot_author_ATR']
      and records[109.]['stronger_price']==100. and records[109.]['neighbor_ATR_postfilter']['author_ATR']==10.)
check('ATR_clock_excludes_subject_but_score_waits_last_close',records[109.]['neighbor_ATR_postfilter']['ATR_known_at_ms']==2*DAY
      and records[109.]['neighbor_ATR_postfilter']['ATR_latest_input_index']==1
      and records[109.]['neighbor_ATR_postfilter']['evidence_available_after_last_bar_close_ms']==3*DAY)
kept,_,_=run([118.,109.,100.],[1.,2.,3.])
check('removed_middle_level_cannot_suppress_other_survivor',kept==[118.,100.])
kept,records,_=run([100.,109.],[2.,1.],atr=None)
check('unknown_warmup_ATR_preserves_selection',kept==[100.,109.] and all('neighbor_ATR_postfilter' not in x for x in records.values()))
for name,value in [('zero',0.),('negative',-1.),('nan',float('nan')),('infinite',float('inf'))]:
    try:run([100.,109.],[2.,1.],atr=value);passed=False
    except ValueError:passed=True
    check('invalid_ATR_'+name+'_refused',passed)
selected=[SimpleNamespace(price=109.,bsu_index=0,bsu_time='0')]
records={100.:dict(decision='rejected',strength_score=100.),109.:dict(decision='kept',strength_score=1.,reasons=[])}
kept=module.prune_nearby_selected_levels(bars,selected,records,10.)
check('previous_rejected_level_not_revived_or_used_as_winner',[x.price for x in kept]==[109.] and records[100.]['decision']=='rejected')

# Preserve, expose and quantify the existing numerical equality tolerance.
# This is machine comparison behavior, not a newly author-issued second band.
almost_one=10.-5e-12
kept,records,_=run([100.,100.+almost_one],[2.,1.])
actual_gap=(100.+almost_one)-100.
check('near_boundary_machine_equality_band_explicitly_observed',actual_gap<10.
      and math.isclose(actual_gap,10.,rel_tol=1e-12,abs_tol=0.) and len(kept)==2,
      dict(actual_gap=actual_gap,ratio=actual_gap/10.,kept=kept))
kept,_,_=run([100.,110.-2e-11],[2.,1.])
check('below_boundary_outside_equality_band_removed',kept==[100.])

snapshot=read(BASE/'result/snapshot.json')
working=read(BASE/'result/working_selection.json')
raw=read(BASE/'result/preselection.json')
weaker=next(x for x in snapshot['selection_audit'] if x['price']==59081.4)
stronger=next(x for x in snapshot['selection_audit'] if x['price']==58042.6)
audit=weaker['neighbor_ATR_postfilter']
check('actual59081_rejected_by_one_ATR_rule',weaker['decision']=='rejected' and weaker['reasons']==['nearby_stronger_level_within_snapshot_author_ATR'])
check('actual58042_retained_and_strictly_stronger',stronger['decision']=='kept' and stronger['strength_score']>weaker['strength_score'])
check('actual_gap_less_than_same_snapshot_ATR',abs(59081.4-58042.6)<audit['author_ATR']
      and abs(audit['gap_ATR']-0.7579273008507391)<1e-14)
check('actual_working_membership',59081.4 not in [x['price'] for x in working['selection']]
      and 58042.6 in [x['price'] for x in working['selection']] and working['selection_count']==20)
check('historical_limit_not_deleted_from_raw',any(x['price']==59081.4 for x in raw) and len(raw)==687)
check('actual_ATR_and_scale_unchanged',audit['author_ATR']==1370.5799999999958
      and audit['scale']==snapshot['scale']=='author_prior_closed_D1_ATR5')
for name in ['engine/neighbor_spacing.py','engine/level_structure.py','author_scale.py']:
    a=bind(BASE/'candidate'/name);b=bind(T/'foundation_roles_resume_20261023/candidate_clock'/name)
    check('unchanged_from_prior_baseline_'+name,hashlib.sha256(a.read_bytes()).digest()==hashlib.sha256(b.read_bytes()).digest())
selection=bind(BASE/'candidate/engine/level_selection.py').read_text(encoding='utf-8')
check('native_call_uses_existing_ATR_last_value','prune_nearby_selected_levels(bars,selected,records,atrs[-1] if atrs else None)' in selection)
check('this_filter_does_not_use_3_5percent','3.5' not in module_path.read_text(encoding='utf-8'))
bind(Path(__file__))
check('all_bound_inputs_unchanged',all(hashlib.sha256((ROOT/k).read_bytes()).hexdigest()==v for k,v in hashes.items()))
result=dict(schema='independent_existing_one_ATR_postfilter_controls_v1',all_checks_passed=all(x['passed'] for x in checks),
    checks=checks,source_hashes=hashes,actual_current_weaker_audit=weaker,
    actual_stronger_summary={k:stronger[k] for k in ['price','decision','strength_score']},
    numerical_boundary_caveat=dict(operator='gap<ATR and not math.isclose(gap,ATR,rel_tol=1e-12,abs_tol=0)',
        exactly_one_ATR_removed=False,ordinary_below_one_ATR_removed=True,
        microscopic_below_one_ATR_treated_as_equal=True,author_defined_extra_band=False,
        actual59081_affected=False),
    no_full_OHLC_or_training_run=True,no_engine_or_old_state_edits=True)
(OUT/'verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(dict(all_checks_passed=result['all_checks_passed'],checks=len(checks),failures=[x for x in checks if not x['passed']]),ensure_ascii=False))
