"""Verify the separate author-ATR feature schema on404 prepared closed states."""
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import sys

OUT=Path(__file__).resolve().parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
T=OUT.parent
COLLECTION=T.parent
sys.path.insert(0,str(ROOT))
sys.dont_write_bytecode=True

from knowledge_bot.train_market_scenario_models import load_prepared_cases
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.prepare_market_training import DAY,HOUR,closed_prefix
from knowledge_bot.scenario_author_model_features import (
    context_features,entry_features,CONTEXT_FEATURE_NAMES,ENTRY_FEATURE_NAMES,
    CONTEXT_FEATURE_SCHEMA,ENTRY_FEATURE_SCHEMA)
from knowledge_bot.scenario_author_daily_geometry import analyze_prerequisites_with_author_atr


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    cases,_,provenance=load_prepared_cases(COLLECTION)
    assert len(cases)==404
    code={Path(m.__file__).resolve().relative_to(ROOT).as_posix():sha(m.__file__)
          for m in tuple(sys.modules.values()) if getattr(m,'__file__',None)
          and Path(m.__file__).suffix=='.py'
          and Path(m.__file__).resolve().is_relative_to(ROOT/'knowledge_bot')}
    code[Path(__file__).relative_to(ROOT).as_posix()]=sha(__file__)
    source_paths=[T/'market_v2/cases.jsonl',T/'market_v2/preparation_report.json',
                  T/'context_and_signal_resume_20261008/author_ATR_Tradingview.txt']
    sources={p.relative_to(ROOT).as_posix():sha(p) for p in source_paths}
    cache={};rows=[];lp_checks=0
    for case in sorted(cases,key=lambda c:c['scenario_id']):
        history={}
        for tf in ('daily','hourly'):
            name=case[f'source_{tf}_cache']
            if name not in cache:
                cache[name]=load_case_history(COLLECTION,case,tf)
                path=COLLECTION/name;sources[path.relative_to(ROOT).as_posix()]=sha(path)
            history[tf]=cache[name]
        at,signal,level=case['decision_time_ms'],case['signal_d1_open_time_ms'],case['level']
        values,timing=context_features(history['daily'],history['hourly'],level,at,signal)
        assert tuple(values)==CONTEXT_FEATURE_NAMES and all(math.isfinite(v) for v in values.values())
        assert timing==dict(daily_close_time_ms=at//DAY*DAY,hourly_close_time_ms=at)
        for frame,tf,interval in (('d1','daily',DAY),('h1','hourly',HOUR)):
            prefix=closed_prefix(history[tf],at//interval*interval,interval)
            geometry=analyze_prerequisites_with_author_atr(prefix,level,interval_ms=interval)
            for side in ('long','short'):
                roles={e['code'] for e in geometry['evidence'][side]}
                for name,role in (('one_bar','false_breakout'),('two_bar','false_breakout_two_bar')):
                    assert values[f'{frame}_{side}_false_breakout_{name}']==float(role in roles)
                    lp_checks+=1
        entry={}
        for side in ('long','short'):
            vector,audit=entry_features(history['hourly'],level,at,signal+DAY,side)
            assert tuple(vector)==ENTRY_FEATURE_NAMES and all(math.isfinite(v) for v in vector.values())
            assert audit['base_scale']['as_of_close_time_ms']==at-HOUR
            assert max(audit['base_scale']['source_history_open_times_ms'])<at-HOUR
            entry[side]=dict(feature_count=len(vector),base_scale=audit['base_scale']['value'],
                feature_sha256=hashlib.sha256(json.dumps(vector,sort_keys=True).encode()).hexdigest())
        rows.append(dict(scenario_id=case['scenario_id'],cutoff_ms=at,timing=timing,
            context_feature_sha256=hashlib.sha256(json.dumps(values,sort_keys=True).encode()).hexdigest(),
            entry=entry))
        if len(rows)%100==0:print(f'Feature smoke {len(rows)}/404',flush=True)
    assert all(sha(ROOT/name)==expected for name,expected in code.items())
    assert all(sha(ROOT/name)==expected for name,expected in sources.items())
    result=dict(schema='author_ATR_model_features_corpus_smoke_v1',
        recorded_at_utc=datetime.now(timezone.utc).isoformat(),cases=len(rows),
        context_vectors=len(rows),entry_vectors_both_candidate_sides=2*len(rows),
        LP_binary_checks_against_current_author_geometry=lp_checks,
        context_schema=CONTEXT_FEATURE_SCHEMA,entry_schema=ENTRY_FEATURE_SCHEMA,
        context_features=len(CONTEXT_FEATURE_NAMES),entry_features=len(ENTRY_FEATURE_NAMES),
        all_assertions_passed=True,code_sha256=code,source_sha256=sources,
        prepared_provenance=provenance,rows=rows,
        source_check=dict(old_numerical_modules_not_modified=True,
            legacy_models_refitted=False,labels_changed=False,source_or_code_changed_during_run=False,
            extractor_receives_no_scenario_identity_or_review=True),
        limitations=['One prepared cutoff per case; root evaluates the complete2433-state refit separately.',
                     'Numerical/schema/causality validation only, not prediction quality or trading profitability.'])
    target=OUT/'model_feature_source_check.json'
    target.write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(json.dumps(dict(cases=len(rows),entry_vectors=2*len(rows),LP_checks=lp_checks,
                         artifact=str(target),sha256=sha(target))),flush=True)


if __name__=='__main__':main()
