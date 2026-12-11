"""Render two unlabelled source-bound OHLC groups for author review only."""
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json
import math

from PIL import Image, ImageDraw, ImageFont
from knowledge_bot.align_scenario_market import COLLECTION
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.train_market_scenario_models import load_prepared_cases

ROOT = Path.cwd()
OUT = Path(__file__).resolve().parent
T = OUT.parent
HOUR = 3_600_000
IDS = (150, 197)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def utc(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc).isoformat().replace('+00:00', 'Z')


def ms(value):
    return int(datetime.fromisoformat(value.replace('Z', '+00:00')).timestamp() * 1000)


def select_closed(history, start, end):
    # Restrict source OHLC before constructing any chart or comparison.
    prefix = [bar for bar in history if bar['close_time_ms'] <= end]
    prior = [bar for bar in prefix if bar['close_time_ms'] <= start][-12:]
    selected = [bar for bar in prefix if start <= bar['open_time_ms'] < end]
    assert len(prior) == 12 and len(selected) == 4
    rows = prior + selected
    assert [bar['open_time_ms'] for bar in rows] == list(range(start - 12 * HOUR, end, HOUR))
    for bar in rows:
        assert bar['close_time_ms'] == bar['open_time_ms'] + HOUR
        assert all(math.isfinite(bar[key]) for key in ('open', 'high', 'low', 'close'))
        assert bar['low'] <= min(bar['open'], bar['close']) <= max(bar['open'], bar['close']) <= bar['high']
    return deepcopy(prior), deepcopy(selected)


def format_price(value, symbol):
    return f'{value:.2f}' if symbol == 'ZECUSDT' else f'{value:.4f}'


def render(windows):
    canvas = Image.new('RGB', (1800, 1260), 'white')
    draw = ImageDraw.Draw(canvas)
    title = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 32)
    label = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 25)
    small = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 21)
    bold = ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf', 21)
    draw.text((30, 16), 'Прилипание: проверка границ двух групп', font=title, fill='#172d40')
    draw.text((30, 61), 'Жёлтым выделены предложенные бары. Границы пока не подтверждены.', font=label, fill='#394c5e')
    for index, item in enumerate(windows):
        top = 180 + index * 515
        bottom = top + 355
        left, right = 140, 1735
        rows = item['prior12_bars'] + item['selected_bars']
        level = item['level']
        symbol = item['symbol']
        start = datetime.fromtimestamp(item['start_ms'] / 1000, timezone.utc)
        end = datetime.fromtimestamp(item['end_exclusive_ms'] / 1000, timezone.utc)
        header = (f"{item['panel']}  №{item['scenario_id']} · {symbol} · "
                  f"{start:%d.%m.%Y}  {start:%H:%M}–{end:%H:%M} UTC")
        draw.text((30, top - 71), header, font=label, fill='#172d40')
        draw.text((30, top - 35), 'До выделения — 12 закрытых H1. После выделения данные не показаны.',
                  font=small, fill='#526374')
        low = min(level, min(bar['low'] for bar in rows))
        high = max(level, max(bar['high'] for bar in rows))
        pad = (high - low) * .13
        low, high = low - pad, high + pad
        step = (right - left) / len(rows)
        X = lambda i: left + (i + .5) * step
        Y = lambda value: bottom - (value - low) / (high - low) * (bottom - top)
        draw.rectangle((left + 12 * step, top, right, bottom), fill='#fff0b9')
        for tick in range(6):
            price = low + tick * (high - low) / 5
            y = Y(price)
            draw.line((left, y, right, y), fill='#dfe7ec', width=1)
            draw.text((14, y - 11), format_price(price, symbol), font=small, fill='#5b6773')
        draw.line((left, Y(level), right, Y(level)), fill='#2463c3', width=3)
        draw.text((left + 8, top + 8), f'Уровень {level:.6f}', font=small, fill='#2463c3')
        for i, bar in enumerate(rows):
            x = X(i)
            color = '#16816e' if bar['close'] >= bar['open'] else '#d3474a'
            draw.line((x, Y(bar['low']), x, Y(bar['high'])), fill=color, width=4)
            draw.line((x - step * .20, Y(bar['open']), x, Y(bar['open'])), fill=color, width=4)
            draw.line((x, Y(bar['close']), x + step * .20, Y(bar['close'])), fill=color, width=4)
            stamp = datetime.fromtimestamp(bar['open_time_ms'] / 1000, timezone.utc)
            font = bold if i >= 12 else small
            text = f'{stamp:%H:%M}'
            width = draw.textbbox((0, 0), text, font=font)[2]
            draw.text((x - width / 2, bottom + 10), text, font=font, fill='#23384a')
            if i == 0 or stamp.hour == 0:
                draw.text((x - 31, bottom + 40), f'{stamp:%d.%m}', font=small, fill='#526374')
    draw.text((30, 1123), 'Под каждым баром — время его открытия (UTC).',
              font=small, fill='#526374')
    draw.text((30, 1162), 'Открытие — засечка слева; закрытие — справа. Полный размер бара включает оба хвоста.',
              font=small, fill='#344859')
    draw.text((30, 1201), 'Это разметка формы у заданного уровня, а не проверка сигнала входа.',
              font=small, fill='#344859')
    canvas.save(OUT / 'review_windows_OHLC.png')


