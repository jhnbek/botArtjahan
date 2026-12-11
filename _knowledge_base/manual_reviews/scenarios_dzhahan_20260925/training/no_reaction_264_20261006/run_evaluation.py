"""All-corpus diagnostic of a partial source-backed prerequisite majority."""
from collections import Counter
from datetime import datetime,timezone
from pathlib import Path
import json

from knowledge_bot.align_scenario_market import COLLECTION,digest
from knowledge_bot.evaluate_confirmation_zone_policy import write
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.train_market_scenario_models import load_prepared_cases
from knowledge_bot.train_corrected_action_candidate import execute
from knowledge_bot.scenario_pre_daily_reclaim import apply_pre_daily_reclaim
from knowledge_bot.scenario_daily_prerequisite_ledger import build_daily_prerequisite_ledger
from knowledge_bot.scenario_prerequisite_majority import count_prerequisites,apply_prerequisite_majority
from knowledge_bot.prepare_market_training import DAY
from knowledge_bot.scenario_daily_tie_confirmation import apply_daily_tie_confirmation
from knowledge_bot.scenario_no_reaction_breakout import apply_reviewed_no_reaction_breakout


def run():
    c=COLLECTION;t=c/'training';out=t/'no_reaction_264_20261006'
    checkpoint=json.loads((t/'TRAINING_STATE.json').read_text(encoding='utf-8'))
    for name,sha in checkpoint['artifacts_sha256'].items():
        if digest(t/name)!=sha:raise ValueError('checkpoint_changed:'+name)
    source_names=['direction_wick_body_20261002/author_instruction.json',
        'author_prerequisite_majority_compression_20261002.json',
        'direction_majority_20261002/source_inventory.json',
        'confirmation_distance_20261002/report.json',
        'confirmation_distance_20261002/training_states.jsonl',
        'unified_setup_candidate/model.json','corrected_action_candidate_20261002/model.json']
    source_names += ['author_145_direction_tie_20261002.json','author_145_accumulation_20261002.json','author_273_accumulation_20261002.json',
        'direction_accumulation_reviews_20261002/review_inputs.json']
    source_names += ['intraday_accumulation_20261005/remaining_direction_audit.json']
    source_names += ['direction_false_breakout_262_20261005/author_instruction.json',
        'direction_false_breakout_262_20261005/direction_review_inputs.json']
    source_names += ['no_reaction_264_20261006/author_instruction.json', 'no_reaction_264_20261006/review_inputs.json']
    source={name:digest(t/name) for name in source_names}
    reviews=json.loads((t/'direction_accumulation_reviews_20261002/review_inputs.json').read_text(encoding='utf-8'))
    direction_reviews=json.loads((t/'direction_false_breakout_262_20261005/direction_review_inputs.json').read_text(encoding='utf-8'))
    no_reaction_reviews=json.loads((out/'review_inputs.json').read_text(encoding='utf-8'))
    paths=[Path(__file__)]+[Path('knowledge_bot')/name for name in (
        'scenario_author_compression.py','scenario_prerequisite_majority.py',
        'scenario_daily_body_breakout.py','scenario_daily_tie_confirmation.py',
        'scenario_reviewed_approach.py',
        'scenario_no_reaction_review.py', 'scenario_no_reaction_breakout.py',
        'scenario_close_at_extreme.py','detector_prototype.py','scenario_author_direction_review.py',
        'scenario_daily_prerequisite_ledger.py','scenario_pre_daily_reclaim.py',
        'scenario_confirmation_zone_policy.py','scenario_setup_expiry.py',
        'train_corrected_action_candidate.py','scenario_entry_execution.py',
        'scenario_prerequisites.py')]
    code={str(p):digest(p) for p in paths}
    cases,_,preparation=load_prepared_cases(c);cases={x['scenario_id']:x for x in cases}
    model=json.loads((t/'unified_setup_candidate/model.json').read_text(encoding='utf-8'))
    previous=json.loads((t/'confirmation_distance_20261002/report.json').read_text(encoding='utf-8'))
    policies={int(k):v for k,v in previous['explicit_policies'].items()}
    states=[json.loads(s) for s in (t/'confirmation_distance_20261002/training_states.jsonl').read_text(encoding='utf-8').splitlines()]
    counts={part:Counter() for part in ('train','validation','test')}
    histories={};ledgers={};majorities={};rows=[];changes=[];regressions=[];case260=[]
    for s in sorted(states,key=lambda r:(r['scenario_id'],r['cutoff_ms'])):
        sid=s['scenario_id'];case=cases[sid];at=s['cutoff_ms']
        if sid not in histories:
            histories[sid]={tf:load_case_history(c,case,tf) for tf in ('daily','hourly')}
            ledgers[sid]=build_daily_prerequisite_ledger(histories[sid]['daily'],case['level'],
                case['signal_d1_open_time_ms']+DAY,case['signal_d1_open_time_ms'],
                intraday_accumulation_review=reviews.get(str(sid)),
                direction_prerequisite_review=direction_reviews.get(str(sid)),
                no_reaction_review=no_reaction_reviews.get(str(sid)),
                market_symbol=case['market_symbol'],market_category=case['market_category'])
            majorities[sid]=count_prerequisites(ledgers[sid]['facts'],ledgers[sid]['context_known_at_ms'])
        hist=histories[sid]
        base=execute(case,hist,s,model,policies.get(sid,'at_confirmation'))
        base=apply_pre_daily_reclaim(base,hist['hourly'],case['level'],at,case['signal_d1_open_time_ms'],
            level_bounds=s['snapshot']['sides']['long']['confirmation']['level_bounds'],
            price_event=dict(price=s['snapshot']['last_closed_price'],observed_at_ms=at))
        new=apply_daily_tie_confirmation(base,ledgers[sid],majorities[sid],hist['hourly'],case['level'],at,case['signal_d1_open_time_ms'],
            level_bounds=s['snapshot']['sides']['long']['confirmation']['level_bounds'])
        new=apply_reviewed_no_reaction_breakout(new,ledgers[sid],majorities[sid],hist['hourly'],case['level'],at,case['signal_d1_open_time_ms'],
            level_bounds=s['snapshot']['sides']['long']['confirmation']['level_bounds'],
            price_event=dict(price=s['snapshot']['last_closed_price'],observed_at_ms=at))
        row=dict(scenario_id=sid,split=s['split'],cutoff_ms=at,label=s['label'],
            previous_action=base['action'],candidate_action=new['action'],
            previous_direction=base['predicted_direction'],chosen_direction=new['chosen_direction'],
            prerequisite_counts=majorities[sid]['counts'],guard=new['prerequisite_majority_guard'],
            candidate_reason=new['reason'],cycle_preserved=new['setup_cycle']==base['setup_cycle'],
            expiry_preserved=new['setup_expiry']==base['setup_expiry'],
            daily_tie_H1_review=new.get('daily_tie_H1_review'),
            daily_tie_H1_confirmation=new.get('daily_tie_H1_confirmation'))
        rows.append(row)
        if row['previous_action']!=row['candidate_action']:changes.append(row)
        if sid==260:case260.append(row)
        label=s['label'];summary=counts[s['split']];summary['states']+=1
        if label in ('long','short'):
            summary['positive_boundary_labels']+=1
            summary['previous_direction_correct']+=base['predicted_direction']==label
            summary['subset_majority_direction_correct']+=new['chosen_direction']==label
            summary['subset_majority_undecided']+=new['chosen_direction'] is None
            summary['previous_correct_boundary_actions']+=base['action']==label
            summary['candidate_correct_boundary_actions']+=new['action']==label
            if base['action']==label and new['action']!=label:regressions.append(row)
        elif label=='wait':
            summary['verified_waits']+=1
            summary['previous_wait_violations']+=base['execution_signal']
            summary['candidate_wait_violations']+=new['execution_signal']
    # Verify the specific rejected-refit issue without fitting it or adopting it.
    rejected=json.loads((t/'corrected_action_candidate_20261002/model.json').read_text(encoding='utf-8'))
    s=next(s for s in states if s['scenario_id']==260 and s['cutoff_ms']==1745157600000)
    raw=execute(cases[260],histories[260],s,rejected,'at_confirmation')
    guarded=apply_prerequisite_majority(raw,majorities[260])
    focus=dict(ledger=ledgers[260],majority=majorities[260],boundary_decisions=case260,
        rejected_refit_14h=dict(before=raw['action'],after=guarded['action'],
                               chosen_direction=guarded['chosen_direction']),
        exact_new_LONG_entry_proven=False,entry_day_excluded_from_D1_prerequisites=True)
    checks=dict(all404_cases_and2433_states=len(cases)==404 and len(rows)==2433,
        case260_obsolete_near_close_vote_removed=majorities[260]['counts']==dict(long=1,short=1),
        author262_two_LONG_one_SHORT=majorities[262]['counts']==dict(long=2,short=1),
        author264_two_LONG_two_SHORT=majorities[264]['counts']==dict(long=2,short=2),
        author264_no_SHORTs=all(r['candidate_action']!='short' for r in rows if r['scenario_id']==264),
        no_near_level_close_vote_with_false_breakout=all(not (
            any(f['prerequisite_id']=='D1.false_breakout' for f in x['facts']) and
            any(f['prerequisite_id']=='D1.close_near_level' for f in x['facts'])) for x in ledgers.values()),
        case260_all_boundary_SHORTs_suppressed=all(r['candidate_action']!='short' for r in case260),
        rejected_refit_14h_SHORT_suppressed=raw['action']=='short' and guarded['action']=='wait',
        no_new_entry_fabricated=all(r['candidate_action']==r['previous_action'] or r['candidate_action']=='wait' for r in rows),
        cycles_and_expiry_unchanged=all(r['cycle_preserved'] and r['expiry_preserved'] for r in rows),
        registry_incomplete_is_explicit=all(not x['complete_author_checklist'] for x in ledgers.values()),
        regression_report_complete=True,
        no_wrong_direction_on_positive_author_labels=all(r['candidate_action'] in ('wait',r['label']) for r in rows if r['label'] in ('long','short')),
        author145_daily_votes_tied=majorities[145]['counts']==dict(long=1,short=1),
        author145_extreme_rejected=ledgers[145]['close_at_extreme']['confirmed'] is False,
        author273_extreme_accepted=ledgers[273]['close_at_extreme']['confirmed'] is True,
        unresolved_PN_144_327_unknown=all(ledgers[i]['close_at_extreme']['confirmed'] is None for i in [144,327]))
    for name,sha in source.items():
        if digest(t/name)!=sha:raise ValueError('source_changed:'+name)
    for name,sha in code.items():
        if digest(Path(name))!=sha:raise ValueError('code_changed:'+name)
    write(out/'case260.json',focus)
    write(out/'ledgers.json',[dict(scenario_id=sid,split=cases[sid]['split'],ledger=ledgers[sid],majority=majorities[sid]) for sid in sorted(ledgers)])
    write(out/'boundary_predictions.json',rows)
    report=dict(status='reviewed_D1_tie_and_H1_adhesion_no_reaction_264_not_promoted',created_utc=datetime.now(timezone.utc).isoformat(),
        scenario_count=len(cases),state_count=len(rows),summary=counts,
        action_changes=changes,removed_correct_boundary_signals=regressions,
        changed_scenario_ids=sorted({r['scenario_id'] for r in changes}),
        removed_correct_signal_ids=sorted({r['scenario_id'] for r in regressions}),
        checks=checks,source_sha256=source,code_sha256=code,preparation=preparation,
        partial_registry_not_complete_author_checklist=True,
        current_active_model_and_pipeline_replaced=False,candidate_promoted=False,
        user_majority_rule_rejected=False,
        why_not_promoted='Incomplete prerequisite detection and missing correct-side family routing; subset vote count must not stand in for full author checklist.',
        author_labels_changed=False,weights_fitted=False,test_used_to_fit=False,
        explicit_author_accumulation_review_ids=[145,273],
        explicit_author_uninterrupted_approach_review_ids=[262],
        explicit_author_no_reaction_review_ids=[264],
        automatic_H1_adhesion_detector_implemented=False,
        automatic_D1_uninterrupted_approach_direction_vote_implemented=False,
        automatic_H1_accumulation_detector_implemented=False,
        reviewed_examples_are_not_independent_detection_accuracy=True,
        all_cases_are_diagnostic_not_new_unseen_assessment=True,
        exact_new_LONG_entry_260_proven=False,
        boundary_script_performs_minute_or_profit_replay=False,
        separate_minute_replay_report='no_reaction_264_20261006/minute_replay.json',
        automatic_order_execution_allowed=False,overall_goal_complete=False)
    write(out/'report.json',report)
    write(out/'verification.json',dict(checks=checks,source_sha256=source,code_sha256=code,
        artifacts_sha256={name:digest(out/name) for name in ('case260.json','ledgers.json','boundary_predictions.json','report.json')}))
    print(json.dumps(dict(summary=counts,changed_ids=report['changed_scenario_ids'],
        removed_correct_signal_ids=report['removed_correct_signal_ids'],checks=checks),indent=2),flush=True)


if __name__=='__main__':run()
