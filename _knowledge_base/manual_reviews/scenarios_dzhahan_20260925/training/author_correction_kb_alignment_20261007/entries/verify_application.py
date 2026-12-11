"""Read-only audit of persisted predictions, with one direct current expiry check.

This does not rerun a market backtest or claim an observed quote was a real fill.
Run after build_alignment.py; only files inside this new entries stage are written.
"""
import hashlib
import json
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
T = OUT.parents[1]
sys.path.insert(0, str(ROOT))


def load(p):
    return json.loads(p.read_text(encoding='utf-8'))


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def ref(p, **extra):
    return dict(path=p.relative_to(ROOT).as_posix(), sha256=sha(p), **extra)


def save(name, value):
    (OUT/name).write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')


def main():
    stage=T/'false_breakout_retest307_20261007'
    manifest=load(stage/'verification.json')
    pins=[]
    for category in ('code_sha256','artifacts_sha256'):
        for path, digest in manifest[category].items():
            p=(stage if category=='artifacts_sha256' else ROOT)/path
            pins.append(dict(category=category,path=p.relative_to(ROOT).as_posix(),expected_sha256=digest,
                             actual_sha256=sha(p) if p.exists() else None,
                             matches=p.exists() and sha(p)==digest))
    boundaries=load(stage/'boundary_predictions.json')
    boundary_ref=ref(stage/'boundary_predictions.json')
    current_code_matches=all(p['matches'] for p in pins if p['category']=='code_sha256')
    boundary_pinned=any(p['matches'] and p['path']==boundary_ref['path'] for p in pins)
    assert current_code_matches and boundary_pinned and all(p['matches'] for p in pins), 'Current snapshot differs; do not reuse this claim.'
    checks=[]

    def add(cid,sids,passed,meaning,evidence,kind,limits):
        checks.append(dict(id=cid,scenario_ids=sids,passed=bool(passed),interpretation=meaning,
                           evidence=evidence,verification_kind=kind,limits=limits))

    by_case={sid:[r for r in boundaries if r['scenario_id']==sid] for sid in range(1,410)}
    compact={str(sid):[dict(utc=r['utc'],cutoff_ms=r['cutoff_ms'],label=r['label'],
                          action=r['candidate']['action'],
                          chosen_direction=r['candidate'].get('chosen_direction'),
                          selected_setup=r['candidate'].get('selected_setup'),
                          reason=r['candidate'].get('reason'),
                          setup_expiry=r['candidate'].get('setup_expiry')) for r in rows]
             for sid,rows in by_case.items()}
    add('V95',[95],
        all(r['candidate']['action']=='wait' for r in by_case[95] if r['utc'][11:16]<'03:00')
        and next(r for r in by_case[95] if r['utc'][11:16]=='03:00')['candidate']['action']=='long',
        'В №95 LONG разрешён в 03:00 UTC после закрытия подтверждающего H1 02:00–03:00.',
        [boundary_ref], 'saved_current_wrapper_boundary_predictions_hash_verified',
        'Проверены сохранённые часовые границы; это не новый минутный прогон и не заявка на бирже.')
    for sid in (171,310):
        add(f'V{sid}',[sid],all(r['candidate']['action']=='wait' for r in by_case[sid]),
            f'№{sid}: на всех сохранённых границах WAIT из-за расстояния до уровня; SHORT не заменяет ожидаемый LONG.',
            [boundary_ref], 'saved_current_wrapper_boundary_predictions_hash_verified',
            f'Проверено {len(by_case[sid])} сохранённых границ, от {by_case[sid][0]["utc"]} до {by_case[sid][-1]["utc"]}. Не утверждается отсутствие входа за пределами этого окна.')
    r195=next(r for r in by_case[195] if r['utc'][11:16]=='01:00')
    add('V195boundary',[195],r195['candidate']['action']=='wait' and r195['candidate']['reason']=='wait_observed_zone_after_full_H1',
        'В №195 закрытие полного H1 в 01:00 ещё не разрешает вход далеко от уровня: продолжается ожидание зоны.',
        [boundary_ref], 'saved_current_wrapper_boundary_predictions_hash_verified',
        'Последний сохранённый H1 снимок — 01:00; последующее наблюдаемое попадание в зону проверяется по отдельному историческому M1 replay.')

    replay_path=T/'confirmation_distance_20261002/minute_replay.json'
    replay=load(replay_path)
    expected={159:('17:08','long','full_bar_confirmation'),
              173:('01:41','long','daily_breakout_continuation'),
              195:('01:14','long','confirmed_H1_zone_entry'),
              283:('01:03','long','confirmed_H1_zone_entry'),
              323:('10:10','long','post_chop_retouch')}
    historical=[]
    for sid,(hm,direction,setup) in expected.items():
        r=next(x for x in replay if x['scenario_id']==sid)
        history=Path(r['history_path'])
        history_matches=history.exists() and sha(history)==r['history_sha256']
        events=r['emitted_once']['author_policy']
        assert history_matches
        first=events[0] if events else {}
        ok=first.get('utc','')[11:16]==hm and first.get('action')==direction and first.get('setup')==setup
        evidence=[ref(replay_path,json_selector=f'scenario_id={sid}/emitted_once/author_policy'),ref(history)]
        historical.append(dict(scenario_id=sid,first_observed_event=first,
                               minute_history_hash_matches=history_matches,evidence=evidence))
        add(f'V{sid}minute',[sid],ok,
            f'Историческое применение №{sid}: первое сохранённое наблюдение {hm} UTC, {direction.upper()}, ветка {setup}.',
            evidence,'historical_M1_replay_hash_verified_not_rerun_on_current_wrapper',
            'Сохранённый прогон 02.10.2026. Наблюдались M1 open/close; точный тик и исполнение ордера не известны. Поздние обёртки проверены отдельно на сохранённых H1 границах; свежий M1 replay этой ветки не запускался.')
    modern=load(stage/'minute_replay.json')
    for sid in (260,307):
        r=next(x for x in modern['cases'] if x['scenario_id']==sid)
        events=r['per_side_consumed_events_candidate']
        first=events[0]
        ok=first['utc'][11:16]=='06:01' and first['candidate']['action']=='long' and all(e['candidate']['action']!='short' for e in events)
        add(f'V{sid}minute',[sid],ok,
            f'№{sid}: сохранённый текущий replay даёт LONG в 06:01; для №307 отвергнутый ранний SHORT не потребляет сценарий.',
            [ref(stage/'minute_replay.json',json_selector=f'cases/scenario_id={sid}/per_side_consumed_events_candidate')],
            'saved_current_wrapper_M1_predictions_hash_verified',
            'Это проверка сохранённого последнего прогона с тем же кодом, а не новый backtest; разрешение автора уже входит в supervised correction.')

    from knowledge_bot.prepare_market_training import HOUR
    from knowledge_bot.scenario_setup_expiry import apply_setup_expiry
    formed=1745107200000
    base=dict(action='long',setup_cycle='audited_original_D1_cycle',execution_signal=True)
    before=apply_setup_expiry(base,setup_known_at_ms=formed,observed_at_ms=formed+30*HOUR-1)
    at=apply_setup_expiry(before,setup_known_at_ms=formed,observed_at_ms=formed+30*HOUR)
    reset_rejected=False
    try:
        apply_setup_expiry(before,setup_known_at_ms=formed+HOUR,observed_at_ms=formed+30*HOUR)
    except ValueError as e:
        reset_rejected=str(e)=='same_scenario_cannot_reset_formation_time'
    all_clocks=[]
    for row in boundaries:
        ex=row['candidate'].get('setup_expiry')
        if ex:
            signal_d1_open=int(ex['setup_cycle'].split(':')[0])
            all_clocks.append(ex['setup_known_at_ms']==signal_d1_open+24*HOUR
                              and ex['deadline_ms']==ex['setup_known_at_ms']+30*HOUR
                              and not ex['confirmation_or_zone_resets_clock'])
    add('V30h',[],before['action']=='long' and at['action']=='wait' and reset_rejected and all(all_clocks),
        'Срок 30 часов отсчитывается от исходного D1 разрешения. В точке 30 часов новых входов уже нет; H1 подтверждение и ожидание цены не начинают срок заново.',
        [ref(ROOT/'knowledge_bot/scenario_setup_expiry.py'),boundary_ref],
        'fresh_current_expiry_function_plus_saved_current_wrapper_clock_audit',
        'Прямой вызов проверяет границу и запрет сброса времени; все сохранённые setup clocks сверены с исходным D1. Проверка не закрывает ранее открытые позиции.')
    expiry=dict(before_deadline=before['setup_expiry'],at_deadline=at['setup_expiry'],
                reset_rejected=reset_rejected,saved_boundary_clocks_checked=len(all_clocks))
    save('current_application_checks.json',dict(
        schema='correction_application_checks_v1',checks=checks,all_checks_passed=all(c['passed'] for c in checks),
        snapshot_verification=ref(stage/'verification.json'),snapshot_pins=pins,
        saved_boundary_predictions=boundary_ref,all_409_saved_boundary_results=compact,
        historical_minute_findings=historical,expiry_fresh_check=expiry,
        full_market_replay_rerun=False,real_orders_sent=False,runtime_files_changed=False,
        interpretation='Current-wrapper results and historical M1 results have separate provenance; no blanket claim that every historic M1 was rerun under the current wrapper.'))
    assert all(c['passed'] for c in checks)
    case_index=load(OUT/'case_index.json')
    for sid,row in case_index['cases'].items():
        row['current_application_check_ids']=[c['id'] for c in checks if int(sid) in c['scenario_ids']]
        row['global_application_check_ids']=['V30h']
        row['saved_current_boundary_state_count']=len(by_case[int(sid)])
    case_index['application_checks_file']='current_application_checks.json'
    save('case_index.json',case_index)
    groups=load(OUT/'correction_groups.json')
    for g in groups:
        g['application_check_ids']=[c['id'] for c in checks if set(g['scenario_ids'])&set(c['scenario_ids'])]
        if g['id']=='G01':g['application_check_ids']=['V30h']
    save('correction_groups.json',groups)
    print(json.dumps(dict(checks=len(checks),passed=all(c['passed'] for c in checks),
                          current_code_pins=sum(p['category']=='code_sha256' for p in pins),
                          boundary_rows=len(boundaries),expiry_clocks=len(all_clocks))))


if __name__=='__main__':
    main()
