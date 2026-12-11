"""Re-score frozen predictions against new author timing corrections only."""
from __future__ import annotations

from collections import Counter
from datetime import datetime,timezone
import json
from pathlib import Path

from .align_scenario_market import COLLECTION,digest
from .evaluate_observed_entry_candidate import evaluation_label


def run(collection=COLLECTION):
    t=Path(collection)/'training'
    state=json.loads((t/'TRAINING_STATE.json').read_text(encoding='utf-8'))
    for name,sha in state['artifacts_sha256'].items():
        if digest(t/name)!=sha:raise ValueError(f'checkpoint_changed: {name}')
    author_path=t/'author_entry_family_followup_20261001.json'
    author=json.loads(author_path.read_text(encoding='utf-8'))
    exact={(x['scenario_id'],x['cutoff_ms']):x for x in author['exact_state_overrides']}
    reports={}
    for folder in ('observed_entry_candidate','hourly_false_breakout_candidate'):
        path=t/folder/'predictions.jsonl'
        counts={s:Counter() for s in ('train','validation','test')};changes=[];accepted=[]
        for line in path.read_text(encoding='utf-8').splitlines():
            x=json.loads(line);sid=x['scenario_id'];at=x['cutoff_ms'];before=x['label']
            label,reason=evaluation_label(sid,at,before,{},author['accepted_first_entry_windows'])
            if (sid,at) in exact:
                label=exact[(sid,at)]['label'];reason='explicit_author_state_correction'
            s=counts[x['split']];s['states']+=1
            if label!='unlabelled':
                s['verified_waits' if label=='wait' else 'entry_windows']+=1
                if label=='wait':s['boundary_early_signals']+=x['execution_signal']
                else:s['boundary_signals_matching_labelled_hour']+=x['action']==label
            if label!=before:
                changes.append(dict(scenario_id=sid,cutoff_ms=at,previous_evaluation_label=before,
                    reviewed_label=label,reason=reason,action=x['action']))
            for window in author['accepted_first_entry_windows']:
                if sid==window['scenario_id'] and at==window['exact_confirmation_time_ms']:
                    accepted.append(dict(scenario_id=sid,confirmation_time_ms=at,
                        action=x['action'],matches_author_exact_time=x['action']==window['direction'],
                        execution_condition=x['execution_condition']))
        reports[folder]=dict(source_predictions_sha256=digest(path),summary=counts,
                             label_changes=changes,accepted_confirmation_checks=accepted)
    report=dict(status='evaluation_label_revision_only_not_new_model',created_utc=datetime.now(timezone.utc).isoformat(),
        author_source=author_path.name,author_source_sha256=digest(author_path),pipelines=reports,
        code_sha256=digest(Path(__file__)),
        evaluation_label_helper_sha256=digest(Path(__file__).with_name('evaluate_observed_entry_candidate.py')),
        runtime_changed=False,weights_retrained=False,original_label_files_changed=False,
        boundary_hour_match_does_not_prove_intrabar_condition=True,
        unresolved_conditions_audit='hourly_false_breakout_candidate/execution_condition_audit.json')
    destination=t/'entry_family_candidate/author_timing_replay.json'
    destination.write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(json.dumps({name:{'summary':r['summary'],'label_changes':r['label_changes']} for name,r in reports.items()},indent=2))
    return report


if __name__=='__main__':run()
