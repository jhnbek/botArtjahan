"""Reproducible active ATR call audit; does not fit or modify trading modules."""
import ast
from collections import Counter
from contextlib import ExitStack
from datetime import datetime, timezone
import hashlib
import importlib
import io
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
T = OUT.parent
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True

from knowledge_bot.align_scenario_market import COLLECTION
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.prepare_market_training import DAY, HOUR
from knowledge_bot.scenario_author_daily_atr import predict_with_author_daily_atr
from knowledge_bot.scenario_author_atr import closed_author_atr
from knowledge_bot.scenario_hourly_atr import closed_hourly_atr
from knowledge_bot.train_market_scenario_models import load_prepared_cases
from knowledge_bot.unified_setup_pipeline import AUTHOR_ATR_SCHEMA


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def run():
    source_files = sorted((ROOT/'knowledge_bot').glob('*.py'))
    hashes = {p.relative_to(ROOT).as_posix(): sha(p) for p in source_files}
    own = ['knowledge_bot/scenario_reviewed_reverse_lp_atr.py',
           'tests/test_author_reverse_lp_atr_forwarding.py']
    frozen = {name: sha(ROOT/name) for name in own}
    model_path = T/'d1_tie260_quarantine_20261008/model.json'
    model = json.loads(model_path.read_text(encoding='utf-8'))
    assert model['feature_schema'] == AUTHOR_ATR_SCHEMA
    state = json.loads((T/'TRAINING_STATE.json').read_text(encoding='utf-8'))
    maps = {key:json.loads((T/value).read_text(encoding='utf-8'))
            for key,value in state['current_context_review_inputs'].items()}
    for mapping in maps.values():
        for review in mapping.values():
            if isinstance(review,dict) and review.get('source_ref'):
                p = ROOT/review['source_ref']
                if not p.exists():
                    p = COLLECTION/review['source_ref']
                assert sha(p) == review['source_sha256'], str(p)
    sensitive = {'assess_daily_false_breakout','assess_closed_hourly_false_breakout',
                 'build_daily_prerequisite_ledger','validate_no_reaction_review',
                 'analyze_prerequisites','prerequisite_features_from_ohlc',
                 'analyze_prerequisites_with_author_atr','closed_author_atr',
                 'closed_hourly_atr','atr_series'}
    static = []
    for p in source_files:
        tree = ast.parse(p.read_text(encoding='utf-8-sig'))
        functions = [node for node in ast.walk(tree) if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef))]
        for fn in functions:
            for node in ast.walk(fn):
                if isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id in sensitive:
                    static.append(dict(path=p.relative_to(ROOT).as_posix(),function=fn.name,
                        line=node.lineno,callee=node.func.id,
                        daily_scale_method=next((ast.unparse(k.value) for k in node.keywords
                                                  if k.arg=='daily_scale_method'),None),
                        call=ast.unparse(node)))
    forbidden = {
        'scenario_prerequisites': ('analyze_prerequisites','prerequisite_features_from_ohlc'),
        'daily_false_breakout_pipeline': ('analyze_prerequisites',),
        'scenario_daily_prerequisite_ledger': ('analyze_prerequisites',),
        'scenario_no_reaction_review': ('analyze_prerequisites',),
        'scenario_hourly_false_breakout': ('analyze_prerequisites',),
        'unified_setup_pipeline': ('context_features','entry_features'),
        'level_structure': ('atr_series',),
    }
    dispatch, functions_seen = Counter(), Counter()
    module_prefix = str(ROOT/'knowledge_bot').casefold()
    profile_keys = {}
    def profile(frame, event, arg):
        if event != 'call':
            return
        name = frame.f_code.co_name
        if name not in sensitive and not name.startswith(('predict','apply','assess','build_','context_features','entry_features')):
            return
        if not frame.f_code.co_filename.casefold().startswith(module_prefix):
            return
        if frame.f_code not in profile_keys:
            profile_keys[frame.f_code] = Path(frame.f_code.co_filename).relative_to(ROOT).as_posix()
        path = profile_keys[frame.f_code]
        functions_seen[(path,name)] += 1
        if name in sensitive:
            parent = frame.f_back
            origin = None if parent is None else parent.f_code.co_name
            method = frame.f_locals.get('daily_scale_method')
            interval = frame.f_locals.get('interval_ms')
            dispatch[(path,name,origin,method,interval)] += 1
            if name in ('assess_daily_false_breakout','assess_closed_hourly_false_breakout',
                        'build_daily_prerequisite_ledger','validate_no_reaction_review'):
                assert method == 'author_prior_closed_D1_ATR5', (path,name,origin,method)
    ids = {145,173,185,195,215,260,262,264,271,273,307}
    cases = [c for c in load_prepared_cases(COLLECTION)[0] if c['scenario_id'] in ids]
    observations, h1_parity = [], []
    with ExitStack() as stack:
        for module,names in forbidden.items():
            obj=importlib.import_module('knowledge_bot.'+module)
            for name in names:
                stack.enter_context(patch.object(obj,name,
                    side_effect=AssertionError('legacy active ATR call '+module+'.'+name)))
        for c in cases:
            sid=c['scenario_id']
            d,h=[load_case_history(COLLECTION,c,tf) for tf in ('daily','hourly')]
            for tf in ('daily','hourly'):
                p=COLLECTION/c['source_'+tf+'_cache']
                hashes[p.relative_to(ROOT).as_posix()]=sha(p)
            permission=c['signal_d1_open_time_ms']+DAY
            for hour in (0,3,6,12,30):
                cutoff=permission+hour*HOUR
                kwargs={key:mapping.get(str(sid)) for key,mapping in maps.items()}
                bounds=next((review['level_bounds'] for review in kwargs.values()
                             if isinstance(review,dict) and 'level_bounds' in review),None)
                sys.setprofile(profile)
                try:
                    result=predict_with_author_daily_atr(d,h,c['level'],cutoff,
                        c['signal_d1_open_time_ms'],model,**kwargs,level_bounds=bounds,
                        market_symbol=c['market_symbol'],market_category=c['market_category'])
                finally:
                    sys.setprofile(None)
                observations.append(dict(scenario_id=sid,hour=hour,cutoff_ms=cutoff,
                    action=result['action'],daily_scale_method=result['daily_prerequisite_ledger']['daily_scale_method']))
                old=closed_hourly_atr(h,cutoff)
                new=closed_author_atr(h,cutoff,interval_ms=HOUR)
                fields=('value','branch','selected_bar_open_times_ms','selected_bar_ranges')
                equal=all(old[k]==new[k] for k in fields)
                assert equal,(sid,hour)
                h1_parity.append(dict(scenario_id=sid,hour=hour,equal_value_branch_and_slots=equal))
            print('Active ATR dispatch checked',sid,flush=True)
    log=io.StringIO()
    suite=unittest.defaultTestLoader.loadTestsFromNames([
        'tests.test_author_reverse_lp_atr_forwarding','tests.test_reviewed_reverse_lp_atr'])
    tested=unittest.TextTestRunner(stream=log,verbosity=2).run(suite)
    (OUT/'reverse_lp_ATR_tests.log').write_text(log.getvalue(),encoding='utf-8')
    after={name:sha(ROOT/name) for name in frozen}
    assert frozen==after, 'owned_runtime_or_tests_changed_during_verification'
    assert tested.wasSuccessful(),log.getvalue()
    active_functions={(row[0],row[1]) for row in functions_seen}
    report=dict(schema='active_author_ATR_call_chain_audit_v1',
        created_utc=datetime.now(timezone.utc).isoformat(),
        author_instruction=dict(path=(OUT/'author_instruction.json').relative_to(ROOT).as_posix(),
                                sha256=sha(OUT/'author_instruction.json')),
        formula_source=dict(path=(T/'context_and_signal_resume_20261008/author_ATR_Tradingview.txt').relative_to(ROOT).as_posix(),
                            sha256=sha(T/'context_and_signal_resume_20261008/author_ATR_Tradingview.txt')),
        active_model=dict(path=model_path.relative_to(ROOT).as_posix(),sha256=sha(model_path),
                          feature_schema=model['feature_schema']),
        production_changes=own[:1],new_tests=own[1:],owned_frozen_sha256=frozen,
        correction=dict(location='scenario_reviewed_reverse_lp_atr.apply_reviewed_reverse_lp_atr',
            prior_issue='Repeated daily LP assessment omitted daily_scale_method, defaulting to prior_TR14.',
            now='Validate exact causal ledger; derive mode from its marker for fast callers; explicit public predictor forwards mode; reject invalid/cross-context mode; pass mode into repeated assessment.',
            signature='apply_reviewed_reverse_lp_atr(..., daily_scale_method=None)',
            compatibility='Unmarked historical ledgers retain legacy only for historical direct callers. The active author ledger is always marked; explicit legacy cannot override it.',
            strategy_thresholds_changed=False,
            pre_fix_proof=dict(path='direction_readiness_resume_20261008/next185_307_source_scope.json',
                              sha256=sha(T/'direction_readiness_resume_20261008/next185_307_source_scope.json'),
                              observations=64,repeated_calls=50,full_result_changes_after_isolated_forwarding=0),
            active_review_case_ids=sorted(int(x) for x in maps['reverse_lp_atr_review'])),
        no_other_active_TR14_fallback_found=True,
        static_sensitive_calls=static,
        observed_active_sensitive_calls=[row for row in static if (row['path'],row['function']) in active_functions],
        dynamic_dispatch=[dict(path=path,function=name,caller=caller,daily_scale_method=method,
                               interval_ms=interval,count=count)
                          for (path,name,caller,method,interval),count in sorted(dispatch.items(),key=str)],
        observed_execution_and_ATR_functions=[dict(path=path,function=name,count=count)
                            for (path,name),count in sorted(functions_seen.items())],
        forbidden_legacy_functions=forbidden,forbidden_legacy_calls=0,
        scope=dict(public_entrypoint='predict_with_author_daily_atr',cases=sorted(ids),
                   observations=len(observations),hours=[0,3,6,12,30],
                   all_404_corpus_replay='Separate root R/evaluate_activation.py; not claimed by this bounded dispatch audit.'),
        observations=observations,
        H1_equivalence=dict(checks=len(h1_parity),all_values_branches_source_slots_equal=True,
            scope='closed_hourly_atr already implements the supplied 5 High-Low 50-150% formula; it is not prior_TR14.',
            remaining_metadata_debt='Its old docstring says full Pine unavailable and evidence flags are historical; no numerical change is made here.',checks_detail=h1_parity),
        inactive_historical_apis=[
            'scenario_prerequisites.analyze_prerequisites and scenario_image_features are only the historical model-schema branch, forbidden during author-model audit.',
            'daily_false_breakout_pipeline.predict_with_daily_false_breakout, scenario_hourly_false_breakout.predict_with_hourly_false_breakout and scenario_extended_confirmation_retest.predict_with_extended_confirmation_retest are historical standalone APIs; the active chain uses their separately propagated apply helpers.',
            'level_structure.atr_series fallback remains for historical level APIs; author geometry passes a nonempty per-bar ATR series, and its None warmup slots are skipped rather than replaced by TR14.',
            'scenario_intraday_accumulation_features retains an offline TR descriptor; active prerequisite path consumes validated review facts, not that descriptor.',
            'prepare_market_training and legacy training helpers retain historical descriptor builders; new Q model fit explicitly uses AUTHOR_ATR_SCHEMA.',
        ],
        loader_scope='This audit supplies a verified author-schema Q model. Public research wrapper still accepts old-schema models for historical comparison; root active checkpoint loader must require author schema and exact hash.',
        verification=dict(tests_run=tested.testsRun,failures=len(tested.failures),errors=len(tested.errors),
                          log_sha256=sha(OUT/'reverse_lp_ATR_tests.log'),owned_sources_changed=False),
        source_sha256={**hashes,**frozen},
        source_changes_since_start=[name for name,value in hashes.items()
                                   if name.startswith('knowledge_bot/') and sha(ROOT/name)!=value],
        no_new_no_reaction_detector_or_adhesion_work=True,
        quality_statement='Non-blind numerical/call-chain regression verification, not a profitability or execution-quality result.')
    target=OUT/'active_ATR_call_chain_review.json'
    target.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    print(json.dumps(dict(report=str(target.relative_to(ROOT)),sha256=sha(target),
                         observations=len(observations),tests=tested.testsRun,forbidden_legacy_calls=0)))


if __name__=='__main__':
    run()
