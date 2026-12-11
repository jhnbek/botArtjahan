"""Recover a bounded adhesion label from existing author caption and alignment.

This separate source audit never expands the five retrieval prototypes, infers
labels from entry outcomes, or changes the trading runtime. Run as a module
from the repository root. All charts contain real cached OHLC only.
"""
from collections import Counter
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json

from PIL import Image, ImageDraw, ImageFont

from knowledge_bot.align_scenario_market import COLLECTION
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.train_market_scenario_models import load_prepared_cases
from knowledge_bot.scenario_adhesion_full_range import describe_adhesion_full_range
from knowledge_bot.scenario_adhesion_retrieval import rank_adhesion


ROOT = Path.cwd()
OUT = Path(__file__).resolve().parent
T = OUT.parent
HOUR = 3_600_000
CAPTION = '1) НА ЧАСОВИКЕ МЫ ВИДИМ ОТСУТСТВИЕ РЕАКЦИИ НА ЛП (СЛЕДУЮЩИЕ 4 БАРА ПРИЛИПЛИ К УРОВНЮ)'
EXPECTED_IDS = [37, 38, 98, 110, 123, 131, 144, 150, 197, 202, 219, 239, 256, 264, 278, 357, 368, 388]
EXPECTED_TRAIN_CANDIDATES = [37, 38, 98, 110, 123, 131, 144, 150, 197, 202, 256]
WINDOW_NOTES = {
    37: 'Four bars following the labelled LP are explicit; geometry maps slots 15 through 18.',
    38: 'Adhesion/protorgovka named; daily-close and later full-H1 anchors do not delimit adhesion.',
    98: 'Adhesion after D1 named; daily-close x352 and entry conditions do not define its bounds.',
    110: 'H1 rectangle explicitly says accumulation; do not relabel that box as exact adhesion.',
    123: 'Arrow x680 explicitly names adhesion; first subsequent breakout x710, group boundaries not explicit.',
    131: 'Adhesion/accumulation named; D1 x575 and entry x630 do not establish adhesion boundaries.',
    144: 'Arrow near x550 names adhesion; do not label every bar since D1 x334 positive.',
    150: 'Adhesion after uninterrupted growth named; exact group boundaries unknown.',
    197: 'Compression and adhesion named; D1 x444 and breakout x464 do not establish group start.',
    202: 'Adhesion/no LP reaction named; D1 x599 does not establish exact adhesion interval.',
    256: 'Arrow x426 labels no LP reaction/adhesion, not exact group boundaries; prepared D1 date is 2025-09-20, original annotation says 2026-09-20.',
}


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def lines(path):
    return [(number, json.loads(line)) for number, line in enumerate(path.read_text(encoding='utf-8-sig').splitlines(), 1)]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, value):
    path.write_bytes((json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n').encode('utf-8'))


def utc(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc).isoformat().replace('+00:00', 'Z')


def chart(history, level, start, end):
    selected = [b for b in history if start <= b['open_time_ms'] < end]
    prior = [b for b in history if b['close_time_ms'] <= start][-12:]
    rows = prior + selected
    assert len(prior) == 12 and len(selected) == 4
    assert all(b['close_time_ms'] <= end for b in rows)
    canvas = Image.new('RGB', (1540, 850), 'white')
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 23)
    small = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 20)
    title = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 29)
    left, right, top, bottom = 130, 1490, 145, 660
    low, high = min(level, min(b['low'] for b in rows)), max(level, max(b['high'] for b in rows))
    pad = (high - low) * .12
    low, high = low - pad, high + pad
    step = (right - left) / len(rows)
    X = lambda index: left + (index + .5) * step
    Y = lambda price: bottom - (price - low) / (high - low) * (bottom - top)
    draw.text((25, 16), '№37 · ETHUSDT · четыре бара после отмеченного ЛП', fill='#1c2a38', font=title)
    draw.text((25, 62), 'Прилипание: 16.07.2025 21:00 — 17.07.2025 01:00 UTC', fill='#263746', font=font)
    draw.text((25, 100), 'Синяя линия — уровень; жёлтая область — четыре бара из авторской подписи', fill='#465563', font=small)
    draw.rectangle((left + 12 * step, top, right, bottom), fill='#fff0c7')
    for index in range(6):
        price = low + (high - low) * index / 5
        y = Y(price)
        draw.line((left, y, right, y), fill='#e2e7eb')
        draw.text((15, y - 11), f'{price:.2f}', fill='#58626b', font=small)
    draw.line((left, Y(level), right, Y(level)), fill='#2463c3', width=3)
    draw.text((left + 10, top + 10), f'Уровень {level:.4f}', fill='#2463c3', font=small)
    for index, bar in enumerate(rows):
        x = X(index)
        color = '#187963' if bar['close'] >= bar['open'] else '#c14543'
        draw.line((x, Y(bar['low']), x, Y(bar['high'])), fill=color, width=4)
        draw.line((x - step * .22, Y(bar['open']), x, Y(bar['open'])), fill=color, width=4)
        draw.line((x, Y(bar['close']), x + step * .22, Y(bar['close'])), fill=color, width=4)
        draw.text((x - 26, bottom + 12), utc(bar['open_time_ms'])[11:16], fill='#555e67', font=small)
        if bar['open_time_ms'] == start - HOUR:
            draw.text((x - 18, bottom + 45), 'ЛП', fill='#973b3b', font=small)
    draw.text((25, 749), 'ЛП 20:00–21:00 исключён из группы. После 01:00 данные не показаны.', fill='#34424f', font=font)
    draw.text((25, 792), 'Открытие бара — засечка слева; закрытие — справа. Это разметка формы, не сигнал входа.', fill='#34424f', font=small)
    canvas.save(OUT / 'source37_OHLC.png')


