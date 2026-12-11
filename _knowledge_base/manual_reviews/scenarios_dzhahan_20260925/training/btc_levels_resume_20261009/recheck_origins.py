"""Recalculate reviewed BTC origin bars using the current shared ATR and PN rule."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
T = HERE.parent
ROOT = next(p for p in HERE.parents if (p / 'knowledge_bot').is_dir())
sys.path.insert(0, str(ROOT))
from knowledge_bot.paranormal_scale import prior_author_atr_observation
from knowledge_bot.detector_prototype import is_paranormal_range

sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    source = ROOT / '_knowledge_base/manual_reviews/anchor_size_review_20260925/historical/snapshot.json'
    snapshot = json.loads(source.read_text(encoding='utf8'))
    bars = snapshot['bars']
    dates = ['2025-04-22', '2025-05-22', '2025-08-05', '2025-08-29', '2026-06-25']
    results = []
    for date in dates:
        index = next(i for i, bar in enumerate(bars) if bar['open_time'][:10] == date)
        bar = bars[index]
        scale = prior_author_atr_observation(bars, index)
        assert scale['status'] == 'known' and scale['subject_bar_excluded']
        atr = scale['value']
        result = dict(date=date, source_bar_index=index,
                      OHLC={key:bar[key] for key in ('open', 'high', 'low', 'close')},
                      prior_closed_author_ATR=atr, ATR_source_last_day=bars[index-1]['open_time'][:10],
                      range_atr=(bar['high']-bar['low'])/atr,
                      body_atr=abs(bar['close']-bar['open'])/atr,
                      PN_range18=is_paranormal_range(bar['high'], bar['low'], atr),
                      ATR_provenance=scale)
        results.append(result)
    sources = [source, ROOT/'knowledge_bot/paranormal_scale.py', ROOT/'knowledge_bot/scenario_author_atr.py',
               ROOT/'knowledge_bot/detector_prototype.py', T/'paranormal_range18_20261008/author_instruction.json',
               ROOT/'_knowledge_base/user_level_feedback.jsonl']
    output = dict(schema='BTC_author_origin_scale_recheck_v1', instrument='Bybit BTCUSDT D1',
                  created_utc=datetime.now(timezone.utc).isoformat(), rows=results,
                  source_sha256={p.relative_to(ROOT).as_posix():sha(p) for p in sources},
                  producer_sha256=sha(Path(__file__)),
                  interpretation=dict(
                      origin_1074326='Author chose the 2025-08-29 origin. Its current PN classification is false; these are separate conclusions. Do not remove the author origin or fabricate a PN vote.',
                      origin_580426='2026-06-25 is PN under the current full-range rule. This does not by itself repair the independent structural-reaction selection gate.',
                      origin_94000='2025-04-22 remains PN; the spacing/ranking competitor requires a separate explanation.'),
                  active_runtime_changed=False, author_feedback_changed=False,
                  corrected_level_selection_claimed=False)
    assert results[0]['PN_range18'] and results[-1]['PN_range18']
    assert not next(r for r in results if r['date']=='2025-08-29')['PN_range18']
    (HERE/'origin_scale_recheck.json').write_text(json.dumps(output,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    draw_origin(bars)
    print(json.dumps([dict(date=r['date'],ATR=r['prior_closed_author_ATR'],range_atr=r['range_atr'],PN=r['PN_range18']) for r in results]))


def draw_origin(bars):
    from PIL import Image, ImageDraw, ImageFont
    rows = [b for b in bars if '2025-08-18' <= b['open_time'][:10] <= '2025-09-09']
    image = Image.new('RGB', (1500, 710), 'white')
    draw = ImageDraw.Draw(image)
    font = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 19)
    small = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 17)
    title = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 27)
    left, right, top, bottom = 100, 1440, 115, 570
    low = min(b['low'] for b in rows)-600
    high = max(b['high'] for b in rows)+600
    x = lambda i: left + (i+.5)*(right-left)/len(rows)
    y = lambda price: bottom - (price-low)/(high-low)*(bottom-top)
    draw.text((30, 20), 'BTCUSDT · Bybit · D1 · бары OHLC', font=title, fill='#173d72')
    draw.text((30, 60), 'Выбранная автором БСУ: 29 августа 2025 · Low 107 432,6', font=font, fill='#173d72')
    index = next(i for i,b in enumerate(rows) if b['open_time'][:10]=='2025-08-29')
    draw.rectangle((x(index)-18,top,x(index)+18,bottom), fill='#fff5cf')
    for price in range(int(low/2000+1)*2000,int(high)+1,2000):
        draw.line((left,y(price),right,y(price)),fill='#e4e9ef',width=1)
        draw.text((12,y(price)-10),f'{price:,}'.replace(',',' '),font=small,fill='#555555')
    for i, bar in enumerate(rows):
        color = '#147d64' if bar['close'] >= bar['open'] else '#be3a42'
        draw.line((x(i),y(bar['high']),x(i),y(bar['low'])),fill=color,width=3)
        draw.line((x(i)-11,y(bar['open']),x(i),y(bar['open'])),fill=color,width=3)
        draw.line((x(i),y(bar['close']),x(i)+11,y(bar['close'])),fill=color,width=3)
        if i%2==0 or i==index:
            date = bar['open_time'][8:10]+'.'+bar['open_time'][5:7]
            draw.text((x(i)-23,bottom+12),date,font=small,fill='#333333')
    draw.line((left,y(107432.6),right,y(107432.6)),fill='#245aad',width=2)
    draw.text((right-170,y(107432.6)+6),'107 432,6',font=font,fill='#245aad')
    draw.text((30, 625), 'ATR по истории 28.08: 3 595,50. Диапазон бара 29.08: 1,442 ATR — не ПН (порог 1,8 ATR).', font=font, fill='#333333')
    draw.text((30, 660), 'Выбор БСУ и классификация ПН проверяются отдельно. Даты UTC. Источник: сохранённые биржевые OHLC.', font=small, fill='#555555')
    image.save(HERE/'BTC_1074326_D1_bars.png')


if __name__=='__main__':
    main()
