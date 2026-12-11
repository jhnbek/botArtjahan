"""Record full-executor regressions; never promote based on aggregate scores."""
import hashlib
import json
from pathlib import Path

OUT=Path(__file__).resolve().parent


def read(name):return json.loads((OUT/name).read_text(encoding='utf8'))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    verification=read('verification.json'); assert verification['all_checks_passed']
    rows=read('boundary_predictions.json'); report=read('boundary_report.json'); minutes=read('minute_replay.json')
    findings={}
    for model in ('legacy_refit','author_refit'):
        lost=[];recovered=[];opposite=[];new_wait_signals=[];removed_wait_signals=[]
        for row in rows:
            label=row['label'];old=row['decisions']['accepted'];new=row['decisions'][model]
            point=dict(scenario_id=row['scenario_id'],utc=row['utc'],label=label,split=row['split'],
                old_action=old['action'],new_action=new['action'],new_reason=new['reason'])
            if label in ('long','short'):
                if old['action']==label and new['action']!=label:lost.append(point)
                if old['action']!=label and new['action']==label:recovered.append(point)
                if new['action'] not in ('wait',label):opposite.append(point)
            elif label=='wait':
                if new['execution_signal'] and not old['execution_signal']:new_wait_signals.append(point)
                if old['execution_signal'] and not new['execution_signal']:removed_wait_signals.append(point)
        minute_findings=[]
        for case in minutes['results']:
            def describe(values):
                return [dict(utc=r['utc'],price=r['price'],action=r['decision']['action']) for r in values]
            previous=describe(case['signals']['accepted']);current=describe(case['signals'][model])
            minute_findings.append(dict(scenario_id=case['scenario_id'],accepted=previous,candidate=current,
                equal=previous==current,missing_LONG=any(r['action']=='long' for r in previous) and not any(r['action']=='long' for r in current),
                emits_SHORT=any(r['action']=='short' for r in current)))
        findings[model]=dict(lost_correct_labelled_entries=lost,recovered_labelled_entries=recovered,
            opposite_labelled_entries=opposite,new_signals_on_verified_WAIT=new_wait_signals,
            removed_signals_on_verified_WAIT=removed_wait_signals,minute_comparison=minute_findings)
    candidate=findings['author_refit']
    reasons=[]
    if candidate['lost_correct_labelled_entries']:reasons.append('loses_previous_correct_annotated_entries')
    if candidate['opposite_labelled_entries']:reasons.append('opposite_direction_on_annotated_positive')
    if candidate['new_signals_on_verified_WAIT']:reasons.append('new_signal_on_author_verified_WAIT')
    if any(r['missing_LONG'] for r in candidate['minute_comparison']):reasons.append('misses_previously_verified_intrabar_LONG')
    if any(r['emits_SHORT'] for r in candidate['minute_comparison']):reasons.append('emits_SHORT_in_reviewed_LONG_minute_window')
    if not reasons:reasons.append('no_independent_confirmation_for_promotion; full_market_validation_still_pending')
    value=dict(schema='same_label_ATR_model_full_executor_review_v1',selected_model='unified_setup_candidate/model.json',
        new_models_promoted=False,candidate='model.json',legacy_control='model_legacy_refit.json',
        source_sha256={n:sha(OUT/n) for n in ('verification.json','boundary_predictions.json','boundary_report.json','minute_replay.json','fitting_verification.json','refit260_diagnostic.json')},
        directional_regression_diagnostic='refit260_diagnostic.json',
        accepted_model_unchanged=True,author_ATR_rules_not_reverted=True,
        frozen_old_weights_keep_historical_feature_schema=True,new_feature_schema_uses_required_author_ATR=True,
        promotion_rejection_reasons=reasons,comparisons=findings,scores=report['scores'],
        no_new_labels_created_to_improve_metrics=True,test_not_used_to_refit=True,
        historical_test_previously_observed=True,author_reviewed_corpus_not_blind_profitability_test=True,
        next_step='Review readiness versus observed entry-zone representation and directional-family selection; preserve corrected labels and supplied ATR.')
    (OUT/'model_selection_decision.json').write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(dict(reasons=reasons,models={k:dict(lost=len(v['lost_correct_labelled_entries']),recovered=len(v['recovered_labelled_entries']),
        opposite=len(v['opposite_labelled_entries']),new_WAIT_signals=len(v['new_signals_on_verified_WAIT']),minute=v['minute_comparison']) for k,v in findings.items()}),ensure_ascii=False))


if __name__=='__main__':main()