def run():
    cases, preparation, provenance = load_prepared_cases(COLLECTION)
    by_id = {case['scenario_id']: case for case in cases}
    annotation_path = COLLECTION / 'visual_analysis/scenario_analysis.jsonl'
    annotations = [(line, row) for line, row in lines(annotation_path)
                   if 'прилип' in json.dumps(row, ensure_ascii=False).lower()]
    assert [row['scenario_id'] for _, row in annotations] == EXPECTED_IDS
    counts = Counter(by_id[row['scenario_id']]['split'] for _, row in annotations)
    assert counts == dict(train=12, validation=5, test=1)
    train_ids = [row['scenario_id'] for _, row in annotations
                 if by_id[row['scenario_id']]['split'] == 'train' and row['scenario_id'] != 264]
    assert train_ids == EXPECTED_TRAIN_CANDIDATES
    inventory = []
    for line, row in annotations:
        sid = row['scenario_id']
        case = by_id[sid]
        inventory.append(dict(scenario_id=sid, split=case['split'], symbol=case['market_symbol'],
            source_annotation=dict(path=annotation_path.relative_to(ROOT).as_posix(), line=line),
            original_date_label=row['date_label'], prepared_signal_d1_open_utc=utc(case['signal_d1_open_time_ms']),
            source_review_file=case['source_review_file'], original_images=row['image_files'],
            exact_window_recovered_this_audit=sid == 37,
            historical_existing_exact_review=sid == 264,
            window_label_recovered_this_audit=True if sid == 37 else None,
            split_eligible_for_current_train_review=case['split'] == 'train',
            note=WINDOW_NOTES.get(sid, 'Existing reviewed case 264 retained separately.' if sid == 264
                                   else 'Held-out partition: inventory count only; no boundary selection or tuning.')))

    case = by_id[37]
    assert case['split'] == 'train'
    alignment_path = T / 'market_hourly_alignment.jsonl'
    alignment_line, alignment = next((line, row) for line, row in lines(alignment_path) if row['scenario_id'] == 37)
    review_path = T / 'anchor_reviews_market_001_153.jsonl'
    review_line, review = next((line, row) for line, row in lines(review_path) if row['scenario_id'] == 37)
    image_path = COLLECTION / 'images/1H_37.jpg'
    assert sha(image_path) == alignment['fingerprint']['source_sha256'] == review['source_sha256']
    assert sha(image_path) == case['source_images_sha256']['images/1H_37.jpg']
    assert alignment['accepted'] and alignment['interval_ms'] == HOUR and alignment['first_slot'] == 0
    assert alignment['first_open_time_ms'] == 1752645600000
    stems = {bar['slot']: bar['x'] for bar in alignment['fingerprint']['bars']}
    assert stems[14] == 262
    selected_slots = [15, 16, 17, 18]
    assert [stems[slot] for slot in selected_slots] == [272, 281, 291, 300]
    start = alignment['first_open_time_ms'] + selected_slots[0] * HOUR
    end = alignment['first_open_time_ms'] + (selected_slots[-1] + 1) * HOUR
    assert start == 1752699600000 and end == 1752714000000
    assert utc(start) == '2025-07-16T21:00:00Z' and utc(end) == '2025-07-17T01:00:00Z'
    actual_d1_close = case['signal_d1_open_time_ms'] + 24 * HOUR
    assert start < actual_d1_close < end
    assert case['marker_offset_from_UTC_daily_close_hours'] == -2.0
    bars = load_case_history(COLLECTION, case, 'hourly')
    selected = [bar for bar in bars if start <= bar['open_time_ms'] < end]
    lp = next(bar for bar in bars if bar['open_time_ms'] == start - HOUR)
    assert len(selected) == 4 and [b['open_time_ms'] for b in selected] == list(range(start, end, HOUR))
    assert lp['open_time_ms'] == 1752696000000 and lp['close_time_ms'] == start
    assert lp not in selected and all(bar['close_time_ms'] <= end for bar in selected)
    description = describe_adhesion_full_range(bars, case['level'], start, end)
    prefix = [bar for bar in bars if bar['close_time_ms'] <= end]
    assert describe_adhesion_full_range(prefix, case['level'], start, end) == description
    poisoned = deepcopy(bars)
    for bar in poisoned:
        if bar['close_time_ms'] > end:
            bar.update(open=float('nan'), high=float('nan'), low=float('nan'), close=float('nan'))
    assert describe_adhesion_full_range(poisoned, case['level'], start, end) == description
    reference_path = T / 'adhesion_candidate_20261007/reference_features.json'
    references = []
    for anchor in read(reference_path):
        saved = anchor['description']
        references.append(dict(id=anchor['id'], description=describe_adhesion_full_range(
            saved['prior24_bars'] + saved['selected_bars'], saved['level'], saved['start_ms'], saved['known_at_ms'])))
    assert len(references) == 5 and all('37' not in anchor['id'] for anchor in references)
    ranking = rank_adhesion(description, references)
    assert ranking == rank_adhesion(describe_adhesion_full_range(prefix, case['level'], start, end), references)
    assert ranking == rank_adhesion(describe_adhesion_full_range(poisoned, case['level'], start, end), references)
    source_paths = [annotation_path, image_path, alignment_path, review_path, reference_path,
                    T / 'market_v2/cases.jsonl', T / 'market_v2/preparation_report.json',
                    COLLECTION / case['source_hourly_cache'], COLLECTION / case['source_daily_cache']]
    sources = {path.relative_to(ROOT).as_posix(): sha(path) for path in source_paths}
    code_paths = [Path(__file__).resolve(), ROOT / 'knowledge_bot/scenario_adhesion_full_range.py',
                  ROOT / 'knowledge_bot/scenario_adhesion_features.py', ROOT / 'knowledge_bot/scenario_adhesion_retrieval.py',
                  ROOT / 'knowledge_bot/evaluate_market_scenario_pipeline.py', ROOT / 'knowledge_bot/train_market_scenario_models.py']
    code = {path.relative_to(ROOT).as_posix(): sha(path) for path in code_paths}
    shared = dict(source_sha256=sources, code_sha256=code, prepared_case_provenance=provenance,
                  research_only=True, trading_runtime_changed=False, independent_unseen_test=False,
                  entry_label=None, trade_direction_label=None, profit_replayed=False,
                  automatic_adhesion_detector_trained=False, automatic_direction_or_entry_gate_changed=False)
    inventory_report = dict(schema='existing_author_adhesion_source_inventory_v1', matching_scenarios=len(annotations),
        partition_counts=dict(counts), train_candidates_excluding_existing264=train_ids,
        candidate_count=11, newly_recovered_exact_window_ids=[37], existing_exact264_not_relabelled=True,
        explicit_negative_window_count=0, absence_of_adhesion_not_inferred_from_wait_stop_or_no_accumulation=True,
        validation_and_test_used_for_inventory_counts_only=True, scenarios=inventory,
        limitations=['Keyword inventory is not a complete semantic search of every chart.',
                     'All other train candidates have unknown exact adhesion window boundaries in this audit.'], **shared)
    source_review = dict(schema='source_caption_adhesion_window_review_v1', scenario_id=37, split='train',
        symbol=case['market_symbol'], market_category=case['market_category'], level=case['level'],
        label=True, label_source='source_caption_and_existing_market_alignment', new_author_reply=False,
        exact_author_caption=CAPTION, source_image=image_path.relative_to(ROOT).as_posix(),
        source_annotation=dict(path=annotation_path.relative_to(ROOT).as_posix(), line=37),
        source_alignment=dict(path=alignment_path.relative_to(ROOT).as_posix(), line=alignment_line),
        source_review=dict(path=review_path.relative_to(ROOT).as_posix(), line=review_line),
        geometry=dict(first_slot=0, first_open_time_ms=alignment['first_open_time_ms'], selected_slots=selected_slots,
                      selected_stem_x=[272, 281, 291, 300], preceding_LP_slot=14, preceding_LP_stem_x=262,
                      geometry_error=alignment['geometry_error'], color_agreement=alignment['color_agreement'],
                      matched_stems=alignment['matched_stems']),
        start_ms=start, known_at_ms=end, start_utc=utc(start), end_utc=utc(end), selected_bar_count=4,
        preceding_LP_bar_excluded=lp, selected_bars=selected,
        actual_D1_close_ms=actual_d1_close, actual_D1_close_utc=utc(actual_d1_close),
        starts_before_actual_D1_close=True, authored_D1_marker_offset_hours=-2.0,
        window_anchor_is_market_geometry_not_authored_D1_marker=True,
        source_level_retrospective_not_proven_autonomous=True,
        whole_window_not_added_to_post_D1_scan_pool=True,
        author_window_recovered_without_threshold_tuning=True, **shared)
    features = dict(schema='recovered_source37_full_range_features_v1', scenario_id=37, author_label=True,
        label_source='source_caption_and_existing_market_alignment', description=description,
        ranking_against_unchanged_five_references=ranking, fixed_reference_ids=[anchor['id'] for anchor in references],
        source37_added_to_retrieval_prototypes=False,
        feature_and_ranking_prefix_invariance=True, feature_and_ranking_future_poison_invariance=True,
        source37_source_label_not_inferred_from_similarity=True, **shared)
    chart(bars, case['level'], start, end)
    source_review['chart_file'] = (OUT / 'source37_OHLC.png').relative_to(ROOT).as_posix()
    source_review['chart_sha256'] = sha(OUT / 'source37_OHLC.png')
    for name, checksum in sources.items():
        assert sha(ROOT / name) == checksum, name
    write(OUT / 'existing_source_inventory.json', inventory_report)
    write(OUT / 'source37_review.json', source_review)
    write(OUT / 'source37_features.json', features)
    print(json.dumps(dict(source37_window=[utc(start), utc(end)], selected_bars=len(selected),
        inventory_counts=dict(counts), added_to_prototypes=False, nearest_reference=ranking['nearest_reference_id'],
        distance=ranking['distance'], prefix_and_future_poison_invariance=True), indent=2))


if __name__ == '__main__':
    run()
