"""Source-led, read-only review of scenario 215; writes only the new report."""
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import sys

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
sys.path.insert(0, str(ROOT)); sys.dont_write_bytecode = True
from knowledge_bot.scenario_author_compression import analyze_author_compression


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    sources = []
    def source(path, kind, start=None, end=None):
        path = path.resolve()
        item = dict(path=path.relative_to(ROOT).as_posix(), sha256=digest(path), kind=kind)
        if start is not None:
            lines = path.read_text(encoding='utf-8').splitlines()
            item.update(line_start=start, line_end=end or start,
                excerpt='\n'.join(lines[start-1:end or start]))
        sources.append(item)
        return item['path']
    def row(name):
        path = T / name
        for i, line in enumerate(path.read_text(encoding='utf-8').splitlines(), 1):
            item = json.loads(line)
            if item.get('scenario_id') == 215:
                source(path, 'saved_alignment_not_new_author_instruction', i, i)
                return item
        raise AssertionError(name)
    lectures = ROOT / 'knowledge/catalog/lectures'
    primary = [
        ('a596b3431b6f215ca6d00b62f7cc1c54fa2cca6621538e28e787fbb578eca455/source_unit-0002.md', 433, 463,
            'At a level, three bars minimum; timeframe independent.'),
        ('a596b3431b6f215ca6d00b62f7cc1c54fa2cca6621538e28e787fbb578eca455/source_unit-0002.md', 475, 509,
            'Tail sweep preserves compression if closes advance; three bars and more; adverse low and close break it.'),
        ('74100fbf616867553e112942c2a95cb0db033b9a5595952dbdaf90dbab4cbb2f/source_unit-0001.md', 17, 55,
            'A question about two versus three bars introduces clarification; compression can resume after a broken episode.'),
        ('74100fbf616867553e112942c2a95cb0db033b9a5595952dbdaf90dbab4cbb2f/source_unit-0001.md', 101, 163,
            'A different-color bar alone does not break compression. Both adverse extreme and adverse close are required. Restored compression is a new situation.'),
        ('d32963e49cbbf8f5d89a00da5388ac24e3c9b24cbafdee9eb7cb16acbadb1dea/source_unit-0002.md', 595, 623,
            'Two bars are called incomplete compression in a specific H1 LP/no-reaction/near-retest context; not a universal D1 vote rule.'),
        ('f84e580cd4fe67790f0f4e1ae0228d9a2629a5aeb7d10f475d8b03736384aadf/source_unit-0002.md', 153, 197,
            'Dynamic buyer, favorable lows, and joint low/close failure explain the structure.'),
    ]
    primary_contexts = []
    for name, start, end, interpretation in primary:
        path = source(lectures / name, 'primary_lecture_transcript', start, end)
        primary_contexts.append(dict(path=path, lines=[start,end], interpretation=interpretation))
    instruction = read(T / 'author_prerequisite_majority_compression_20261002.json')
    source(T / 'author_prerequisite_majority_compression_20261002.json', 'latest_explicit_author_pair_rule')
    source(ROOT / 'AGENTS.md', 'standing_project_instructions')
    source(ROOT / 'knowledge_bot/scenario_author_compression.py', 'implementation_under_review')
    source(ROOT / 'knowledge_bot/scenario_daily_prerequisite_ledger.py', 'caller_fixed_four_bar_observation')
    source(T / 'daily_author_atr_20261008/scenario215_followup.json', 'earlier_saved_diagnosis')
    image_d = T.parent / 'images/1D_215.jpg'
    image_h = T.parent / 'images/1H_215.jpg'
    source(image_d, 'original_author_D1_caption_and_bars')
    source(image_h, 'original_author_H1_caption_and_bars')
    index = read(T / 'author_correction_kb_alignment_20261007/context_index.json')
    source(T / 'author_correction_kb_alignment_20261007/context_index.json', 'all_history_correction_index')
    entry_records = read(T / 'author_correction_kb_alignment_20261007/entries/all_409_cases_correction_alignment.json')
    entry = next(r for r in entry_records if r['scenario_id']==215)
    source(T / 'author_correction_kb_alignment_20261007/entries/all_409_cases_correction_alignment.json', 'historical_409_case_correction_registry')
    d, h = row('market_daily_alignment.jsonl'), row('market_hourly_alignment.jsonl')
    anchor = row('anchor_reviews_market_154_409.jsonl')
    daily_path, hourly_path = [T.parent / match['cache_file'] for match in (d,h)]
    daily, hourly = [read(path)['bars'] for path in (daily_path,hourly_path)]
    source(daily_path, 'saved_exchange_D1_OHLC'); source(hourly_path, 'saved_exchange_H1_OHLC')
    d_by_x = {f['x']:(f,daily[d['offset']+f['slot']]) for f in d['fingerprint']['bars']}
    h_by_x = {f['x']:(f,hourly[h['offset']+f['slot']]) for f in h['fingerprint']['bars']}
    signal = d_by_x[503][1]
    signal_index = daily.index(signal)
    level = math.exp(h['price_axis_intercept']-h['price_axis_slope']*363.5)
    daily_level = math.exp(d['price_axis_intercept']-d['price_axis_slope']*302.5)
    diagnostic = []
    for window in (2,3,4):
        r = analyze_author_compression(daily,level,decision_index=signal_index,observation_window=window)
        diagnostic.append(dict(window=window, source_bars=daily[signal_index-window+1:signal_index+1],
            long_status=r['sides']['long']['status'], pairs=r['sides']['long']['pairs'],
            diagnostic_only_no_new_vote=True))
    earlier = analyze_author_compression(daily,level,decision_index=signal_index-2,observation_window=3)
    pixels = []
    for x in (419,436,453,470,486,503):
        f,b=d_by_x[x]
        pixels.append(dict(x=x,source_date=b['open_time'],OHLC={k:b[k] for k in ('open','high','low','close')},
            observed_stroke_edge_y=dict(high=-f['high'],low=-f['low']),
            calibrated_center_y={k:(d['price_axis_intercept']-math.log(b[k]))/d['price_axis_slope'] for k in ('open','high','low','close')}))
    report = dict(schema='scenario215_source_led_compression_review_v1',
        scope='Read-only original images, saved exchange alignment, current four-bar convention and primary compression definitions. No runtime, level, label, model or old report changed.',
        sources=sources, primary_contexts=primary_contexts,
        author_rule=dict(source_kind='verbatim_user_correction_20261002',
            text=instruction['author_text_verbatim'],mirror=instruction['mirror_confirmation_verbatim'],
            four_bars_scope='Explicitly describes scenario260; does not establish a universal four-bar minimum.',
            pair_semantics='LONG: higher low OR lower low plus higher close. SHORT: mirror. No new equality rule or allowed number of failures introduced.'),
        individual_215_correction=dict(status=entry['author_correction_status'],
            correction_group_ids=entry['author_entry_group_ids'],
            source_scope='All-409 correction registry / historical index, not only recent cases.',
            original_caption_is_not_new_confirmation=True),
        original_images=dict(D1=dict(caption='21 апреля 2025 aave; 1) закрытие возле уровня; 2) поджатие снизу',
            arrow_x=503,blue_level_y=302.5,bar_date=signal['open_time'],
            visual_reading='The red bar x486 extends lower and closes lower than preceding green x470; the green x503 recovers. Original image itself shows the failing pair.'),
            H1=dict(caption='ТВХ: после того как бар полностью закрепится над уровнем; закрытие дневки',
            daily_close_arrow_x=425,TVX_arrow_x=516,blue_level_y=363.5,
            visual_reading='Marked x516 is fully above blue line; later x547 is a different full bar after intervening return/chop.')),
        exchange_alignment=dict(market='Bybit linear AAVEUSDT', source_feed_on_original_crop_explicit=False,
            source_feed_identity_limit='Geometry match supports these dates; the cropped author picture does not independently certify the exchange feed.',
            D1=dict(matched_stems=d['matched_stems'],color_agreement=d['color_agreement'],median_range_error=d['median_range_error'],price_axis_scale=d['price_axis_scale']),
            H1=dict(matched_stems=h['matched_stems'],color_agreement=h['color_agreement'],median_range_error=h['median_range_error'],price_axis_scale=h['price_axis_scale']),
            local_D1_image_to_OHLC=pixels,
            level_calibration=dict(working_H1_level=level,D1_blue_level=daily_level,difference=daily_level-level,
                discrepancy_percent=(daily_level/level-1)*100,
                April21_high=signal['high'],high_calibrated_center_y=pixels[-1]['calibrated_center_y']['high'],
                high_colored_edge_y=305,blue_colored_edge_rows=[302,303],
                one_clear_pixel_between_strokes_explains_visual_gap=True,
                D1_close=signal['close'],author_prior_D1_ATR=6.622,
                half_ATR_price_limit=signal['close']+.5*6.622,
                required_level_reduction_to_reach_half_ATR=level-(signal['close']+.5*6.622),
                conclusion='Independent D1/H1 log fits agree closely. No evidence supports moving the level down by about0.541 to manufacture the near-close vote.'),
            H1_anchor_bars=[dict(x=x,pixel=h_by_x[x][0],bar=h_by_x[x][1]) for x in (425,505,516,527,537,547)],
            anchor_review=anchor,
            original_TVX_closed_H1_time='2025-04-22T09:00:00Z',
            old_runtime_later_entry_time='2025-04-22T12:00:00Z',
            exact_TVX_author_reconfirmation=False),
        compression_window_diagnostics=diagnostic,
        earlier_episode=dict(bar_dates=[b['open_time'] for b in daily[signal_index-4:signal_index-1]],
            status=earlier['sides']['long']['status'],
            interpretation='April17–19 satisfies three-bar LONG geometry; April20 breaks it by lower low and lower close. April20–21 supplies only one renewed pair.'),
        conclusions=[
            dict(classification='KB_supported',text='Three-bar compression near a level is explicitly described; a hard universal four-bar minimum is not supported.'),
            dict(classification='not_established',text='A universal two-bar confirmed D1 vote is not established. The found two-bar example is explicitly incomplete and has separate LP/no-reaction/near-retest context.'),
            dict(classification='implementation_matches_latest_author_pair_rule',text='For215, both three- and four-bar terminal windows fail on April19→20; only a two-bar window passes. This is not resolved by changing4to3.'),
            dict(classification='alignment_supported_with_feed_limit',text='Date/color/local price geometry corroborate saved market alignment; lower low/lower close are visible in the source itself. No demonstrated alignment error repairs the pair.'),
            dict(classification='author_clarification_needed_for_215_specific_interpretation',text='The original caption still says compression, while current clarified pair logic shows a broken episode followed by only one renewed pair. Ask which bars the author intends; do not silently count an incomplete pair or skip April20.'),
        ],
        suggested_root_question='В №215 бар20апреля имеет и минимум, и закрытие ниже19апреля — по вашему правилу он прерывает поджатие. После него до закрытия21апреля остаются два бара. Какие бары вы здесь считаете поджатием: новую пару20–21апреля или другую последовательность?',
        no_changes=['No generic two-bar vote introduced','No failed pair skipped','No level adjusted','No prior ATR restored','No12:00entry treated as an author-approved target'],
        script_sha256=digest(Path(__file__)))
    (OUT/'source_review215.json').write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(json.dumps(dict(sources=len(sources),windows=[(r['window'],r['long_status']) for r in diagnostic],
        D1_level=daily_level,H1_level=level,report_sha256=digest(OUT/'source_review215.json')),ensure_ascii=False))


if __name__=='__main__':main()
