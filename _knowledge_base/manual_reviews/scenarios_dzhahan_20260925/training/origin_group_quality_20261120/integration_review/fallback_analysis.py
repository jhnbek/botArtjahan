"""Explain the remaining Jan21 native episode without changing its rules."""
import json
from pathlib import Path
import importlib.util

HERE=Path(__file__).resolve().parent;STAGE=HERE.parent;T=STAGE.parent
PRIOR=T/'native_start_priority_20261120'
spec=importlib.util.spec_from_file_location('_fallback_source',PRIOR/'common.py')
common=importlib.util.module_from_spec(spec);spec.loader.exec_module(common)
read,save,sha,rel=common.read,common.save,common.sha,common.rel


def main():
    assert not (HERE/'fallback_report.json').exists()
    snapshot=read(PRIOR/'public_result/snapshot.json')
    raw=read(PRIOR/'public_result/preselection.json')
    rows=read(common.MARKET)['bars'];offset=snapshot['breakout_attribution']['working_offset']
    item=next(r for r in raw if r['price']==90597.)
    audit=next(r for r in snapshot['selection_audit'] if r['price']==90597.)
    event=next(e for e in item['structure']['events'] if e['index']==456-offset and e['kind']=='H')
    context=next(e for e in audit['stopping_contacts'] if e['index']==456 and e['kind']=='H')
    params=read(T/'own_strength_selection_20261120/selector_input.json')['params']
    corrected=read(HERE/'report_corrected.json')
    episode=corrected['details']['native_90597']['after'][0]
    price=90597.;boundary=88565.5
    chronology=[];path=0.;previous=price
    for i in range(456,467):
        row=rows[i];step=previous-row['close'];path+=abs(step)
        chronology.append(dict(index=i,date=row['open_time'][:10],
            **{k:row[k] for k in ('open','high','low','close')},
            short_step=step,close_above_neighbor=row['close']>boundary,
            close_below_subject=row['close']<price,
            crossing_neighbor_down=previous>=boundary>row['close'],
            reclaim_neighbor_up=previous<=boundary<row['close']))
        previous=row['close']
    within_events=[e for e in item['structure']['events'] if 456-offset<=e['index']<=466-offset]
    checks=dict(fallback_is_Jan21_H_near_touch=event['role']=='near_touch' and event['kind']=='H'
                  and rows[456]['open_time'][:10]=='2026-01-21',
        contact_geometry_known_at456=event['own_geometry_known_index']+offset==456,
        ordinary_admission_known_at463=event['known_index']+offset==463 and context['known_index']==463,
        fallback_remains_before_origin=456<item['bsu_index']+offset==463,
        full_window_reaches466=456+params['working_reaction_bars']==466,
        every_close_stays_on_subject_short_side=all(r['close_below_subject'] for r in chronology),
        fallback_distance_reproduced=abs((price-rows[466]['close'])/event['atr']-episode['best']['distance_atr'])<1e-10,
        fallback_efficiency_reproduced=abs((price-rows[466]['close'])/path-episode['best']['efficiency'])<1e-10,
        quality_reproduced=abs(min(episode['best']['distance_atr'],4.)*episode['best']['efficiency']-episode['best']['quality'])<1e-10,
        origin_route_alone_does_not_remove_native_reaction=bool(corrected['details']['native_90597']['after']))
    sources=[Path(__file__),HERE/'report_corrected.json',PRIOR/'public_result/snapshot.json',
        PRIOR/'public_result/preselection.json',common.MARKET,
        T/'own_strength_selection_20261120/selector_input.json',
        STAGE/'candidate/engine/level_selection.py',STAGE/'candidate/engine/late_contact_attribution.py',
        STAGE/'candidate/engine/origin_closed_priority.py']
    report=dict(schema='remaining_preorigin_reaction456_v1',all_checks_passed=all(checks.values()),checks=checks,
        result_status='negative_complete_90597_reaction_removal_not_achieved',
        factual_contact=dict(global_index=456,date='2026-01-21',kind='H',role='near_touch',
            actual_high=rows[456]['high'],subject_price=price,author_ATR=event['atr'],
            geometry_known_index=456,consumer_known_index=463,
            consumer_known_at_ms=rows[463]['open_time_ms']+common.DAY,
            event=event,context=context),
        remaining_episode=episode,OHLC_path=chronology,local_profile_events_in_path=within_events,
        observed_neighbor=boundary,
        existing_parameters={k:params[k] for k in ('working_reaction_bars','working_min_reaction_atr',
            'working_reaction_start_atr','working_reaction_start_bars','working_min_reaction_efficiency')},
        arithmetic=dict(displacement=price-rows[466]['close'],path=path,
            distance_atr=(price-rows[466]['close'])/event['atr'],
            efficiency=(price-rows[466]['close'])/path,quality=episode['best']['quality']),
        explanation=[
            '21 января (456) — верхний near_touch 90 542,2 к линии90 597. Это отдельный подтверждающий контакт с rejection_tail; собственный хвост0,60245ATR.',
            'В native profile собственная геометрия контакта известна456, но участие в завершённой зеркальной основе допускается лишь на463 (28 января): consumer_scope independent_mirror_pair_only_after_complete_formation. Контекст также known463.',
            'ordinary_departures не меняет начало физического пути на время признания основы: считает от456 и допускает оценку после known463. Он не требует contact>=subject_origin; такие старые подтверждения поддерживают групповые и зеркальные основы.',
            'Период реакции10 баров допускает путь до466 (31 января). Все закрытия456–466 ниже90 597, поэтому собственная граница не завершает short-эпизод.',
            'LP23 января не создаёт положительного short-gain: его close выше предыдущего. Вычитание положительного LP-gain равнонулю; это не означает, чтоLP превращёнв обычноекасание.',
            'Ни новыйorigin-route (требуетcontact==origin), ни прежнийlate-route (требуетcontact>origin) не охватываетcontact456<origin463.',
            'Непосредственно следующий за456 бар не проходит вниз88 565,5. Позднее этаграница пересечена25января (460), возвращена27января (462), затем снова пройдена29января (464). Текущий next-close observer такой внутренний путь не распределяет.',
            'После снятия directorigin463 основным становится старыйcontact456: distance6,328679ATR, efficiency0,6816025, quality2,7264099. Это конкретный отрицательный результат полного удаления native реакции; авторское исключение90597 пока не доказано автоматикой.',
        ],
        next_research_contract=[
            'Отдельно доказать допустимость границы и сравнения в момент внутреннего crossing, сохраняя physical contact time и delayed formation/admission time.',
            'Не использовать origin463 как известный до его появления: retrospective групповая геометрия требует явной delayed-availability модели.',
            'Проверять пересечение и reclaim внутри reactionepisode; не делать generic reset на появлении новойБСУ и не удалять собственные касания/ЛП.',
            'Сохранить negative control исходных групповых/зеркальных основ и независимую силу; полныйотборисполняетсяrootотдельно.',
        ],
        engine_changed=False,full_selector_recomputed=False,source_hashes={rel(p):sha(p) for p in sources})
    save(HERE/'fallback_report.json',report)
    print(json.dumps(dict(all_checks_passed=report['all_checks_passed'],checks=checks,
        dates=[dict(index=r['index'],date=r['date'],close=r['close'],cross=r['crossing_neighbor_down'],
                    reclaim=r['reclaim_neighbor_up']) for r in chronology],
        sha256=sha(HERE/'fallback_report.json')),ensure_ascii=False))


if __name__=='__main__':main()
