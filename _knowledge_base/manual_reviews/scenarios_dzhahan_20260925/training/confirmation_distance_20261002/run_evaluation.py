"""Evaluate explicit latest author policies; no test fitting or ID runtime inputs."""
from collections import Counter
from copy import deepcopy
from datetime import datetime, timezone
import json
from pathlib import Path

from knowledge_bot.align_scenario_market import COLLECTION, digest
from knowledge_bot.corrected_action_training import rewrite_label_bytes
from knowledge_bot.evaluate_confirmation_zone_policy import minute_replay, write
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.scenario_pre_daily_reclaim import apply_pre_daily_reclaim
from knowledge_bot.train_corrected_action_candidate import execute
from knowledge_bot.train_market_scenario_models import load_prepared_cases


def run():
    c = COLLECTION; t = c/'training'; out = t/'confirmation_distance_20261002'
    before = t/'corrected_action_candidate_20261002'
    author_path = t/'author_confirmation_distance_129_195_20261002.json'
    author = json.loads(author_path.read_text(encoding='utf-8'))
    market = json.loads((out/'market_audit.json').read_text(encoding='utf-8'))
    audited = {r['scenario_id']: r for r in market['results']}
    if market['author_source_sha256'] != digest(author_path):
        raise ValueError('market_audit_author_source_changed')
    sources = [author_path, t/'author_confirmation_zone_283_20261002.json',
        before/'training_states.jsonl', before/'labels_verification.json',
        t/'unified_setup_candidate/model.json',
        t/'pre_daily_reclaim_candidate_20261002/report.json',
        t/'pre_daily_reclaim_candidate_20261002/verification.json',
        t/'scenario_expiry_30h_20261002/report.json',
        t/'author_283_zone_20261002/evaluation/minute_replay.json',
        out/'market_audit.json', out/'minutes/195.json']
    source_sha = {str(p.relative_to(t)): digest(p) for p in sources}
    code_sha = {str(p): digest(p) for p in [Path(__file__), *[
        Path('knowledge_bot')/name for name in ('scenario_pre_daily_reclaim.py',
        'scenario_confirmation_zone_policy.py', 'scenario_setup_expiry.py',
        'train_corrected_action_candidate.py', 'evaluate_confirmation_zone_policy.py',
        'scenario_entry_execution.py', 'scenario_entry_revision.py',
        'scenario_prior_atr_chop.py', 'corrected_action_training.py')]]}
    cases, _, preparation = load_prepared_cases(c)
    cases = {case['scenario_id']: case for case in cases}
    model = json.loads((t/'unified_setup_candidate/model.json').read_text(encoding='utf-8'))
    raw = (before/'training_states.jsonl').read_bytes()
    states = [json.loads(line) for line in raw.splitlines()]
    state_map = {(s['scenario_id'], s['cutoff_ms']): s for s in states}
    zone283 = json.loads((t/'author_confirmation_zone_283_20261002.json').read_text(encoding='utf-8'))
    old_policies = {zone283['scenario_id']: zone283['correction']['entry_policy']}
    policies = dict(old_policies)
    reviewed_ids = set()
    for item in author['corrections']:
        sid = item['scenario_id']; reviewed_ids.add(sid)
        if not item['previous_immediate_full_H1_entry_withdrawn']:
            raise ValueError('unexpected_author_correction')
        # The skipped case is implemented by the same distance rule; its full
        # 30h range audit proves no zone visit, without adding an ID veto.
        if item.get('author_entry_disposition') == 'skip':
            policies[sid] = 'after_full_H1_zone'
        else:
            policies[sid] = item['entry_policy']
    histories = {}; rows = []; changes = []; labels = []; corrected = []
    counts = {split: Counter() for split in ('train','validation','test')}
    for s in states:
        sid = s['scenario_id']; case = cases[sid]; at = s['cutoff_ms']
        if sid not in histories:
            histories[sid] = {tf:load_case_history(c,case,tf) for tf in ('daily','hourly')}
        history = histories[sid]
        old = execute(case, history, s, model, old_policies.get(sid,'at_confirmation'))
        new = execute(case, history, s, model, policies.get(sid,'at_confirmation'))
        new = apply_pre_daily_reclaim(new, history['hourly'], case['level'], at,
            case['signal_d1_open_time_ms'],
            level_bounds=s['snapshot']['sides']['long']['confirmation']['level_bounds'],
            price_event=dict(price=s['snapshot']['last_closed_price'],observed_at_ms=at))
        label = s['label']
        if sid in reviewed_ids and label in ('long','short'):
            label = 'wait'
            labels.append(dict(scenario_id=sid,split=s['split'],cutoff_ms=at,
                previous_label=s['label'],label=label,
                source=author_path.name,reason='author_withdrew_distant_immediate_full_H1_entry'))
        revised = deepcopy(s); revised['label'] = label; corrected.append(revised)
        row = dict(scenario_id=sid,split=s['split'],cutoff_ms=at,label=label,
            previous_label=s['label'],previous_action=old['action'],action=new['action'],
            selected_setup=new['selected_setup'],reason=new['reason'],
            explicit_entry_policy=policies.get(sid,'at_confirmation'),
            policy_is_supervision_not_model_output=sid in policies,
            setup_expiry=new['setup_expiry'],pre_daily_reclaim=new.get('pre_daily_reclaim'))
        rows.append(row)
        if old['action'] != new['action']:
            changes.append(row)
        counter=counts[s['split']]; counter['states']+=1
        if label == 'wait':
            counter['verified_waits']+=1
            counter['old_signals_on_verified_waits']+=old['execution_signal']
            counter['new_signals_on_verified_waits']+=new['execution_signal']
        elif label in ('long','short'):
            counter['positive_boundary_labels']+=1
            counter['old_correct_boundary_actions']+=old['action']==label
            counter['new_correct_boundary_actions']+=new['action']==label
    (out/'training_states.jsonl').write_bytes(rewrite_label_bytes(raw,corrected))
    write(out/'label_changes.json',labels)
    write(out/'boundary_predictions.json',rows)
    prior=json.loads((t/'author_283_zone_20261002/evaluation/minute_replay.json').read_text(encoding='utf-8'))
    minutes=[]; minute_changes=[]
    for old in prior:
        sid=old['scenario_id']
        if sid in reviewed_ids:
            path=out/'minutes/195.json' if sid==195 else Path(old['history_path'])
            current,_=minute_replay(path,cases[sid],histories[sid],state_map,model,policies[sid])
            current['replay_fresh_for_this_revision']=True
            current['pre_daily_reclaim_cannot_change_window']=True
        else:
            current=deepcopy(old)
            current['replay_fresh_for_this_revision']=False
            current['reuse_reason']='Unchanged model and explicit policy; window before24h; new reclaim only changed case143 at D1 permission in all2433 boundary audit.'
            if digest(Path(old['history_path']))!=old['history_sha256']:
                raise ValueError('reused_minute_history_changed')
        before_events=old['emitted_once']['author_policy']
        after_events=current['emitted_once']['author_policy']
        def identities(events):
            return [(x['observed_at_ms'],x['price'],x['action']) for x in events]
        if identities(before_events)!=identities(after_events):
            minute_changes.append(dict(scenario_id=sid,previous=before_events,current=after_events))
        minutes.append(current)
    write(out/'minute_replay.json',minutes)
    checks=dict(all404_cases_and2433_states=len(cases)==404 and len(rows)==2433,
        latest_author_only_two_boundary_labels_changed=len(labels)==2,
        boundary_action_changes_only129143195={r['scenario_id'] for r in changes}=={129,143,195},
        no_signals_on_verified_waits=all(v['new_signals_on_verified_waits']==0 for v in counts.values()),
        first195_observed_zone_is0114=next(a for a in minutes if a['scenario_id']==195)['emitted_once']['author_policy'][0]['observed_at_ms']==1773623640000,
        case129_no_observed_signal=not next(a for a in minutes if a['scenario_id']==129)['emitted_once']['author_policy'],
        case129_no_zone_after_full_H1_before30h=(audited[129]['no_later_zone_entry_before_30h_proved']
            and not audited[129]['H1_zone_range_witnesses']
            and audited[129]['post_permission_H1_count']==30
            and audited[129]['post_confirmation_H1_count']==28
            and audited[129]['expiry_decision']['setup_expiry']['expired']),
        case195_first_quote_is_causal=audited[195]['future_truncation_preserves_first_zone_decision'],
        other_minute_policies_and_model_unchanged={x['scenario_id'] for x in minute_changes}=={129,195},
        lifetime30h_every_boundary=all(r['setup_expiry']['lifetime_ms']==30*3600000 for r in rows),
        features_and_splits_unchanged=all({k:v for k,v in s.items() if k!='label'}=={k:v for k,v in n.items() if k!='label'} for s,n in zip(states,corrected)))
    # case129's full 30h no-touch evidence is stored and checked independently
    # in market_audit.json; no absence of an hourly signal is used as proof.
    if not all(checks.values()): raise ValueError(checks)
    for name,sha in source_sha.items():
        if digest(t/name)!=sha: raise ValueError('source_changed:'+name)
    for name,sha in code_sha.items():
        if digest(Path(name))!=sha: raise ValueError('code_changed:'+name)
    report=dict(status='latest_author_policies_and_pre_D1_reclaim_evaluated',
        created_utc=datetime.now(timezone.utc).isoformat(),scenario_count=len(cases),state_count=len(rows),
        explicit_policies=policies,automatic_policy_selector_trained=False,
        runtime_function='knowledge_bot.scenario_pre_daily_reclaim.predict_with_pre_daily_reclaim',
        model='unified_setup_candidate/model.json',model_retrained=False,
        summary=counts,boundary_action_changes=changes,label_changes=labels,
        minute_changes=minute_changes,minute_count=sum(a['minute_count'] for a in minutes),
        minute_scenario_count=len(minutes),fresh_minute_case_ids=sorted(reviewed_ids),
        historical_minute_evidence_reused_for_other_cases=True,all_minutes_replayed_fresh=False,
        source_sha256=source_sha,code_sha256=code_sha,preparation=preparation,checks=checks,
        boundary_scores_are_not_trade_recall=True,exact_order_fill_assumed=False,
        profitability_recomputed=False,automatic_order_execution_allowed=False,
        overall_goal_complete=False)
    write(out/'report.json',report)
    write(out/'verification.json',dict(checks=checks,source_sha256=source_sha,code_sha256=code_sha,
        artifacts_sha256={name:digest(out/name) for name in ('report.json','boundary_predictions.json',
            'training_states.jsonl','label_changes.json','minute_replay.json')}))
    print(json.dumps(dict(summary=counts,changes=[r['scenario_id'] for r in changes],
        minute_changes=minute_changes,checks=checks),indent=2),flush=True)


if __name__=='__main__':run()
