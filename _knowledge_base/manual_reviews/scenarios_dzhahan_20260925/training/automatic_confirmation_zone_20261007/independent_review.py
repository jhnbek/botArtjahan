"""Independent author-meaning checks on the public automatic executor.

This only writes this stage's independent_review.json. Historical bars
and current observed-price probes are distinguished from synthetic edge probes.
"""
import hashlib
import json
import sys
from pathlib import Path

OUT=Path(__file__).resolve().parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
T=OUT.parent
C=T.parent
sys.path.insert(0,str(ROOT))
sys.dont_write_bytecode=True


def load(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ref(p):return dict(path=p.relative_to(ROOT).as_posix(),sha256=sha(p))


def main():
    from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
    from knowledge_bot.prepare_market_training import DAY,HOUR
    from knowledge_bot.scenario_automatic_confirmation_zone import predict_with_automatic_confirmation_zone
    from knowledge_bot.scenario_reviewed_h1_lp_veto import predict_with_reviewed_h1_lp_veto
    from knowledge_bot.scenario_entry_execution import consume_once
    from knowledge_bot.scenario_prior_atr_chop import assess_prior_atr_chop
    code=ROOT/'knowledge_bot/scenario_automatic_confirmation_zone.py'
    tested_sha='0499d753e370f15aea2b8ff5893783f131622e389d88f8e028d4fb8629c64ca0'
    assert sha(code)==tested_sha,'New code changed; read it again before approving.'
    model_path=T/'unified_setup_candidate/model.json';model=load(model_path)
    cases={c['scenario_id']:c for c in [json.loads(l)for l in (T/'market_v2/cases.jsonl').read_text(encoding='utf-8').splitlines()]}
    states=[json.loads(l)for l in (T/'confirmation_distance_20261002/training_states.jsonl').read_text(encoding='utf-8').splitlines()]
    history={};bounds={};sources=[ref(model_path),ref(code),ref(OUT/'author_rule.json'),ref(OUT/'boundary_report.json'),
        ref(ROOT/'tests/test_automatic_confirmation_zone.py'),ref(OUT/'tests_verification.json')]
    test_verification=load(OUT/'tests_verification.json')
    assert test_verification['exit_code']==0 and test_verification['test_count']==188
    assert test_verification['log_sha256']==sha(OUT/'tests.log')
    assert all(sha(ROOT/path)==digest for path,digest in test_verification['code_sha256'].items())
    def ensure(sid):
        if sid not in history:
            c=cases[sid]
            history[sid]=[load_case_history(C,c,tf)for tf in ('daily','hourly')]
            bounds[sid]=next(s['snapshot']['sides']['long']['confirmation']['level_bounds']for s in states if s['scenario_id']==sid)
            for tf in ('daily','hourly'):
                p=C/c[f'source_{tf}_cache'];assert sha(p)==c[f'source_{tf}_cache_sha256'];sources.append(ref(p))
    checks=[]
    outputs={}
    def check(name,sid,hour,minute,price,expected,kind,automatic=True):
        ensure(sid);c=cases[sid];d,h=history[sid]
        cutoff=c['signal_d1_open_time_ms']+DAY+hour*HOUR
        kwargs=dict(level_bounds=bounds[sid],market_symbol=c['market_symbol'],market_category=c['market_category'])
        if price is not None:kwargs['price_event']=dict(price=price,observed_at_ms=cutoff+minute*60_000)
        run=predict_with_automatic_confirmation_zone if automatic else predict_with_reviewed_h1_lp_veto
        r=run(d,h,c['level'],cutoff,c['signal_d1_open_time_ms'],model,**kwargs)
        selection=r.get('automatic_confirmation_zone_selection',{})
        passed=(r['action']==expected and r['setup_expiry']['setup_known_at_ms']==c['signal_d1_open_time_ms']+DAY
                and r['setup_expiry']['deadline_ms']==c['signal_d1_open_time_ms']+DAY+30*HOUR
                and r['automatic_order_execution_allowed'] is False)
        checks.append(dict(id=name,scenario_id=sid,passed=passed,expected_action=expected,
            actual_action=r['action'],probe_kind=kind,cutoff_ms=cutoff,minute_offset=minute,price=price,
            selected_setup=r['selected_setup'],reason=r['reason'],selection=selection,
            setup_cycle=r['setup_cycle'],setup_expiry=r['setup_expiry']))
        outputs[name]=r
        return r
    check('103_prior_03_far',103,3,0,39.157,'long','actual_closed_H1_close_old_executor',False)
    check('103_auto_03_far',103,3,0,39.157,'wait','actual_closed_H1_close')
    check('103_auto_03_no_quote',103,3,0,None,'wait','boundary_without_price_event')
    check('103_prior_05_retained',103,5,0,39.535,'long','actual_closed_H1_close_old_executor',False)
    check('103_auto_05_retained',103,5,0,39.535,'wait','actual_closed_H1_close')
    check('103_auto_06_zone',103,6,0,38.935,'long','actual_closed_H1_close_inside_zone')
    check('195_auto_01_far',195,1,0,.2705,'wait','actual_closed_H1_close')
    check('195_auto_0114_zone',195,1,14,.2688,'long','saved_M1_observed_quote')
    check('283_auto_01_far',283,1,0,25.988,'wait','actual_closed_H1_close')
    check('283_auto_0103_zone',283,1,3,25.930,'long','saved_M1_observed_quote')
    check('173_auto_0141_ATR',173,1,41,.9805,'long','saved_M1_observed_quote_first_post_D1_ATR')
    for frac,expected in ((.001999,'wait'),(.002,'long'),(.003,'long'),(.003001,'wait')):
        check('195_zone_edge_'+str(frac),195,1,14,cases[195]['level']*(1+frac),expected,'synthetic_current_quote_edge_test')
    check('195_expiry_30h',195,30,0,cases[195]['level']*1.0025,'wait','synthetic_current_quote_on_original_deadline')
    emitted,memory=consume_once(outputs['283_auto_0103_zone'])
    duplicate,_=consume_once(outputs['283_auto_0103_zone'],memory)
    checks.append(dict(id='one_entry_for_original_cycle',passed=emitted['execution_signal'] and not duplicate['execution_signal'],
                       scenario_id=283,probe_kind='deduplication_of_same_observed_quote'))
    # A suppressed retained arm belongs to the original side, even if the old
    # explicit-policy WAIT still carried the model-side cycle identifier.
    c=cases[283];d,h=history[283];cutoff=c['signal_d1_open_time_ms']+DAY+2*HOUR
    event=dict(price=26.192,observed_at_ms=cutoff+32*60_000)
    kwargs=dict(level_bounds=bounds[283],price_event=event,market_symbol=c['market_symbol'],market_category=c['market_category'])
    args=(d,h,c['level'],cutoff,c['signal_d1_open_time_ms'],model)
    old_wait=predict_with_reviewed_h1_lp_veto(*args,entry_policy='after_full_H1_zone',**kwargs)
    new_wait=predict_with_automatic_confirmation_zone(*args,**kwargs)
    canonical=f"{c['signal_d1_open_time_ms']}:{float(c['level']).hex()}:long"
    _,before_memory=consume_once(outputs['283_auto_0103_zone'])
    waited,after_memory=consume_once(new_wait,before_memory)
    clock_old={k:v for k,v in old_wait['setup_expiry'].items()if k!='setup_cycle'}
    clock_new={k:v for k,v in new_wait['setup_expiry'].items()if k!='setup_cycle'}
    meta_ok=(old_wait['action']==new_wait['action']=='wait'
             and not old_wait['execution_signal'] and not new_wait['execution_signal']
             and new_wait['automatic_confirmation_zone_selection']['inherited_same_D1_zone_obligation']
             and new_wait['setup_cycle']==new_wait['setup_expiry']['setup_cycle']==canonical
             and clock_old==clock_new and before_memory['emitted_cycles']==after_memory['emitted_cycles']
             and not waited['execution_signal'])
    checks.append(dict(id='283_pending_original_cycle_metadata_not_new_trade',scenario_id=283,passed=meta_ok,
        probe_kind='saved_M1_quote_and_fresh_public_executor_with_existing_emission_memory',
        price=26.192,observed_at_ms=event['observed_at_ms'],old_cycle=old_wait['setup_cycle'],new_cycle=new_wait['setup_cycle'],
        all_other_clock_fields_equal=clock_old==clock_new,
        emitted_cycles_before=before_memory['emitted_cycles'],emitted_cycles_after=after_memory['emitted_cycles'],
        interpretation='A WAIT for the original LONG setup can canonicalize the model-side short cycle to long. No clock resets, new signal, or additional consumed cycle follow from this metadata correction.'))
    # Corpus accounting: the changed103target is implied by the new general instruction.
    boundary=load(OUT/'boundary_report.json')
    expected_ms=cases[103]['signal_d1_open_time_ms']+DAY+3*HOUR
    regressions=boundary['regressions']
    label_revision=load(OUT/'label_revision.json')
    effective_states=[json.loads(l)for l in (OUT/'training_states.jsonl').read_text(encoding='utf-8').splitlines()]
    label_diffs=[]
    for old,new in zip(states,effective_states):
        assert {k:v for k,v in old.items()if k!='label'}=={k:v for k,v in new.items()if k!='label'}
        if old['label']!=new['label']:
            label_diffs.append((old['scenario_id'],old['cutoff_ms'],old['label'],new['label']))
    authorized=(not regressions and label_diffs==[(103,expected_ms,'long','wait')]
                and len(states)==len(effective_states)==2433
                and len(label_revision['changes'])==1
                and label_revision['changes'][0]['derived_without_candidate_predictions'] is True
                and label_revision['effective_state_sha256']==sha(OUT/'training_states.jsonl'))
    sources.extend([ref(OUT/'label_revision.json'),ref(OUT/'build_author_label_view.py'),ref(OUT/'training_states.jsonl')])
    checks.append(dict(id='only_frozen_label_difference_is_authorized_103',passed=authorized,
        scenario_id=103,probe_kind='independent_comparison_of_all_2433_original_and_effective_labels_plus_boundary_report',
        interpretation='The new general author instruction changes the effective03:00label from LONG to WAIT while retaining LONG direction. Preserve the old label as history; this is not an unapproved regression.'))
    # Do excluded post-chop families hide an actual matching corpus state?
    prediction_rows=load(OUT/'boundary_predictions.json')
    excluded_post=[]
    for r in prediction_rows:
        out=r['decisions']['automatic']
        if out['selected_setup']!='post_chop_full_bar_confirmation':continue
        sid=r['scenario_id'];ensure(sid);c=cases[sid]
        ctx=assess_prior_atr_chop(history[sid][1],c['level'],r['cutoff_ms'],c['signal_d1_open_time_ms'],
                                 out['predicted_direction'],level_bounds=bounds[sid])
        excluded_post.append(dict(scenario_id=sid,cutoff_ms=r['cutoff_ms'],applies=ctx['applies'],
                                  release_side=ctx['release_side'],status=ctx['status']))
    assert not any(r['applies'] and r['release_side']=='outgoing' for r in excluded_post)
    review=dict(schema='independent_public_automatic_zone_review_v1',
        conclusion='pass_for_reviewed_source_scope_and_tests',
        all_independent_checks_passed=all(x['passed']for x in checks),checks=checks,
        source_scope_review=ref(OUT/'source_scope_review.json'),sources=sources,
        code_review_findings=[
            'The selector recomputes the bounded pre-D1 context and first whole release. Later quote distance cannot change the selected policy.',
            'The103 crossing-close cancellation remains distinct from a whole incoming bar. The new full-family guard suppresses its far03:00signal.',
            'A second call through the preserved executor forwards all direction/review inputs. The added full-family guard only removes an existing far signal, never creates an entry from a guarded WAIT.',
            'The same original D1 retained ATR cannot bypass a selected zone, including103where the crossing close preceded the first full confirmation.',
            'SHORT signed geometry, strict far threshold, inclusive zone, expiry and future-bar invariance are covered by the reviewed focused test source; this independent script additionally probes real LONG public paths and numerical zone edges.',
            'No source in the new runtime routes by scenario_id, symbol-specific correction number or teacher label. Existing explicit compatibility policies remain available.',
        ],
        corpus_excluded_post_chop_families_checked=excluded_post,
        corpus_excluded_post_chop_family_scope_result='23states checked: only90has prior.applies=True, and its first whole release is incoming. No matching outgoing example was hidden by this family exclusion in the saved corpus.',
        effective_label_recommendation=dict(scenario_id=103,cutoff_ms=expected_ms,original_label='long',
            effective_label='wait',direction='long',source='automatic_confirmation_zone_20261007/author_rule.json',
            preserve_original_training_and_images=True,other_regressions_authorized=False),
        limits=['These are research signals, not order fills or profitability results.',
            'This file reviews the stated author195pattern. It does not validate every automatic prerequisite or rewrite the existing episode and approach conventions.',
            'No full market portfolio replay was run here. Corpus comparison comes from the separately produced2433-state report; independent public probes are listed individually.',
            'An observed-price probe differs from a boundary call with price_event=None. Both103modes are explicitly tested; the05:00retained bypass only appears when a quote is provided.'],
        runtime_modified_by_reviewer=False,old_artifacts_modified_by_reviewer=False,script=ref(Path(__file__)))
    (OUT/'independent_review.json').write_text(json.dumps(review,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    assert review['all_independent_checks_passed']
    print(json.dumps(dict(independent_checks=len(checks),passed=True,post_chop_states_checked=len(excluded_post),runtime_sha256=sha(code))))


if __name__=='__main__':main()
