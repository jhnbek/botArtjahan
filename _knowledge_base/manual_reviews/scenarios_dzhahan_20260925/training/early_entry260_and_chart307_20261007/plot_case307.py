"""Plot real OHLC bars, including only the known prefix at the disputed signal."""
from pathlib import Path
import json
import hashlib
import sys
from PIL import Image, ImageDraw, ImageFont

ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'knowledge_bot').is_dir())
sys.path.insert(0, str(ROOT))
from knowledge_bot.align_scenario_market import COLLECTION
from knowledge_bot.train_market_scenario_models import load_prepared_cases
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.evaluate_observed_entry_candidate import verify_minutes

OUT = Path(__file__).resolve().parent
OLD = OUT.parent / 'direction_entry_260_307_20261007'


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    case = next(c for c in load_prepared_cases(COLLECTION)[0] if c['scenario_id'] == 307)
    hourly = load_case_history(COLLECTION, case, 'hourly')
    minutes = verify_minutes(OLD / 'minutes/307.json', case, hourly)
    evidence = json.loads((OLD / 'case307_early_short.json').read_text(encoding='utf-8'))
    at = 1745119800000
    prefix = evidence['hourly_prefix'][:3]
    assert prefix[-1]['close_time_ms'] == at - 30 * 60_000
    partial = [b for b in minutes['bars'] if at - 30 * 60_000 <= b['open_time_ms'] and b['close_time_ms'] <= at]
    assert len(partial) == 30
    bar = dict(open=partial[0]['open'], high=max(b['high'] for b in partial),
        low=min(b['low'] for b in partial), close=partial[-1]['close'])
    level = case['level']
    assert bar['close'] == 297.87 and prefix[2]['high'] == 298.7
    font = 'C:/Windows/Fonts/arial.ttf'
    bold = 'C:/Windows/Fonts/arialbd.ttf'
    f = {size: ImageFont.truetype(font, size) for size in (21, 23, 25, 27, 29)}
    title = ImageFont.truetype(bold, 37)
    im = Image.new('RGB', (1800, 1100), 'white')
    draw = ImageDraw.Draw(im)
    ink, grey, blue, red, green, amber = '#23334c', '#606d7e', '#2666cc', '#bf3e4c', '#197965', '#bb7419'
    draw.text((75, 42), '№307 · Бар, из-за которого алгоритм выбрал шорт', font=title, fill=ink)
    draw.text((75, 99), 'TAOUSDT · 20 апреля 2025 · время UTC · реальные биржевые бары', font=f[25], fill=grey)
    draw.text((105, 166), 'Часовые бары и незакрытый бар на момент сигнала', font=f[25], fill=ink)
    left, right, top, bottom = 110, 1085, 238, 840
    y = lambda p: round(bottom - (p - 287.5) / 12.7 * (bottom - top))
    centers = [235, 465, 695, 925]
    for price in range(288, 301, 2):
        draw.line((left, y(price), right, y(price)), fill='#e5e9f0', width=1)
        draw.text((left - 20, y(price)), str(price), anchor='rm', font=f[23], fill=grey)
    draw.rectangle((centers[2] - 68, top, centers[2] + 68, bottom), fill='#fff3f3')
    draw.line((left, y(level), right, y(level)), fill=blue, width=3)
    draw.text((left + 7, y(level) - 14), 'Уровень 298,5215', anchor='ls', font=f[23], fill=blue)
    draw.line((left, top, left, bottom, right, bottom), fill='#adb8c7', width=2)
    for i, b in enumerate(prefix + [bar]):
        color = amber if i == 3 else (green if b['close'] >= b['open'] else red)
        x = centers[i]
        draw.line((x, y(b['low']), x, y(b['high'])), fill=color, width=6)
        draw.line((x - 30, y(b['open']), x, y(b['open'])), fill=color, width=6)
        draw.line((x, y(b['close']), x + 30, y(b['close'])), fill=color, width=6)
        label = ['00:00–01:00', '01:00–02:00', '02:00–03:00', '03:00–03:30'][i]
        draw.text((x, bottom + 24), label, anchor='mt', font=f[23], fill=color if i >= 2 else ink)
    draw.text((925, bottom + 59), 'неполный H1', anchor='mt', font=f[21], fill=amber)
    endpoint = (centers[3] + 30, y(bar['close']))
    draw.ellipse((endpoint[0] - 7, endpoint[1] - 7, endpoint[0] + 7, endpoint[1] + 7), fill=red)
    draw.line((endpoint, (1020, 560)), fill=red, width=2)
    draw.multiline_text((837, 574), 'Сигнал SHORT\n03:30 · 297,87', font=f[23], fill=red, spacing=8)
    draw.text((centers[2] - 175, y(295.61) + 13), 'Закрылся\nна 295,61', font=f[23], fill=red)
    draw.ellipse((centers[2] - 10, y(298.7) - 10, centers[2] + 10, y(298.7) + 10), outline=red, width=3)

    # Separate scale makes the tiny upper penetration visible without altering bars.
    zl, zr, zt, zb = 1190, 1700, 274, 589
    zy = lambda p: round(zb - (p - 298.30) / .55 * (zb - zt))
    draw.text((zl, 174), 'Увеличен верх бара 02:00–03:00', font=f[23], fill=ink)
    draw.rounded_rectangle((zl - 15, 218, zr + 15, 640), radius=12, outline='#d8dfeb', width=2)
    zx = 1435
    draw.line((zl, zy(level), zr, zy(level)), fill=blue, width=3)
    draw.line((zx, zb, zx, zy(298.7)), fill=red, width=6)
    draw.ellipse((zx - 6, zy(298.7) - 6, zx + 6, zy(298.7) + 6), fill=red)
    draw.text((zx - 35, zy(298.7) - 13), 'Максимум 298,70', anchor='rs', font=f[23], fill=red)
    draw.text((zl + 6, zy(level) + 13), 'Уровень 298,5215', font=f[23], fill=blue)
    draw.line((zx + 40, zy(298.7), zx + 40, zy(level)), fill=grey, width=2)
    for py in (zy(298.7), zy(level)):
        draw.line((zx + 32, py, zx + 48, py), fill=grey, width=2)
    draw.multiline_text((zx + 64, zy(298.7) + 5), '+0,1785\n≈ 0,060%', font=f[23], spacing=8, fill=ink)
    draw.text((zl, 681), 'Как это прочитал алгоритм:', font=f[25], fill=ink)
    draw.multiline_text((zl, 727), '1. Небольшой прокол вверх.\n2. Закрытие ниже уровня.\n3. Возврат к уровню в 03:30.', font=f[23], spacing=18, fill=ink)
    draw.text((75, 959), 'Слева на баре — открытие, справа — закрытие. Вертикаль — весь диапазон цены.', font=f[23], fill=grey)
    draw.text((75, 1009), 'Красной точкой отмечен спорный сигнал алгоритма. Его правильность ещё не подтверждена.', font=f[25], fill=ink)
    target = OUT / 'case307_disputed_short_bars.png'
    im.save(target)
    sources = [OLD / 'case307_early_short.json', OLD / 'minutes/307.json', COLLECTION / case['source_hourly_cache'], Path(__file__)]
    manifest = dict(schema='case307_disputed_SHORT_real_OHLC_chart_v1', observed_at_ms=at,
        level=level, penetration_price=prefix[2]['high'] - level,
        penetration_percent=(prefix[2]['high'] / level - 1) * 100,
        full_closed_bars=prefix, current_H1_closed_M1_prefix=bar, partial_H1_minutes=30,
        future_OHLC_in_picture=False, direction_is_algorithm_output_not_author_confirmed=True,
        image_sha256=sha(target), source_sha256={p.relative_to(ROOT).as_posix(): sha(p) for p in sources})
    (OUT / 'case307_chart_sources.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(dict(image=str(target), high=298.7, level=level,
        penetration_percent=manifest['penetration_percent'], signal_price=bar['close'])))


if __name__ == '__main__':
    main()
