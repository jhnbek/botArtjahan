"""Full public regression for source-bound entry families74 and380.

Keep the final38 premise review, all labels and model parameters unchanged.
"""
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

OUT=Path(__file__).resolve().parent
T=OUT.parent
S=T/'scenario_entry_resume_20261009'
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
W=T/'paranormal_range18_20261008'
sys.path.insert(0,str(ROOT))
sys.dont_write_bytecode=True
from knowledge_bot.active_scenario_model import predict_active_scenario
from knowledge_bot.align_scenario_market import COLLECTION
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.train_market_scenario_models import load_prepared_cases

KEYS=('action','predicted_direction','chosen_direction','selected_setup',
      'reason','execution_signal','setup_cycle','setup_expiry')
sources={}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def record(p,expected=None):
    actual=sha(p)
    assert expected is None or actual==expected,str(p)
    sources[p.relative_to(ROOT).as_posix()]=actual
    return p
def read(p):return json.loads(record(p).read_text(encoding='utf8'))
def save(name,value):
    with (OUT/name).open('x',encoding='utf8') as f:
        json.dump(value,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
def review_sources(review):
    if review.get('source_ref'):
        path=ROOT/review['source_ref']
        if not path.is_file():path=COLLECTION/review['source_ref']
        record(path,review['source_sha256'])
    for child in review.get('reviews',[]):review_sources(child)

def main():
    code={p.relative_to(ROOT).as_posix():sha(p) for p in (ROOT/'knowledge_bot').glob('*.py')}
    record(Path(__file__))
    checkpoint=read(OUT/'source_checkpoint/TRAINING_STATE.json')
    manifest_path=OUT/'source_checkpoint/ACTIVE_SCENARIO_MODEL.json'
    manifest=read(manifest_path)
    record(ROOT/manifest['model_path'],manifest['model_sha256'])
    states=[json.loads(line) for line in record(T/checkpoint['latest_training_label_view']['path']).read_bytes().splitlines()]
    proof=read(S/'approach38/boundary_verification.json')
    previous={(r['scenario_id'],r['cutoff_ms']):r for r in read(record(S/'approach38/boundary_predictions.json',proof['outputs_sha256']['boundary_predictions.json']))}
    assert len(states)==len(previous)==2433
    reviews={key:read(T/path) for key,path in checkpoint['current_context_review_inputs'].items()}
    old_h1_reviews=reviews['h1_false_breakout_review']
    reviews['h1_false_breakout_review']=read(OUT/'h1_false_breakout_review_inputs.json')
    reviews['entry_family_review']=read(OUT/'entry_family_review_inputs.json')
    assert set(reviews['entry_family_review'])=={'74','380'}
    for mapping in reviews.values():
        for review in mapping.values():review_sources(review)
    cases={c['scenario_id']:c for c in load_prepared_cases(COLLECTION,feature_code_root=W/'source_code/knowledge_bot')[0]}
    record(T/'market_v2/cases.jsonl')
    histories={};rows=[];changes=[];scores={v:Counter() for v in ('previous','current')}
    old_review_controls=[]
    for index,state in enumerate(sorted(states,key=lambda s:(s['scenario_id'],s['cutoff_ms']))):
        sid,at=state['scenario_id'],state['cutoff_ms'];case=cases[sid]
        if sid not in histories:
            histories[sid]={tf:load_case_history(COLLECTION,case,tf) for tf in ('daily','hourly')}
            for tf in histories[sid]:record(COLLECTION/case[f'source_{tf}_cache'],case[f'source_{tf}_cache_sha256'])
        hist=histories[sid]
        args=(hist['daily'],hist['hourly'],case['level'],at,case['signal_d1_open_time_ms'])
        kw=dict(manifest_path=manifest_path,level_bounds=state['snapshot']['sides']['long']['confirmation']['level_bounds'],
            price_event=dict(price=state['snapshot']['last_closed_price'],observed_at_ms=at),
            market_symbol=case['market_symbol'],market_category=case['market_category'],
            **{key:mapping.get(str(sid)) for key,mapping in reviews.items()})
        raw=predict_active_scenario(*args,**kw)
        old=previous[sid,at]
        assert (old['label'],old['split'])==(state['label'],state['split'])
        row=dict(scenario_id=sid,cutoff_ms=at,label=state['label'],split=state['split'],
                 previous=old['current'],current={k:raw.get(k) for k in KEYS})
        ledger=raw['daily_prerequisite_ledger']
        row['daily_facts']=[{k:f[k] for k in ('prerequisite_id','direction','confirmed')} for f in ledger['facts']]
        row['daily_counts']=raw['prerequisite_majority']['counts']
        if sid in (38,74,380):
            control=predict_active_scenario(*args,**{**kw,'entry_family_review':None,
                'h1_false_breakout_review':old_h1_reviews.get(str(sid))})
            assert {k:control.get(k) for k in KEYS}==old['current']
            old_review_controls.append(dict(scenario_id=sid,cutoff_ms=at,without_family_review_output_unchanged=True))
            row['entry_family_evidence']=raw.get('reviewed_entry_family')
            row['H1_LP_direction_veto']=raw.get('reviewed_H1_LP_direction_veto')
        else:
            assert row['current']==row['previous'],('unexpected_other_case_change',sid,at)
        if any(row['current'][k]!=row['previous'][k] for k in ('action','execution_signal')):changes.append(row)
        rows.append(row)
        for variant in scores:
            score,value,label=scores[variant],row[variant],state['label'];score['states']+=1
            if label in ('long','short'):
                score['positive_states']+=1;score['correct']+=value['action']==label
                score['opposite']+=value['action'] not in ('wait',label)
            elif label=='wait':
                score['wait_targets']+=1;score['signals_on_wait']+=bool(value['execution_signal'])
            else:score['unknown_not_scored']+=1
        if (index+1)%400==0:print(f'Boundary {index+1}/2433',flush=True)
    for name,digest in {**sources,**code}.items():assert sha(ROOT/name)==digest,name
    save('boundary_predictions.json',rows)
    save('boundary_report.json',dict(states=len(rows),cases=len(histories),scores=scores,
        changed_states=changes,changed_scenario_ids=sorted({r['scenario_id'] for r in changes}),
        other401_cases_unchanged=True,old_review_controls=old_review_controls,
        labels_changed=False,model_weights_changed=False,scores_are_not_winrate=True,
        case38_historical_WAIT_labels_unchanged=True))
    save('boundary_verification.json',dict(all_checks_passed=True,completed_utc=datetime.now(timezone.utc).isoformat(),
        public_calls=len(rows)+len(old_review_controls),cases=len(histories),code_sha256=code,source_sha256=sources,
        outputs_sha256={n:sha(OUT/n) for n in ('boundary_predictions.json','boundary_report.json')}))
    print(json.dumps(dict(scores=scores,changed_cases=sorted({r['scenario_id'] for r in changes}))))

if __name__=='__main__':main()
