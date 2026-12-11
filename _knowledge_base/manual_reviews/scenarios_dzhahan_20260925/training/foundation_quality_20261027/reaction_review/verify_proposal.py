"""Closed-clock and identity guards for the read-only termination proposal."""
from copy import deepcopy
import hashlib
import importlib
import importlib.util
import json
from pathlib import Path
import sys
from types import SimpleNamespace
from analyze import T,ROOT,OUT,BASE
sys.dont_write_bytecode=True
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    sys.path[:0]=[str(ROOT),str(T/'level_chop_context_20261014'),str(T/'level_causal_lineage_20261014')]
    name='_termination_proposal_guard'
    spec=importlib.util.spec_from_file_location(name,BASE/'candidate/__init__.py',submodule_search_locations=[str(BASE/'candidate')])
    m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m)
    spec=importlib.util.spec_from_file_location(name+'.engine._proposal',OUT/'termination_proposal.py')
    p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
    inputs=json.loads((T/'author_71805_mirror_20261023/mirror_experiment/inputs.json').read_text(encoding='utf-8-sig'))
    bars=[SimpleNamespace(**b) for b in inputs['bars']]
    diag=json.loads((OUT/'diagnostic.json').read_text(encoding='utf-8-sig'))
    profile=json.loads((T/'limit_group_quality_20261023/contact_62810/evidence.json').read_text(encoding='utf-8-sig'))['local_probe']['scoped_current_profile']
    event=next(e for e in profile['events'] if e['index']==511 and e['role']=='chop')
    checks={}
    def witness(change=None,bs=None):
        e=deepcopy(event)
        if change:change(e)
        return p.prior_closed_own_lp_witnesses(bars if bs is None else bs,62810.,[e])
    w=witness();checks['actual_Aug16_prefix_LP_proved']=len(w)==1 and w[0]['prior_role_known_index']==511 and w[0]['current_role_known_index']==512
    checks['current_chop_not_known_on_Aug16_no_future_use']=not witness(bs=bars[:512])
    checks['current_chop_known_at_Aug17_close']=bool(witness(bs=bars[:513]))
    checks['foreign_primary_owner_rejected']=not witness(lambda e:e.update(origin_price=63232.7))
    checks['null_primary_cannot_shadow_foreign_protected_owner']=not witness(lambda e:e.update(origin_price=None,protected_origin_price=63232.7))
    checks['wrong_OHLC_identity_rejected']=not witness(lambda e:e.update(price=e['price']+1))
    checks['malformed_current_clock_rejected']=not witness(lambda e:e.update(known_at_ms=1))
    checks['boolean_index_rejected']=not witness(lambda e:e.update(index=True))
    checks['not_single_first_chop_bar_rejected']=not witness(lambda e:e.update(indices=[511,512]))
    checks['actual_LP_role_not_relabelled']=not witness(lambda e:e.update(role='false_breakout'))
    checks['future_current_chop_index_rejected']=not witness(lambda e:e.update(known_index=len(bars)))
    body=deepcopy(bars);body[511].close=62809.
    checks['body_cross_pending_LP2_not_single_LP']=not witness(bs=body)
    opened=deepcopy(bars);opened[511].open=62809.
    checks['opening_wrong_side_not_single_LP']=not witness(bs=opened)
    reflection=[SimpleNamespace(**{**vars(b),'open':2*62810-b.open,'close':2*62810-b.close,'high':2*62810-b.low,'low':2*62810-b.high}) for b in bars]
    reflected=deepcopy(event);reflected.update(kind='H',price=reflection[511].high)
    checks['H_L_reflected_geometry_symmetric']=bool(p.prior_closed_own_lp_witnesses(reflection,62810.,[reflected]))
    def stop(patterns=[{509}],contact=508,scan=511,context=None,known=[509],witnesses=None):
        return p.prior_entry_termination_at(w if witnesses is None else witnesses,patterns,contact,scan,context,pattern_known_indices=known)
    checks['prior_single_LP_then_historical_LP_terminates']=stop() is not None
    checks['single_historical_LP_alone_does_not_terminate']=stop(patterns=[],known=[]) is None
    checks['before_historical_LP_no_termination']=stop(scan=510) is None
    checks['new_ordinary_contact_after_historical_LP_allowed']=stop(contact=512,scan=514) is None
    checks['clean_hold_exception_already_known_preserved']=stop(context={'basis':'clean_hold','known_index':511}) is None
    checks['future_clean_hold_not_backdated']=stop(context={'basis':'clean_hold','known_index':512}) is not None
    checks['future_LP2_proof_not_used']=stop(patterns=[{510,511}],known=[512]) is None
    checks['LP2_at_its_actual_known_close_available']=stop(patterns=[{509,510}],known=[510]) is not None
    checks['missing_pattern_clock_fails_closed']=stop(known=[None]) is None
    checks['mismatched_pattern_clock_shape_fails_closed']=stop(known=[]) is None
    checks['later_current_LP_cannot_invent_prior_terminal_decision']=stop(patterns=[{513}],known=[513],scan=514) is None
    older=deepcopy(w[0]);older.update(index=510,prior_role_known_index=510,current_role_known_index=511)
    checks['two_erased_historical_roles_without_simultaneous_current_proof_insufficient']=stop(patterns=[],known=[],witnesses=[older,w[0]]) is None
    checks['duplicate_same_physical_pattern_not_double_counted']=stop(patterns=[{511}],known=[511]) is None
    checks['historical_witness_required_not_global_existing_gate_override']=stop(witnesses=[]) is None
    checks['physical_end_before_termination_unchanged']=stop(scan=501) is None
    before=deepcopy((bars,event,w));stop();witness()
    checks['helper_inputs_immutable']=before==(bars,event,w)
    checks['all31_active_native_episode_controls_exact']=sum(x['fixture']=='active_native_profile' for x in diag['examples'])==31 and all(x['before']==x['after'] for x in diag['examples'] if x['fixture']=='active_native_profile')
    checks['all41_closed_detector_proof_controls_match']=diag['checks']['native_single_bar_conditions_match_closed_prefix_detector_for_all41_fixtures']
    report=dict(all_checks_passed=all(checks.values()),checks=checks,source_hashes={str(pth.relative_to(ROOT)).replace('\\','/'):sha(pth) for pth in [OUT/'termination_proposal.py',OUT/'diagnostic.json',Path(__file__),T/'author_71805_mirror_20261023/mirror_experiment/inputs.json',T/'limit_group_quality_20261023/contact_62810/evidence.json']})
    (OUT/'guard_report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'all_checks_passed':report['all_checks_passed'],'checks':len(checks),'failed':[k for k,v in checks.items() if not v],'helper_sha':sha(OUT/'termination_proposal.py')},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
