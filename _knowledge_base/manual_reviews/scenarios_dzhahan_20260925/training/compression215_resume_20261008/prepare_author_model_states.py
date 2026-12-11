"""Version numerical inputs; keep labels, groups and historical model artifacts intact."""
import gzip
import hashlib
import json
from pathlib import Path
import sys

OUT=Path(__file__).resolve().parent;T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
sys.path.insert(0,str(ROOT));sys.dont_write_bytecode=True
from knowledge_bot.align_scenario_market import COLLECTION
from knowledge_bot.train_market_scenario_models import load_prepared_cases
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.unified_setup_pipeline import build_inputs, AUTHOR_ATR_SCHEMA, schema_feature_names
from knowledge_bot.prepare_market_training import DAY,HOUR

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def read(path):return json.loads(Path(path).read_text(encoding='utf8'))
def write(name,obj):(OUT/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf8')

def main():
    checkpoint=read(OUT/'source_checkpoint/TRAINING_STATE.json')
    path=T/checkpoint['latest_training_label_view']['path']
    source={path.relative_to(ROOT).as_posix():sha(path)}
    names=('scenario_author_model_features.py','unified_setup_pipeline.py','scenario_author_atr.py','scenario_author_piercing.py','level_structure.py')
    code={f'knowledge_bot/{n}':sha(ROOT/'knowledge_bot'/n) for n in names}
    states=[json.loads(l) for l in path.read_bytes().splitlines()]
    cases,_,provenance=load_prepared_cases(COLLECTION);cases={c['scenario_id']:c for c in cases}
    for group in ('source_sha256','review_sources_sha256'):
        for name,digest in provenance[group].items():assert sha(COLLECTION/name)==digest,name
    histories={};output=[];changed=0;poisoned=0;legacy_equal=0
    for i,state in enumerate(states):
        sid=state['scenario_id'];case=cases[sid];cutoff=state['cutoff_ms']
        first=sid not in histories
        if first:
            histories[sid]={tf:load_case_history(COLLECTION,case,tf) for tf in ('daily','hourly')}
            for tf in ('daily','hourly'):
                p=COLLECTION/case[f'source_{tf}_cache'];assert sha(p)==case[f'source_{tf}_cache_sha256']
                source[p.relative_to(ROOT).as_posix()]=sha(p)
        h=histories[sid];bounds=state['snapshot']['sides']['long']['confirmation']['level_bounds']
        args=(h['daily'],h['hourly'],case['level'],cutoff,case['signal_d1_open_time_ms'])
        features,snapshot=build_inputs(*args,level_bounds=bounds,feature_schema=AUTHOR_ATR_SCHEMA)
        assert tuple(features)==schema_feature_names(AUTHOR_ATR_SCHEMA)
        assert (state['group'],state['split'])==(case['group'],case['split'])
        assert features!=state['features'];changed+=1
        row={**state,'features':features,'snapshot':snapshot,'feature_schema':AUTHOR_ATR_SCHEMA}
        assert {k:v for k,v in row.items() if k not in ('features','snapshot','feature_schema')}=={
            k:v for k,v in state.items() if k not in ('features','snapshot','feature_schema')}
        output.append(row)
        if first:
            legacy=build_inputs(*args,level_bounds=bounds)
            assert legacy==(state['features'],state['snapshot']),(sid,'legacy changed')
            legacy_equal+=1
            future=(h['daily']+[dict(close_time_ms=(cutoff//DAY+2)*DAY)],
                    h['hourly']+[dict(close_time_ms=cutoff+HOUR)],*args[2:])
            assert build_inputs(*future,level_bounds=bounds,feature_schema=AUTHOR_ATR_SCHEMA)==(features,snapshot)
            poisoned+=1
        if (i+1)%400==0:print(f'Prepared author ATR inputs {i+1}/{len(states)}',flush=True)
    target=OUT/'author_ATR_feature_states.jsonl.gz'
    with gzip.open(target,'wt',encoding='utf8',newline='\n') as out:
        for row in output:out.write(json.dumps(row,separators=(',',':'),ensure_ascii=False,allow_nan=False)+'\n')
    assert all(sha(ROOT/n)==d for n,d in code.items())
    write('model_features_verification.json',dict(states=len(output),cases=len(histories),feature_schema=AUTHOR_ATR_SCHEMA,
        feature_count=len(schema_feature_names(AUTHOR_ATR_SCHEMA)),labels_groups_splits_preserved=True,
        legacy_public_inputs_equal=legacy_equal,future_poison_checks=poisoned,
        source_sha256=source,code_sha256=code,feature_states_sha256=sha(target),
        feature_states_path=target.relative_to(ROOT).as_posix(),script_sha256=sha(__file__),
        frozen_models_rewritten=False,all_checks_passed=True))
    print(json.dumps(dict(states=len(output),cases=len(histories),legacy_equal=legacy_equal,future_poison_checks=poisoned)),flush=True)

if __name__=='__main__':main()
