"""Render only saved real daily OHLC bars, never generated market imagery."""
from pathlib import Path
from datetime import datetime
import hashlib
import json
from PIL import Image, ImageDraw, ImageFont

ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'knowledge/catalog').is_dir())
T = ROOT / '_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training'
OUT = Path(__file__).resolve().parent
SOURCE = T / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
AUDIT = T / 'own_strength_selection_20261120/result/snapshot.json'
REPORT = OUT / 'report.json'


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    bars = json.loads(SOURCE.read_text(encoding='utf-8'))['bars']
    audit = json.loads(AUDIT.read_text(encoding='utf-8'))
    bars = [b for b in bars if b['open_time_ms'] + 86400000 <= audit['as_of_ms']]
    record = next(r for r in audit['selection_audit'] if r['price'] == 114061.7)
    font_path = Path('C:/Windows/Fonts/arial.ttf')
    bold_path = Path('C:/Windows/Fonts/arialbd.ttf')
    def font(size, bold=False):
        return ImageFont.truetype(str(bold_path if bold else font_path), size)
    img = Image.new('RGB', (1700, 1260), '#ffffff')
    d = ImageDraw.Draw(img)
    dark, grey, blue = '#142130', '#7e8995', '#1761c3'
    d.text((48, 28), 'BTC D1 — уровень робота 114061.7', font=font(33, True), fill=dark)
    d.text((48, 76), 'Реальные OHLC-бары: слева открытие, справа закрытие. Все даты — UTC, 2025 год.', font=font(21), fill=dark)
    d.line((50, 119, 98, 119), fill=blue, width=3)
    d.text((110, 105), '114061.7 — обсуждаемая линия', font=font(21), fill=blue)
    d.line((590, 119, 638, 119), fill=grey, width=2)
    d.text((650, 105), '111968 и 117896.7 — соседние ориентиры', font=font(21), fill=grey)
    panels = [
        ('2025-07-30', '2025-08-15', 165, 635,
         [('2025-08-02', 'high', '2 авг: H 114011.4', -130, -64),
          ('2025-08-04', 'low', '4 авг: L 114061.7', -150, 66),
          ('2025-08-07', 'low', '7 авг: L 114218.0', 12, 100)],
         '30 июля — 15 августа: минимум 4 августа, возврат 7 августа и последующее движение'),
        ('2025-10-18', '2025-10-24', 760, 1160,
         [('2025-10-21', 'high', '21 окт: H 114000.0', 32, -48)],
         '18 — 24 октября: поздний подход к линии верхним экстремумом'),
    ]
    panel_data = []
    for first, last, top, bottom, marks, title in panels:
        chosen = [(i, b) for i,b in enumerate(bars) if first <= b['open_time'][:10] <= last]
        left, right = 130, 1480
        lows = [b['low'] for _,b in chosen] + [111968]
        highs = [b['high'] for _,b in chosen] + [117896.7]
        low, high = min(lows), max(highs)
        pad = (high-low)*.10
        low, high = low-pad, high+pad
        y = lambda price: bottom - (price-low)/(high-low)*(bottom-top)
        xs = {i: left+(j+.5)*(right-left)/len(chosen) for j,(i,_) in enumerate(chosen)}
        d.text((48, top-34), title, font=font(23, True), fill=dark)
        tick = 2000
        for val in range(int(low//tick+1)*tick, int(high)+1, tick):
            yy = y(val)
            d.line((left,yy,right,yy), fill='#e5e9ef', width=1)
            d.text((48,yy-11), f'{val:,}'.replace(',', ' '), font=font(18), fill=grey)
        for price in (111968,117896.7,114061.7):
            yy = y(price); color = blue if price==114061.7 else grey
            d.line((left,yy,right,yy), fill=color, width=3 if price==114061.7 else 2)
            label = f'{price:.1f}' if float(price) % 1 else f'{price:.0f}'
            d.text((right+12,yy-12),label,font=font(20,price==114061.7),fill=color)
        half = min(17, (right-left)/len(chosen)*.19)
        for idx,b in chosen:
            xx = xs[idx]
            color = '#16735a' if b['close']>=b['open'] else '#b34545'
            d.line((xx,y(b['high']),xx,y(b['low'])),fill=color,width=3)
            d.line((xx-half,y(b['open']),xx,y(b['open'])),fill=color,width=3)
            d.line((xx,y(b['close']),xx+half,y(b['close'])),fill=color,width=3)
            day = datetime.fromisoformat(b['open_time'].replace('Z','+00:00'))
            label = day.strftime('%d.%m')
            box=d.textbbox((0,0),label,font=font(18))
            d.text((xx-(box[2]-box[0])/2,bottom+14),label,font=font(18),fill=dark)
        for date,kind,label,dx,dy in marks:
            idx,b=next((i,b)for i,b in chosen if b['open_time'][:10]==date)
            xx,yy=xs[idx],y(b[kind])
            tx,ty=xx+dx,yy+dy
            box=d.textbbox((tx,ty),label,font=font(20,True))
            d.rectangle((box[0]-5,box[1]-4,box[2]+5,box[3]+4),fill='white')
            d.line((xx,yy,tx+4,ty+12),fill=blue,width=2)
            d.ellipse((xx-5,yy-5,xx+5,yy+5),outline=blue,width=3)
            d.text((tx,ty),label,font=font(20,True),fill=blue)
        if first=='2025-07-30':
            note='5–6 августа: минимумы ниже линии; открытия и закрытия выше неё.'
            d.text((130,bottom+52),note,font=font(21),fill=dark)
        panel_data.append({'date_from':first,'date_to':last,'bars':[{'index':i,**b}for i,b in chosen],
                           'highlights':[{'date':date,'wick':kind,'actual_value':next(b[kind]for _,b in chosen if b['open_time'][:10]==date)} for date,kind,*_ in marks]})
    d.text((48, 1223), 'Наблюдения на графике не назначают авторскую оценку и не меняют собственные роли LP / распила.',font=font(20),fill=grey)
    OUT.mkdir(parents=True,exist_ok=True)
    png=OUT/'chart.png';img.save(png)
    payload={'schema':'real_OHLC_bar_review_v1','question_status':'NOT_ASKED','symbol':'BTCUSDT','interval':'1d',
             'line_price':114061.7,'technical_origin':'2025-08-04 Low','author_unique_BSU_assigned':False,
             'chart_kind':'OHLC bars, not candles','source_as_of_ms':audit['as_of_ms'],'panels':panel_data,
             'native_own_evidence':{'ordinary_contacts':[{k:e.get(k)for k in ['index','time','kind','price','role','known_index']}for e in record['independent_strength']['profile']['events']if e.get('confirms_level')],
                                    'reaction_episodes':record['independent_strength']['reaction_episodes']},
             'proposed_question':'Робот проводит линию 114061.7 по минимуму 4 августа 2025. На графике также видны подход 7 августа и поздний подход 21 октября к 114000; 5–6 августа минимумы прошли ниже линии, а закрытия остались выше. Как вы оцениваете сам этот уровень: пригоден он, только локальный или его лучше исключить? Что в этих барах определяет его качество?',
             'source_review_note':'No exact or rounded 114000/114061 decision found in the bounded source review. J206 concerns a different 113900 line from September 24 and is not transferred.',
             'source_hashes':{SOURCE.relative_to(ROOT).as_posix():sha(SOURCE),AUDIT.relative_to(ROOT).as_posix():sha(AUDIT),REPORT.relative_to(ROOT).as_posix():sha(REPORT),Path(__file__).relative_to(ROOT).as_posix():sha(Path(__file__))},
             'image_sha256':sha(png)}
    (OUT/'chart.json').write_text(json.dumps(payload,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'png':str(png),'sha256':sha(png),'panels':len(panel_data),'bars':sum(len(x['bars'])for x in panel_data)}))


if __name__=='__main__':
    main()
