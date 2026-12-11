"""Read-only bounded source assessment and reverse-LP ATR dispatch probe."""
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
from unittest.mock import patch

OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
T = OUT.parent
S = T/'compression215_resume_20261008'
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True
from knowledge_bot.align_scenario_market import COLLECTION
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.prepare_market_training import DAY, HOUR
from knowledge_bot.scenario_author_daily_atr import predict_with_author_daily_atr
from knowledge_bot.scenario_hourly_atr import closed_hourly_atr
from knowledge_bot.train_market_scenario_models import load_prepared_cases
from knowledge_bot import scenario_reviewed_reverse_lp_atr as reverse_module

AUTHOR = 'author_prior_closed_D1_ATR5'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def utc(value):
    return datetime.fromtimestamp(value/1000, timezone.utc).isoformat()


def trim(bar):
    return {k: bar[k] for k in ('open_time_ms','close_time_ms','open','high','low','close')}


def run():
    sources = {}
    def record(path):
        path = Path(path).resolve()
        sources[path.relative_to(ROOT).as_posix()] = sha(path)
        return path
    def read(path):
        return json.loads(record(path).read_text(encoding='utf-8'))
    def excerpt(path, spans):
        path = record(ROOT/path)
        lines = path.read_text(encoding='utf-8').splitlines()
        return dict(path=path.relative_to(ROOT).as_posix(), sha256=sha(path),
                    excerpts=[dict(lines=[lo,hi],text='\n'.join(lines[lo-1:hi])) for lo,hi in spans])
    record(ROOT/'AGENTS.md'); record(ROOT/'TRAINING_HANDOFF.md')
    state = read(T/'TRAINING_STATE.json')
    maps = {key: read(T/name) for key,name in state['current_context_review_inputs'].items()}
    inventory = []
    for key,mapping in maps.items():
        for sid in ('185','307'):
            item = mapping.get(sid)
            if item is None:
                continue
            p = ROOT/item['source_ref']
            if not p.exists():
                p = COLLECTION/item['source_ref']
            record(p)
            assert sha(p) == item['source_sha256']
            inventory.append(dict(scenario_id=int(sid), input_keyword=key,
                mapping=state['current_context_review_inputs'][key], schema=item['schema'],
                source_ref=item['source_ref'], source_sha256=item['source_sha256'],
                explicit_author_supervision=item.get('explicit_author_supervision'),
                known_at_ms=item.get('known_at_ms'), source_quote=item.get('source_quote'),
                remaining_manual_fields={k:v for k,v in item.items() if k in (
                    'direction','confirmed_direction','no_false_breakout_reaction_confirmed',
                    'known_at_ms','forbidden_direction','decision','entry_trigger')}))
    author307 = read(S/'author_307_D1_long_context.json')
    rejection = read(T/'early_entry260_and_chart307_20261007/author_307_rejection.json')
    atr_instructions = read(T/'author_h1_atr_corrections_20260928.json')
    read(T/'direction_entry_260_307_20261007/source_review_185.json')
    read(T/'direction_entry_260_307_20261007/source_review_307.json')
    primary = [
        excerpt('knowledge/catalog/lectures/68b149bb85ef14d2adb891a9a12f82cce9f08c543d98c6abc5d2586d8beec3f4/transcript_segment-0001.md',
                [(97,109),(145,163),(211,227),(273,275)]),
        excerpt('knowledge/catalog/lectures/20dee445cff73c0b6e9820009610618d3d45d6cab70e1e16a40916275c37d52c/transcript_segment-0003.md',
                [(537,549),(693,701)]),
        excerpt('knowledge/catalog/lectures/86d7d1424431851a9554d4ab731f287d9e708c3a8149943e8312192f55cbb1b8/transcript_segment-0001.md',
                [(287,295),(399,407),(573,585),(603,617)]),
        excerpt('knowledge/catalog/lectures/86d7d1424431851a9554d4ab731f287d9e708c3a8149943e8312192f55cbb1b8/transcript_segment-0003.md',
                [(413,429),(445,469)]),
        excerpt('knowledge/catalog/lectures/7f01fdb30f26421a5bbc94e39e6bdad4012561eae97db8d2fba921af24bbd4b8/transcript_segment-0001.md',
                [(235,243),(303,307)]),
        excerpt('knowledge/catalog/lectures/70ed711006c5d8f5a994be9450227b5e47ba37417760d0a24e7be5c841b35777/transcript_segment-0001.md',
                [(589,611)]),
    ]
    cases,_,_ = load_prepared_cases(COLLECTION)
    model = read(T/'unified_setup_candidate/model.json')
    replay = read(S/'minute_replay.json')
    histories = {}
    factual = []
    for sid in (185,307):
        c = next(c for c in cases if c['scenario_id'] == sid)
        d,h = [load_case_history(COLLECTION,c,tf) for tf in ('daily','hourly')]
        histories[sid] = (c,d,h)
        for tf in ('daily','hourly'):
            p = record(COLLECTION/c[f'source_{tf}_cache'])
            assert sha(p) == c[f'source_{tf}_cache_sha256']
        for tf in ('1D','1H'):
            record(COLLECTION/f'images/{tf}_{sid}.jpg')
        permission = c['signal_d1_open_time_ms']+DAY
        signal = next(b for b in d if b['close_time_ms'] == permission)
        review = maps['reverse_lp_atr_review'][str(sid)]
        prefix = [b for b in h if permission <= b['open_time_ms'] and b['close_time_ms'] <= review['known_at_ms']]
        first = next((b for b in prefix if b['close'] > review['level_bounds'][1]), None)
        response = []
        for hour in range(1,8):
            cutoff = permission+hour*HOUR
            b = next(b for b in h if b['close_time_ms'] == cutoff)
            atr = closed_hourly_atr(h,cutoff)['value']
            response.append(dict(close_utc=utc(cutoff), **trim(b),
                H1_ATR_known_at_close=atr, next_observation_long_ATR_threshold=c['level']+atr))
        factual.append(dict(scenario_id=sid, symbol=c['market_symbol'],level=c['level'],
            level_bounds=review['level_bounds'], signal_D1=trim(signal),
            first_closed_H1_beyond_upper_level_band=trim(first),
            first_closed_H1_beyond_upper_level_band_utc=utc(first['close_time_ms']),
            existing_review_known_at_utc=utc(review['known_at_ms']),
            review_known_time_is_assistant_selected_closed_context_not_direct_author_timing_rule=True,
            post_D1_prefix_min_low=min(b['low'] for b in prefix),
            D1_low_not_updated_in_reviewed_H1_prefix=min(b['low'] for b in prefix) >= signal['low'],
            closed_H1_trace=response,
            existing_accepted_M1_signal=next(r for r in replay['results'] if r['scenario_id']==sid)['signals']['accepted'][0]))
    record(ROOT/'knowledge_bot/scenario_reviewed_reverse_lp_atr.py')
    record(ROOT/'knowledge_bot/daily_false_breakout_pipeline.py')
    for name in ('test_reviewed_reverse_lp_atr.py','test_author_hourly_lp_atr.py','test_author_model_schema.py'):
        record(ROOT/'tests'/name)
    runtime_before = {p.relative_to(ROOT).as_posix():sha(p) for p in (ROOT/'knowledge_bot').glob('*.py')}
    original = reverse_module.assess_daily_false_breakout
    observations, dispatch = [], []
    for sid,(c,d,h) in histories.items():
        permission = c['signal_d1_open_time_ms']+DAY
        checks = [(permission+i*HOUR,None,'H1_boundary') for i in range(31)]
        quote = next(r for r in replay['results'] if r['scenario_id']==sid)['signals']['accepted'][0]
        checks.append((quote['observed_at_ms']//HOUR*HOUR,
                       dict(price=quote['price'],observed_at_ms=quote['observed_at_ms']),'actual_M1_accepted_quote'))
        for cutoff,event,kind in checks:
            kwargs = {key:mapping.get(str(sid)) for key,mapping in maps.items()}
            kwargs.update(level_bounds=kwargs['reverse_lp_atr_review']['level_bounds'],price_event=event,
                          market_symbol=c['market_symbol'],market_category=c['market_category'])
            args = (d,h,c['level'],cutoff,c['signal_d1_open_time_ms'],model)
            def spy(*a,**kw):
                legacy = original(*a,**kw)
                author = original(*a,**{**kw,'daily_scale_method':AUTHOR})
                keys = ('status','applies','former_direction','invalidated_at_ms','direction','execution_signal')
                dispatch.append(dict(scenario_id=sid,cutoff_ms=cutoff,kind=kind,
                    passed_daily_scale_method=kw.get('daily_scale_method'),
                    effective_method=kw.get('daily_scale_method','legacy_prior_TR14'),
                    consumed_legacy={k:legacy.get(k) for k in keys},
                    consumed_author={k:author.get(k) for k in keys},
                    consumed_fields_equal=all(legacy.get(k)==author.get(k) for k in keys),
                    author_D1_scale=(author.get('daily_ATR') or {}).get('value'),
                    extra_author_fields=sorted(set(author)-set(legacy))))
                return legacy
            with patch.object(reverse_module,'assess_daily_false_breakout',side_effect=spy):
                before = predict_with_author_daily_atr(*args,**kwargs)
            def authored(*a,**kw):
                return original(*a,**{**kw,'daily_scale_method':AUTHOR})
            with patch.object(reverse_module,'assess_daily_false_breakout',side_effect=authored):
                after = predict_with_author_daily_atr(*args,**kwargs)
            observations.append(dict(scenario_id=sid,cutoff_ms=cutoff,kind=kind,
                observed_at_ms=cutoff if event is None else event['observed_at_ms'],
                entire_public_result_equal=before==after, before_action=before['action'],after_action=after['action'],
                changed_top_level_fields=[k for k in set(before)|set(after) if before.get(k)!=after.get(k)]))
        print('Read-only public dispatch checked',sid,flush=True)
    runtime_after = {name:sha(ROOT/name) for name in runtime_before}
    code_changes = [name for name in runtime_before if runtime_before[name]!=runtime_after[name]]
    assert not code_changes, code_changes
    sources.update(runtime_after)
    code = excerpt('knowledge_bot/scenario_reviewed_reverse_lp_atr.py',[(147,155),(177,190),(219,247)])
    report = dict(schema='next185_307_source_bound_automation_scope_v1',
        created_utc=datetime.now(timezone.utc).isoformat(),runtime_models_state_modified=False,
        source_checkpoint='compression215_resume_20261008',current_context_review_inventory=inventory,
        latest_author_priority=dict(author307=author307,
            prior307_wick_rejection=rejection,
            prior_exact_H1_only_scope_superseded_by_original_D1_episode_guard=True,
            explicit_ATR_entry_instructions=[r for r in atr_instructions['instructions'] if r['scenario_id'] in (185,307)],
            removed_PN264_is_separate_and_not_reintroduced=True),
        primary_sources=primary,factual_cases=factual,
        distinctions=[
            'Original images were inspected:185 D1 requires absence of LP reaction, H1 names no pullback after rise and accumulation;307 H1 names no LP reaction and nearby retest through LP.',
            'A closed H1 beyond the level cancels the old LP side under the existing project convention; it is not by itself an author-confirmed general no-reaction detector.',
            'The supplied one-H1-ATR trigger is already computed from closed history; manual no-reaction review still chooses its context and arming time.',
            '30% in the nearby-retest lecture is a fraction of a specified initial movement; it is not30%ATR or0.3% price proximity.',
            'The source alternates less-than10 and up-to10 bars; no boundary decision at exactly10 is required by these two examples.',
            'The large wick rejection307 has no universal numeric tail/body threshold; the >50%ATR LP-tail level-drawing exception and the deep-LP discussion are separate scopes.',
            'Latest D1LONG307 rejects everySHORT without needing a dangerous-wick detector; an independent eligibleLONG is still required.',
        ],
        one_bounded_automatable_component=dict(
            name='causal_post_D1_LP_response_trace',status='proposal_for_measurement_only_not_a_new_vote_or_entry_rule',
            inputs='Existing verified signal-D1 LP, fixed working level/band, closed H1 prefix and observation cutoff.',
            outputs=['Timestamp/price of first closed H1 beyond the original LP return side.',
                     'Observed post-LP minimum/maximum and whether the original D1 extreme has been updated.',
                     'Elapsed closed bars and known-at timestamp for each measurement.'],
            existing_support='The return-side-loss event already exists in daily_false_breakout_pipeline; factor/reuse this evidence instead of declaring a new strategy.',
            no_new_numeric_threshold=True,not_sufficient_for_no_reaction_vote=True,
            does_not_select_impulse_anchor_or_general_dangerous_wick_threshold=True,
            retains_reviewed_arming_times_and_confirmed_D1_direction=True,
            later_full_detector_requires='Source-bound initial movement anchors or a clearly confirmed additional qualitative rule; neither is selected merely to reproduce these entries.'),
        concrete_optional_author_question=dict(
            needed_for='Replacing the manual no-reaction arming criterion, not for the proposed diagnostic component or preserving existing entries.',
            draft='В №307 первый час 20 апреля 00:00–01:00 опустился до288,29, затем бар03:00–04:00 закрылся299,03 над уровнем298,52. В №185 первый час16 марта уже закрылся0,09794 над уровнем0,0979139. Достаточно ли такого возврата закрытием за уровень, при сохранении лоу дневного ЛП, чтобы считать отсутствие реакции подтверждённым и дальше ждать1H1ATR, или нужен ещё признак? Вход до прохожденияATR я этим не разрешаю.',
            caution='03:00/06:00 in the current review files were closed-context choices by the earlier assistant, not a direct author requirement to wait exactly this many hours.',
            question_sent=False),
        ATR_call_scope_finding=dict(
            status='confirmed_active_missing_keyword_no_runtime_change_made',code=code,
            public_entrypoint='knowledge_bot.scenario_author_daily_atr.predict_with_author_daily_atr',
            inner_call='apply_reviewed_reverse_lp_atr -> assess_daily_false_breakout',
            missing_keyword='daily_scale_method',effective_fallback='legacy_prior_TR14',
            impact_fields=['Original D1 LP detection/candidate direction and return-side-loss validation use legacy geometry in this repeated check.',
                           'The calling route consumes status/former_direction/invalidated_at_ms, not the whole daily_ATR metadata.'],
            active_review_case_ids=sorted(int(x) for x in maps['reverse_lp_atr_review']),
            corpus_scope='404 prepared cases; this inner call is after the no-review early return, so with current review inputs only185/307 can reach it.',
            public_probe_observations=len(observations),dispatch_calls=len(dispatch),
            unchanged_public_observations=sum(r['entire_public_result_equal'] for r in observations),
            current_case_consumed_field_differences=sum(not r['consumed_fields_equal'] for r in dispatch),
            observations=observations,dispatch=dispatch,
            tests_gap='Existing reverse-LP tests cover reviewed routes and guards; H1 author-ATR forwarding tests spy H1 helpers, not this repeated D1 assess call.',
            minimal_fix_proposal='Pass the existing base daily_false_breakout/daily_prerequisite_ledger daily_scale_method to this repeated assess_daily_false_breakout call, defaulting to legacy for historical callers. Add one focused public author-path dispatch spy plus invalid-method test and verify full published corpus.',
            avoids_new_strategy_rules=True,
            limitation='64 exact public observations, not every minute/tick. Unreviewed cases are excluded structurally; no outcome improvement is inferred from numerical consistency.'),
        source_sha256=sources,source_changes_during_probe=code_changes,
        no_adhesion_work_resumed=True,automatic_no_reaction_or_near_retest_detector_not_claimed=True)
    target=OUT/'next185_307_source_scope.json'
    target.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    print(json.dumps(dict(report=target.relative_to(ROOT).as_posix(),sha256=sha(target),
        observations=len(observations),dispatch_calls=len(dispatch),
        public_differences=sum(not r['entire_public_result_equal'] for r in observations)),ensure_ascii=False))


if __name__=='__main__':
    run()
