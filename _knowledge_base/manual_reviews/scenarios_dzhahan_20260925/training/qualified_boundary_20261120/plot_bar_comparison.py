"""Render real OHLC bars for an author review; never generate market prices."""
from datetime import datetime, timezone
from math import ceil, floor
from PIL import Image, ImageDraw, ImageFont
from common import *


def main():
    source = read(MARKET)
    rows = source['bars']
    destination = OUT / 'bar_review'
    destination.mkdir(exist_ok=True)
    image = Image.new('RGB', (2200, 1500), 'white')
    draw = ImageDraw.Draw(image)
    fonts = {}
    def text(x, y, value, size=25, color='#253346', bold=False):
        key = size, bold
        if key not in fonts:
            fonts[key] = ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf' if bold else 'C:/Windows/Fonts/arial.ttf', size)
        draw.text((round(x), round(y)), value, font=fonts[key], fill=color)
    def line(points, color='#dee3e8', width=1):
        draw.line([(round(x), round(y)) for x, y in points], fill=color, width=width)
    text(65, 25, 'BTCUSDT · Bybit linear · D1 · UTC', 34, bold=True)
    text(65, 80, 'Сравнение двух соседних линий по реальным барам', 34, bold=True)
    text(65, 135, '74 900 — High 16 марта 2026', 28, '#225bb8', True)
    text(870, 135, '76 053,9 — High 17 марта 2026', 28, '#c86c0b', True)
    windows = [('2026-03-09', '2026-03-25'), ('2026-04-10', '2026-05-04')]
    selected = []
    for panel, (start, end) in enumerate(windows):
        frame = []
        for index, row in enumerate(rows):
            day = datetime.fromtimestamp(row['open_time_ms'] / 1000, timezone.utc)
            if start <= day.strftime('%Y-%m-%d') <= end:
                frame.append((index, day, row))
        selected.extend(index for index, _, _ in frame)
        left, right, top, bottom = 140, 2100, 245+panel*550, 670+panel*550
        lo = min(bar['low'] for _, _, bar in frame)
        hi = max(bar['high'] for _, _, bar in frame)
        margin = (hi-lo)*.15
        lo -= margin; hi += margin
        xx = lambda i: left + (right-left)*(i+.5)/len(frame)
        yy = lambda value: bottom - (value-lo)/(hi-lo)*(bottom-top)
        text(65, top-55, f'{start} — {end}', 28, bold=True)
        for value in range(ceil(lo/2000)*2000, floor(hi/2000)*2000+1, 2000):
            line([(left, yy(value)), (right, yy(value))])
            text(25, yy(value)-13, f'{value:,}'.replace(',', ' '), 23, '#65758a')
        for price, color in [(74900., '#225bb8'), (76053.9, '#c86c0b')]:
            line([(left, yy(price)), (right, yy(price))], color, 2)
        for pos, (index, day, bar) in enumerate(frame):
            x = xx(pos)
            color = '#137557' if bar['close'] >= bar['open'] else '#b53840'
            tick = min(18, (right-left)/len(frame)*.23)
            line([(x, yy(bar['low'])), (x, yy(bar['high']))], color, 3)
            line([(x-tick, yy(bar['open'])), (x, yy(bar['open']))], color, 3)
            line([(x, yy(bar['close'])), (x+tick, yy(bar['close']))], color, 3)
            if pos % 2 == 0:
                text(x-30, bottom+12, day.strftime('%d.%m'), 23, '#65758a')
            notes = {
                510: ('16 марта: High 74 900', -460, -120),
                511: ('17 марта: High 76 053,9', 65, -65),
                539: ('14 апреля: High 76 010,3', -180, -85),
                547: ('22 апреля: Low 76 100', -180, 105),
                554: ('29 апреля: Low 74 900', -100, 100),
            }
            if index in notes:
                label, dx, dy = notes[index]
                y = yy(bar['low'] if index in (547, 554) else bar['high'])
                tx, ty = max(left, x+dx), max(top+2, min(bottom-35, y+dy))
                line([(x, y), (x, ty+16), (tx+100, ty+16)], '#555', 2)
                draw.ellipse((x-6,y-6,x+6,y+6),fill='white',outline='#444',width=2)
                draw.rectangle((tx-4,ty-3,tx+340,ty+31),fill='white')
                text(tx, ty, label, 24, bold=True)
    text(65, 1335, 'Вертикаль — High–Low; штрих слева — Open; справа — Close.', 27)
    text(65, 1380, 'Это сравнение оснований уровней, а не сигнал на вход. Цены взяты из сохранённой истории.', 26)
    image.save(destination / 'BTC_74900_76053_real_bars.png')
    save(destination / 'chart_source.json', dict(source=rel(MARKET), sha256=sha(MARKET),
        indices=selected, windows=windows, prices=[74900., 76053.9],
        generated_OHLC=False, entry_signal=False, author_choice_inferred=False))
    print('Real OHLC chart saved:', destination / 'BTC_74900_76053_real_bars.png')


if __name__ == '__main__':
    main()
