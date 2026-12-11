"""Show the exact J46 origin and subsequent ordinary contacts as actual OHLC bars."""
from datetime import datetime, timezone
from pathlib import Path
import math
from PIL import Image, ImageDraw, ImageFont
from build_chart import OUT, ROOT, MARKET, BASE, read, save, sha, date


def main():
    quote = 114710.0
    boundary = 117896.7
    rows = read(MARKET)['bars']
    origin = next(b for b in rows if date(b) == '2025-07-25')
    assert origin['low'] == quote
    assert next(b for b in rows if date(b) == '2025-07-10')['high'] == boundary
    raw = next(r for r in read(BASE/'result/preselection.json') if r['price'] == quote)
    contacts = {e['time'][:10]: e for e in raw['structure']['events'] if e.get('confirms_level')}
    windows = [('2025-07-01', '2025-08-10', 'Июль — начало августа: минимум 25 июля'),
               ('2025-08-12', '2025-09-20', 'Август — сентябрь: последующие касания')]
    image = Image.new('RGB', (2300, 1550), 'white')
    draw = ImageDraw.Draw(image)
    fonts = {}

    def text(x, y, label, size=23, color='#253346', bold=False):
        key = (size, bold)
        if key not in fonts:
            fonts[key] = ImageFont.truetype(
                'C:/Windows/Fonts/arialbd.ttf' if bold else 'C:/Windows/Fonts/arial.ttf', size)
        draw.text((round(x), round(y)), label, font=fonts[key], fill=color)

    def line(points, color='#dfe4eb', width=1):
        draw.line([(round(x), round(y)) for x, y in points], fill=color, width=width)

    text(80, 25, 'BTCUSDT · Bybit linear · D1 · UTC', 36, bold=True)
    text(80, 76, '114 710 — минимум 25 июля 2025 и последующие контакты', 32, bold=True)
    text(80, 121, 'Синяя линия — проверяемый уровень; серая — ваш уровень 117 896,7 от 10 июля.', 25)
    payload = []
    for panel, (start, end, title) in enumerate(windows):
        bars = [b for b in rows if start <= date(b) <= end]
        payload.append(dict(start=start, end=end, bars=bars))
        left, right, top, bottom = 155, 2190, 240+panel*560, 690+panel*560
        low = min(b['low'] for b in bars)
        high = max(b['high'] for b in bars)
        margin = (high-low)*.16
        low -= margin
        high += margin
        xx = lambda i: left+(right-left)*(i+.5)/len(bars)
        yy = lambda v: bottom-(v-low)/(high-low)*(bottom-top)
        text(80, top-53, title, 28, bold=True)
        for v in range(math.ceil(low/2000)*2000, math.floor(high/2000)*2000+1, 2000):
            line([(left, yy(v)), (right, yy(v))])
            text(40, yy(v)-12, f'{v:,}'.replace(',', ' '), 22, '#65758a')
        for i, b in enumerate(bars):
            if date(b) in contacts:
                x = xx(i)
                width = (right-left)/len(bars)*.72
                color = '#fff2d3' if date(b) == '2025-07-25' else '#eef4ff'
                draw.rectangle((round(x-width/2), top, round(x+width/2), bottom), fill=color)
        for price, label, color in [(boundary, '117 896,7', '#7b8796'), (quote, '114 710', '#2457b8')]:
            for x in range(left, right, 24):
                line([(x, yy(price)), (min(x+14, right), yy(price))], color, 2)
            text(right-140, yy(price)-27, label, 24, color, True)
        for i, b in enumerate(bars):
            color = '#20775f' if b['close'] >= b['open'] else '#bd3d3a'
            x = xx(i)
            tick = min(18, (right-left)/len(bars)*.25)
            line([(x, yy(b['low'])), (x, yy(b['high']))], color, 3)
            line([(x-tick, yy(b['open'])), (x, yy(b['open']))], color, 3)
            line([(x, yy(b['close'])), (x+tick, yy(b['close']))], color, 3)
            key = date(b)
            if key in contacts:
                e = contacts[key]
                value = b['high'] if e['kind'] == 'H' else b['low']
                y = yy(value)
                draw.ellipse((x-6, y-6, x+6, y+6), fill='white', outline='#2457b8', width=3)
                # Stagger September labels, whose bars are consecutive.
                shift = {'2025-09-12': -13, '2025-09-16': -28, '2025-09-17': 27}.get(key, 0)
                ty = y-62 if e['kind'] == 'H' else y+45
                if key == '2025-09-17':
                    ty += 38
                line([(x, y-9 if e['kind'] == 'H' else y+9),
                      (x+shift, ty+25 if e['kind'] == 'H' else ty)], '#718096', 2)
                label = datetime.fromisoformat(key).strftime('%d.%m')
                draw.rectangle((x+shift-34, ty-2, x+shift+35, ty+27), fill='white')
                text(x+shift-30, ty, label, 23, '#2457b8', True)
        for i in range(0, len(bars), 5):
            text(xx(i)-30, bottom+16,
                 datetime.fromtimestamp(bars[i]['open_time_ms']/1000, timezone.utc).strftime('%d.%m'),
                 21, '#65758a')
    text(80, 1340, 'Кружками отмечены контакты, которыми робот обосновывает лимитную/зеркальную линию.', 25)
    text(80, 1384, 'Это основания робота, а не утверждение, что все эти бары вы одобрили.', 25)
    text(80, 1428, 'Вертикаль — High–Low; штрих слева — Open; справа — Close. Реальная сохранённая история.', 25)
    path = OUT/'charts/BTC_114710_Jul25_2025_OHLC.png'
    image.save(path)
    save(OUT/'charts/114710_source.json', dict(
        symbol='BTCUSDT', exchange='bybit', market='linear', interval='1d', timezone='UTC',
        quote=quote, technical_origin=origin, windows=payload, annotated_contacts=contacts,
        comparison_boundary=dict(price=boundary, date='2025-07-10', wick='high'),
        chart_sha256=sha(path), chart_type='OHLC_bars_not_candles', new_author_labels=False,
        source_hashes={p.relative_to(ROOT).as_posix(): sha(p)
                       for p in [MARKET, BASE/'result/preselection.json', Path(__file__)]}))
    print(path)


if __name__ == '__main__':
    main()
