"""Plot the three actual WLD wick contacts before the decision date."""
from datetime import date, timedelta
from PIL import Image, ImageDraw, ImageFont
from frames import HERE, STAGE, TRAINING, read

metadata = read(next((STAGE / 'remaining_levels').glob('WLDUSDT*_from_2024*')))
bars = read(TRAINING / metadata['source'])['bars']
image = Image.new('RGB', (1440, 600), 'white')
draw = ImageDraw.Draw(image)


def label(x, y, value, size=17, anchor='la', color='#243347'):
    draw.text((x, y), value, fill=color, anchor=anchor,
              font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf', size))


label(35, 20, 'WLDUSDT   ·   Два варианта цены одного уровня', 34)
label(36, 78, 'Дневные бары Bybit, UTC. Состояние на 30 октября 2024, 00:00.', 22)
marks = [('2024-02-12', 'low', 2.460, '12 февраля'), ('2024-06-18', 'low', 2.460, '18 июня'),
         ('2024-07-26', 'high', 2.457, '26 июля')]
for panel, (mark, kind, value, title) in enumerate(marks):
    center = date.fromisoformat(mark)
    start, end = (center + timedelta(days=d) for d in (-6, 6))
    rows = [b for b in bars if start.isoformat() <= b['open_time'][:10] <= end.isoformat()]
    assert len(rows) == 13 and rows[6][kind] == value and end.isoformat() < metadata['cutoff']
    left, right = 68 + panel * 474, 451 + panel * 474
    low, high = min(b['low'] for b in rows), max(b['high'] for b in rows)
    def y(price):
        return 450 - (price - low) / (high - low) * 250
    label(left, 150, title + ('  ·  минимум 2,460' if kind == 'low' else '  ·  максимум 2,457'), 21)
    for tick in range(4):
        price = low + (high - low) * tick / 3
        draw.line((left, y(price), right, y(price)), fill='#d8dde0')
        label(left - 5, y(price), f'{price:.2f}', 14, 'rm')
    for price, color in [(2.460, '#2b58b1'), (2.457, '#be733b')]:
        draw.line((left, y(price), right, y(price)), fill=color)
    for i, b in enumerate(rows):
        x = left + (i + .5) * (right - left) / len(rows)
        color = '#12755e' if b['close'] >= b['open'] else '#b44446'
        draw.line((x, y(b['low']), x, y(b['high'])), fill=color, width=2)
        draw.line((x-7, y(b['open']), x, y(b['open'])), fill=color, width=2)
        draw.line((x, y(b['close']), x+7, y(b['close'])), fill=color, width=2)
        if i == 6:
            draw.ellipse((x-5, y(value)-5, x+5, y(value)+5), outline='#362c6b', width=2)
    label(left, 476, start.strftime('%d.%m'), 16)
    label(right, 476, end.strftime('%d.%m'), 16, 'ra')
label(36, 542, 'Кружком отмечен конец хвоста. Расстояние между вариантами цены 0,003 USDT (около 0,12%).', 21)
image.save(HERE / 'WLD_2460_vs_2457.png')
