"""Render stored Bybit OHLC bars before reviewed scenario145 entry; no future bars."""
from datetime import datetime, timezone
from pathlib import Path
import csv
import json
import math

from PIL import Image, ImageDraw

from knowledge_bot.align_scenario_market import COLLECTION, digest
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.prepare_market_training import DAY, HOUR
from knowledge_bot.render_layer7_case_chart import load_font
from knowledge_bot.train_market_scenario_models import load_prepared_cases


OUT = Path(__file__).parent
WIDTH, HEIGHT = 2000, 1440
BG = '#f5f7fb'
TEXT = '#172537'
MUTED = '#54677a'
GRID = '#e0e7ef'
UP, DOWN, BLUE = '#108f79', '#d9434f', '#2765dc'


def utc(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc)


def run():
    case = next(c for c in load_prepared_cases(COLLECTION)[0] if c['scenario_id'] == 145)
    history = load_case_history(COLLECTION, case, 'hourly')
    daily = load_case_history(COLLECTION, case, 'daily')
    start = case['signal_d1_open_time_ms']
    entry = case['decision_time_ms']
    assert start + DAY + HOUR == entry
    bars = [b for b in history if start - DAY <= b['open_time_ms'] and b['close_time_ms'] <= entry]
    assert len(bars) == 49
    assert [b['open_time_ms'] for b in bars] == list(range(start - DAY, entry, HOUR))
    d1 = next(b for b in daily if b['open_time_ms'] == start)
    inner = [b for b in bars if start <= b['open_time_ms'] < start + DAY]
    assert len(inner) == 24
    aggregated = dict(open=inner[0]['open'], high=max(b['high'] for b in inner),
                      low=min(b['low'] for b in inner), close=inner[-1]['close'])
    assert all(abs(aggregated[k] - d1[k]) < 1e-9 for k in aggregated)
    level = case['level']
    image = Image.new('RGB', (WIDTH, HEIGHT), BG)
    draw = ImageDraw.Draw(image)
    title, sub, small = load_font(42, True), load_font(25), load_font(21)
    draw.text((64, 28), '№145 · ZECUSDT · часовые бары перед ТВХ', fill=TEXT, font=title)
    draw.text((64, 90), 'Bybit, линейный контракт  |  Время UTC  |  Штрих слева — открытие, справа — закрытие', fill=MUTED, font=sub)

    def dashed(x1, y1, x2, y2, color, width=2):
        if x1 == x2:
            for y in range(int(y1), int(y2), 14):
                draw.line((x1, y, x2, min(y+7, y2)), fill=color, width=width)
        else:
            for x in range(int(x1), int(x2), 14):
                draw.line((x, y1, min(x+7, x2), y2), fill=color, width=width)

    def panel(selected, top, bottom, caption, step):
        left, right = 88, 1660
        t0 = selected[0]['open_time_ms']
        tx = lambda t: left + (t-t0) / (entry-t0) * (right-left)
        lo = math.floor((min(b['low'] for b in selected)-.5)*2)/2
        hi = math.ceil((max(b['high'] for b in selected)+.7)*2)/2
        py = lambda price: bottom - (price-lo)/(hi-lo)*(bottom-top)
        draw.text((64, top-54), caption, fill=TEXT, font=load_font(28, True))
        draw.rectangle((left, top, right, bottom), fill='white', outline=GRID)
        draw.rectangle((max(left, tx(start)), top, tx(start+DAY), bottom), fill='#edf4ff')
        tick = .5 if hi-lo < 8 else 1.
        value = math.ceil(lo / tick) * tick
        while value <= hi:
            y = py(value)
            draw.line((left, y, right, y), fill=GRID)
            draw.text((right+15, y-14), f'{value:.2f}', fill=MUTED, font=small)
            value += tick
        for b in selected:
            t = b['open_time_ms']
            if utc(t).hour % step == 0:
                x = tx(t)
                draw.line((x, top, x, bottom), fill=GRID)
                draw.text((x-23, bottom+9), utc(t).strftime('%H:%M'), fill=MUTED, font=small)
                if utc(t).hour == 0:
                    draw.text((x-25, bottom+35), utc(t).strftime('%d.%m'), fill=TEXT, font=small)
        w = min(10, (right-left)/len(selected)*.27)
        for b in selected:
            x = tx(b['open_time_ms'] + HOUR/2)
            color = UP if b['close'] >= b['open'] else DOWN
            draw.line((x, py(b['low']), x, py(b['high'])), fill=color, width=3)
            draw.line((x-w, py(b['open']), x, py(b['open'])), fill=color, width=3)
            draw.line((x, py(b['close']), x+w, py(b['close'])), fill=color, width=3)
        y = py(level)
        draw.line((left, y, right, y), fill=BLUE, width=2)
        draw.rounded_rectangle((right+7, y-18, right+135, y+18), 6, fill=BLUE)
        draw.text((right+16, y-15), f'{level:.4f}', fill='white', font=small)
        midnight = tx(start+DAY)
        dashed(midnight, top, midnight, bottom, '#6c5ec9')
        draw.text((midnight-290, top+9), 'Закрытие D1 · 07.09 00:00', fill='#6455b5', font=small)
        dashed(right, top, right, bottom, '#b86816')
        draw.text((right+170, top+65), 'ТВХ', fill='#a45b12', font=load_font(29, True))
        draw.text((right+170, top+104), '07.09', fill=TEXT, font=sub)
        draw.text((right+170, top+138), '01:00', fill=TEXT, font=sub)
        draw.text((right+170, top+172), 'UTC', fill=MUTED, font=small)
        last = selected[-1]
        x = tx(last['open_time_ms'] + HOUR/2)
        ylow = py(last['low'])
        # Identify the completed LP bar; do not assert accumulation locations.
        labelx, labely = right-300, min(bottom-60, ylow+34)
        draw.text((labelx, labely), 'H1 с ложным пробоем', fill=DOWN, font=small)
        draw.line((labelx+200, labely, x, ylow+6), fill=DOWN, width=2)

    panel(bars, 208, 663, 'Общий вид · 05–07 сентября 2025', 6)
    panel([b for b in bars if b['open_time_ms'] >= start], 830, 1275,
          'Крупнее · все 24 часа внутри ПН D1 и следующий красный H1', 2)
    draw.rectangle((66, 1360, 88, 1382), fill='#edf4ff', outline='#b8ccef')
    draw.text((104, 1354), 'Голубой фон: ПН D1 06.09.2025. Синяя линия: уровень 46,0824.', fill=MUTED, font=small)
    draw.text((64, 1390), 'График заканчивается на ТВХ. Движение после входа не показано.', fill=MUTED, font=small)
    output = OUT / 'scenario145_H1_before_entry.png'
    image.save(output)
    with (OUT / 'hourly_bars.csv').open('w', encoding='utf-8-sig', newline='') as fh:
        writer = csv.DictWriter(fh, fieldnames=['open_utc', 'close_utc', 'open', 'high', 'low', 'close'])
        writer.writeheader()
        writer.writerows(dict(open_utc=utc(b['open_time_ms']).isoformat(), close_utc=utc(b['close_time_ms']).isoformat(),
                             **{k: b[k] for k in ('open', 'high', 'low', 'close')}) for b in bars)
    metadata = dict(scenario_id=145, symbol=case['market_symbol'], timeframe='H1',
        start_utc=utc(start-DAY).isoformat(), end_utc=utc(entry).isoformat(), bar_count=len(bars),
        level=level, entry_marker='reviewed author H1 boundary after the closed false-breakout bar',
        is_confirmed_exchange_fill=False, future_bars_shown=False,
        hourly_aggregation_equals_D1=True, D1_OHLC=aggregated,
        source_hourly_cache=case['source_hourly_cache'], source_hourly_cache_sha256=case['source_hourly_cache_sha256'],
        source_daily_cache=case['source_daily_cache'], source_daily_cache_sha256=case['source_daily_cache_sha256'],
        source_images_sha256=case['source_images_sha256'], chart_sha256=digest(output),
        renderer_sha256=digest(Path(__file__)))
    (OUT / 'chart_metadata.json').write_text(json.dumps(metadata, indent=2), encoding='utf-8')
    print(output)


if __name__ == '__main__':
    run()
