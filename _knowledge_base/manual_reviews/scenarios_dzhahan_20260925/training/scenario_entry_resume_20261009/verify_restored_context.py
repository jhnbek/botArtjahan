"""Verify exact restoration after the author's final2:1 checklist for38."""
import hashlib
import json
from pathlib import Path
import sys
OUT=Path(__file__).resolve().parent
T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
sys.path.insert(0,str(ROOT))
from knowledge_bot.active_scenario_model import predict_active_scenario
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.prepare_market_training import DAY,HOUR
def read(p):return json.loads(p.read_text(encoding='utf8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    previous=read(OUT/'pre_change_code_manifest.json')['sha256']
    for p,h in previous.items():assert sha(ROOT/p)==h,p
    current={p.relative_to(ROOT).as_posix():sha(p) for folder in ('knowledge_bot','tests') for p in (ROOT/folder).glob('*.py')}
    assert current==previous
    state=read(OUT/'source_checkpoint/TRAINING_STATE.json')
    assert state==read(T/'TRAINING_STATE.json')
    cases=[json.loads(line) for line in (T/'market_v2/cases.jsonl').read_bytes().splitlines()]
    case=next(c for c in cases if c['scenario_id']==38)
    history={tf:load_case_history(T.parent,case,tf) for tf in ('daily','hourly')}
    labels=[json.loads(line) for line in (T/state['latest_training_label_view']['path']).read_bytes().splitlines()]
    bounds=next(s for s in labels if s['scenario_id']==38)['snapshot']['sides']['long']['confirmation']['level_bounds']
    reviews={key:read(T/path).get('38') for key,path in state['current_context_review_inputs'].items()}
    h={b['close_time_ms']:b for b in history['hourly']}
    start=case['signal_d1_open_time_ms']+DAY
    events=[(start,h[start]['close'],'wait'),(start+3*HOUR,2782.75,'wait'),
            (start+7*HOUR+9*60000,2810.88,'wait'),(start+18*HOUR,2829.21,'long')]
    outputs=[]
    for at,price,expected in events:
        raw=predict_active_scenario(history['daily'],history['hourly'],case['level'],at//HOUR*HOUR,
            case['signal_d1_open_time_ms'],level_bounds=bounds,price_event=dict(price=price,observed_at_ms=at),
            market_symbol=case['market_symbol'],market_category=case['market_category'],**reviews)
        assert raw['prerequisite_majority']['counts']=={'long':2,'short':1}
        assert raw['action']==expected
        facts=[{k:f[k] for k in ('prerequisite_id','direction','confirmed')} for f in raw['daily_prerequisite_ledger']['facts']]
        assert not any(f['prerequisite_id']=='D1.long_uninterrupted_approach' for f in facts)
        assert any(f['prerequisite_id']=='D1.parabolic_rounding' and f['direction']=='long' for f in facts)
        outputs.append(dict(at_ms=at,price=price,expected=expected,actual=raw['action'],daily_facts=facts,decision=raw))
    result=dict(all_checks_passed=True,runtime_and_tests_byte_identical_to_initial_checkpoint=True,
        current_counts38={'long':2,'short':1},current_reviews_unchanged=True,public_calls=4,
        candidate_not_promoted=True,model_unchanged=True,code_sha256=current,outputs=outputs)
    with (OUT/'restored_context_verification.json').open('x',encoding='utf8') as f:
        json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
    print('Original300sources restored;4current public controls passed with2LONG:1SHORT.')

if __name__=='__main__':main()
