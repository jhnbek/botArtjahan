"""Focused staged tests and actual-public-base smoke; no production installation."""
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

OUT=Path(__file__).resolve().parent
T=OUT.parent
C=T.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
sys.path.insert(0,str(ROOT));sys.dont_write_bytecode=True
from knowledge_bot.active_scenario_model import predict_active_scenario
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.prepare_market_training import DAY,HOUR
from knowledge_bot.scenario_daily_direction_guard import apply_daily_direction_guard


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def load(path):return json.loads(path.read_text(encoding='utf8'))
def save(name,value):
    with (OUT/name).open('x',encoding='utf8') as handle:
        json.dump(value,handle,ensure_ascii=False,indent=2,allow_nan=False);handle.write('\n')


def main():
    files=[OUT/'staged_code'/name for name in ('scenario_reviewed_entry_family.py','test_reviewed_entry_family.py')]
    code={path.relative_to(ROOT).as_posix():sha(path) for path in [*sorted((ROOT/'knowledge_bot').glob('*.py')),*files,Path(__file__)]}
    done=subprocess.run([sys.executable,'-X','utf8','-B',str(files[1])],cwd=ROOT,capture_output=True,text=True,encoding='utf8')
    with (OUT/'staged_entry_family_tests_final.log').open('x',encoding='utf8') as handle:
        handle.write(done.stdout+done.stderr)
    assert done.returncode==0
    spec=importlib.util.spec_from_file_location('knowledge_bot._reviewed_entry_family_staged_smoke',files[0])
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    source_paths=[OUT/'entry_family_review_inputs.json',OUT/'source_checkpoint/TRAINING_STATE.json',
                  T/'ACTIVE_SCENARIO_MODEL.json',T/'market_v2/cases.jsonl']
    state=load(source_paths[1]);review_map=load(source_paths[0]);manifest=load(source_paths[2])
    source_paths.append(ROOT/manifest['model_path'])
    maps={key:load(T/name) for key,name in state['current_context_review_inputs'].items()}
    source_paths.extend(T/name for name in state['current_context_review_inputs'].values())
    cases={row['scenario_id']:row for row in (json.loads(line) for line in source_paths[3].read_text(encoding='utf8').splitlines())}
    results=[]
    for sid in (74,380):
        c=cases[sid];review=review_map[str(sid)];source=ROOT/review['source_ref']
        assert sha(source)==review['source_sha256'];source_paths.append(source)
        d,h=[load_case_history(C,c,tf) for tf in ('daily','hourly')]
        source_paths.extend(C/c[f'source_{tf}_cache'] for tf in ('daily','hourly'))
        permission=c['signal_d1_open_time_ms']+DAY
        kwargs={key:rows.get(str(sid)) for key,rows in maps.items()}
        if sid==74:
            probes=[(permission+k*HOUR,next(b for b in h if b['close_time_ms']==permission+k*HOUR)['close'],
                     'long' if k in (4,5) else 'wait') for k in (2,3,4,5)]
            probes.append((permission+4*HOUR+60000,probes[2][1],'wait'))
        else:
            minute_path=T/'scenario_entry_resume_20261009/case380/minute_history.json'
            source_paths.append(minute_path);minutes=load(minute_path)['bars']
            probes=[(minutes[k]['open_time_ms'],minutes[k]['open'],'short' if k==19 else 'wait') for k in (18,19)]
        for at,price,expected in probes:
            cutoff=at//HOUR*HOUR;event=dict(price=price,observed_at_ms=at)
            arguments=dict(level_bounds=review['level_bounds'],price_event=event,
                market_symbol=c['market_symbol'],market_category=c['market_category'])
            base=predict_active_scenario(d,h,c['level'],cutoff,c['signal_d1_open_time_ms'],**arguments,**kwargs)
            before=deepcopy(base)
            assert mod.apply_reviewed_entry_family(base,d,h,c['level'],cutoff,c['signal_d1_open_time_ms'],**arguments)==base
            revised=mod.apply_reviewed_entry_family(base,d,h,c['level'],cutoff,c['signal_d1_open_time_ms'],
                **arguments,entry_family_review=review)
            final=apply_daily_direction_guard(revised,d,c['level'],cutoff,c['signal_d1_open_time_ms'],
                price_event=event,market_symbol=c['market_symbol'],market_category=c['market_category'],
                daily_direction_review=kwargs.get('daily_direction_review'))
            assert base==before and final['action']==expected and final['automatic_order_execution_allowed'] is False
            assert final['daily_prerequisite_ledger']==base['daily_prerequisite_ledger']
            assert final['model_readiness']==base['model_readiness']
            results.append(dict(scenario_id=sid,utc=datetime.fromtimestamp(at/1000,timezone.utc).isoformat(),
                price=price,baseline_action=base['action'],revised_action=final['action'],
                execution_signal=final['execution_signal'],rule=final['reviewed_entry_family']))
    for name,value in code.items():assert sha(ROOT/name)==value,('code_changed',name)
    save('staged_entry_family_verification.json',dict(all_checks_passed=True,test_process_exit_code=0,
        focused_tests=19,actual_public_base_calls=len(results),model_sha256=manifest['model_sha256'],
        production_installed=False,state_or_labels_or_weights_changed=False,results=results,
        code_sha256=code,source_sha256={p.relative_to(ROOT).as_posix():sha(p) for p in source_paths},
        test_log_sha256=sha(OUT/'staged_entry_family_tests_final.log')))
    print(json.dumps(dict(all_checks_passed=True,focused_tests=19,actual_public_base_calls=len(results),
        code_sha256={p.name:sha(p) for p in files},verification_sha256=sha(OUT/'staged_entry_family_verification.json')),indent=2))


if __name__=='__main__':main()
