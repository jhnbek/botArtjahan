"""Verify all trained inputs against the final runtime after integration fixes."""
from pathlib import Path
import gzip
import hashlib
import json
import sys

D=Path(__file__).resolve().parent; T=D.parent
R=next(p for p in D.parents if (p/'knowledge_bot').is_dir())
sys.path.insert(0,str(R))
from knowledge_bot.align_scenario_market import COLLECTION
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.train_market_scenario_models import load_prepared_cases
from knowledge_bot.unified_setup_pipeline import AUTHOR_ATR_SCHEMA,build_inputs
from knowledge_bot.active_scenario_model import load_active_model
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text('utf8'))

assert not (D/'final_feature_parity.json').exists()
binding=read(D/'feature_migration.json')
assert binding['all_checks_passed'] and binding['feature_schema']==AUTHOR_ATR_SCHEMA
assert sha(D/'feature_states.jsonl.gz')==binding['artifacts_sha256']['feature_states.jsonl.gz']
model=load_active_model()
assert model==read(D/'model.json')
cases={c['scenario_id']:c for c in load_prepared_cases(COLLECTION,
    feature_code_root=T/'paranormal_range18_20261008/source_code/knowledge_bot')[0]}
sources={p.relative_to(R).as_posix():sha(p) for p in (R/'knowledge_bot').glob('*.py')}
for p in (D/'model.json',D/'feature_states.jsonl.gz',T/'ACTIVE_SCENARIO_MODEL.json',Path(__file__)):
    sources[p.relative_to(R).as_posix()]=sha(p)
with gzip.open(D/'feature_states.jsonl.gz','rt',encoding='utf8') as f:
    rows=[json.loads(line) for line in f]
histories={};features_equal=snapshots_equal=future=0;differences=[]
for i,row in enumerate(rows):
    sid=row['scenario_id'];case=cases[sid];first=sid not in histories
    if first:
        histories[sid]={tf:load_case_history(COLLECTION,case,tf) for tf in ('daily','hourly')}
        for tf in ('daily','hourly'):
            p=COLLECTION/case[f'source_{tf}_cache']
            assert sha(p)==case[f'source_{tf}_cache_sha256']
            sources[p.relative_to(R).as_posix()]=sha(p)
    h=histories[sid];at=row['cutoff_ms']
    args=(h['daily'],h['hourly'],case['level'],at,case['signal_d1_open_time_ms'])
    kw=dict(feature_schema=AUTHOR_ATR_SCHEMA,level_bounds=row['snapshot']['sides']['long']['confirmation']['level_bounds'])
    values=build_inputs(*args,**kw)
    fe=values[0]==row['features'];se=values[1]==row['snapshot']
    features_equal+=fe;snapshots_equal+=se
    if not fe or not se:differences.append(dict(scenario_id=sid,cutoff_ms=at,features_equal=fe,snapshot_equal=se))
    if first:
        poisoned=(h['daily']+[dict(close_time_ms=(at//86400000+2)*86400000)],
                  h['hourly']+[dict(close_time_ms=at+3600000)],*args[2:])
        assert build_inputs(*poisoned,**kw)==values
        future+=1
    if (i+1)%500==0:print(f'Final feature parity {i+1}/2433',flush=True)
for name,digest in sources.items():assert sha(R/name)==digest,name
result=dict(all_checks_passed=not differences,states=len(rows),cases=len(histories),
    feature_values_equal_to_fitted_archive=features_equal,snapshots_equal_to_fitted_archive=snapshots_equal,
    future_poison_checks=future,differences=differences,model_sha256=sha(D/'model.json'),
    source_sha256=sources,refit_not_repeated_only_if_all_values_and_snapshots_equal=not differences)
(D/'final_feature_parity.json').write_text(json.dumps(result,indent=2)+'\n','utf8')
print(json.dumps({k:v for k,v in result.items() if k!='source_sha256'}),flush=True)
assert not differences,differences
