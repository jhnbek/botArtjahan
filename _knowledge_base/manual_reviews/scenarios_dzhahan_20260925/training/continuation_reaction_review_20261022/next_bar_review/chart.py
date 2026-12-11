"""Render actual closed D1 OHLC bars for one author question; no engine execution."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import math

from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge/catalog/lectures').is_dir())
T = ROOT / '_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training'
BASE = T / 'separated_holding_rule_20261022/result_typed'
DAY = 86_400_000
source_hashes = {}


def bind(path):
    source_hashes[path.relative_to(ROOT).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return path


def read(path):
    return json.loads(bind(path).read_text(encoding='utf-8-sig'))


market = read(T / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')
snapshot = read(BASE / 'snapshot.json')
working = read(BASE / 'working_selection.json')
raws = read(BASE / 'preselection.json')
read(T / 'author_channel_accumulation_20261022/source_preferences_v31.json')
manual = read(ROOT / '_knowledge_base/manual_reviews/spacing_and_rejections_20260924/review.json')
l19 = next(x for x in manual['levels'] if x['id'] == 'L19')
journal_path = bind(ROOT / '_knowledge_base/user_level_feedback.jsonl')
journal = [json.loads(s) for s in journal_path.read_text(encoding='utf-8').splitlines() if s.strip()]
j43 = journal[42]
bind(Path(__file__))
bars = [b for b in market['bars'] if b['open_time_ms'] + DAY <= snapshot['as_of_ms']]
audit = next(x for x in working['selection'] if x['price'] == 70066)
raw = next(x for x in raws if x['price'] == 70066)
offset = audit['bsu_index'] - raw['bsu_index']
targets = [(491, '25.02 H 69 989,8', '#b47719'),
           (496, '02.03 H 70 066', '#6841a7'),
           (666, '19.08 H 70 052,6', '#226bae')]

W, H = 2200, 1630
image = Image.new('RGB', (W, H), 'white')
draw = ImageDraw.Draw(image)
fonts = {}


def text(x, y, value, size=22, color='#172637', bold=False):
    key = (size, bold)
    if key not in fonts:
        fonts[key] = ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf' if bold else 'C:/Windows/Fonts/arial.ttf', size)
    draw.text((round(x), round(y)), value, font=fonts[key], fill=color)


def line(points, color='#dfe5ec', width=1):
    draw.line([(round(x), round(y)) for x, y in points], fill=color, width=width)


def dash(x0, x1, y, color, width=2, length=12):
    x = x0
    while x < x1:
        line([(x, y), (min(x + length, x1), y)], color, width)
        x += length * 1.7


def price_label(value):
    return f'{value:,.1f}'.replace(',', ' ').replace('.', ',').removesuffix(',0')


plotted = []
panels = []


def panel(x, y, w, h, start, end, title, tick_every, zoom=False):
    ids = [i for i, b in enumerate(bars) if start <= b['open_time'][:10] <= end]
    plotted.extend(ids)
    left, right, top, bottom = x + 91, x + w - 22, y + 58, y + h - 52
    low = min(bars[i]['low'] for i in ids)
    high = max(max(bars[i]['high'] for i in ids), 71816.07473885626)
    pad = (high - low) * 0.10
    low, high = low - pad, high + pad
    xx = lambda n: left + (right - left) * (n + .5) / len(ids)
    yy = lambda p: bottom - (p - low) / (high - low) * (bottom - top)
    text(x + 5, y + 3, title, 27, bold=True)
    step = 2000 if high - low < 16000 else 5000
    for p in range(math.ceil(low / step) * step, math.floor(high / step) * step + 1, step):
        line([(left, yy(p)), (right, yy(p))])
        text(x + 1, yy(p) - 13, price_label(p), 19, '#637181')
    # Two very close author/reference values are not a new tolerance band.
    dash(left, right, yy(71805), '#60766d', 2, 13)
    dash(left, right, yy(71816.07473885626), '#60766d', 1, 3)
    line([(left, yy(70066)), (right, yy(70066))], '#9c83bf', 2)
    dash(left, right, yy(69989.8), '#c5a56d', 1, 6)
    for n, i in enumerate(ids):
        b = bars[i]
        xc = xx(n)
        color = '#087f67' if b['close'] >= b['open'] else '#c94945'
        tick = min(12, (right - left) / len(ids) * .29)
        line([(xc, yy(b['low'])), (xc, yy(b['high']))], color, 3)
        line([(xc - tick, yy(b['open'])), (xc, yy(b['open']))], color, 3)
        line([(xc, yy(b['close'])), (xc + tick, yy(b['close']))], color, 3)
        if n % tick_every == 0 or (n == len(ids) - 1 and n % tick_every >= 2):
            text(xc - 26, bottom + 13, b['open_time'][8:10] + '.' + b['open_time'][5:7], 18, '#637181')
        for target_i, label, highlight in targets:
            if i != target_i:
                continue
            yp = yy(b['high'])
            draw.ellipse((xc - 6, yp - 6, xc + 6, yp + 6), fill='white', outline=highlight, width=3)
            # Vertical offsets separate nearby Feb25 and Mar2 labels in the overview.
            extra = 65 if i == 491 and not zoom else 26
            tx = max(left + 3, min(xc - 90, right - 230))
            ty = yp - extra - 31
            line([(xc, yp - 8), (xc, ty + 26), (tx + 12, ty + 26)], highlight, 2)
            text(tx, ty, label, 21, highlight, True)
    panels.append({'title': title, 'start': start, 'end': end, 'bar_indices': ids,
                   'price_axis_min': low, 'price_axis_max': high})


text(38, 23, 'BTC: 70 066 и ранее принятая область около 71 805', 35, bold=True)
text(38, 74, 'Реальные дневные OHLC-бары (UTC): слева открытие, справа закрытие; вертикаль от Low до High.', 24)
text(38, 113, 'Фиолетовая линия: 70 066. Золотая: 69 989,8 (J43). Серо-зелёная: принятая область ≈71 805 (L19).', 22)
text(38, 147, 'Ручная координата L19: 71 816,0747. Авторскую БСУ этой области не назначаем; масштабы осей панелей различаются.', 21, '#637181')
panel(30, 192, 2140, 494, '2026-02-01', '2026-03-31', '1. Общий контекст: февраль — март 2026', 4)
panel(30, 723, 1040, 540, '2026-02-23', '2026-03-06', '2. Подробно: 25 февраля и 2 марта', 1, True)
panel(1125, 723, 1045, 540, '2026-08-14', '2026-08-24', '3. Повтор цены: 19 августа', 1, True)
text(43, 1300, 'Дата / отмеченный High', 23, bold=True)
text(530, 1300, 'Open', 23, bold=True)
text(860, 1300, 'High', 23, bold=True)
text(1190, 1300, 'Low', 23, bold=True)
text(1520, 1300, 'Close', 23, bold=True)
for row, (i, label, highlight) in enumerate(targets):
    y = 1340 + row * 39
    text(43, y, bars[i]['open_time'][:10] + ' / ' + label.split(' H ')[1], 23, highlight, True)
    for col, key in enumerate(('open', 'high', 'low', 'close')):
        text(530 + col * 330, y, price_label(bars[i][key]), 23)
text(43, 1473, 'Известно от автора: J43 — 69 989,8 / High 25 февраля отвергнут как внутриканальный; L19 — область ≈71 805 принята.', 21)
text(43, 1509, 'Новый вопрос касается самостоятельной рабочей силы 70 066 после последующих касаний; ответ по 71 805 не повторяется.', 21)
text(43, 1546, 'Источник OHLC: сохранённый Bybit BTCUSDT D1; только закрытые бары. Роли и значения не дорисованы, метки не изменены.', 20, '#637181')
png = OUT / 'chart.png'
image.save(png)

selected_events = []
for e in raw['structure']['events']:
    if e.get('confirms_level'):
        selected_events.append({**{k: e.get(k) for k in ('time', 'kind', 'price', 'role', 'contact_rule', 'confirms_level', 'reaction_atr')},
                                'index': e['index'] + offset,
                                'known_index': e.get('known_index', e['index']) + offset})
target_bars = [{'index': i, 'date': bars[i]['open_time'][:10],
                **{k: bars[i][k] for k in ('open', 'high', 'low', 'close')},
                'bar_closed_at_ms': bars[i]['open_time_ms'] + DAY} for i, _, _ in targets]
question = ('Вы уже одобрили область около 71 805, а максимум 25 февраля 69 989,8 назвали внутриканальным. '
            'Сейчас робот выделяет 70 066 по максимуму 2 марта и близкому максимуму 19 августа 70 052,6. '
            'При этом основную силу он берёт из снижения после 25 февраля. '
            'Делают ли эти последующие касания линию 70 066 самостоятельным рабочим уровнем, или она остаётся локальной внутри канала?')
checks = {
    'market_has_701_closed_D1_bars': len(bars) == 701,
    'all_plotted_bars_closed_by_saved_asof': all(bars[i]['open_time_ms'] + DAY <= snapshot['as_of_ms'] for i in plotted),
    'three_exact_Highs_and_origin_dates_verified': [(bars[i]['open_time'][:10], bars[i]['high']) for i, _, _ in targets] == [('2026-02-25', 69989.8), ('2026-03-02', 70066), ('2026-08-19', 70052.6)],
    'current_70066_origin_is_March2_High': audit['bsu_index'] == 496 and raw['structure']['kind'] == 'H',
    'three_native_ordinary_contacts': len(selected_events) == 3 and [e['index'] for e in selected_events] == [491, 496, 666],
    'only_scored_reaction_starts_Feb25': len(audit['reaction_episodes']) == 1 and audit['reaction_episodes'][0]['index'] == 491,
    'separated_group_March2_Aug19': audit['origin_evidence']['separated_stopping_group']['indices'] == [496, 666],
    'J43_is_specific_69989_rejection': j43['price'] == 69989.8 and j43['action'] == 'hide_robot_level' and j43['bsu']['time'].startswith('2026-02-25'),
    'L19_accepted_region_without_assigned_BSU': l19['price_approx'] == 71805 and l19['manual_price'] == 71816.07473885626 and l19['bsu_date'] is None and l19['touches'] == [],
    'local_global_offset_is_152': offset == 152,
    'source_hashes_unchanged': all(hashlib.sha256((ROOT / p).read_bytes()).hexdigest() == h for p, h in source_hashes.items()),
}
report = {
    'schema': '70066_vs_accepted_71805_author_question_chart_v1',
    'scope': {'question_sent': False, 'new_author_labels': False, 'selector_or_candidate_executed': False,
              'renderer': 'Pillow OHLC bars: vertical H-L stem, left Open tick, right Close tick; no candle bodies',
              'closed_count': len(bars), 'as_of_ms': snapshot['as_of_ms'],
              'true_bar_close_rule': 'open_time_ms + 86400000; source close_time_ms is the open-time label'},
    'question_plain': question,
    'panels': panels,
    'highlighted_bars': target_bars,
    'plotted_bars': [{'index': i, 'date': bars[i]['open_time'][:10], **{k: bars[i][k] for k in ('open', 'high', 'low', 'close')}} for i in sorted(set(plotted))],
    'author_sources': {'J43': {'path': journal_path.relative_to(ROOT).as_posix(), 'line': 43,
                               **{k: j43.get(k) for k in ('price', 'action', 'bsu', 'note', 'reason_labels')}},
                       'L19': {'path': '_knowledge_base/manual_reviews/spacing_and_rejections_20260924/review.json',
                               'json_pointer': '/levels/17', 'record': l19}},
    'current_native_evidence': {'price': audit['price'], 'origin_index': audit['bsu_index'], 'origin_date': '2026-03-02',
                                'strength_score': audit['strength_score'], 'ordinary_contacts': selected_events,
                                'separated_group': audit['origin_evidence']['separated_stopping_group'],
                                'reaction_episodes': audit['reaction_episodes'],
                                'own_reactions': audit['origin_evidence']['own_reactions']},
    'interpretation_limits': ['J43 rejects the February25 origin; that label is not transferred automatically to a different March2 origin with later contacts.',
                              'L19 is already accepted. Neither the February4 Low71805.2 nor any other bar is assigned as its author BSU by this preparation.',
                              'The source manual quote71816.07473885626 and approximate71805 are not a new numeric tolerance band.',
                              'Native geometry and current retrospective score are not claims that the March2 candidate existed on February25.',
                              'March2/Aug19 holding group is a native observation, not an author approval; the August19 high touch is distinct from crediting its upward movement to a low.'],
    'chart': {'path': png.relative_to(ROOT).as_posix(), 'sha256': hashlib.sha256(png.read_bytes()).hexdigest(), 'width': W, 'height': H},
    'checks': checks, 'all_checks_passed': all(checks.values()), 'source_hashes': source_hashes,
}
(OUT / 'chart.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(json.dumps({'all_checks_passed': report['all_checks_passed'], 'checks': len(checks), 'sources': len(source_hashes),
                  'chart': str(png), 'json_sha256': hashlib.sha256((OUT / 'chart.json').read_bytes()).hexdigest()}, ensure_ascii=False))
assert report['all_checks_passed'], checks
