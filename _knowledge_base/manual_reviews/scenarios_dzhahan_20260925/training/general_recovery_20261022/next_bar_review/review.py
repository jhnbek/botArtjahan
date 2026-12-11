"""Prepare a source-bound question and actual D1 OHLC chart; no selector run."""
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import re
import sys

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
T = OUT.parent.parent
ROOT = next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE = T/'native_breakout_attribution_20261021'
HASHES = {}


def bind(path):
    path = Path(path).resolve()
    HASHES[path.relative_to(ROOT).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return path


def read(path):
    return json.loads(bind(path).read_text('utf-8-sig'))


def date(bar):
    return datetime.fromtimestamp(bar['open_time_ms']/1000, timezone.utc).date().isoformat()


def main():
    bind(__file__)
    snapshot = read(BASE/'result/snapshot.json')
    working = read(BASE/'result/working_selection.json')
    raw = read(BASE/'result/preselection.json')
    market_path = T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
    market = read(market_path)
    bars = [b for b in market['bars'] if b['open_time_ms']+86400000 <= snapshot['as_of_ms']]
    subject = next(r for r in raw if r['price']==88539.9)
    record = next(r for r in snapshot['selection_audit'] if r['price']==subject['price'])
    offset = record['bsu_index']-subject['bsu_index']
    profile = subject['structure']
    ordinary = []
    for event in profile['events']:
        if event.get('confirms_level') and not event.get('entry_context_only'):
            index = event['index']+offset
            distance = event['price']-subject['price']
            ordinary.append(dict(index=index, date_UTC=date(bars[index]), kind=event['kind'],
                quote=event['price'], role=event['role'], signed_quote_minus_line=distance,
                absolute_distance=abs(distance), distance_percent=abs(distance)/subject['price']*100,
                same_exact_quote=event['price']==subject['price'], ATR=event['atr'],
                distance_ATR=event['gap_atr'], native_stopping_context=next(
                    x for x in record['stopping_contacts'] if x['index']==index and x['kind']==event['kind']),
                quote_OHLC_verified=bars[index]['high' if event['kind']=='H' else 'low']==event['price']))
    period = [dict(global_index=i,date_UTC=date(b), **{k:b[k] for k in ('open_time_ms','open','high','low','close')})
              for i,b in enumerate(bars) if '2025-11-15'<=date(b)<='2026-01-05']
    focus = [b for b in period if '2025-12-14'<=b['date_UTC']<='2025-12-27']
    sources = read(T/'same_bar_recovery_20261021/source_scope/review.json')
    primary = []
    for c in sources['primary_contexts']:
        if c['id'] not in ('TYPE_SPECIFIC_CONFIRMATION','CHANNEL_QUALITY_COMPARISON','CHOP_EXISTENCE_AND_RECONFIRMATION'):
            continue
        path = bind(ROOT/c['path'])
        assert HASHES[c['path']]==sources['source_hashes'][c['path']]
        assert '\n'.join(path.read_text('utf-8').splitlines()[c['start_line']-1:c['end_line']])==c['exact_context']
        primary.append({k:c[k] for k in ('id','path','start_line','end_line','supports','does_not_establish')})
    author = {}
    for stage in ('author_local_strength_20261019','confirmed_limit_strength_20261019',
                  'author_90025_review_20261019','contact_density_review_20261020'):
        p=T/stage/'author_reply.json';answer=read(p)
        author[stage]=dict(path=p.relative_to(ROOT).as_posix(),
            exact_user_answer=answer.get('exact_user_answer',answer.get('verbatim')))
    prior = read(T/'collateral_level_review_20261019/source_review.json')['findings']['88539.9']
    read(T/'sept20_breakout_attribution_20261021/source_preferences_v28.json')
    journal_path = bind(ROOT/'_knowledge_base/user_level_feedback.jsonl')
    journal = [json.loads(line) for line in journal_path.read_text('utf-8').splitlines() if line.strip()]
    exact_journal = [dict(line=i+1,record=r) for i,r in enumerate(journal)
                     if r.get('symbol')=='BTCUSDT' and r.get('price')==subject['price']]
    apr = journal[52]
    code = bind(BASE/'candidate/engine/level_selection.py').read_text('utf-8')
    params = bind(BASE/'candidate/engine/level_discovery.py').read_text('utf-8')
    penalty = float(re.search(r'working_interaction_chop_penalty:\s*float\s*=\s*([\d.]+)',params).group(1))
    components = dict(ordinary_episode_quality=sum(sorted((e['best']['quality'] for e in record['reaction_episodes']),reverse=True)[:2]),
        episode_count=0.4*min(len(record['reaction_episodes']),4),
        precise_contact_count=0.35*min(profile['precise_contact_count'],4),
        mirror_pair=1.0 if profile.get('mirror_pair') else 0.0,
        clean_limit_group=1.0 if profile.get('clean_limit_group') else 0.0,
        reinforced_round_origin=1.0 if profile.get('reinforced_round_origin') else 0.0,
        confirmed_inflection=4.0 if record['confirmed_inflection'] else 0.0,
        round_price=0.5 if profile.get('round_price_context') else 0.0,
        higher_timeframe=1.0 if subject['higher_timeframe_confirmed'] else 0.0,
        origin_evidence=record['origin_evidence']['strength_bonus'],
        type_confluence=record['type_confluence']['strength_bonus'],
        interaction_chop_penalty=-penalty*record['interaction_chopping']['fraction'])
    question = ('По BTC линия 88 539,9 проведена по High 20 декабря 2025. '
        'Ранее рядом был Low 19 ноября 88 571,6; также есть касания 25 ноября и 25 декабря. '
        'Вы бы выделили эту декабрьскую опору как самостоятельный рабочий зеркальный уровень '
        'или оставили локальной внутри отмеченного вами канала 85 211–90 025? '
        'Что в этом участке определяет её рабочую силу?')

    from PIL import Image, ImageDraw, ImageFont
    image=Image.new('RGB',(2200,1480),'white')
    draw=ImageDraw.Draw(image)
    def font(size,bold=False):
        return ImageFont.truetype('C:/Windows/Fonts/'+('arialbd.ttf' if bold else 'arial.ttf'),size)
    def text(x,y,value,size=23,fill='#27313b',bold=False):
        draw.text((x,y),value,font=font(size,bold),fill=fill)
    text(85,25,'BTCUSDT D1 · линия 88 539,9 и авторские границы 85 211–90 025',34,bold=True)
    text(85,77,'Фактические OHLC · Open — отметка слева, Close — справа · даты UTC',23)
    text(85,111,'Зелёный: Close ≥ Open; красный: Close < Open. Горизонтальные линии — сравниваемые ориентиры.',21)
    panels=[]
    for data,title,top,bottom in [(period,'15 ноября 2025 — 5 января 2026',220,720),
                                  (focus,'Окружение 20 декабря: 14–27 декабря 2025',865,1300)]:
        prices=[v for b in data for v in (b['low'],b['high'])]+[85211,90025]
        pad=(max(prices)-min(prices))*.075
        low,high=min(prices)-pad,max(prices)+pad
        left,right=120,2040
        def px(i):return left+(i+.65)/(len(data)+.3)*(right-left)
        def py(price):return bottom-(price-low)/(high-low)*(bottom-top)
        text(left,top-48,title,28,bold=True)
        for n in range(7):
            v=low+n*(high-low)/6;y=py(v)
            draw.line((left,y,right,y),fill='#e5e9ec',width=1)
            text(15,y-13,f'{v:,.0f}'.replace(',',' '),21)
        for price,color in [(85211,'#237a5c'),(90025,'#2364a6'),(88539.9,'#8137a5')]:
            y=py(price)
            if price==subject['price']:draw.line((left,y,right,y),fill=color,width=3)
            else:
                for x in range(left,right,24):draw.line((x,y,min(x+14,right),y),fill=color,width=2)
            text(right+12,y-14,f'{price:,.1f}'.replace(',',' ').replace('.',','),21,fill=color)
        for x,b in enumerate(data):
            color='#15805f' if b['close']>=b['open'] else '#c34642'
            cx=px(x);tick=min(16,(right-left)/len(data)*.23)
            draw.line((cx,py(b['low']),cx,py(b['high'])),fill=color,width=3)
            draw.line((cx-tick,py(b['open']),cx,py(b['open'])),fill=color,width=3)
            draw.line((cx,py(b['close']),cx+tick,py(b['close'])),fill=color,width=3)
            if b['date_UTC']=='2025-12-20':
                cy=py(b['high']);draw.ellipse((cx-6,cy-6,cx+6,cy+6),fill='#8137a5')
                tx=cx-330;ty=top+20
                draw.line((tx+180,ty+30,cx,cy),fill='#8137a5',width=2)
                draw.rectangle((tx-5,ty-4,tx+298,ty+31),fill='white')
                text(tx,ty,'20 дек · High 88 539,9',23,fill='#632286',bold=True)
            if b['date_UTC']=='2025-11-19':
                cy=py(b['low']);draw.ellipse((cx-6,cy-6,cx+6,cy+6),fill='#8137a5')
                tx=cx+30;ty=bottom-36
                draw.line((cx,cy,tx,ty),fill='#8137a5',width=2)
                draw.rectangle((tx-5,ty-4,tx+300,ty+30),fill='white')
                text(tx,ty,'19 ноя · Low 88 571,6',23,fill='#632286',bold=True)
        ticks=list(range(0,len(data),5 if len(data)>20 else 1))
        if len(data)-1 not in ticks:
            if len(data)>20 and len(data)-1-ticks[-1]<3:ticks.pop()
            ticks.append(len(data)-1)
        for x in ticks:
            text(px(x)-28,bottom+15,datetime.fromisoformat(data[x]['date_UTC']).strftime('%d.%m'),20)
        panels.append(dict(start=data[0]['date_UTC'],end=data[-1]['date_UTC'],count=len(data),
            global_indices=[b['global_index'] for b in data]))
    for n,index in enumerate([393,424]):
        b=bars[index]
        values=' · '.join(f'{field[0].upper()} {b[field]:,.1f}'.replace(',',' ').replace('.',',')
                         for field in ('open','high','low','close'))
        text(120,1370+n*35,f'{date(b)}: {values}',23)
    text(120,1440,'Сохранённые закрытые D1-бары. График для исторического сравнения, не заявка на раннее обнаружение линии.',20)
    OUT.mkdir(parents=True,exist_ok=True)
    image_path=OUT/'BTC_88539_Nov19_Dec20.png'
    image.save(image_path)
    chart_hash=hashlib.sha256(image_path.read_bytes()).hexdigest()
    checks=dict(raw_exact_origin_H=bars[record['bsu_index']]['high']==subject['price'],
        Nov19_low_quote_exact=bars[393]['low']==88571.6,
        all_six_ordinary_quotes_match_OHLC=len(ordinary)==6 and all(x['quote_OHLC_verified'] for x in ordinary),
        four_ordinary_contacts_in_chart=sum('2025-11-15'<=x['date_UTC']<='2026-01-05' for x in ordinary)==4,
        one_exact_contact_not_five=profile['exact_price_contact_count']==1 and profile['precise_contact_count']==5,
        current_working_record_matches_saved_audit=next(x for x in working['selection'] if x['price']==subject['price'])==record,
        score_sum_matches=math.isclose(sum(components.values()),record['strength_score'],abs_tol=1e-12),
        sole_reaction_predates_December_origin=len(record['reaction_episodes'])==1 and record['reaction_episodes'][0]['index']==162,
        own_Dec20_stop_absent=not next(x for x in record['stopping_contacts'] if x['index']==424)['basis'],
        J53_not_Dec20_label=apr['price']==88560.1 and apr['bsu']['time'].startswith('2025-04-02') and not exact_journal,
        prior_expanded_source_audit_unknown=prior['author_working_label'] is None,
        three_primary_contexts_verified=len(primary)==3,
        all_plotted_bars_closed=all(x['open_time_ms']+86400000<=snapshot['as_of_ms'] for x in period),
        chart_requested_period_exact=period[0]['date_UTC']=='2025-11-15' and period[-1]['date_UTC']=='2026-01-05',
        bound_inputs_unchanged=all(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==s for p,s in HASHES.items()))
    report=dict(schema='next_bar_88539_readonly_source_and_OHLC_review_v1',
        identity=dict(symbol='BTCUSDT',interval='1d',price=subject['price'],origin_index=424,origin_date_UTC='2025-12-20',kind='H'),
        current_baseline=BASE.relative_to(ROOT).as_posix(),current_preferences='v28',working_count=len(working['selection']),
        as_of_ms=snapshot['as_of_ms'],index_scope=dict(full_global=True,raw_local_offset=offset),
        chart=dict(path=image_path.relative_to(ROOT).as_posix(),sha256=chart_hash,panels=panels,
            market_source=market_path.relative_to(ROOT).as_posix(),market_sha256=HASHES[market_path.relative_to(ROOT).as_posix()],
            only_actual_OHLC=True,AI_generated_image=False,synthetic_bars=False,
            manual_horizontal_references=[85211,90025],manual_lines_are_not_automatic_BSU_assignments=True,
            channel_context_is_retrospective_not_earliest_availability=True),
        plotted_OHLC=period,ordinary_contacts=ordinary,
        count_semantics=dict(native_ordinary_contacts=6,precise_contacts_with_tolerance=5,exact_same_price=1,
            four_in_chart_period=True,ordinary_contact_does_not_equal_strong_reaction=True),
        robot_arguments=dict(working_selected=True,score=record['strength_score'],score_components=components,
            own_mirror=record['origin_evidence']['own_mirror_witness'],
            reaction_episodes=record['reaction_episodes'],own_reactions=record['origin_evidence']['own_reactions'],
            original_foundation_valid=record['origin_evidence']['original_foundation_valid'],
            independent_held_basis=record.get('independent_held_limit_basis'),
            native_chopping=record['interaction_chopping'],
            reason='Own mirror admits the December origin. Current quote-conditioned historical April2–8 reaction supplies the only strong episode and its body/arrival bonus. Contact/mirror/confluence bonuses also contribute. This is not evidence the December bar itself stopped a strong movement.',
            mirror_known_after_close_UTC='2025-12-21T00:00:00+00:00',
            actual_first_full_engine_discovery_claimed=False),
        primary_contexts=primary,author_answers=author,
        prior_source_scope=dict(expanded_audit_path=(T/'collateral_level_review_20261019/source_review.json').relative_to(ROOT).as_posix(),
            exact_December_decision_found=False,old_April_record=dict(line=53,record=apr),
            transfer_old_negative_to_new_origin=False,channel_context=prior['author_channel_context'],
            present_direct_journal_rows=len(journal),present_exact_quote_records=exact_journal,
            repository_exhaustiveness_claimed=False),
        unresolved=dict(author_working_label=None,author_foundation_existence_label=None,
            issue='Does this later mirror deserve an independent working line inside the author channel? Admission, old historical reaction and current working quality are different claims.',
            no_universal_inside_channel_rejection=True,no_universal_two_touch_rejection=True),
        proposed_question=question,question_sent=False,
        checks=checks,all_checks_passed=all(checks.values()),source_hashes=HASHES,
        selector_run=False,PN_graph_run=False,active_code_or_labels_changed=False)
    (OUT/'review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(all_checks_passed=report['all_checks_passed'],checks=len(checks),source_hashes=len(HASHES),
        chart_sha256=chart_hash,report_sha256=hashlib.sha256((OUT/'review.json').read_bytes()).hexdigest()),ensure_ascii=False))
    assert report['all_checks_passed'],[k for k,v in checks.items() if not v]


if __name__=='__main__':
    main()
