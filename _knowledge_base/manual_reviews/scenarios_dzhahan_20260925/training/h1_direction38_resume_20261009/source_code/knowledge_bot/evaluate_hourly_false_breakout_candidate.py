"""Compare a closed-H1 LP candidate with the frozen observed-entry baseline."""
from __future__ import annotations

from collections import Counter,defaultdict
from datetime import datetime,timezone
import json
from pathlib import Path

from .align_scenario_market import COLLECTION,digest
from .evaluate_market_scenario_pipeline import load_case_history
from .scenario_entry_execution import consume_once
from .scenario_hourly_false_breakout import apply_hourly_false_breakout
from .train_market_scenario_models import load_prepared_cases


def write(path,data):
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')


def run(collection=COLLECTION):
    c=Path(collection);t=c/'training';prior=t/'observed_entry_candidate';out=t/'hourly_false_breakout_candidate'
    checkpoint=json.loads((t/'TRAINING_STATE.json').read_text(encoding='utf-8'))
    for name,sha in checkpoint['artifacts_sha256'].items():
        if digest(t/name)!=sha:raise ValueError(f'checkpoint_changed: {name}')
    verification=json.loads((prior/'verification.json').read_text(encoding='utf-8'))
    for name,sha in verification['artifacts_sha256'].items():
        if digest(prior/name)!=sha:raise ValueError(f'prior_artifact_changed: {name}')
    for name,sha in verification['code_sha256'].items():
        if digest(Path(name))!=sha:raise ValueError(f'prior_code_changed: {name}')
    baseline_report=json.loads((prior/'report.json').read_text(encoding='utf-8'))
    for name,sha in baseline_report['source']['code_sha256'].items():
        if digest(Path(__file__).with_name(name))!=sha:raise ValueError(f'prior_execution_code_changed: {name}')
    cases,_,provenance=load_prepared_cases(c);cases={x['scenario_id']:x for x in cases}
    baseline=[json.loads(line) for line in (prior/'predictions.jsonl').read_text(encoding='utf-8').splitlines()]
    if digest(t/'unified_setup_candidate/feature_states.jsonl')!=baseline_report['source']['features_sha256']:
        raise ValueError('frozen_feature_states_changed')
    states={(x['scenario_id'],x['cutoff_ms']):x for x in (
        json.loads(line) for line in (t/'unified_setup_candidate/feature_states.jsonl').read_text(encoding='utf-8').splitlines())}
    sources=dict(baseline_report_sha256=digest(prior/'report.json'),baseline_predictions_sha256=digest(prior/'predictions.jsonl'),
        feature_states_sha256=digest(t/'unified_setup_candidate/feature_states.jsonl'),preparation=provenance,
        code_sha256={name:digest(Path(__file__).with_name(name)) for name in (
            'scenario_hourly_false_breakout.py','evaluate_hourly_false_breakout_candidate.py','scenario_prerequisites.py',
            'level_structure.py','prepare_market_training.py')})
    counts={s:Counter() for s in ('train','validation','test')};history={};predictions=[];changes=[]
    memories={name:{} for name in ('baseline','candidate')};emissions=defaultdict(lambda:defaultdict(list))
    for base in sorted(baseline,key=lambda x:(x['scenario_id'],x['cutoff_ms'])):
        sid=base['scenario_id'];case=cases[sid];cutoff=base['cutoff_ms']
        if sid not in history:history[sid]=load_case_history(c,case,'hourly')
        h=history[sid];st=states[(sid,cutoff)]
        bounds=st['snapshot']['sides']['long']['confirmation']['level_bounds']
        close=next(b for b in h if b['close_time_ms']==cutoff)['close']
        result=apply_hourly_false_breakout(base,h,case['level'],cutoff,case['signal_d1_open_time_ms'],
            level_bounds=bounds,price_event=dict(price=close,observed_at_ms=cutoff))
        predictions.append(result);s=counts[base['split']];s['states']+=1
        if result['selected_setup']=='closed_hourly_false_breakout_after_D1':
            s['closed_H1_LP_selected_states']+=1
        label=base['label']
        if label!='unlabelled':
            s['verified_waits' if label=='wait' else 'entry_windows']+=1
            for name,decision in (('baseline',base),('candidate',result)):
                if label=='wait':s[name+'_boundary_early_signals']+=decision['execution_signal']
                else:s[name+'_boundary_correct_entry_signals']+=decision['action']==label
        if result['action']!=base['action']:
            changes.append(dict(scenario_id=sid,split=base['split'],cutoff_ms=cutoff,
                utc=datetime.fromtimestamp(cutoff/1000,timezone.utc).isoformat(),label=label,
                previous_action=base['action'],new_action=result['action'],selected_setup=result['selected_setup'],
                condition=result['hourly_false_breakout']))
            s['changed_actions']+=1
        for name,decision in (('baseline',base),('candidate',result)):
            final,memory=consume_once(decision,memories[name].get(sid));memories[name][sid]=memory
            if final['execution_signal']:
                emissions[sid][name].append(dict(cutoff_ms=cutoff,action=final['action'],setup=final['selected_setup'],label=label))
    for name,sha in sources['code_sha256'].items():
        if digest(Path(__file__).with_name(name))!=sha:raise ValueError('candidate_code_changed_during_run')
    out.mkdir(parents=True,exist_ok=True)
    report=dict(status='research_candidate_not_promoted',created_utc=datetime.now(timezone.utc).isoformat(),
        scenario_count=len(cases),replayed_states=len(predictions),summary=counts,changes=changes,
        boundary_signal_sequences=emissions,boundary_sequences_omit_intrabar_events=True,
        hourly_entry_window_improvement_is_not_first_execution_fix=True,
        candidate_executes_one_bar_LP_only=True,two_bar_LP_reactivation_enabled=False,
        weights_retrained=False,original_labels_changed=False,baseline_code_and_models_unchanged=True,
        test_previously_observed=True,automatic_order_execution_allowed=False,
        source=sources)
    write(out/'report.json',report)
    (out/'predictions.jsonl').write_text(''.join(json.dumps(x,allow_nan=False)+'\n' for x in predictions),encoding='utf-8')
    print(json.dumps(dict(summary=counts,changes=[{k:v for k,v in x.items() if k!='condition'} for x in changes]),indent=2))
    return report


if __name__=='__main__':run()
