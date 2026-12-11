"""Measure closed D1 context without turning unconfirmed geometry into votes."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True
from knowledge_bot.align_scenario_market import COLLECTION
from knowledge_bot.train_market_scenario_models import load_prepared_cases
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.prepare_market_training import DAY, closed_prefix
from knowledge_bot.scenario_prerequisites import analyze_prerequisites
from knowledge_bot.detector_prototype import is_paranormal_body


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def utc(at):
    return datetime.fromtimestamp(at / 1000, timezone.utc).isoformat()


def write(name, value):
    (OUT / name).write_text(json.dumps(value, ensure_ascii=False, indent=2,
                                     allow_nan=False) + '\n', encoding='utf-8')


def observe(history, level, signal_open):
    """Describe geometry known at D1 close, not the author's missing rule."""
    d = closed_prefix(history, signal_open + DAY, DAY)
    if d[-1]['open_time_ms'] != signal_open:
        raise ValueError('missing_signal_daily_bar')
    observations = []
    for i in range(len(d) - 10, len(d)):
        bar = d[i]
        # Independently reproduce the existing prior14 TR convention.
        trs = [max(b['high'] - b['low'], abs(b['high'] - a['close']),
                   abs(b['low'] - a['close'])) for a, b in zip(d[:i], d[1:i])]
        prior = trs[-14:]
        if len(prior) != 14:
            raise ValueError('insufficient_prior_daily_scale')
        scale = sum(prior) / len(prior)
        geometry = analyze_prerequisites(d[:i + 1], level)
        assert abs(scale - geometry['scale_prior_tr']) < 1e-10
        body = abs(bar['close'] - bar['open'])
        observations.append(dict(
            **{key: bar[key] for key in ('open_time_ms', 'close_time_ms',
                                        'open', 'high', 'low', 'close')},
            date_utc=utc(bar['open_time_ms'])[:10], prior_TR14=scale,
            body=body, range=bar['high'] - bar['low'], body_prior_TR14=body / scale,
            paranormal_by_existing_body_1_6_rule=is_paranormal_body(bar['open'], bar['close'], scale),
            close_distance_percent=abs(bar['close'] - level) / level * 100,
            close_distance_prior_TR14=abs(bar['close'] - level) / scale))
    sides = {}
    for direction, sign in [('long', 1), ('short', -1)]:
        index = len(d) - 1
        while index > 0 and sign * (d[index]['close'] - d[index - 1]['close']) > 0:
            index -= 1
        origin = d[index]
        if index >= 16 and index < len(d) - 1:
            scale = analyze_prerequisites(d[:index + 1], level)['scale_prior_tr']
            extremum = origin['low'] if sign == 1 else origin['high']
            sides[direction] = dict(
                close_run_start_utc=utc(origin['close_time_ms']),
                origin_bar_utc=utc(origin['open_time_ms']),
                advancing_close_steps=len(d) - 1 - index,
                origin_close=origin['close'], origin_extremum=extremum,
                origin_scale_prior_TR14=scale,
                close_origin_to_level_prior_TR14=sign * (level - origin['close']) / scale,
                extremum_origin_to_level_prior_TR14=sign * (level - extremum) / scale,
                close_run_is_not_proof_of_uninterrupted_approach=True)
        else:
            sides[direction] = None
    current, prior = observations[-1], observations[-2]
    approach_sign = 1 if prior['close'] > prior['open'] else -1 if prior['close'] < prior['open'] else 0
    opposite_extreme = current['low'] if approach_sign == 1 else current['high']
    return dict(
        context_known_at_ms=signal_open + DAY, signal_daily_open_time_ms=signal_open,
        level=level, bars=observations, advancing_close_runs=sides,
        previous_bar_followup=dict(
            prior_body_direction='long' if approach_sign == 1 else 'short' if approach_sign == -1 else None,
            next_close_progress=approach_sign * (current['close'] - prior['close']),
            excursion_against_prior_close=max(0, approach_sign * (prior['close'] - opposite_extreme)),
            excursion_fraction_of_prior_body=(max(0, approach_sign * (prior['close'] - opposite_extreme)) / prior['body']
                                             if prior['body'] else None),
            next_close_progress_is_not_proof_of_no_intrabar_pullback=True),
        parameter_scope='existing_prior14_daily_TR_and_body1.6; no_new_vote_or_trade_rule',
        automatic_direction_facts_added=0)


