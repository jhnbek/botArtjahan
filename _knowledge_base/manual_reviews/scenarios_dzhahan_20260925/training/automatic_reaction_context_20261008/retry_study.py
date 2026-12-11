"""Isolated research of independent ATR waves; never a production retry policy.

--prepare-events requires the frozen current public executor. --simulate uses
those saved causal event lists and the existing portfolio outcome engine.
All output names begin retry_. Existing model, labels, runtime and consume_once
memory are never changed. The13 selected LP contexts are a source-reviewed
subset, not the full general tied-D1/chop rule or a blind profitability sample.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
from hashlib import sha256
import json
import math
from pathlib import Path
import sys

OUT=Path(__file__).resolve().parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
T=OUT.parent
sys.path.insert(0,str(ROOT));sys.dont_write_bytecode=True
HOUR=3_600_000;DAY=86_400_000;MINUTE=60_000
REARMS=('below_previous_frozen_ATR_trigger','return_incoming_side_of_level')
POLICIES=('A_first_wave','B_second_wave_only','C_third_wave_only','D_after_stop_max_2','E_after_stop_max_3')


def digest(path):return sha256(Path(path).read_bytes()).hexdigest()
def read(path):return json.loads(Path(path).read_text(encoding='utf-8'))
def utc(at):return datetime.fromtimestamp(at/1000,timezone.utc).isoformat()
def write(path,value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
def positive(x):return type(x) in (int,float) and math.isfinite(x) and x>0


class WaveCounter:
    """Research rearm semantics. A held quote or changing ATR is not a new wave."""
    def __init__(self,level,direction,permission,deadline,rearm):
        if not positive(level) or direction not in ('long','short') or rearm not in REARMS:
            raise ValueError('invalid_research_wave_context')
        if type(permission) is not int or type(deadline) is not int or deadline!=permission+30*HOUR:
            raise ValueError('original_30h_deadline_required')
        self.level=level;self.side=direction;self.sign=1 if direction=='long' else -1
        self.permission=permission;self.deadline=deadline;self.rearm=rearm
        self.previous=None;self.last_attempt=None;self.armed=None;self.count=0

    def observe(self,*,observed_at_ms,price,ATR,context_eligible):
        if type(observed_at_ms) is not int or observed_at_ms<self.permission or not positive(price) or not positive(ATR) or type(context_eligible) is not bool:
            raise ValueError('invalid_research_wave_quote')
        quote=(observed_at_ms,price,ATR,context_eligible)
        if self.previous is not None:
            if observed_at_ms<self.previous[0]:raise ValueError('out_of_order_wave_quote')
            if observed_at_ms==self.previous[0]:
                if quote!=self.previous:raise ValueError('conflicting_duplicate_wave_quote')
                return None
        previous=self.previous;self.previous=quote
        if observed_at_ms>=self.deadline:return None
        trigger=self.level+self.sign*ATR
        if self.last_attempt is not None and self.armed is None and previous is not None:
            reset=self.last_attempt['threshold_price'] if self.rearm==REARMS[0] else self.level
            # An actual price crosses back through a fixed anchor. ATR changes
            # never shift this rearm boundary. Equality remains on trigger side.
            if self.sign*(previous[1]-reset)>=0 and self.sign*(price-reset)<0:
                self.armed=dict(observed_at_ms=observed_at_ms,price=price,reset_price=reset,
                                criterion=self.rearm,prior_wave=self.count)
        if not context_eligible:return None
        beyond=self.sign*(price-trigger)>=0 or math.isclose(price,trigger,rel_tol=1e-12)
        if not beyond:return None
        if self.last_attempt is not None:
            if self.armed is None or previous is None:return None
            # The price itself must cross CURRENT threshold outward. If ATR
            # shrinks below a stationary/already-beyond quote, no new attempt.
            if not (self.sign*(previous[1]-trigger)<0 and self.sign*(price-previous[1])>0):return None
        self.count+=1
        event=dict(wave=self.count,observed_at_ms=observed_at_ms,observed_at_utc=utc(observed_at_ms),
                   direction=self.side,price=price,ATR=ATR,threshold_price=trigger,
                   rearm_evidence=self.armed,research_only=True,exact_fill_assumed=False,
                   quote_source='actual_M1_open',original_deadline_ms=self.deadline)
        self.last_attempt=event;self.armed=None
        return event


def atr_stop_signal(event,*,symbol,level,permission,source_refs):
    """Explicit research adapter: the new trigger is an ATR entry for stop2."""
    return dict(symbol=symbol,observed_at_ms=event['observed_at_ms'],entry=event['price'],
        direction=event['direction'],level=level,permission_ms=permission,
        signal_id=f"research_ATR_wave:{symbol}:{permission}:{event['direction']}:{event['wave']}",
        setup='research_ATR_wave',condition={'trigger':'observed_one_H1_ATR'},
        source_runtime_trigger='observed_one_H1_ATR_after_chop',
        stop_adapter_classification='explicit_ATR_alias_for_frozen_structural_stop',source_refs=source_refs)


def source_bundle():
    paths=[OUT/'author_general_chop_rule.json',OUT/'repeat_attempt_source_scope.json',OUT/'retry_data_verification.json',
           OUT/'context_comparison.json',T/'ACTIVE_SCENARIO_MODEL.json',OUT/'review_inputs.json',Path(__file__)]
    sources={p.relative_to(ROOT).as_posix():digest(p) for p in paths}
    sources.update({p.relative_to(ROOT).as_posix():digest(p) for p in (ROOT/'knowledge_bot').glob('*.py')})
    return sources


def assert_sources(sources):
    for rel,value in sources.items():assert digest(ROOT/rel)==value,rel


def prepare_events():
    from knowledge_bot.active_scenario_model import predict_active_scenario
    from knowledge_bot.align_scenario_market import COLLECTION
    from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
    from knowledge_bot.scenario_automatic_chop_atr import _observe_directional_chop
    sources=source_bundle()
    data_verification=read(OUT/'retry_data_verification.json');assert data_verification['all_checks_passed']
    assert_sources(data_verification['source_sha256'])
    sources.update(data_verification['source_sha256'])
    checkpoint=read(OUT/'source_checkpoint/TRAINING_STATE.json')
    maps={k:read(T/path) for k,path in checkpoint['current_context_review_inputs'].items()}
    maps['reverse_lp_atr_review']=read(OUT/'review_inputs.json')
    assert maps['reverse_lp_atr_review']=={},'Automatic general route should not require old185/307 reviewed family.'
    for k,path in checkpoint['current_context_review_inputs'].items():sources[(T/path).relative_to(ROOT).as_posix()]=digest(T/path)
    cases={r['scenario_id']:r for r in [json.loads(s) for s in (T/'market_v2/cases.jsonl').read_text(encoding='utf-8').splitlines()]}
    sources[(T/'market_v2/cases.jsonl').relative_to(ROOT).as_posix()]=digest(T/'market_v2/cases.jsonl')
    labels_path=T/'d1_tie260_quarantine_20261008/training_states.jsonl'
    sources[labels_path.relative_to(ROOT).as_posix()]=digest(labels_path)
    labels=[json.loads(s) for s in labels_path.read_text(encoding='utf-8').splitlines()]
    bounds={r['scenario_id']:r['snapshot']['sides']['long']['confirmation']['level_bounds'] for r in labels}
    selected=read(OUT/'context_comparison.json')['records'];all_records=[]
    for row in selected:
        sid=row['scenario_id'];c=cases[sid];level=c['level'];side=row['opposite_breakout_direction'];sign=1 if side=='long' else -1
        permission=c['signal_d1_open_time_ms']+DAY;deadline=permission+30*HOUR
        history={tf:load_case_history(COLLECTION,c,tf) for tf in ('daily','hourly')}
        for tf in history:sources[(COLLECTION/c['source_'+tf+'_cache']).relative_to(ROOT).as_posix()]=digest(COLLECTION/c['source_'+tf+'_cache'])
        d,h=history['daily'],history['hourly'];kwargs={k:v.get(str(sid)) for k,v in maps.items()}
        minutes=read(OUT/'retry_data'/f'{sid}_1m.json')['bars'];contexts=[]
        for hour in range(30):
            cutoff=permission+hour*HOUR
            price=next(b['close'] for b in h if b['close_time_ms']==cutoff)
            base=predict_active_scenario(d,h,level,cutoff,c['signal_d1_open_time_ms'],
                level_bounds=bounds[sid],price_event={'price':price,'observed_at_ms':cutoff},
                market_symbol=c['market_symbol'],market_category=c['market_category'],**kwargs)
            observation=_observe_directional_chop(h,level,cutoff,c['signal_d1_open_time_ms'],side,level_bounds=bounds[sid])
            assert observation['direction']==side
            counts=base['prerequisite_majority']['counts'];block=[];old=base.get('execution_condition') or {}
            if counts['long']<=0 or counts['long']!=counts['short']:block.append('not_positive_D1_tie')
            # The new general rule does not require a LP/return-loss classifier.
            # These13 histories and fixed study sides were selected beforehand
            # from the broad LP-context comparison, not from trade outcomes.
            if not observation['chop_latched_within_original_D1_lifetime']:block.append('chop_not_yet_known')
            if (base.get('confirmation_zone_policy') or {}).get('entry_policy')=='after_full_H1_zone' or (base.get('automatic_confirmation_zone_selection') or {}).get('selected_policy')=='after_full_H1_zone':block.append('full_H1_zone_obligation')
            if (base.get('reviewed_confirmation_zone') or {}).get('applies'):block.append('reviewed_zone_obligation')
            if (base.get('extended_confirmation_retest') or {}).get('applies') or old.get('full_H1_or_ATR_alone_sufficient') is False or old.get('one_ATR_entry_permitted') is False:block.append('explicit_confirmation_or_retest_obligation')
            inherited=base.get('prior_atr_chop') or {}
            if observation['prior_ATR_chop']['applies'] or (inherited.get('direction') in (None,side) and (inherited.get('applies') or inherited.get('block_ATR_entry'))):block.append('prior_ATR_confirmation_obligation')
            review=kwargs['daily_direction_review']
            if review is not None and review['confirmed_direction']!=side:block.append('explicit_D1_direction_opposes_candidate')
            atr=observation['current_closed_H1_author_ATR']['value']
            contexts.append(dict(cutoff_ms=cutoff,known_at_utc=utc(cutoff),eligible=not block,blockers=block,
                D1_counts=counts,direction=side,ATR=atr,threshold_price=level+sign*atr,
                level_bounds=bounds[sid],first_chop_ms=observation['first_post_D1_chop_known_at_ms'],
                public_action=base['action'],public_selected_setup=base['selected_setup'],
                public_execution_signal=base['execution_signal'],
                automatic_context_status=(base.get('automatic_chop_atr') or {}).get('status'),
                public_observation_is_independent_quote_not_policy_override=True,
                no_reaction_required=False,original_LP_return_loss_not_required=True))
        wave_sets={}
        for rearm in REARMS:
            counter=WaveCounter(level,side,permission,deadline,rearm);waves=[]
            for b in minutes:
                at=b['open_time_ms']
                if at>=deadline:break
                ctx=contexts[(at-permission)//HOUR]
                edge=bounds[sid][1] if sign==1 else bounds[sid][0]
                event=counter.observe(observed_at_ms=at,price=b['open'],ATR=ctx['ATR'],
                    context_eligible=ctx['eligible'] and sign*(b['open']-edge)>0)
                if event is not None:event['context_cutoff_ms']=ctx['cutoff_ms'];waves.append(event)
            wave_sets[rearm]=waves
        all_records.append(dict(scenario_id=sid,symbol=c['market_symbol'],category=c['market_category'],split=c['split'],
            level=level,direction=side,permission_ms=permission,deadline_ms=deadline,end_ms=permission+78*HOUR,
            contexts=contexts,waves=wave_sets,source_daily_cache=c['source_daily_cache'],source_hourly_cache=c['source_hourly_cache']))
        print(f"ATR waves {sid}: "+', '.join(f'{k}={len(v)}' for k,v in wave_sets.items()),flush=True)
    assert_sources(sources)
    write(OUT/'retry_events.json',dict(schema='isolated_causal_ATR_wave_research_v1',records=all_records,
        records_count=len(all_records),H1_public_snapshots=30*len(all_records),minute_open_observations=30*60*len(all_records),
        subset_scope='13 preselected LP-context episodes; candidate direction opposite original LP. General author rule is broader and permits other cases/directions.',
        not_full_active_strategy_or_consume_once_replay=True,no_fabricated_WAIT_used=True,
        first_event='First eligible observed M1 open beyond current1ATR.',
        subsequent_event='Fixed previous trigger or original level must be crossed back, then actual price crosses current1ATR outward; ATR shrink alone is insufficient.',
        rearm_is_research_choice_not_confirmed_author_rule=True,source_sha256=sources))


def simulate_policy(waves,policy,simulate_one):
    """Selection never uses future profit to choose skipped first/second waves."""
    if policy not in POLICIES:raise ValueError('unknown_research_policy')
    if policy in POLICIES[:3]:
        index=POLICIES.index(policy)
        if len(waves)<=index:return dict(trades=[],open_positions=[],rejections=[],selected_wave_ids=[],
            skipped_wave_ids=[w['wave'] for w in waves],ending_equity=10000.,no_requested_wave=True)
        chosen=waves[index];result=simulate_one(chosen,10000.)
        return {**result,'selected_wave_ids':[chosen['wave']], 'skipped_wave_ids':[w['wave'] for w in waves[:index]],'no_requested_wave':False}
    max_entries=2 if policy==POLICIES[3] else 3
    trades=[];opened=[];rejections=[];selected=[];cash=10000.;last_stop_known=None
    for wave in waves:
        if len(selected)>=max_entries:break
        if selected and (last_stop_known is None or wave['observed_at_ms']<=last_stop_known):continue
        outcome=simulate_one(wave,cash);selected.append(wave['wave'])
        trades.extend(outcome['trades']);opened.extend(outcome['open_positions']);rejections.extend(outcome['rejections'])
        cash=outcome['ending_equity']
        if outcome['rejections'] or outcome['open_positions'] or not outcome['trades']:break
        latest=outcome['trades'][-1]
        if latest['exit_reason'] not in ('stop','gap_stop'):break
        # Recorded at the end of the stop minute if exact touch order is unknown.
        # Equal-time reentry is rejected; no intraminute ordering is invented.
        last_stop_known=latest['exit_time_ms']
    return dict(trades=trades,open_positions=opened,rejections=rejections,selected_wave_ids=selected,
        skipped_wave_ids=[],ending_equity=cash,no_requested_wave=not waves,
        same_D1_context_after_structural_stop_is_research_assumption=True,
        no_guarantee_H1_picture_survives_stop=True)


def simulate():
    from knowledge_bot.research_portfolio_report import structural_stop
    from knowledge_bot.research_portfolio import simulate_portfolio
    from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
    from knowledge_bot.align_scenario_market import COLLECTION
    events=read(OUT/'retry_events.json');assert_sources(events['source_sha256'])
    data_verification=read(OUT/'retry_data_verification.json');assert data_verification['all_checks_passed']
    assert_sources(data_verification['source_sha256'])
    sources=source_bundle();sources[(OUT/'retry_events.json').relative_to(ROOT).as_posix()]=digest(OUT/'retry_events.json')
    sources.update(data_verification['source_sha256'])
    manifest=read(OUT/'retry_data_request_manifest.json');jobs={j['scenario_id']:j for j in manifest['requests']}
    cases={r['scenario_id']:r for r in [json.loads(s) for s in (T/'market_v2/cases.jsonl').read_text(encoding='utf-8').splitlines()]}
    instruments=read(OUT/'retry_data/instruments.json')['instruments'];outputs=[]
    for episode in events['records']:
        sid=episode['scenario_id'];symbol=episode['symbol'];c=cases[sid]
        minutes=read(OUT/'retry_data'/f'{sid}_1m.json')['bars']
        funding_data=read(OUT/'retry_data'/f'{sid}_funding.json')
        funding=[dict(symbol=symbol,observed_at_ms=f['timestamp_ms'],rate=f['funding_rate'],price=f['price'],
            price_observed_at_ms=f['timestamp_ms'],price_source=f['price_source'],source_refs=[str((OUT/'retry_data'/f'{sid}_funding.json').relative_to(ROOT))]) for f in funding_data['events']]
        hourly=load_case_history(COLLECTION,c,'hourly');daily=load_case_history(COLLECTION,c,'daily')
        tick=float(instruments[symbol]['priceFilter']['tickSize'])
        for rearm,waves in episode['waves'].items():
            for stop_variant in ('last_level_interaction','confirmation_or_last_H1'):
                for target in (2,3):
                    cache={}
                    def one(wave,balance):
                        cache_key=(wave['wave'],balance)
                        if cache_key in cache:return cache[cache_key]
                        signal=atr_stop_signal(wave,symbol=symbol,level=episode['level'],permission=episode['permission_ms'],
                            source_refs=[str((OUT/'retry_events.json').relative_to(ROOT))])
                        stop,evidence=structural_stop(signal,hourly,daily,tick,stop_variant)
                        if stop is None:return dict(trades=[],open_positions=[],rejections=[dict(wave=wave['wave'],reason='no_valid_causal_structural_stop',evidence=evidence)],ending_equity=balance)
                        signal.update(stop=stop,stop_evidence=evidence)
                        result=simulate_portfolio([signal],{symbol:minutes},start_ms=wave['observed_at_ms'],end_ms=episode['end_ms'],
                            initial_equity=balance,fixed_risk_money=100,target_r=target,fee_rate=.00055,slippage_fraction=.0001,
                            max_gross_leverage=3,funding_events=funding,funding_coverage_complete=True,instrument_specs={symbol:instruments[symbol]})
                        for t in result['trades']+result['open_positions']:t.update(wave=wave['wave'],stop_evidence=evidence)
                        cached=dict(trades=result['trades'],open_positions=result['open_positions'],rejections=result['rejected_signals'],
                            ending_equity=result['ending_marked_equity'])
                        cache[cache_key]=cached;return cached
                    for policy in POLICIES:
                        result=simulate_policy(waves,policy,one)
                        selected_signals=[];stop_rejections=[]
                        for wave in waves:
                            if wave['wave'] not in result['selected_wave_ids']:continue
                            signal=atr_stop_signal(wave,symbol=symbol,level=episode['level'],permission=episode['permission_ms'],
                                source_refs=[str((OUT/'retry_events.json').relative_to(ROOT))])
                            stop,evidence=structural_stop(signal,hourly,daily,tick,stop_variant)
                            if stop is None:stop_rejections.append(dict(wave=wave['wave'],reason='no_valid_causal_structural_stop',evidence=evidence));continue
                            signal.update(stop=stop,stop_evidence=evidence,wave=wave['wave']);selected_signals.append(signal)
                        # One whole-episode rerun gives drawdown, funding and
                        # fees along the same sequential equity path. Do not
                        # add independent per-trade maximum drawdowns.
                        whole=simulate_portfolio(selected_signals,{symbol:minutes},start_ms=episode['permission_ms'],end_ms=episode['end_ms'],
                            initial_equity=10000.,fixed_risk_money=100,target_r=target,fee_rate=.00055,slippage_fraction=.0001,
                            max_gross_leverage=3,funding_events=funding,funding_coverage_complete=True,instrument_specs={symbol:instruments[symbol]})
                        assert math.isclose(whole['ending_marked_equity'],result['ending_equity'],rel_tol=1e-12,abs_tol=1e-8)
                        assert len(whole['trades'])==len(result['trades']) and len(whole['open_positions'])==len(result['open_positions'])
                        by_id={s['signal_id']:s for s in selected_signals}
                        for trade in whole['trades']+whole['open_positions']:
                            signal=by_id[trade['signal_id']];trade.update(wave=signal['wave'],stop_evidence=signal['stop_evidence'])
                        result.update(trades=whole['trades'],open_positions=whole['open_positions'],
                            rejections=stop_rejections+whole['rejected_signals'],
                            total_fees=whole['total_fees'],estimated_funding_cashflow=whole['estimated_funding_cashflow'],
                            max_observed_drawdown_money=whole['max_observed_drawdown_money'],
                            max_observed_drawdown_fraction=whole['max_observed_drawdown_fraction'],
                            equity_curve=whole['equity_curve'],cash_events=whole['cash_events'],
                            sequential_selection_matches_whole_episode_replay=True)
                        first_outcome=one(waves[0],10000.) if waves else None
                        missed_first_winner=bool(policy in POLICIES[1:3] and first_outcome and any(t['net_pnl']>0 for t in first_outcome['trades']))
                        trades=result['trades'];opens=result['open_positions']
                        result.update(scenario_id=sid,symbol=symbol,rearm=rearm,stop_variant=stop_variant,target_R=target,policy=policy,
                            wave_count=len(waves),closed_count=len(trades),censored_open_count=len(opens),
                            stops=sum(t['exit_reason'] in ('stop','gap_stop') for t in trades),
                            target_hits=sum(t['exit_reason'] in ('target','gap_target') for t in trades),
                            net_wins=sum(t['net_pnl']>0 for t in trades),
                            ambiguous_stop_target_minutes=sum(bool(t.get('ambiguous_stop_and_target')) for t in trades),
                            closed_net_pnl=sum(t['net_pnl'] for t in trades),marked_pnl=result['ending_equity']-10000,
                            independent_episode_start_balance=10000,price_risk_per_simulated_entry=100,
                            skipped_first_wave_would_have_been_net_winner=missed_first_winner,
                            financial_return_of_shared_account=False)
                        outputs.append(result)
        print(f"Outcomes {sid}:40 paired variants",flush=True)
    aggregate=[]
    for rearm in REARMS:
        for stop in ('last_level_interaction','confirmation_or_last_H1'):
            for target in (2,3):
                for policy in POLICIES:
                    selected=[r for r in outputs if (r['rearm'],r['stop_variant'],r['target_R'],r['policy'])==(rearm,stop,target,policy)]
                    row=dict(rearm=rearm,stop_variant=stop,target_R=target,policy=policy,episodes=len(selected),
                        episodes_with_trade=sum(bool(r['trades'] or r['open_positions']) for r in selected),
                        episodes_without_requested_wave=sum(r['no_requested_wave'] for r in selected),
                        rejected_attempts=sum(len(r['rejections']) for r in selected))
                    for k in ('closed_count','censored_open_count','stops','target_hits','net_wins','ambiguous_stop_target_minutes','closed_net_pnl','marked_pnl'):row[k]=sum(r[k] for r in selected)
                    for k in ('total_fees','estimated_funding_cashflow'):row[k]=sum(r[k] for r in selected)
                    row['skipped_first_net_winners']=sum(r['skipped_first_wave_would_have_been_net_winner'] for r in selected)
                    row['worst_individual_episode_drawdown_money']=max(r['max_observed_drawdown_money'] for r in selected)
                    row['worst_individual_episode_drawdown_fraction']=max(r['max_observed_drawdown_fraction'] for r in selected)
                    row['net_win_rate_closed_only']=row['net_wins']/row['closed_count'] if row['closed_count'] else None
                    row['sum_independent_episode_pnl_not_shared_account_return']=True
                    aggregate.append(row)
    assert_sources(sources)
    write(OUT/'retry_results.json',dict(schema='isolated_ATR_second_third_attempt_outcome_study_v1',records=outputs,aggregate=aggregate,
        limitations=['13 retrospective selected LP-context examples, not blind test or whole active strategy.',
            'Each scenario starts with independent$10000; sum of episodePnL is not one account return.',
            'No active retry policy selected or consume_once memory reset.',
            'SkippingfirstN and retryingafterstop are separate policies; attempts use actual observed rearm/cross.',
            'D/E assume original D1context sufficient after a structural stop; KB does not establish survival of the H1picture.',
            'Entry observations are M1opens; transient intraminute triggers can be missed.',
            'Within-minute stop/target order unknown: stop first, ambiguous flag retained.',
            '30h entry lifetime never resets; positions still open at78h censored, not forced closed.',
            'Fee.055% and adverse slip.01% per side are assumptions; actual funding uses markH1open proxy.',
            'Current tick/quantity filters assumed historical; no liquidation simulation.',
            'Fewer stops may result from fewer trades and missed winners; compare coverage, targets, censored cases and PnL together.'],
        source_sha256=sources,automatic_order_execution_allowed=False,active_policy_changed=False))
    write(OUT/'retry_study_verification.json',dict(all_checks_passed=True,episodes=13,variants=40,episode_variant_records=len(outputs),
        source_sha256=sources,artifacts_sha256={'retry_events.json':digest(OUT/'retry_events.json'),'retry_results.json':digest(OUT/'retry_results.json')},
        original_lifetime_hours=30,outcome_observation_hours=78,excluded_scenario_ids=[260],
        no_models_labels_runtime_or_signal_journal_changed=True))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prepare-events',action='store_true');parser.add_argument('--simulate',action='store_true')
    args=parser.parse_args();sys.stdout.reconfigure(encoding='utf-8')
    if not args.prepare_events and not args.simulate:parser.error('Select --prepare-events or --simulate')
    if args.prepare_events:prepare_events()
    if args.simulate:simulate()


if __name__=='__main__':main()
