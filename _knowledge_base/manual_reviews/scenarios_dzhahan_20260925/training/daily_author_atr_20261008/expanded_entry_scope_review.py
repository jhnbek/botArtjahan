"""Bounded review of author ATR forwarding; does not re-audit price classifiers."""
from collections import Counter
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
from unittest.mock import patch

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    spec = importlib.util.spec_from_file_location('expanded_replay_helpers', T / 'early_entry260_and_chart307_20261007/check_260_revision.py')
    p = importlib.util.module_from_spec(spec); spec.loader.exec_module(p)
    from knowledge_bot.scenario_author_daily_atr import predict_with_author_daily_atr
    from knowledge_bot.scenario_daily_prerequisite_ledger import AUTHOR_DAILY_SCALE
    from knowledge_bot import scenario_automatic_confirmation_zone as automatic
    baseline = read(OUT / 'source_checkpoint/TRAINING_STATE.json')
    sources = {}
    def record(path):
        sources[path.relative_to(ROOT).as_posix()] = digest(path)
    modules = ['scenario_author_atr', 'scenario_author_daily_atr', 'daily_false_breakout_pipeline',
        'scenario_entry_execution', 'scenario_prior_atr_chop', 'scenario_entry_revision',
        'scenario_confirmation_zone_policy', 'scenario_pre_daily_reclaim', 'scenario_daily_prerequisite_ledger',
        'scenario_automatic_confirmation_zone', 'scenario_retained_chop_breakout',
        'scenario_full_h1_zone_tie', 'scenario_reviewed_reverse_lp_atr', 'scenario_reviewed_h1_lp_veto',
        'scenario_no_reaction_review', 'scenario_hourly_false_breakout',
        'scenario_daily_tie_confirmation', 'scenario_author_direction_review',
        'scenario_extended_confirmation_retest']
    for name in modules: record(ROOT / 'knowledge_bot' / (name + '.py'))
    frozen = {}
    for name in ['scenario_prerequisites', 'train_market_context_direction', 'unified_setup_pipeline',
                 'scenario_model', 'whole_approach_pipeline']:
        path = ROOT / 'knowledge_bot' / (name + '.py')
        record(path)
        key = path.relative_to(ROOT).as_posix()
        assert sources[key] == baseline['latest_continuation_code_sha256'][key], key
        frozen[key] = sources[key]
    record(T / 'unified_setup_candidate/model.json')
    assert digest(T / 'unified_setup_candidate/model.json') == '519fe364caf607d4803540511b3f7afced20e41d925aeeb10cc3e16dc32013bd'
    record(OUT / 'author_instruction.json')
    record(OUT / 'no_reaction_ATR_tests_verification.json')
    record(OUT / 'hourly_LP_ATR_tests_verification.json')
    cases = {c['scenario_id']: c for c in p.load_prepared_cases(p.COLLECTION)[0]}
    reviews = {k: read(T / v) for k, v in baseline['current_context_review_inputs'].items()}
    states = [json.loads(line) for line in (T / baseline['latest_training_label_view']['path']).read_bytes().splitlines()]
    model = read(T / 'unified_setup_candidate/model.json')
    trace, legacy_calls, observations = [], Counter(), []
    def profile(frame, event, arg):
        if event != 'call': return
        name = Path(frame.f_code.co_filename).name
        if not name.endswith('.py') or name[:-3] not in modules + ['scenario_prerequisites']: return
        local = frame.f_locals
        if 'daily_scale_method' in local:
            trace.append(dict(module=name, function=frame.f_code.co_name, method=local['daily_scale_method'],
                entry_policy=local.get('entry_policy')))
        if name == 'scenario_prerequisites.py' and frame.f_code.co_name == 'analyze_prerequisites':
            caller = frame.f_back
            legacy_calls[f'{Path(caller.f_code.co_filename).name}:{caller.f_code.co_name}'] += 1
    for sid, elapsed in [(195, 0), (195, 1), (264, 0), (264, 2)]:
        c = cases[sid]
        daily, hourly = [p.load_case_history(p.COLLECTION, c, tf) for tf in ('daily', 'hourly')]
        for tf in ('daily', 'hourly'): record(p.COLLECTION / c[f'source_{tf}_cache'])
        cutoff = c['signal_d1_open_time_ms'] + p.DAY + elapsed * p.HOUR
        state = next(row for row in states if row['scenario_id'] == sid)
        bounds = state['snapshot']['sides']['long']['confirmation']['level_bounds']
        price = next(b['close'] for b in hourly if b['close_time_ms'] == cutoff)
        kwargs = dict(market_symbol=c['market_symbol'], market_category=c['market_category'],
            **{k: v.get(str(sid)) for k, v in reviews.items()})
        sys.setprofile(profile)
        try:
            decision = predict_with_author_daily_atr(daily, hourly, c['level'], cutoff,
                c['signal_d1_open_time_ms'], model, level_bounds=bounds,
                price_event=dict(price=price, observed_at_ms=cutoff), **kwargs)
        finally:
            sys.setprofile(None)
        assert decision['daily_prerequisite_ledger']['daily_scale_method'] == AUTHOR_DAILY_SCALE
        assert decision['daily_false_breakout']['daily_scale_method'] == AUTHOR_DAILY_SCALE
        observations.append(dict(scenario_id=sid, hours_after_D1=elapsed, action=decision['action'],
            daily_ATR=decision['daily_prerequisite_ledger']['scale_value'],
            LP_ATR=decision['daily_false_breakout']['daily_ATR']['value'],
            automatic_policy=decision['automatic_confirmation_zone_selection']['selected_policy']))
    assert trace and all(row['method'] == AUTHOR_DAILY_SCALE for row in trace)
    assert set(legacy_calls) == {'scenario_prerequisites.py:prerequisite_features_from_ohlc'}, legacy_calls
    # Force the automatic rerun arm while spying only on argument transport.
    with patch.object(automatic, 'predict_with_reviewed_h1_lp_veto', return_value={}) as child, \
         patch.object(automatic, 'select_automatic_confirmation_policy', return_value={'selected_policy':'after_full_H1_zone'}), \
         patch.object(automatic, 'apply_automatic_confirmation_selection', return_value={}):
        automatic.predict_with_automatic_confirmation_zone([], [], 100., p.DAY, 0, {}, daily_scale_method=AUTHOR_DAILY_SCALE)
        assert len(child.call_args_list) == 2
        assert [call.kwargs['entry_policy'] for call in child.call_args_list] == ['at_confirmation', 'after_full_H1_zone']
        assert all(call.kwargs['daily_scale_method'] == AUTHOR_DAILY_SCALE for call in child.call_args_list)
    findings = [dict(id='ATR-EXP-01', severity='medium', status='fixed_and_focused_tests_pass',
        path='knowledge_bot/scenario_no_reaction_review.py',
        original='Active author ledger called legacy D1 geometry in no-reaction review validation. Its old-scale LP check could reject a new-scale LP; the diagnostic also still used prior-TR14.',
        fix='Optional method now reaches review validation, LP geometry and prior-D1 diagnostic. Both assessed prior D1 and later signal D1 are excluded from its diagnostic ATR. Source-bound author PN facts are unchanged.',
        author_264_prior_D1_ATR=18.88,
        validation='7 focused tests; parent ledger forwarding also observed dynamically.'),
        dict(id='ATR-EXP-02', severity='low', status='fixed_by_parent',
        path='knowledge_bot/scenario_author_daily_atr.py',
        original='Docstring said only the ledger uses the new formula after entry LP integration had expanded its scope.',
        fix='Docstring now states daily prerequisite and entry rules use the supplied formula, with historical frozen model schema explicitly separate.'),
        dict(id='ATR-EXP-03', severity='medium', status='fixed_and_focused_tests_pass',
        path='knowledge_bot/scenario_hourly_false_breakout.py',
        original='The active H1 LP helper still called legacy TR14 geometry. A profiled author run reached it through the entry chain.',
        fix='Helper now accepts the explicit author mode and calls geometry with interval_ms=HOUR; pre-D1 reclaim and extended retest read mode from the base D1 rule, while both daily-tie routes and reviewed veto read it from the daily ledger.',
        validation='8 focused tests including real helper calls through all five caller routes; legacy/helper equality and prior H1 exclusion preserved.')]
    report = dict(schema='expanded_author_ATR_entry_scope_review_v1', source_sha256=sources,
        script_sha256=digest(Path(__file__)), status='reviewed_forwarding_complete_for_active_D1_and_H1_LP_entry_chain',
        findings=findings, dynamic_forwarding_calls=trace, calendar_cases=observations,
        automatic_rerun_forced_probe='Both at_confirmation and after_full_H1_zone preserve author method',
        remaining_legacy_geometry_calls_in_sample=dict(legacy_calls),
        historical_model_sources_preserved=frozen, model_sha256=digest(T / 'unified_setup_candidate/model.json'),
        runtime_D1_audit=dict(daily_ledger='author formula', execution_daily_false_breakout='author formula',
            no_reaction_D1_LP_validator='author formula', no_reaction_prior_D1_diagnostic='author formula',
            daily_body_continuation='No D1 ATR calculation; H1 ATR trigger unchanged',
            compression='No ATR calculation', frozen_model_D1_features='Legacy schema intentionally retained for weights trained on that schema; historical, not the new ATR API'),
        excluded=dict(price_classifier_and_level_structure='Parent concurrent task; not reviewed here.',
            standalone_historical_predict_d1_guided='Separate old compatibility API, not reached by author executor; left unchanged as requested.',
            standalone_hourly_false_breakout_candidate='Separate historical predict/apply API keeps legacy defaults; active callers now opt into author geometry.',
            profitability='No profitability or quality-improvement inference from forwarding checks.'),
        modifications_by_reviewer=['knowledge_bot/scenario_no_reaction_review.py', 'tests/test_author_no_reaction_atr.py',
            'knowledge_bot/scenario_hourly_false_breakout.py', 'knowledge_bot/scenario_pre_daily_reclaim.py',
            'knowledge_bot/scenario_daily_tie_confirmation.py', 'knowledge_bot/scenario_author_direction_review.py',
            'knowledge_bot/scenario_reviewed_h1_lp_veto.py', 'knowledge_bot/scenario_extended_confirmation_retest.py',
            'tests/test_author_hourly_lp_atr.py'],
        previous_reports='Earlier 0 boundary signal change applies to pre-price-clarification state; this report makes no expanded-corpus performance claim.')
    (OUT / 'expanded_entry_scope_review.json').write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(dict(status=report['status'],forwarding_calls=len(trace),cases=observations,legacy_geometry_calls=dict(legacy_calls)), ensure_ascii=False))


if __name__ == '__main__':
    main()
