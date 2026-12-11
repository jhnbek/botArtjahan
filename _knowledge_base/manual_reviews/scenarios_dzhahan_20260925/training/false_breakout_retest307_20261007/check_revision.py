"""Independent frozen-corpus and observed-M1 replay of one reviewed H1 veto."""
from collections import Counter
from copy import deepcopy
from datetime import datetime, timezone
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'knowledge_bot').is_dir())
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
T = OUT.parent
PREVIOUS = T / 'early_entry260_and_chart307_20261007'
OLD = T / 'direction_entry_260_307_20261007'
spec = importlib.util.spec_from_file_location('previous_replay_helpers', PREVIOUS / 'check_260_revision.py')
p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)
from knowledge_bot.scenario_reviewed_h1_lp_veto import (
    apply_reviewed_h1_lp_veto, predict_with_reviewed_h1_lp_veto)
from knowledge_bot.scenario_hourly_atr import closed_hourly_atr


def write(name, value):
    (OUT/name).write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n', encoding='utf-8')


def main():
    sources = {}
    def record(path):
        path = Path(path).resolve()
        sources[path.relative_to(ROOT).as_posix()] = p.digest(path)
        return path
    def read(path):
        return json.loads(record(path).read_text(encoding='utf-8'))
    checkpoint = read(OUT/'source_checkpoint/TRAINING_STATE.json')
    for name, expected in checkpoint['artifacts_sha256'].items():
        path = (OUT/'source_checkpoint'/name if name in ('NEXT_MODEL_TASKS.json', 'TRAINING_HANDOFF.md')
                and (OUT/'source_checkpoint'/name).is_file() else T/name)
        assert p.digest(path) == expected, name
    for name, expected in checkpoint['latest_continuation_code_sha256'].items():
        assert p.digest(ROOT/name) == expected, name
    code_start = {path.relative_to(ROOT).as_posix():p.digest(path)
                  for path in (ROOT/'knowledge_bot').glob('*.py')}
    pinned = {'knowledge_bot/scenario_reviewed_h1_lp_veto.py':
              'c8387de35c4935132109dfd63023d3bdbdffcdd4f000d8b8cea5ecd717943bcd',
              'tests/test_reviewed_h1_lp_veto.py':
              '4e503aad5b77e4a246adf8bf46f5e9a02078d8adfee8024fce7f5df8cdfcb557'}
    assert all(p.digest(ROOT/name)==sha for name,sha in pinned.items())
    model = read(T/'unified_setup_candidate/model.json')
    assert p.digest(T/'unified_setup_candidate/model.json') == '519fe364caf607d4803540511b3f7afced20e41d925aeeb10cc3e16dc32013bd'
    state_path = record(T/'confirmation_distance_20261002/training_states.jsonl')
    states = [json.loads(line) for line in state_path.read_bytes().splitlines()]
    case_list, _, provenance = p.load_prepared_cases(p.COLLECTION)
    cases = {c['scenario_id']:c for c in case_list}
    record(T/'market_v2/cases.jsonl'); record(T/'market_v2/preparation_report.json')
    for group in ('source_sha256', 'review_sources_sha256'):
        for relative, expected in provenance[group].items():
            assert p.digest(record(p.COLLECTION/relative)) == expected
    assert len(states)==2433 and len(cases)==404
    saved = {(r['scenario_id'],r['cutoff_ms']):r['candidate']
             for r in read(PREVIOUS/'boundary_predictions.json')}
    reviews = {key:read(T/name) for key,name in {
        'intraday_accumulation_review':'direction_accumulation_reviews_20261002/review_inputs.json',
        'direction_prerequisite_review':'direction_false_breakout_262_20261005/direction_review_inputs.json',
        'no_reaction_review':'no_reaction_264_20261006/review_inputs.json'}.items()}
    reverse = read(OLD/'review_inputs.json')
    veto = read(OUT/'review_inputs.json')
    assert set(veto)=={'307'}
    review_verification = read(OUT/'review_inputs_verification.json')
    assert p.digest(OUT/'review_inputs.json') == review_verification['review_inputs_sha256']
    for relative, expected in review_verification['source_sha256'].items():
        assert p.digest(record(ROOT/relative)) == expected
    for review in [*reverse.values(), *veto.values()]:
        path = record(ROOT/review['source_ref'])
        assert p.digest(path)==review['source_sha256']
        for relative, expected in read(path).get('source_sha256', {}).items():
            assert p.digest(record(ROOT/relative))==expected
    policies = {int(k):v for k,v in read(T/'confirmation_distance_20261002/report.json')['explicit_policies'].items()}
    histories, ledgers, counts, bounds = {}, {}, {}, {}
    parity = []
    def context(sid):
        c=cases[sid]
        return {**{key:value.get(str(sid)) for key,value in reviews.items()},
                'market_symbol':c['market_symbol'], 'market_category':c['market_category']}
    def ensure(sid, snapshot=None):
        if sid in histories:
            return
        c=cases[sid]
        histories[sid]={tf:p.load_case_history(p.COLLECTION,c,tf) for tf in ('daily','hourly')}
        for tf in ('daily','hourly'):
            assert p.digest(record(p.COLLECTION/c[f'source_{tf}_cache']))==c[f'source_{tf}_cache_sha256']
        if snapshot is None:
            snapshot=next(s['snapshot'] for s in states if s['scenario_id']==sid)
        bounds[sid]=snapshot['sides']['long']['confirmation']['level_bounds']
        ledgers[sid]=p.build_daily_prerequisite_ledger(histories[sid]['daily'],c['level'],
            c['signal_d1_open_time_ms']+p.DAY,c['signal_d1_open_time_ms'],**context(sid))
        counts[sid]=p.count_prerequisites(ledgers[sid]['facts'],ledgers[sid]['context_known_at_ms'])
    def previous_fast(sid,cutoff,event,features,snapshot):
        c,h=cases[sid],histories[sid]
        common=(h['hourly'],c['level'],cutoff,c['signal_d1_open_time_ms'])
        kwargs=dict(level_bounds=bounds[sid],price_event=event)
        base=p.execution_from_inputs(h['daily'],*common,model,features,snapshot,**kwargs)
        base=p.apply_prior_atr_chop(base,*common,**kwargs)
        base=p.apply_entry_revision(base,*common,**kwargs)
        base=p.apply_confirmation_zone_policy(base,*common,entry_policy=policies.get(sid,'at_confirmation'),**kwargs)
        base=p.apply_pre_daily_reclaim(base,*common,**kwargs)
        ledger={**ledgers[sid],'cutoff_ms':cutoff}
        base=p.apply_daily_tie_confirmation(base,ledger,counts[sid],*common,level_bounds=bounds[sid])
        base=p.apply_reviewed_no_reaction_breakout(base,ledger,counts[sid],*common,**kwargs)
        base={**base,'daily_prerequisite_ledger':ledger,'majority_registry_complete':False,'candidate_promoted':False}
        base=p.apply_retained_chop_breakout(base,h['daily'],*common,entry_policy=policies.get(sid,'at_confirmation'),**kwargs)
        base=p.apply_reviewed_reverse_lp_atr(base,h['daily'],*common,entry_policy=policies.get(sid,'at_confirmation'),
            reverse_lp_atr_review=reverse.get(str(sid)),market_symbol=c['market_symbol'],market_category=c['market_category'],**kwargs)
        return p.apply_full_h1_zone_tie(base,h['daily'],*common,**kwargs)
    def apply(base,sid,cutoff,event,review=None):
        c,h=cases[sid],histories[sid]
        return apply_reviewed_h1_lp_veto(base,h['daily'],h['hourly'],c['level'],cutoff,
            c['signal_d1_open_time_ms'],h1_false_breakout_review=veto.get(str(sid)) if review is None else review,
            level_bounds=bounds[sid],price_event=event,market_symbol=c['market_symbol'],market_category=c['market_category'])
    def public(sid,cutoff,event,with_veto=True,history=None):
        c,h=cases[sid],histories[sid] if history is None else history
        kwargs=dict(entry_policy=policies.get(sid,'at_confirmation'),level_bounds=bounds[sid],price_event=event,
            reverse_lp_atr_review=reverse.get(str(sid)),**context(sid))
        fn=p.predict_with_full_h1_zone_tie
        if with_veto:
            fn=predict_with_reviewed_h1_lp_veto
            kwargs['h1_false_breakout_review']=veto.get(str(sid))
        return fn(h['daily'],h['hourly'],c['level'],cutoff,c['signal_d1_open_time_ms'],model,**kwargs)
    def compare_public(sid,cutoff,event,old,new,kind):
        assert public(sid,cutoff,event,False)==old,(sid,cutoff,'previous public mismatch')
        assert public(sid,cutoff,event)==new,(sid,cutoff,'candidate public mismatch')
        parity.append(dict(scenario_id=sid,cutoff_ms=cutoff,observed_at_ms=event['observed_at_ms'],kind=kind,exact_previous_and_candidate_parity=True))

    rows, changes, unlabelled, failures=[],[],[],[]
    summary={split:Counter() for split in ('train','validation','test')}
    focus=(95,129,143,145,159,173,181,185,195,260,264,283,307,311,312,323)
    for index,state in enumerate(sorted(states,key=lambda s:(s['scenario_id'],s['cutoff_ms']))):
        sid,cutoff=state['scenario_id'],state['cutoff_ms'];ensure(sid,state['snapshot'])
        event=dict(price=state['snapshot']['last_closed_price'],observed_at_ms=cutoff)
        old=previous_fast(sid,cutoff,event,state['features'],state['snapshot'])
        assert p.describe(old)==saved[sid,cutoff],(sid,cutoff,'frozen current baseline mismatch')
        new=apply(old,sid,cutoff,event)
        assert new['setup_expiry']==old['setup_expiry']
        row=dict(scenario_id=sid,split=state['split'],cutoff_ms=cutoff,utc=p.utc(cutoff),label=state['label'],
            previous=p.describe(old),candidate=p.describe(new),veto=new.get('reviewed_H1_LP_direction_veto'))
        rows.append(row); changed=old!=new
        if changed:
            changes.append(row)
            if state['label']=='unlabelled':unlabelled.append(row)
        if changed or sid in focus:compare_public(sid,cutoff,event,old,new,'frozen_boundary')
        counter=summary[state['split']];counter['states']+=1;label=state['label']
        if label in ('long','short'):
            counter['positive_labels']+=1;counter['previous_correct']+=old['action']==label;counter['candidate_correct']+=new['action']==label
            if (old['action']==label and new['action']!=label) or new['action'] not in ('wait',label):failures.append(row)
        elif label=='wait':
            counter['verified_waits']+=1
            if new['execution_signal']:failures.append(row)
        else:counter['unlabelled_not_scored']+=1
        if (index+1)%400==0:print(f'Boundary {index+1}/2433',flush=True)
    write('boundary_predictions.json',rows)
    write('boundary_report.json',dict(state_count=len(states),scenario_count=len(cases),summary=summary,
        changes=changes,unlabelled_changes_not_scored=unlabelled,lost_wrong_or_premature=failures,
        regression_acceptance_passed=not failures,prepared_labels_changed=False,weights_fitted=False,
        explicit307_review_is_supervision_not_blind_test=True,author_rejected_intrahour_signal_audited_separately=True))
    assert not failures,'boundary regression'

    minute_results=[]
    expected_first={307:1745128860000,260:1745128860000,185:1773631320000}
    for sid in (307,260,185):
        ensure(sid);c,h=cases[sid],histories[sid]
        path=record(OLD/f'minutes/{sid}.json');source=p.verify_minutes(path,c,h['hourly']);record(Path(source['cache_path']))
        events=[]
        for b in source['bars']:
            events.extend([(b['open_time_ms'],1,'historical_M1_open',b['open']),
                           (b['close_time_ms'],0,'historical_M1_close',b['close'])])
        events.sort();assert len(events)=={307:1080,260:1200,185:600}[sid]
        previous=next(b['close'] for b in h['hourly'] if b['close_time_ms']==source['start_ms'])
        cache={};memory_old=memory_new=None;emitted_old=[];emitted_new=[];observations=[];changed_rows=[]
        for at,_,kind,price in events:
            cutoff=at//p.HOUR*p.HOUR;event=dict(price=price,previous_price=previous,observed_at_ms=at)
            if cutoff not in cache:cache[cutoff]=p.build_inputs(h['daily'],h['hourly'],c['level'],cutoff,
                c['signal_d1_open_time_ms'],level_bounds=bounds[sid])
            old=previous_fast(sid,cutoff,event,*cache[cutoff]);new=apply(old,sid,cutoff,event)
            old_final,memory_old=p.consume_once(old,memory_old);new_final,memory_new=p.consume_once(new,memory_new)
            assert new['setup_expiry']==old['setup_expiry'] and new['setup_cycle']==old['setup_cycle']
            row=dict(observed_at_ms=at,utc=p.utc(at),quote_kind=kind,price=price,previous_price=previous,
                previous=p.describe(old),candidate=p.describe(new),previous_consumed_action=old_final['action'],
                candidate_consumed_action=new_final['action'],candidate_duplicate_suppressed=new_final['duplicate_signal_suppressed'],
                reviewed_veto_applied=(new.get('reviewed_H1_LP_direction_veto') or {}).get('applied',False))
            observations.append(row)
            if old!=new:changed_rows.append(row)
            if old_final['execution_signal']:emitted_old.append(row)
            if new_final['execution_signal']:emitted_new.append(row)
            if old!=new or at==cutoff or old_final['execution_signal'] or new_final['execution_signal']:
                compare_public(sid,cutoff,event,old,new,kind)
            previous=price
            if kind=='historical_M1_close' and at%p.HOUR==0:print(f'M1 {sid} '+p.utc(at),flush=True)
        assert emitted_new and emitted_new[0]['observed_at_ms']==expected_first[sid] and emitted_new[0]['candidate']['action']=='long'
        if sid==307:
            assert emitted_old[0]['observed_at_ms']==1745119800000 and emitted_old[0]['previous']['action']=='short'
            assert not any(r['candidate']['action']=='short' for r in observations)
            assert all(r['previous']['action']=='short' and r['candidate']['action']=='wait' and r['reviewed_veto_applied'] for r in changed_rows)
        else:assert not changed_rows
        minute_results.append(dict(scenario_id=sid,bars=len(source['bars']),observations=len(observations),
            data_start_utc=p.utc(source['start_ms']),data_end_utc=p.utc(source['end_ms_exclusive']),
            per_side_consumed_events_previous=emitted_old,per_side_consumed_events_candidate=emitted_new,
            first_signal_per_original_D1_level_candidate=emitted_new[:1],changed_observations=changed_rows,
            observations_replay=observations,source_sha256=p.digest(path),H1_aggregate_verified=True,
            opens_and_closes_only=True,intraminute_extremes_used=False,exact_tick_time_or_exchange_fill_verified=False,
            prior_260_00_to05_minutes_not_in_window=sid==260))
    write('minute_replay.json',dict(cases=minute_results,prepared_labels_changed=False,weights_fitted=False,
        observed_307_rejection_is_new_explicit_supervision_not_blind_test=True,
        no_general_wick_threshold_or_universal_retest_detector=True,
        consumption_convention='Per-side consume_once events shown separately from one-first-signal per original D1/level.'))

    checks=[]
    sid=307;c,h=cases[sid],histories[sid];cutoff=c['signal_d1_open_time_ms']+p.DAY+3*p.HOUR
    event=dict(price=297.87,observed_at_ms=1745119800000)
    expected=public(sid,cutoff,event);assert expected['action']=='wait'
    poisoned=deepcopy(h)
    for bars in poisoned.values():
        for b in bars:
            if b['close_time_ms']>cutoff:b.update(open=float('nan'),high=-1,low=999999,close=float('nan'))
    assert public(sid,cutoff,event,history=poisoned)==expected
    prefix={tf:[b for b in bars if b['close_time_ms']<=cutoff] for tf,bars in h.items()}
    assert public(sid,cutoff,event,history=prefix)==expected
    checks.append(dict(check='actual307_veto_prefix_and_poisoned_future_D1_H1',passed=True,cutoff_ms=cutoff))
    pending=deepcopy(veto['307']);pending['hourly_bars'][-1].update(open=float('nan'),high=-1,low=999999,close=float('nan'))
    earlier=cutoff-p.HOUR;earlier_event=dict(price=297.87,observed_at_ms=earlier+1000);old=public(307,earlier,earlier_event,False)
    assert apply(old,307,earlier,earlier_event,review=pending)==old
    checks.append(dict(check='future_review_OHLC_cannot_change_pre_known_public_output',passed=True))
    for key,value in (('market_symbol','WRONG'),('level',c['level']+1),('source_sha256','wrong'),('explicit_author_supervision',1)):
        bad_review=deepcopy(veto['307']);bad_review[key]=value
        try:apply(public(307,cutoff,event,False),307,cutoff,event,review=bad_review)
        except ValueError:pass
        else:raise AssertionError(('invalid_review_accepted',key))
        checks.append(dict(check='review_identity_or_source_validation',field=key,passed=True))
    bad_sha=deepcopy(veto['307']);bad_sha['source_sha256']='0'*64
    assert p.digest(ROOT/bad_sha['source_ref'])!=bad_sha['source_sha256']
    checks.append(dict(check='caller_source_bytes_check_rejects_valid_format_but_wrong_SHA',passed=True,
        runtime_only_checks_SHA_format_and_caller_verifies_bytes=True))
    later=cutoff+4*p.HOUR;future=public(307,later,dict(price=305.57,observed_at_ms=later),False)
    try:apply(future,307,cutoff,event)
    except ValueError:pass
    else:raise AssertionError('future_base_accepted')
    checks.append(dict(check='future_public_base_cannot_be_reused_for_earlier_event',passed=True))
    for sid,hour,sign in ((181,10,-1),(181,11,-1),(173,1,1),(195,1,1),(312,1,-1)):
        ensure(sid);c,h=cases[sid],histories[sid];at=c['signal_d1_open_time_ms']+p.DAY+hour*p.HOUR
        price=c['level']+sign*closed_hourly_atr(h['hourly'],at)['value'];event=dict(price=price,observed_at_ms=at+1000)
        old=public(sid,at,event,False);new=public(sid,at,event)
        assert old==new
        checks.append(dict(check='unrelated_observed_ATR_family_preserved',scenario_id=sid,hour=hour,
            action=new['action'],passed=True,quote_is_synthetic_threshold_probe=True))
    write('focused_checks.json',checks)
    write('public_executor_parity.json',parity)

    tests=['tests.test_reviewed_h1_lp_veto','tests.test_full_h1_zone_tie',
           'tests.test_reviewed_reverse_lp_atr','tests.test_retained_chop_breakout']
    test_result=subprocess.run([sys.executable,'-B','-m','unittest','-v',*tests],cwd=ROOT,
        text=True,capture_output=True,encoding='utf-8',errors='replace')
    write('tests_verification.json',dict(command=[sys.executable,'-B','-m','unittest','-v',*tests],
        exit_code=test_result.returncode,stdout=test_result.stdout,stderr=test_result.stderr))
    assert test_result.returncode==0,'focused regression tests failed'
    code={}
    for module in list(sys.modules.values()):
        filename=getattr(module,'__file__',None)
        if filename:
            path=Path(filename).resolve()
            if path.suffix=='.py' and path.is_relative_to(ROOT/'knowledge_bot'):
                code[path.relative_to(ROOT).as_posix()]=p.digest(path)
    for path in [Path(__file__),PREVIOUS/'check_260_revision.py',*[ROOT/('tests/'+name.split('.')[-1]+'.py') for name in tests]]:
        code[path.relative_to(ROOT).as_posix()]=p.digest(path)
    assert all(p.digest(ROOT/name)==sha for name,sha in code_start.items()),'runtime changed during replay'
    assert all(p.digest(ROOT/name)==sha for name,sha in pinned.items()),'pinned candidate changed'
    assert all(p.digest(ROOT/name)==sha for name,sha in sources.items()),'source changed during replay'
    review=dict(schema='independent_reviewed_H1_LP_veto_review_v1',created_at_utc=datetime.now(timezone.utc).isoformat(),
        blocking_findings=[],source_sha256=sources,code_sha256=code,
        checked=dict(frozen_boundaries=2433,scenarios=404,prepared_positive_and_wait_labels_preserved=True,
            unlabelled_changes_separately_reported=True,actual_M1_observations=sum(r['observations'] for r in minute_results),
            case307_no_SHORT_and_first_LONG_0601=True,case260_first_LONG_0601_preserved=True,
            case185_first_LONG_0322_preserved=True,actual_future_poison_and_prefix_equivalence=True,
            exact_public_parity_checks=len(parity),focused_tests_exit_code=0,source_code_hashes_stable=True,
            old_checkpoint_artifacts_verified=len(checkpoint['artifacts_sha256']),old_checkpoint_code_verified=len(checkpoint['latest_continuation_code_sha256'])),
        scope='One explicit review rejects the exact02-03H1 as SHORT tie confirmation. The veto never creates LONG or forbids all futureSHORT confirmations.',
        limitations=['307 was previously observed and author-reviewed; this is supervised correction, not blind test success.',
            'No universal wick-ratio threshold or automatic nearby-retest classifier was inferred.',
            'M1 opens/closes are sampled observations, not first-tick or exchange-fill proof.',
            '260 minute window starts05UTC; no claim about unavailable earlier M1.',
            'Source bytes are independently hashed by this caller; runtime validates the review declaration and closed source bars.'])
    write('independent_review.json',review)
    artifacts=['boundary_predictions.json','boundary_report.json','minute_replay.json','focused_checks.json',
               'public_executor_parity.json','tests_verification.json','independent_review.json']
    write('verification.json',dict(source_sha256=sources,code_sha256=code,
        artifacts_sha256={name:p.digest(OUT/name) for name in artifacts},all_assertions_passed=True,
        previous_checkpoint_artifacts_verified=len(checkpoint['artifacts_sha256']),
        previous_checkpoint_code_verified=len(checkpoint['latest_continuation_code_sha256']),
        prepared_labels_changed=False,weights_fitted=False,automatic_orders_allowed=False))
    print(json.dumps(dict(boundary_changes=len(changes),boundary_regressions=len(failures),
        minute_changes={r['scenario_id']:len(r['changed_observations']) for r in minute_results},
        first_events={r['scenario_id']:r['first_signal_per_original_D1_level_candidate'][0]['utc'] for r in minute_results},
        parity_checks=len(parity),tests_exit_code=test_result.returncode,source_hashes=len(sources),code_hashes=len(code)),indent=2),flush=True)


if __name__=='__main__':
    main()