def chart(row):
    from PIL import Image, ImageDraw, ImageFont
    sid = row['scenario_id']
    data = row['observation']['bars']
    picture = Image.new('RGB', (1500, 760), 'white')
    draw = ImageDraw.Draw(picture)
    font = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 23)
    title = ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf', 30)
    draw.text((45, 24), f'№{sid}: BNB, дневные бары до закрытия сигнального дня', font=title, fill='#172534')
    focus = data[-2]
    draw.text((45, 77),
              f"{focus['date_utc']}: тело {focus['body']:.2f}; предыдущий ATR {focus['prior_TR14']:.2f}; тело / ATR = {focus['body_prior_TR14']:.3f}",
              font=font, fill='#303d4a')
    draw.text((45, 112), 'Измерения по текущей формуле проекта; это не новая классификация бара.', font=font, fill='#596777')
    left, right, top, bottom = 105, 1430, 195, 645
    lower = min(b['low'] for b in data)
    upper = max(b['high'] for b in data)
    span = upper - lower
    lower -= span * .12
    upper += span * .12
    y = lambda value: top + (upper - value) / (upper - lower) * (bottom - top)
    x_at = lambda index: left + (index + .5) * (right - left) / len(data)
    draw.rectangle((x_at(8) - 43, top, x_at(8) + 43, bottom), fill='#fff3d8')
    for step in range(6):
        value = lower + (upper - lower) * step / 5
        yy = y(value)
        draw.line((left, yy, right, yy), fill='#e0e6ec', width=1)
        draw.text((12, yy - 12), f'{value:.1f}', font=font, fill='#596777')
    for x, b in enumerate(data):
        color = '#087f65' if b['close'] >= b['open'] else '#d13a42'
        xx = x_at(x)
        draw.line((xx, y(b['low']), xx, y(b['high'])), fill=color, width=4)
        draw.line((xx - 24, y(b['open']), xx, y(b['open'])), fill=color, width=4)
        draw.line((xx, y(b['close']), xx + 24, y(b['close'])), fill=color, width=4)
        draw.text((xx - 30, bottom + 15), b['date_utc'][5:], font=font, fill='#172534')
    level = row['observation']['level']
    draw.line((left, y(level), right, y(level)), fill='#2563eb', width=2)
    draw.text((110, y(level) - 30), f'Уровень {level:.4f}', font=font, fill='#2563eb')
    draw.text((110, 713), 'Дата UTC; слева у бара — открытие, справа — закрытие. Вертикаль — весь диапазон.',
              font=font, fill='#596777')
    picture.save(OUT / f'case{sid}_daily_context.png')


def main():
    cases, _, provenance = load_prepared_cases(COLLECTION)
    sources = {}
    for group in ('source_sha256', 'review_sources_sha256'):
        for name, digest in provenance[group].items():
            path = COLLECTION / name
            assert sha(path) == digest, name
            sources[path.relative_to(ROOT).as_posix()] = digest
    result = []
    for c in cases:
        path = COLLECTION / c['source_daily_cache']
        assert sha(path) == c['source_daily_cache_sha256']
        sources[path.relative_to(ROOT).as_posix()] = sha(path)
        history = load_case_history(COLLECTION, c, 'daily')
        known = c['signal_d1_open_time_ms'] + DAY
        observed = observe(history, c['level'], c['signal_d1_open_time_ms'])
        trimmed = [b for b in history if b['close_time_ms'] <= known]
        assert observe(trimmed, c['level'], c['signal_d1_open_time_ms']) == observed
        # An invalid future OHLC cannot enter this closed-D1 observation.
        future = dict(open_time_ms=known, close_time_ms=known + DAY,
                      open=None, high=None, low=None, close=None)
        assert observe(trimmed + [future], c['level'], c['signal_d1_open_time_ms']) == observed
        result.append(dict(scenario_id=c['scenario_id'], market_symbol=c['market_symbol'],
                           split=c['split'], observation=observed))
    write('daily_observations.json', result)
    for row in result:
        if row['scenario_id'] in (262, 264):
            chart(row)
    summary = dict(cases=len(cases), causal_prefix_checks=len(cases),
                   invalid_future_bar_checks=len(cases), independent_TR14_checks=len(cases) * 10,
                   source_sha256=sources, script_sha256=sha(Path(__file__)),
                   direction_votes_changed=False, runtime_modified=False,
                   weights_retrained=False, profitability_recomputed=False,
                   purpose='Closed-history evidence for pending automatic D1 context definitions')
    write('observation_verification.json', summary)
    print(json.dumps({k: v for k, v in summary.items() if k != 'source_sha256'}))


if __name__ == '__main__':
    main()
