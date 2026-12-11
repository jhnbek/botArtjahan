"""Independent bounded guard probes on frozen full-public historical bases."""
from copy import deepcopy
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import sys

ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0,str(ROOT))
T = ROOT/'_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training'
H = Path(__file__).resolve().parent
E = T/'entry_family_resume_20261009'

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def load(p):
    return json.loads(p.read_text(encoding='utf-8'))

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--module-sha',required=True)
    parser.add_argument('--test-sha',required=True)
    args = parser.parse_args()
    module_path = H/'staged_code/scenario_hourly_direction_guard.py'
    test_path = H/'staged_code/test_hourly_direction_guard.py'
    assert sha(module_path) == args.module_sha
    assert sha(test_path) == args.test_sha
    model_path = T/'paranormal_range18_20261008/model.json'
    source_paths = [module_path,test_path,H/'hourly_direction_review_inputs.json',
        H/'author_retest_variant.json',H/'staged_guard_verification_v2.json',
        H/'author_instruction.json',H/'case38_KB_context.json',
        E/'author_38_adhesion_resolution.json',E/'author_38_reaffirmation.json',
        E/'case38_replay/minute_report.json',model_path,
        T/'bybit_history/bybit_linear_ETHUSDT_1h_1749772800000_1752969600000.json',
        T/'bybit_history/bybit_linear_ETHUSDT_1d_1704067200000_1790467200000.json']
    start = {p.relative_to(ROOT).as_posix():sha(p) for p in source_paths}
    spec = importlib.util.spec_from_file_location('knowledge_bot._independent_staged_H1_guard',module_path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    review = load(H/'hourly_direction_review_inputs.json')['38']
    assert review['source_sha256'] == sha(ROOT/review['source_ref'])
    d = load(source_paths[-1])['bars']
    h = load(source_paths[-2])['bars']
    stored = load(E/'case38_replay/minute_report.json')['signals']
    long_signal = next(x for x in stored if x['action']=='long')
    short_signal = next(x for x in stored if x['action']=='short')
    checks = []
    calls = 0
    def invoke(s, *, rows=None, base=None, source=review):
        nonlocal calls
        calls += 1
        return mod.apply_hourly_direction_guard(deepcopy(s['decision'] if base is None else base),
            d,h if rows is None else rows,review['level'],s['decision']['decision_time_ms'],
            review['signal_daily_bar']['open_time_ms'],hourly_direction_review=source,
            level_bounds=review['level_bounds'],price_event=dict(price=s['price'],observed_at_ms=s['at_ms']),
            market_symbol=review['market_symbol'],market_category=review['market_category'])
    def record(name, condition, **evidence):
        assert condition, name
        checks.append(dict(check=name,passed=True,**evidence))

    result = invoke(short_signal)
    diag = result['hourly_direction_guard']
    record('actual_1008_SHORT_becomes_WAIT', result['action']=='wait' and not result['execution_signal']
        and diag['blocked_existing_signal'], old_action=short_signal['action'],new_action=result['action'])
    record('first_LP_and_return_are_causal_not_review_clock',
        diag['observation']['first_opposite_H1_LP']['known_at_ms']==1752116400000
        and diag['observation']['known_at_ms']==1752130800000
        and 'known_at_ms' not in review, first_LP_known_ms=1752116400000,context_known_ms=1752130800000)
    record('actual_three_distinct_names_from_author_context_not_D1votes',
        diag['hourly_assessment']['counts']=={'long':3,'short':0}
        and len({f['prerequisite_id'] for f in diag['hourly_prerequisites']})==3
        and result['prerequisite_majority']['counts']=={'long':2,'short':2},
        premise_names=[f['name'] for f in diag['hourly_prerequisites']],
        source_note='Adhesion is supported by the earlier source; the latest reply explicitly supplies no-good-reaction and nearby-retest. The current source interpretation includes all three; not an exhaustive autonomous H1registry.')
    special = next(f for f in diag['hourly_prerequisites']
        if f['prerequisite_id']=='H1.nearby_retest_after_false_breakout')
    record('latest_via_LP_variant_stronger_descriptive_only_single_vote',
        special['evidence']['variant']=='nearby_retest_via_false_breakout'
        and special['evidence']['relative_strength']=='stronger_than_plain_nearby_retest'
        and special['evidence']['numeric_weight_not_specified'] is True
        and diag['hourly_assessment']['all_prerequisites_equal_weight']
        and all(f['prerequisite_id']!='H1.nearby_retest' for f in diag['hourly_prerequisites']),
        authority=load(H/'author_retest_variant.json')['author_text_exact'])
    keys = ('predicted_direction','model_readiness','daily_prerequisite_ledger',
            'prerequisite_majority','setup_cycle','setup_expiry')
    record('real_base_model_D1_cycle_and_expiry_unchanged',
        all(result[k]==short_signal['decision'][k] for k in keys))
    long_result = invoke(long_signal)
    record('actual_0709_LONG_retains_own_entry',long_result['action']=='long'
        and long_result['execution_signal'] and not long_result['hourly_direction_guard']['blocked_existing_signal']
        and long_result['execution_condition']==long_signal['decision']['execution_condition'])
    waiting = deepcopy(short_signal['decision'])
    waiting.update(action='wait',execution_signal=False,predicts_entry=False,setup_ready=False,reason='wait_existing_zone')
    waiting['execution_condition'].update(execution_signal=False,trigger=None,trigger_met=False)
    wait_result = invoke(short_signal,base=waiting)
    record('WAIT_is_not_converted_to_LONG', wait_result['action']=='wait'
        and not wait_result['execution_signal'] and wait_result['execution_condition']==waiting['execution_condition'])
    waiting['execution_condition'] = None
    no_condition_result = invoke(short_signal,base=waiting)
    record('legitimate_WAIT_with_None_condition_is_supported',
        no_condition_result['action']=='wait' and no_condition_result['execution_condition'] is None)
    no_review = invoke(short_signal,source=None)
    record('no_review_exact_parity',no_review==short_signal['decision'])
    cutoff = short_signal['decision']['decision_time_ms']
    prefix = [b for b in h if b['close_time_ms']<=cutoff]
    record('real_prefix_parity',invoke(short_signal,rows=prefix)==result)
    poisoned = deepcopy(h)
    for b in poisoned:
        if b['close_time_ms']>cutoff:
            b.update(open='UNOBSERVED',high=None,low=float('nan'),close={})
    record('real_future_OHLC_poison_parity',invoke(short_signal,rows=poisoned)==result)
    mutated_source = deepcopy(review)
    mutated_source['market_symbol']='OTHERUSDT'
    try:
        invoke(short_signal,source=mutated_source)
    except ValueError:
        record('wrong_market_source_rejected',True)
    else:
        raise AssertionError('wrong_market_source_accepted')
    end = {p.relative_to(ROOT).as_posix():sha(p) for p in source_paths}
    record('all_reviewed_inputs_unchanged_during_probes',start==end)
    report = dict(schema='independent_staged_hourly_direction_guard_review_v1',
        all_checks_passed=True,blocking_findings=[],runtime_files_edited=False,
        model_files_edited=False,labels_or_state_edited=False,
        reviewed_module_sha256=args.module_sha,reviewed_test_sha256=args.test_sha,
        static_review_completed=True,focused_test_file_read_in_full=True,
        author_agent_focused_tests_passed=20,
        independent_guard_helper_calls=calls,new_full_public_API_calls=0,
        source_checks=checks,
        static_findings=[
          'First post-D1 opposite LP is recovered from causal closed prefixes, not just the last event at current cutoff.',
          'Return bar must open no earlier than the original LP known close, so the LP cannot confirm its own future wick.',
          'The existing closed_prefix validates gaps, ordering, exact boundary and excludes future OHLC before parsing.',
          'Confirmed strict D1 majority and explicit validated daily_direction_review take priority before H1filter; finalD1guard remains required.',
          'No review is exact parity; source/market/level/D1/time validation rejects malformed or reused contexts.',
          'Distinct reviewed H1 facts are counted separately; they do not alter the original D1tie or model probabilities.',
          'The module filters every existing entry family and never constructsLONG fromWAIT or reverses aSHORT intoLONG.',
          'Original30h expiry/cycle survive; source context lifecycle and absence of a universal invalidation detector are explicit.'
        ],
        scope_limits=[
          'No autonomous adhesion/no-response/nearby-retest classification is implemented. Author supplies qualitative context.',
          'Tip-return is a conservative sufficient availability marker; primary also describes touching part of a wick, so this is not a universal earliest rule.',
          'Reviewed context persistence until original30h is an explicit engineering review policy, not a verified physical market-invalidation rule.',
          'Future qualitative shifts require separate validated context/supervision; an opposing1ATRquote is not itself classified as cancellation.',
          'Source byte authentication/semantic attribution is the caller/publisher responsibility; this script independently verified the active mapping source hash.',
          'These probes reuse saved full public bases, not a new full30h public replay, broker fill simulation or blind quality test.',
          'Separate focused tests include mirror equality, before-marker boundaries, syntheticLP2, luft rejection, source malformation, strictD1priority and expiry. Shared LP1/LP2 geometry is reused; no independent real LP2episode was tested here. No claim of broader autonomous strategy validation.'
        ],source_sha256=start,producer_sha256=sha(Path(__file__)))
    out = H/'independent_guard_review.json'
    out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'path':out.relative_to(ROOT).as_posix(),'sha256':sha(out),
        'checks':len(checks),'guard_helper_calls':calls,'all_checks_passed':True}))

if __name__=='__main__':
    main()
