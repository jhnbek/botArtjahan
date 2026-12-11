"""Relative H1 shape retrieval for review; no trading classifier or thresholds.

Run from repository root with python -m and this stage's module path.
The supplied historical levels are annotation references, not proven causal
autonomous levels. Similarity is a review ordering, never a probability/vote.
"""
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from statistics import mean
import gzip
import hashlib
import json
import math

from PIL import Image, ImageDraw, ImageFont

from knowledge_bot.align_scenario_market import COLLECTION
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.train_market_scenario_models import load_prepared_cases
from knowledge_bot.scenario_adhesion_features import describe_adhesion_window


ROOT = Path.cwd()
OUT = Path(__file__).resolve().parent
TRAINING = OUT.parent
EXAMPLES = TRAINING / 'adhesion_examples_20261006'
HOUR = 3_600_000
GROUPS = {
    'size': ('median_range_over_prior24', 'max_range_over_prior24'),
    'body_structure': ('median_body_over_prior24', 'body_envelope_over_prior24_range',
                       'close_span_over_prior24_range'),
    'persistence': ('mean_adjacent_overlap_fraction', 'range_span_over_prior8_span',
                    'absolute_net_displacement_over_prior24_range'),
    'level_position': ('max_close_distance_over_prior24_range',),
    'wick_and_expansion': ('max_wick_over_prior24_range',
                           'last_range_over_previous_window_median'),
}


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def write(path, value):
    path.write_bytes((json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n').encode('utf-8'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def utc(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc).isoformat().replace('+00:00', 'Z')


def ms(value):
    return int(datetime.fromisoformat(value.replace('Z', '+00:00')).timestamp() * 1000)


def distance(a, b):
    """Fixed equal group weighting, bounded x/(1+x); not fitted to outcomes."""
    parts = {}
    for group, names in GROUPS.items():
        pairs = [(a.get(name), b.get(name)) for name in names]
        if any(x is None or y is None for x, y in pairs):
            return None
        if any(not math.isfinite(v) or v < 0 for pair in pairs for v in pair):
            raise ValueError('invalid_retrieval_feature')
        parts[group] = mean(abs(x / (1 + x) - y / (1 + y)) for x, y in pairs)
    return dict(distance=mean(parts.values()), group_distances=parts)


def ranked_description(description, anchors):
    ranks = []
    for anchor in anchors:
        value = distance(description['statistics'], anchor['description']['statistics'])
        if value is not None:
            ranks.append(dict(anchor_id=anchor['id'], **value))
    return min(ranks, key=lambda r: (r['distance'], r['anchor_id'])) if ranks else None


def panel_chart(panels, output):
    """OHLC bars only, no prices after each selected window ends."""
    canvas = Image.new('RGB', (2040, 1360), 'white')
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 20)
    small = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 17)
    title = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 24)
    for index, panel in enumerate(panels):
        x0, y0 = (index % 2) * 1020, (index // 2) * 680
        left, right, top, bottom = x0 + 110, x0 + 985, y0 + 110, y0 + 515
        d = panel['description']
        rows = d['prior24_bars'][-12:] + d['selected_bars']
        level = panel['level']
        lo, hi = min(level, min(b['low'] for b in rows)), max(level, max(b['high'] for b in rows))
        pad = (hi - lo) * .1 or level * .001
        lo, hi = lo - pad, hi + pad
        step = (right - left) / len(rows)
        X = lambda i: left + (i + .5) * step
        Y = lambda price: bottom - (price - lo) / (hi - lo) * (bottom - top)
        draw.text((x0 + 18, y0 + 10), panel['title'], fill='#182532', font=title)
        dates = f"{utc(d['start_ms'])[:16].replace('T',' ')} — {utc(d['known_at_ms'])[11:16]} UTC"
        draw.text((x0 + 18, y0 + 44), dates, fill='#3c4954', font=font)
        draw.text((x0 + 18, y0 + 74), 'Синий — уровень; жёлтый — участок для оценки', fill='#3c4954', font=small)
        draw.rectangle((left + 12 * step, top, right, bottom), fill='#fff1ce')
        for i in range(6):
            price = lo + (hi - lo) * i / 5
            y = Y(price)
            draw.line((left, y, right, y), fill='#e1e5ea')
            draw.text((x0 + 6, y - 9), f'{price:.7g}', fill='#666666', font=small)
        draw.line((left, Y(level), right, Y(level)), fill='#2063c7', width=2)
        draw.text((left + 8, top + 8), f'Уровень {level:g}', fill='#2063c7', font=small)
        for i, bar in enumerate(rows):
            x = X(i)
            color = '#187861' if bar['close'] >= bar['open'] else '#bd453e'
            draw.line((x, Y(bar['low']), x, Y(bar['high'])), fill=color, width=3)
            draw.line((x - step * .22, Y(bar['open']), x, Y(bar['open'])), fill=color, width=3)
            draw.line((x, Y(bar['close']), x + step * .22, Y(bar['close'])), fill=color, width=3)
            if i % 2 == 0 or i >= 12:
                stamp = datetime.fromtimestamp(bar['open_time_ms'] / 1000, timezone.utc).strftime('%H:%M')
                draw.text((x - 23, bottom + 10 + (25 if i >= 12 and i % 2 else 0)), stamp, fill='#555555', font=small)
        draw.text((left, bottom + 68), 'H1: открытие — засечка слева, закрытие — справа', fill='#3c4954', font=small)
        draw.text((left, bottom + 95), panel['caption'], fill='#182532', font=font)
    canvas.save(output)


def run():
    previous = read(OUT / 'previous_checkpoint/TRAINING_STATE.json')
    for path, checksum in previous['artifacts_sha256'].items():
        if path == 'NEXT_MODEL_TASKS.json':
            actual = sha(OUT / 'previous_checkpoint/NEXT_MODEL_TASKS.json')
        else:
            actual = sha(TRAINING / path)
        if actual != checksum:
            raise ValueError('prior_artifact_changed:' + path)
    for path, checksum in previous['latest_continuation_code_sha256'].items():
        if sha(ROOT / path) != checksum:
            raise ValueError('prior_runtime_changed:' + path)
    histories, anchors, sources = {}, [], {}
    example_verification = read(EXAMPLES / 'verification.json')
    for case in read(EXAMPLES / 'feature_cases.json'):
        example = case['example']
        source = EXAMPLES / 'history' / (example['symbol'] + '.json')
        checksum = sha(source)
        verified = example_verification['source_hashes'][example['id']]
        assert checksum == verified['history_file_sha256']
        assert sha(ROOT / verified['source']['path']) == verified['source']['file_sha256']
        bars = read(source)['bars']
        histories[example['symbol']] = bars
        d = describe_adhesion_window(bars, example['level'], case['start_ms'], case['known_at_ms'])
        # Existing descriptive quantities remain stable under the reusable API.
        for name, value in case['statistics'].items():
            if name in d['statistics']:
                assert (value is None and d['statistics'][name] is None) or math.isclose(value, d['statistics'][name], abs_tol=1e-10)
        anchors.append(dict(id=example['id'], symbol=example['symbol'], level=example['level'],
                            label=True, label_source='explicit_author_corrected_example', description=d))
        sources[str(source.relative_to(ROOT))] = checksum
    cases, preparation, provenance = load_prepared_cases(COLLECTION)
    case264 = next(c for c in cases if c['scenario_id'] == 264)
    h264 = load_case_history(COLLECTION, case264, 'hourly')
    review = read(TRAINING / 'no_reaction_264_20261006/review_inputs.json')['264']
    accepted = review['hourly_review']['adhesion_bars']
    d264 = describe_adhesion_window(h264, case264['level'], accepted[0]['open_time_ms'], accepted[-1]['close_time_ms'])
    assert all(all(a[k] == b[k] for k in a) for a, b in zip(accepted, d264['selected_bars']))
    anchors.append(dict(id='scenario264', symbol=case264['market_symbol'], level=case264['level'],
                        label=True, label_source='source_bound_author_hourly_review', description=d264))
    write(OUT / 'reference_features.json', anchors)

    # Keep the ETH correction as window-boundary supervision, not a negative label.
    eth = next(a for a in anchors if a['id'] == 'ETH_20260725')
    eth_start = eth['description']['start_ms']
    eth_variants = []
    for name, start, end, label in (
        ('accepted_two_bars', eth_start, eth_start + 2 * HOUR, True),
        ('withdrawn_three_bar_window', eth_start, eth_start + 3 * HOUR, None),
        ('unlabelled_shifted_two_bars', eth_start + HOUR, eth_start + 3 * HOUR, None),
    ):
        desc = describe_adhesion_window(histories['ETHUSDT'], eth['level'], start, end)
        eth_variants.append(dict(id=name, label=label, description=desc, ranking=ranked_description(desc, anchors)))
    write(OUT / 'ETH_boundary_comparison.json', eth_variants)

    # Retrieve only the fixed TRAIN partition, within the existing 30-hour setup
    # lifetime. Direction, entry labels, later returns and outcomes are not read.
    rows, skips, case_counts = [], [], {}
    for case in cases:
        if case['split'] != 'train':
            continue
        sid = case['scenario_id']
        bars = load_case_history(COLLECTION, case, 'hourly')
        path = COLLECTION / case['source_hourly_cache']
        sources[str(path.relative_to(ROOT))] = case['source_hourly_cache_sha256']
        origin = case['signal_d1_open_time_ms'] + 24 * HOUR
        case_counts[str(sid)] = 0
        for count in (2, 3, 4, 5):
            for offset in range(0, 31 - count):
                start, end = origin + offset * HOUR, origin + (offset + count) * HOUR
                # At the exact expiry no entry is permitted; this scan follows that bound.
                if end >= origin + 30 * HOUR:
                    continue
                # Any overlap with the manually labelled №264 window is not a new discovery.
                if sid == 264 and start < d264['known_at_ms'] and end > d264['start_ms']:
                    continue
                try:
                    desc = describe_adhesion_window(bars, case['level'], start, end)
                except ValueError as exc:
                    skips.append(dict(scenario_id=sid, start_ms=start, end_ms=end, reason=str(exc)))
                    continue
                rank = ranked_description(desc, anchors)
                if rank is None:
                    skips.append(dict(scenario_id=sid, start_ms=start, end_ms=end, reason='missing_ranking_features'))
                    continue
                rows.append(dict(scenario_id=sid, split='train', symbol=case['market_symbol'], level=case['level'],
                    start_ms=start, known_at_ms=end, start_utc=utc(start), end_utc=utc(end), bar_count=count,
                    label=None, adhesion_confirmed=None, statistics=desc['statistics'], **rank))
                case_counts[str(sid)] += 1
    rows.sort(key=lambda r: (r['distance'], r['scenario_id'], r['known_at_ms'], r['bar_count']))
    with (OUT / 'ranked_windows.jsonl.gz').open('wb') as raw, gzip.GzipFile(fileobj=raw, mode='wb', mtime=0) as stream:
        for row in rows:
            stream.write((json.dumps(row, ensure_ascii=False, allow_nan=False) + '\n').encode('utf-8'))
    # A small diverse review queue, one market episode per symbol, no label inference.
    shortlist, symbols = [], set()
    for row in rows:
        if row['symbol'] not in symbols:
            shortlist.append(row)
            symbols.add(row['symbol'])
        if len(shortlist) == 12:
            break
    write(OUT / 'shortlist.json', shortlist)
    write(OUT / 'skipped_windows.json', skips)

    panel_specs = [
        dict(id='reference', symbol='ETHUSDT', level=1870.28, start='2026-07-25T14:00:00Z', end='2026-07-25T16:00:00Z',
             label=True, title='Эталон: ETH — два подтверждённых бара', caption='Ваш исправленный пример: 14:00–16:00'),
        dict(id='A', symbol='ETHUSDT', level=1870.28, start='2026-07-24T00:00:00Z', end='2026-07-24T03:00:00Z',
             label=None, title='A. ETH — три бара', caption='Закрытия рядом с уровнем; диапазоны шире'),
        dict(id='B', symbol='ZECUSDT', level=509.30, start='2026-08-17T08:00:00Z', end='2026-08-17T10:00:00Z',
             label=None, title='B. ZEC — два бара', caption='Первый бар широкий; закрытия рядом с уровнем'),
        dict(id='C', symbol='ZECUSDT', level=509.30, start='2026-08-18T19:00:00Z', end='2026-08-18T22:00:00Z',
             label=None, title='C. ZEC — три бара', caption='Сильное перекрытие соседних диапазонов'),
    ]
    panels = []
    for spec in panel_specs:
        desc = describe_adhesion_window(histories[spec['symbol']], spec['level'], ms(spec['start']), ms(spec['end']))
        panels.append(dict(**spec, description=desc))
    write(OUT / 'contrast_review.json', dict(
        status='awaiting_author_labels_A_B_C', panels=panels,
        automatic_negative_labels=False, historical_level_availability_proven=False,
        selection='three_source_verified_pre_example_windows_selected_for_structural_contrast_not_outcome'))
    panel_chart(panels, OUT / 'contrast_review_OHLC.png')

    # Prove source values after each window cannot change its descriptor/ranking.
    checks = []
    for anchor in anchors:
        bars = h264 if anchor['id'] == 'scenario264' else histories[anchor['symbol']]
        d = anchor['description']
        poison = deepcopy(bars)
        for bar in poison:
            if bar['close_time_ms'] > d['known_at_ms']:
                bar.update(open=float('nan'), high=float('nan'), low=float('nan'), close=float('nan'))
        poisoned = describe_adhesion_window(poison, anchor['level'], d['start_ms'], d['known_at_ms'])
        assert poisoned == d
        prefix = [b for b in bars if b['close_time_ms'] <= d['known_at_ms']]
        assert describe_adhesion_window(prefix, anchor['level'], d['start_ms'], d['known_at_ms']) == d
        checks.append(dict(reference_id=anchor['id'], future_poison_invariance=True, prefix_invariance=True))
    for name in ('author_examples.json', 'author_correction_ETH.json', 'feature_cases.json', 'verification.json'):
        sources[str((EXAMPLES / name).relative_to(ROOT))] = sha(EXAMPLES / name)
    for name in ('no_reaction_264_20261006/review_inputs.json', 'no_reaction_264_20261006/author_instruction.json',
                 'market_v2/cases.jsonl', 'market_v2/preparation_report.json', 'unified_setup_candidate/model.json'):
        sources[str((TRAINING / name).relative_to(ROOT))] = sha(TRAINING / name)
    code = {str(p.relative_to(ROOT)): sha(p) for p in (
        Path(__file__).resolve(), ROOT / 'knowledge_bot/scenario_adhesion_features.py')}
    for path, checksum in sources.items():
        assert sha(ROOT / path) == checksum
    report = dict(schema='adhesion_relative_structure_retrieval_v1',
        created_utc=datetime.now(timezone.utc).isoformat(), positive_reference_count=len(anchors),
        author_negative_window_count=0, ETH_excluded_bar_count=1, ETH_exclusion_is_not_general_negative_label=True,
        train_cases_considered=len(case_counts), train_cases_with_windows=sum(v > 0 for v in case_counts.values()),
        ranked_window_count=len(rows), ranked_windows_file='ranked_windows.jsonl.gz',
        skipped_window_count=len(skips), cases_window_counts=case_counts,
        shortlist_count=len(shortlist), contrast_review_unknown_count=3,
        observation_window_sizes=[2,3,4,5], observation_window_sizes_are_author_thresholds=False,
        setup_lifetime_hours=30, expiry_boundary_excluded=True, context_H1_count=24,
        retrieval_groups=GROUPS, retrieval_metric='equal_mean_of_groups_of_abs_difference_of_x_over_1_plus_x',
        retrieval_metric_is_observation_convention_not_author_rule=True,
        similarity_is_probability=False, classification_threshold=None,
        rank_uses_trade_results=False, historical_levels_are_retrospective_annotation_inputs=True,
        validation_windows_ranked=0, test_windows_ranked=0, model_weights_fitted=False,
        automatic_adhesion_classifier_validated=False, execution_runtime_changed=False,
        PN_accumulation_labels_changed=False, profitability_replayed=False, automatic_order_execution_allowed=False,
        overall_goal_complete=False, source_sha256=sources, code_sha256=code, checks=checks,
        fixed_corpus_provenance=provenance)
    write(OUT / 'report.json', report)
    write(OUT / 'verification.json', dict(checks=checks, sources_verified=True,
        previous_artifact_count_verified=len(previous['artifacts_sha256']),
        previous_runtime_hashes_verified=len(previous['latest_continuation_code_sha256']),
        source_sha256=sources, code_sha256=code,
        artifacts_sha256={p.name: sha(p) for p in OUT.iterdir() if p.is_file() and p.name != 'verification.json'}))
    print(json.dumps({k:report[k] for k in ('positive_reference_count','train_cases_considered','train_cases_with_windows',
        'ranked_window_count','skipped_window_count','contrast_review_unknown_count')}, indent=2))


if __name__ == '__main__':
    run()
