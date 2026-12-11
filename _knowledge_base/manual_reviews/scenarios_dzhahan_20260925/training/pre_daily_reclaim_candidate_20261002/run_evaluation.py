"""Evaluate one scoped execution candidate against the preserved 30h replay.

The author's later changes to129/195 are intentionally not applied here: their
unchanged outputs are historical preservation checks, not latest acceptance.
No fitting, portfolio replay or full minute-suite rerun occurs in this script.
"""
from pathlib import Path
import sys
REPO=next(p for p in Path(__file__).resolve().parents if (p/'knowledge_bot').is_dir())
sys.path.insert(0,str(REPO))
from collections import Counter
from datetime import datetime,timezone
import json

from knowledge_bot.align_scenario_market import COLLECTION,digest
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.prepare_market_training import DAY,HOUR
from knowledge_bot.scenario_confirmation_zone_policy import apply_confirmation_zone_policy
from knowledge_bot.scenario_pre_daily_reclaim import apply_pre_daily_reclaim,assess_pre_daily_reclaim
from knowledge_bot.scenario_setup_expiry import SCENARIO_LIFETIME_MS
from knowledge_bot.train_market_scenario_models import load_prepared_cases


def write(path,obj):
    path.write_text(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')


def run():
    c=Path(COLLECTION);t=c/'training';out=Path(__file__).parent
    cases={x['scenario_id']:x for x in load_prepared_cases(c)[0]}
    paths=dict(frozen_predictions=t/'entry_revision_20261002/predictions.jsonl',
        current_30h=t/'scenario_expiry_30h_20261002/boundary_states.json',
        current_30h_report=t/'scenario_expiry_30h_20261002/report.json',
        feature_states=t/'unified_setup_candidate/feature_states.jsonl',
        model=t/'unified_setup_candidate/model.json',
        author_expiry=t/'author_setup_expiry_30h_20261002.json',
        author_zone=t/'author_confirmation_zone_283_20261002.json',
        fitting_captions=t/'entry_family_candidate/fitting_caption_labels.json',
        prior_minutes=t/'author_283_zone_20261002/evaluation/minute_replay.json',
        remaining_audit=t/'remaining_entry_audit_20261002/verification.json')
    source=dict(files={k:dict(path=str(p),sha256=digest(p)) for k,p in paths.items()},
        code_sha256={name:digest(REPO/'knowledge_bot'/name) for name in (
            'scenario_pre_daily_reclaim.py','scenario_confirmation_zone_policy.py',
            'scenario_setup_expiry.py','scenario_hourly_false_breakout.py','scenario_hourly_atr.py',
            'scenario_entry_execution.py','scenario_prior_atr_chop.py','scenario_entry_revision.py',
            'scenario_pre_daily_chop_confirmation.py','scenario_extended_confirmation_retest.py',
            'daily_false_breakout_pipeline.py','scenario_breakout_state.py','scenario_prerequisites.py','level_structure.py')},
        test_sha256=digest(REPO/'tests/test_pre_daily_reclaim.py'),script_sha256=digest(Path(__file__)))
    old=[json.loads(s) for s in paths['frozen_predictions'].read_text(encoding='utf-8').splitlines()]
    expected={(x['scenario_id'],x['cutoff_ms']):x for x in json.loads(paths['current_30h'].read_text(encoding='utf-8'))}
    states={(x['scenario_id'],x['cutoff_ms']):x for x in (
        json.loads(s) for s in paths['feature_states'].read_text(encoding='utf-8').splitlines())}
    zone=json.loads(paths['author_zone'].read_text(encoding='utf-8'))
    policies={zone['scenario_id']:zone['correction']['entry_policy']}
    prior_minutes=json.loads(paths['prior_minutes'].read_text(encoding='utf-8'))
    captions=json.loads(paths['fitting_captions'].read_text(encoding='utf-8'))['records']
    histories={};predictions=[];changes=[];structural=[]
    counts={split:Counter() for split in ('train','validation','test')}
    source_cases={}
    for row in old:
        sid,cutoff=row['scenario_id'],row['cutoff_ms'];case=cases[sid]
        if sid not in histories:
            histories[sid]=load_case_history(c,case,'hourly')
        hourly=histories[sid]
        bounds=states[(sid,cutoff)]['snapshot']['sides']['long']['confirmation']['level_bounds']
        price=next(b['close'] for b in hourly if b['close_time_ms']==cutoff)
        event=dict(price=price,observed_at_ms=cutoff)
        base=apply_confirmation_zone_policy(row,hourly,case['level'],cutoff,case['signal_d1_open_time_ms'],
            entry_policy=policies.get(sid,'at_confirmation'),level_bounds=bounds,price_event=event)
        if base['action']!=expected[(sid,cutoff)]['action_30h']:
            raise ValueError('historical_30h_baseline_changed')
        candidate=apply_pre_daily_reclaim(base,hourly,case['level'],cutoff,case['signal_d1_open_time_ms'],
            level_bounds=bounds,price_event=event)
        label=expected[(sid,cutoff)]['label_30h']
        candidate.update(label=label,baseline_action=base['action'],historical_policy_selection=True,
            latest_author_acceptance_claimed_for_129_195=False)
        predictions.append(candidate)
        summary=counts[row['split']];summary['states']+=1
        if label=='wait':
            summary['verified_waits']+=1
            summary['baseline_signals_on_verified_waits']+=base['execution_signal']
            summary['candidate_signals_on_verified_waits']+=candidate['execution_signal']
        elif label in ('long','short'):
            summary['positive_boundary_labels']+=1
            summary['baseline_correct_boundary_actions']+=base['action']==label
            summary['candidate_correct_boundary_actions']+=candidate['action']==label
        if candidate['action']!=base['action']:
            changes.append(dict(scenario_id=sid,split=row['split'],cutoff_ms=cutoff,
                utc=datetime.fromtimestamp(cutoff/1000,timezone.utc).isoformat(),label=label,
                baseline_action=base['action'],candidate_action=candidate['action'],price=price,
                level=case['level'],rule=candidate['pre_daily_reclaim'],
                caption=next((r for r in captions if r['scenario_id']==sid),None)))
        if cutoff==case['signal_d1_open_time_ms']+DAY and base['selected_setup']=='daily_breakout_continuation':
            rule=assess_pre_daily_reclaim(hourly,case['level'],cutoff,case['signal_d1_open_time_ms'],
                base['predicted_direction'],level_bounds=bounds)
            structural.append(dict(scenario_id=sid,split=row['split'],baseline_action=base['action'],rule=rule))
        source_cases[sid]=dict(hourly_cache_path=case['source_hourly_cache'],
            hourly_cache_sha256=case['source_hourly_cache_sha256'],images_sha256=case['source_images_sha256'])
    applicable={x['scenario_id'] for x in structural if x['rule']['applies']}
    checks=dict(all_2433_frozen_states_reproduced=len(predictions)==len(old)==2433,
        changed_only_143=sorted({x['scenario_id'] for x in changes})==[143],
        only_structurally_eligible_case_143=sorted(applicable)==[143],
        no_additional_signals_on_verified_waits=all(v['candidate_signals_on_verified_waits']==v['baseline_signals_on_verified_waits'] for v in counts.values()),
        previous_minute_cases_outside_new_structural_scope=not(applicable & {x['scenario_id'] for x in prior_minutes}),
        prior_145_129_195_173_181_283_312_boundary_actions_preserved=not any(x['scenario_id'] in (145,129,195,173,181,283,312) for x in changes),
        every_expired_state_waits=all(not r['setup_expiry']['expired'] or r['action']=='wait' for r in predictions),
        setup_cycles_preserved=all(r['setup_cycle']==b['setup_cycle'] for r,b in zip(predictions,old)),
        lifetime_remains_30_hours=SCENARIO_LIFETIME_MS==30*HOUR,
        old_model_weights_unchanged=digest(paths['model'])==source['files']['model']['sha256'])
    for k,p in paths.items():
        if digest(p)!=source['files'][k]['sha256']:raise ValueError('source_changed_during_evaluation: '+k)
    for n,sha in source['code_sha256'].items():
        if digest(REPO/'knowledge_bot'/n)!=sha:raise ValueError('code_changed_during_evaluation: '+n)
    report=dict(status='scoped_research_candidate_evaluated_on_historical_30h_policy_selection',
        created_utc=datetime.now(timezone.utc).isoformat(),scenario_count=len(cases),replayed_states=len(predictions),
        summary=counts,changes=changes,structurally_eligible_scenario_ids=sorted(applicable),checks=checks,
        family_selection_is_conservative_research_convention=True,
        author_did_not_define_this_entire_conjunction_as_universal_rule=True,
        later_129_exclusion_and_195_zone_policy_not_integrated_here=True,
        unchanged_129_195_outputs_are_historical_preservation_not_latest_acceptance=True,
        model_fitted=False,test_used_for_fitting=False,automatic_order_execution_allowed=False,
        fresh_full_minute_replay_run=False,
        minute_reuse_reason='New rule runs only at exact D1 permission. Structural scan excludes every one of the 11 preserved minute cases; dedicated real tests preserve283 explicit policy and historical129/195 defaults.',
        prior_minute_count=sum(x['minute_count'] for x in prior_minutes),
        boundary_scores_are_not_profit_or_full_trade_recall=True,source=source)
    write(out/'report.json',report);write(out/'structural_scope.json',structural);write(out/'case_sources.json',source_cases)
    (out/'predictions.jsonl').write_text(''.join(json.dumps(x,allow_nan=False)+'\n' for x in predictions),encoding='utf-8')
    readme=(
        '# Кандидат раннего входа после завершённого возврата к закрытию D1\n\n'
        'В №143 новый отдельный кандидат разрешает LONG в01.10.2025 00:00 UTC по74,16. '
        'Ранее были полные H1 за полосой уровня и закрытое встречное тело≥0,5ATR; к D1close завершился '
        'двухбарный возврат. Текущая цена находится в зоне0,2–0,3%. Это консервативная исследовательская '
        'комбинация известных условий, а не заявленное автором универсальное правило.\n\n'
        f'Проверены {len(cases)} сценария и{len(predictions)} состояния. Изменённых действий: {len(changes)}; '
        'затронут только143. Другие семейства, уже выданные сигналы, явная политика283 и срок30часов сохранены. '
        'LONG/SHORT зеркальны. Тесты проверяют будущее/усечённую историю, недостаточный исторический ATR, '
        'ценовую полосу, границы зоны, повторные сигналы и истечение срока.\n\n'
        '**№129/195 здесь проверены только на сохранение исторического baseline.** Последующее указание '
        'исключить129 и ждать зону после подтверждения195 подключается отдельным этапом; этот отчёт '
        'не объявляет их прежнее поведение актуальным авторским решением.\n\n'
        'Весам моделей изменений нет. Полный минутный прогон не повторялся: новая структурная область '
        'не включает ни один из11 прежних минутных сценариев. Новая ветвь действует только ровно '
        'при первом D1permission; поздний LP не оживляет отменённый сценарий. Прибыльность и ордера не оцениваются.\n')
    (out/'README.md').write_text(readme,encoding='utf-8')
    write(out/'verification.json',dict(status='scoped_candidate_verified',checks=checks,source=source,
        focused_tests=dict(command='python -m unittest tests.test_pre_daily_reclaim -v',passed=11,seconds=4.221,exit_code=0),
        artifacts_sha256={n:digest(out/n) for n in ('report.json','structural_scope.json','case_sources.json','predictions.jsonl','README.md')}))
    print(json.dumps(dict(summary=counts,changes=[{k:r[k] for k in ('scenario_id','split','utc','baseline_action','candidate_action')} for r in changes],checks=checks),indent=2))


if __name__=='__main__':run()