def run():
    cases, preparation, provenance = load_prepared_cases(COLLECTION)
    by_id = {case['scenario_id']: case for case in cases}
    audit_path = OUT / 'remaining_source_windows.json'
    audit = read(audit_path)
    sources = {audit_path.relative_to(ROOT).as_posix(): sha(audit_path)}
    for relative, expected in audit['source_sha256'].items():
        assert sha(ROOT / relative) == expected
        sources[relative] = expected
    alignment_path = T / 'market_hourly_alignment.jsonl'
    alignments = {row['scenario_id']: row for row in
                  map(json.loads, alignment_path.read_text(encoding='utf-8').splitlines())}
    windows = []
    for index, sid in enumerate(IDS):
        case = by_id[sid]
        assert case['split'] == 'train'
        original = next(row for row in audit['scenarios'] if row['scenario_id'] == sid)
        proposal = original['proposed_window']
        assert proposal['label'] is None and not proposal['fit_eligible']
        image_path = ROOT / original['image_path']
        assert sha(image_path) == original['image_sha256']
        assert sha(image_path) == case['source_images_sha256'][f'images/1H_{sid}.jpg']
        alignment = alignments[sid]
        assert alignment['accepted'] and alignment['interval_ms'] == HOUR
        assert alignment['fingerprint']['source_sha256'] == original['image_sha256']
        start, end = ms(proposal['start_utc']), ms(proposal['end_exclusive_utc'])
        expected_times = [alignment['first_open_time_ms'] +
                          (slot - alignment['first_slot']) * HOUR for slot in proposal['slots']]
        assert expected_times == list(range(start, end, HOUR))
        stems = {bar['slot']: bar['x'] for bar in alignment['fingerprint']['bars']}
        assert [stems[slot] for slot in proposal['slots']] == proposal['image_stem_x']
        history = load_case_history(COLLECTION, case, 'hourly')
        prior, selected = select_closed(history, start, end)
        prefix = [bar for bar in history if bar['close_time_ms'] <= end]
        assert select_closed(prefix, start, end) == (prior, selected)
        poisoned = deepcopy(history)
        for bar in poisoned:
            if bar['close_time_ms'] > end:
                bar.update(open=float('nan'), high=float('nan'), low=float('nan'), close=float('nan'))
        assert select_closed(poisoned, start, end) == (prior, selected)
        cache_path = COLLECTION / case['source_hourly_cache']
        assert sha(cache_path) == case['source_hourly_cache_sha256']
        raw = read(cache_path)
        source_by_time = {bar['open_time_ms']: bar for bar in raw['bars']}
        assert all(source_by_time[bar['open_time_ms']] == bar for bar in prior + selected)
        for path in (image_path, cache_path, COLLECTION / case['source_daily_cache']):
            sources[path.relative_to(ROOT).as_posix()] = sha(path)
        windows.append(dict(
            panel='AB'[index], scenario_id=sid, split='train', symbol=case['market_symbol'],
            category=case['market_category'], status='unverified_assistant_geometry_only',
            label=None, fit_eligible=False, author_confirmed=False,
            pattern_annotation_only=True, trading_audit=False,
            level=case['level'], level_source='Retrospective prepared scenario level; discovery causality not audited.',
            start_ms=start, end_exclusive_ms=end, known_at_ms=end,
            start_utc=utc(start), end_exclusive_utc=utc(end),
            selected_open_utc=[utc(bar['open_time_ms']) for bar in selected],
            selected_close_utc=[utc(bar['close_time_ms']) for bar in selected],
            slots=proposal['slots'], image_stem_x=proposal['image_stem_x'],
            prior12_bars=prior, selected_bars=selected,
            source_hourly_cache=cache_path.relative_to(ROOT).as_posix(),
            source_hourly_cache_sha256=sha(cache_path),
            source_hourly_cache_payload_sha256=raw['cache_sha256'],
            causal_price_cutoff_verified=True, future_poison_invariance_verified=True,
            raw_cache_rows_exactly_verified=True,
        ))
    for path in (T / 'market_v2/cases.jsonl', T / 'market_v2/preparation_report.json'):
        sources[path.relative_to(ROOT).as_posix()] = sha(path)
    render(windows)
    payload = dict(
        schema='unlabelled_author_adhesion_window_review_v1', review_date='2026-10-07',
        purpose='Ask author to review group bounds; candidate selection is assistant inference.',
        label_count=0, fit_eligible=False, runtime_changed=False, model_fitted=False,
        pattern_annotation_only=True, trading_audit=False, future_bars_displayed=False,
        window_count=2, displayed_bar_count=32, source_sha256=sources,
        prepared_cases_provenance=dict(cases_sha256=provenance['cases_sha256'],
                                      preparation_report_sha256=provenance['preparation_report_sha256']),
        code_sha256={
            Path(__file__).relative_to(ROOT).as_posix(): sha(Path(__file__)),
            'knowledge_bot/evaluate_market_scenario_pipeline.py': sha(ROOT / 'knowledge_bot/evaluate_market_scenario_pipeline.py'),
            'knowledge_bot/train_market_scenario_models.py': sha(ROOT / 'knowledge_bot/train_market_scenario_models.py'),
        },
        chart_sha256=sha(OUT / 'review_windows_OHLC.png'),
        windows=windows,
    )
    (OUT / 'review_windows.json').write_bytes(
        (json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False) + '\n').encode('utf-8'))
    print(json.dumps(dict(window_count=len(windows), displayed_bars=32, labels=0,
                         source_cache_sha256={str(w['scenario_id']): w['source_hourly_cache_sha256'] for w in windows})))


if __name__ == '__main__':
    run()

