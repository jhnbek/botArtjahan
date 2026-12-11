"""Read-only diagnosis of selected remaining entry families; no fitting or orders."""
from pathlib import Path
import sys

REPO = next(p for p in Path(__file__).resolve().parents if (p/'knowledge_bot').is_dir())
sys.path.insert(0, str(REPO))

from collections import Counter
from datetime import datetime, timezone
import json
from knowledge_bot.align_scenario_market import COLLECTION, digest
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.prepare_market_training import DAY, HOUR
from knowledge_bot.scenario_breakout_state import replay_breakout_state
from knowledge_bot.scenario_confirmation_zone_policy import predict_with_confirmation_zone_policy
from knowledge_bot.scenario_hourly_atr import closed_hourly_atr
from knowledge_bot.scenario_prior_atr_chop import assess_prior_atr_chop
from knowledge_bot.scenario_setup_expiry import SCENARIO_LIFETIME_MS
from knowledge_bot.train_market_scenario_models import load_prepared_cases


def write(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False)+'\n', encoding='utf-8')


def utc(at):
    return datetime.fromtimestamp(at/1000, timezone.utc).isoformat()


def run():
    c, out = Path(COLLECTION), Path(__file__).parent
    t = c/'training'
    cases = {x['scenario_id']: x for x in load_prepared_cases(c)[0]}
    paths = dict(frozen_predictions=t/'entry_revision_20261002/predictions.jsonl',
        current_30h_states=t/'scenario_expiry_30h_20261002/boundary_states.json',
        current_30h_report=t/'scenario_expiry_30h_20261002/report.json',
        features=t/'unified_setup_candidate/feature_states.jsonl',
        model=t/'unified_setup_candidate/model.json',
        fitting_captions=t/'entry_family_candidate/fitting_caption_labels.json',
        author_expiry=t/'author_setup_expiry_30h_20261002.json',
        author_283=t/'author_confirmation_zone_283_20261002.json')
    source = dict(files={k: dict(path=str(p), sha256=digest(p)) for k,p in paths.items()},
        code_sha256={name: digest(REPO/'knowledge_bot'/name) for name in (
            'scenario_entry_execution.py', 'scenario_prior_atr_chop.py', 'scenario_entry_revision.py',
            'scenario_confirmation_zone_policy.py', 'scenario_setup_expiry.py',
            'daily_false_breakout_pipeline.py', 'scenario_breakout_state.py', 'scenario_hourly_atr.py')},
        audit_script_sha256=digest(Path(__file__)))
    frozen = [json.loads(x) for x in paths['frozen_predictions'].read_text(encoding='utf-8').splitlines()]
    current = json.loads(paths['current_30h_states'].read_text(encoding='utf-8'))
    now = {(x['scenario_id'], x['cutoff_ms']):x for x in current}
    states = {(x['scenario_id'], x['cutoff_ms']):x for x in (
        json.loads(line) for line in paths['features'].read_text(encoding='utf-8').splitlines())}
    model = json.loads(paths['model'].read_text(encoding='utf-8'))
    captions = json.loads(paths['fitting_captions'].read_text(encoding='utf-8'))['records']
    misses = [r for r in frozen if now[(r['scenario_id'],r['cutoff_ms'])]['label_30h'] in ('long','short')
        and now[(r['scenario_id'],r['cutoff_ms'])]['action_30h'] != now[(r['scenario_id'],r['cutoff_ms'])]['label_30h']]
    inventory = dict(boundary_label_action_mismatches=len(misses),
        reason_counts=dict(Counter(r['reason'] for r in misses)),
        pre_hour_proxy_label_count=sum(cases[r['scenario_id']]['entry_resolution']=='pre_hour_proxy_not_exact_intrabar_entry' for r in misses),
        these_are_not_all_proven_missed_trades=True,
        note='A boundary close differs from the following hour price path. Unobserved intrabar fills and universal false-positive trade counts are not inferred.')
    histories, comparisons, observations = {}, [], []

    def context(sid):
        case=cases[sid]
        if sid not in histories:
            histories[sid]={tf:load_case_history(c,case,tf) for tf in ('daily','hourly')}
        permission=case['signal_d1_open_time_ms']+DAY
        bounds=states[(sid,permission)]['snapshot']['sides']['long']['confirmation']['level_bounds']
        return case, histories[sid], permission, bounds

    for sid in (143,173,195,129,241,137,273):
        case, hist, permission, bounds=context(sid)
        h=[b for b in hist['hourly'] if b['close_time_ms']<=permission]
        index=next(i for i in range(len(h)-1,-1,-1) if h[i]['high']<bounds[0])
        start=h[index+1]['open_time_ms'] if index+1<len(h) else permission
        approach=replay_breakout_state(h,case['level'],permission,start,'long',pullback_measure='body')
        first=approach['first_contact']
        origin=(first or {}).get('origin') or approach['approach_origin']
        pulls=[]
        for b in h:
            if origin and b['open_time_ms']>=origin['time_ms'] and b['close']<b['open']:
                atr=closed_hourly_atr(h,b['open_time_ms'])['value']
                ratio=(b['open']-b['close'])/atr
                if ratio>=.5:
                    pulls.append(dict(bar_open_time_ms=b['open_time_ms'], known_at_ms=b['close_time_ms'],
                        bar_open_utc=utc(b['open_time_ms']), body_atr=ratio, atr_at_bar_open=atr))
        full=[dict(open_time_ms=b['open_time_ms'],known_at_ms=b['close_time_ms'],low=b['low'])
            for b in h if b['open_time_ms']>=start and b['low']>bounds[1]]
        hits=[]
        for b in h:
            if b['open_time_ms']<start:
                continue
            atr=closed_hourly_atr(h,b['open_time_ms'])['value']
            if b['high']>=case['level']+atr:
                hits.append(dict(open_time_ms=b['open_time_ms'], known_at_ms=b['close_time_ms'],
                    prior_frozen_atr=atr,threshold=case['level']+atr,high=b['high'],retrospective_range_witness=True))
        comparisons.append(dict(scenario_id=sid,split=case['split'],fit_performed=False,
            daily_permission_ms=permission,daily_permission_utc=utc(permission),level=case['level'],level_bounds=bounds,
            D1_close=h[-1]['close'],distance_fraction=h[-1]['close']/case['level']-1,
            bounded_start_ms=start,approach=approach,historical_opposite_bodies_at_least_half_ATR=pulls,
            pre_D1_full_outgoing_bars=full,historical_ATR_range_witnesses=hits,
            prior_ATR_gate=assess_prior_atr_chop(hist['hourly'],case['level'],permission,
                case['signal_d1_open_time_ms'],'long',level_bounds=bounds),
            frozen_D1_snapshot_long=states[(sid,permission)]['snapshot']['sides']['long'],
            h1_two_bar_false_breakout_feature=states[(sid,permission)]['features'].get('h1_long_false_breakout_two_bar'),
            source_caption=next((r for r in captions if r['scenario_id']==sid),None),
            closed_H1_context=h[-16:]))

    def probe(sid, cutoff, price=None, witness=False):
        case,hist,permission,bounds=context(sid)
        if price is None:
            price=next(b['close'] for b in hist['hourly'] if b['close_time_ms']==cutoff)
        at=cutoff+HOUR-1 if witness else cutoff
        r=predict_with_confirmation_zone_policy(hist['daily'],hist['hourly'],case['level'],cutoff,
            case['signal_d1_open_time_ms'],model,level_bounds=bounds,
            price_event=dict(price=price,observed_at_ms=at))
        row=dict(scenario_id=sid,split=case['split'],fit_eligible=case['split']=='train',fit_performed=False,
            observed_at_ms=at,observed_at_utc=utc(at),closed_H1_cutoff_ms=cutoff,price=price,
            quote_is_historical_boundary_close=not witness,retrospective_range_witness=witness,
            witness_time_is_placeholder_not_actual_hit_time=witness,
            not_added_as_an_exact_execution_label=True,decision=r)
        if witness:
            b=next(b for b in hist['hourly'] if b['open_time_ms']==cutoff)
            row.update(source_hour=b,price_inside_source_hour_range=b['low']<=price<=b['high'])
        observations.append(row)
        return row

    schedule={143:(0,1,2,3),181:(0,1,3,10,11,12,13,14),307:(0,3,4,5,6,7),312:(0,1,2)}
    for sid,hours in schedule.items():
        _,_,permission,_=context(sid)
        for hour in hours:
            probe(sid,permission+hour*HOUR)
    for sid in (307,312):
        case=cases[sid]
        probe(sid,case['decision_time_ms'],case['correction_evidence']['threshold_price'],True)
    case,hist,permission,_=context(181)
    for hour in (10,11):
        cutoff=permission+hour*HOUR
        probe(181,cutoff,case['level']-closed_hourly_atr(hist['hourly'],cutoff)['value'],True)
    for sid in sorted(histories):
        case,hist,permission,bounds=context(sid)
        source['files'][f'case_{sid}_H1']=dict(path=case['source_hourly_cache'],sha256=case['source_hourly_cache_sha256'])
        source['files'][f'case_{sid}_D1']=dict(path=case['source_daily_cache'],sha256=case['source_daily_cache_sha256'])
        for name,sha in case['source_images_sha256'].items():
            if digest(c/name)!=sha:
                raise ValueError('source_image_changed')
            source['files'][f'case_{sid}_{Path(name).stem}']=dict(path=name,sha256=sha)
    p143=next(r for r in observations if r['scenario_id']==143 and r['closed_H1_cutoff_ms']==cases[143]['decision_time_ms'])
    w312=next(r for r in observations if r['scenario_id']==312 and r['retrospective_range_witness'])
    w307=next(r for r in observations if r['scenario_id']==307 and r['retrospective_range_witness'])
    w181=[r for r in observations if r['scenario_id']==181 and r['retrospective_range_witness']]
    checks=dict(current_lifetime_is_30_hours=SCENARIO_LIFETIME_MS==30*HOUR,
        current_state_inventory_is_2433=len(current)==2433,
        all_range_witness_prices_are_inside_source_H1=all(r.get('price_inside_source_hour_range',True) for r in observations),
        case143_model_already_ready_but_execution_wait=p143['decision']['model_readiness']['learned_action']=='long' and p143['decision']['action']=='wait',
        case312_ATR_quote_can_execute_SHORT=w312['decision']['action']=='short',
        case307_ATR_quote_has_no_execution_route=w307['decision']['action']=='wait' and w307['decision']['model_readiness']['learned_action']=='long',
        case181_ATR_quotes_lost_after_branch_cancellation=all(r['decision']['action']=='wait' and r['decision']['daily_breakout_continuation']['status']=='D1_breakout_side_lost' for r in w181),
        test_cases_never_fit=True,exact_intrabar_times_not_invented=True)
    for k,p in paths.items():
        if digest(p)!=source['files'][k]['sha256']:
            raise ValueError('audit_input_changed: '+k)
    for name,sha in source['code_sha256'].items():
        if digest(REPO/'knowledge_bot'/name)!=sha:
            raise ValueError('runtime_changed_during_audit: '+name)
    write(out/'observations.json',observations)
    write(out/'approach_comparison.json',comparisons)
    write(out/'inventory.json',inventory)
    write(out/'verification.json',dict(status='read_only_diagnostic_no_runtime_or_label_changes',
        created_utc=datetime.now(timezone.utc).isoformat(),checks=checks,source=source,
        artifacts_sha256={name:digest(out/name) for name in ('observations.json','approach_comparison.json','inventory.json','README.md')}))
    print(json.dumps(dict(inventory=inventory,checks=checks,observation_count=len(observations)),indent=2))


if __name__=='__main__':
    run()
