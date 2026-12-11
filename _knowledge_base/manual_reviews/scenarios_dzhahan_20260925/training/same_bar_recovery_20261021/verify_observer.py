"""Meaningful causal and arithmetic controls for the proposed pure observer."""
from copy import deepcopy
import hashlib
import importlib.util
import json
from math import isclose
from pathlib import Path
import sys

OUT=Path(__file__).resolve().parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
sys.path.insert(0,str(ROOT))
FILE=OUT/'proposal/recovery_observer.py'
spec=importlib.util.spec_from_file_location('_pure_recovery_controls',FILE)
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

def bar(i,o,h,l,c):return dict(open_time_ms=i*m.DAY,open=o,high=h,low=l,close=c)

def main():
    rows=[bar(0,102,104,100,103),bar(1,103,104,101,103),bar(2,103,104,90,102),
          bar(3,102,106,101,105),bar(4,105,106,103,104)]
    b=dict(price=100.,origin_index=0,kind='L',known_index=0,verification_known_index=1,
        source_closed_count=2,proof_indices=[0],source_field='synthetic_closed_origin_control',
        quality_certificate=dict(fresh_closed_prefix=True,independent_foundation_established=True,
            prefix_last_index=1,types=['closed_ordinary_own_reaction']))
    def observe(boundary=b,bars=rows):return m.observe_recovery(bars,2,'L',90.,10.,[boundary],.5)
    result=observe()[0]
    checks=dict(closed_LP_recovery_detected=result['eligible_for_attribution_review'],
        no_consumer_or_entry_permission=not result['strength_change_authorized'] and not result['ordinary_contact_role_changed'],
        contact_close_available_immediately=observe(b,rows[:3])==observe(),
        detailed_intrabar_path_not_inferred=not result['intrabar_execution_path_known'])
    future=deepcopy(b);future['known_index']=3
    checks['future_proof_refused']=not observe(future)[0]['eligible_for_attribution_review']
    future=deepcopy(b);future['proof_indices'].append(2)
    checks['disputed_contact_cannot_prove_prior_boundary']=not observe(future)[0]['eligible_for_attribution_review']
    future=deepcopy(b);future['quality_certificate']['independent_foundation_established']=False
    checks['mirror_or_flagless_boundary_not_qualified']=not observe(future)[0]['eligible_for_attribution_review']
    future=deepcopy(b);future['kind']='H'
    checks['wrong_origin_side_refused']=not observe(future)[0]['eligible_for_attribution_review']
    changed=deepcopy(rows);changed[1]['low']=99.
    checks['preceding_crossing_prevents_LP']=observe(b,changed)==[]
    changed=deepcopy(rows);changed[2]['close']=99.
    checks['no_recovery_without_own_side_close']=observe(b,changed)==[]
    changed=deepcopy(rows);changed[2]['low']=99.98
    checks['piercing_below_003_percent_is_luft']=observe(b,changed)==[]
    changed=deepcopy(rows);changed[3]['close']=1.;changed[4]['close']=1e7
    checks['future_close_changes_do_not_change_closed_observation']=observe(b,changed)==observe()
    partition=m.partition_after_recovery(rows,2,4,'L',90.,10.,result,{3:1.})
    checks['no_double_deduction']=isclose(partition['total_new_exclusion'],2.)
    checks['initial_recovery_preserved']=partition['steps'][0]['recovery_excluded_positive_gain']==0.
    checks['negative_step_retained']=partition['steps'][-1]['recovery_excluded_positive_gain']==0.
    checks['remaining_distance_and_path_exact']=isclose(partition['adjusted_displacement'],11.) and isclose(partition['adjusted_path'],13.)
    checks['diagnostic_not_automatic_strength_change']=not partition['strength_change_authorized']
    reflected=[bar(i,300-r['open'],300-r['low'],300-r['high'],300-r['close']) for i,r in enumerate(rows)]
    rb=deepcopy(b);rb.update(price=200.,kind='H')
    mirrored=m.observe_recovery(reflected,2,'H',210.,10.,[rb],.5)[0]
    mp=m.partition_after_recovery(reflected,2,4,'H',210.,10.,mirrored,{3:1.})
    checks['short_mirror_geometry']=mirrored['eligible_for_attribution_review']
    checks['short_mirror_arithmetic']=mp['adjusted_displacement']==partition['adjusted_displacement'] and mp['steps']==partition['steps']
    stopped=m.partition_after_recovery(rows,2,2,'L',90.,10.,result)
    checks['contact_bar_alone_keeps_its_full_recovery']=not stopped['applied'] and stopped['adjusted_displacement']==12.
    invalid=[]
    for excluded in ({1:1.},{3:4.},{4:1.}):
        try:m.partition_after_recovery(rows,2,4,'L',90.,10.,result,excluded)
        except ValueError:invalid.append(True)
    checks['invalid_prior_gain_rejected']=len(invalid)==3
    sources=[Path(__file__),FILE,ROOT/'knowledge_bot/scenario_author_piercing.py']
    report=dict(checks=checks,all_checks_passed=all(checks.values()),
        source_hashes={p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in sources},
        tests_are_synthetic_causal_controls_not_author_labels=True,production_promoted=False)
    (OUT/'observer_checks.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(dict(passed=report['all_checks_passed'],checks=len(checks),failed=[k for k,v in checks.items() if not v]))
    assert report['all_checks_passed']

if __name__=='__main__':main()
