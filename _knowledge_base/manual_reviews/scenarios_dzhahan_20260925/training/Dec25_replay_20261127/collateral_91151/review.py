"""Read-only source bridge for the newly selected historical January 9 line."""
from pathlib import Path
import hashlib
import json
import re

OUT = Path(__file__).resolve().parent
STAGE = OUT.parent
T = STAGE.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
READS = {}


def read(path):
    READS[path.relative_to(ROOT).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return json.loads(path.read_text(encoding='utf-8-sig'))


def save(name, data):
    (OUT / name).write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main():
    jp = ROOT / '_knowledge_base/user_level_feedback.jsonl'
    READS[jp.relative_to(ROOT).as_posix()] = hashlib.sha256(jp.read_bytes()).hexdigest()
    journal = [json.loads(x) for x in jp.read_text(encoding='utf-8-sig').splitlines() if x.strip()]
    same = [(i + 1, x) for i, x in enumerate(journal) if x.get('bsu', {}).get('time', '').startswith('2025-01-09') and x.get('symbol') == 'BTCUSDT']
    assert len(same) == 1
    line, author = same[0]
    assert line == 57 and author['price'] == 91158.8 and author['action'] == 'hide_robot_level'
    old_levels = read(ROOT / '_knowledge_base/manual_reviews/inflection_algorithm_v2/before.json')
    old = next(x for x in old_levels if x['price'] == 91158.8)
    old_data = read(ROOT / '_knowledge_base/manual_reviews/inflection_algorithm_v2/candles_before.json')
    old_bars = old_data['bars']
    bars = read(STAGE / 'capture/closed_bars.json')
    inventory = read(T / 'level_group_coverage_20261123/source_inventory.json')
    source = next(x for x in inventory['records'] if x['id'] == 'LEVEL-J0057')
    registry = read(T / 'author_correction_kb_alignment_20261007/levels/correction_registry.json')
    correction = next(x for x in registry if x['id'] == 'LEVEL-J0057')
    prefs = read(T / 'author_Aug29_neighbor_20261127/source_preferences_v47.json')
    prefs_text = json.dumps(prefs, ensure_ascii=False)
    exact_prefs_hits = [x for x in ('91151', '91158.8', '2025-01-09', 'LEVEL-J0057') if x in prefs_text]
    for p in correction['primary_sources']:
        path = ROOT / p['path']
        READS[p['path']] = hashlib.sha256(path.read_bytes()).hexdigest()
    frame = {}
    rows = {}
    for name in ('baseline', 'trial'):
        audit = read(STAGE / 'selection' / name / 'selection_audit.json')
        row = next(x for x in audit if x['price'] == 91151.0 and x['bsu_index'] == 79)
        rows[name] = row
        frame[name] = {k: row[k] for k in ('price', 'bsu_index', 'bsu_time', 'decision', 'reasons', 'strength_score', 'native_admission_strength_score')}
        frame[name]['own_reactions'] = row['origin_evidence']['own_reactions']
        frame[name]['profile_currently_chopped'] = row['independent_strength']['profile']['currently_chopped']
    selected = read(STAGE / 'selection/trial/selector_selected_levels.json')
    current = next(x for x in selected if x['price'] == 91151)
    assert old['bsu'] == author['bsu']
    assert bars[79]['open_time_ms'] == 1736380800000 and bars[79]['low'] == 91151
    assert all(bars[79][k] == old_bars[79][k] for k in ('open_time_ms', 'open', 'high', 'low', 'close'))
    assert old_data['market'] == 'linear' and old_data['symbol'] == author['symbol'] and old_data['interval'] == author['interval']
    assert current['bsu_index'] == 79 and current['structure']['kind'] == 'L'
    assert rows['baseline']['origin_evidence'] == rows['trial']['origin_evidence']
    source_bridge = dict(
        author_group='LEVEL-J0057', journal_line=line, journal_record=author,
        old_algorithm_object=old, original_market_metadata={k: v for k, v in old_data.items() if not isinstance(v, list)},
        replay_origin=bars[79], same_market_date_index_side_and_exact_OHLC=True,
        old_price_is_not_exact_wick=True, old_minus_native_price=91158.8-91151,
        old_price_equals_mean_of_Jan9_and_Feb3_lows=(91151+91166.6)/2 == 91158.8,
        mean_formula_causal_provenance_proven=False,
        price_proximity_is_not_identity_basis=True,
        source_inventory_record=source,
        current_preferences_exact_hits=exact_prefs_hits,
        same_origin_journal_record_count=len(same),
        later_positive_supersession_found=False,
        original_chart_available_in_this_bounded_review=False,
        chart_is_regenerated_from_bound_OHLC_not_original_screenshot=True,
        native_basis_tags=current['basis_tags'], native_side=current['side'],
        native_touch_indices=current['touch_indices'],
        native_ordinary_contacts=rows['trial']['independent_strength']['touch_entry_evidence']['ordinary_contacts'],
        origin_role_rejection_applies_to_this_same_BSU=True,
        independent_later_mirror_group_blanket_rejection_proven=False,
        warning='The original review mode is inflection and rejects this January 9 origin for channel/no reaction. The new object is tagged mirror_level and carries the same rejected origin reaction. This proves a source-role conflict to resolve, not automatic rejection of every later independent group at this price.')
    save('source_bridge.json', source_bridge)
    save('baseline_trial.json', frame)
    save('primary_KB_context.json', dict(author_id='LEVEL-J0057', themes=correction['themes'], sources=correction['primary_sources'], interpretation=correction['interpretation'], boundaries=correction['interpretation_boundaries'], scope='Explanation of preserved author rationale only; does not independently label this bar.'))
    public_snapshot = read(STAGE / 'selection/trial/snapshot.json')
    public_match = [x for x in public_snapshot['levels'] if x['price'] == 91151 and x['bsu_index'] == 79]
    assert len(public_match) == 1 and public_snapshot['as_of_ms'] == 1766620800000
    current19 = read(T / 'author_Aug29_neighbor_20261127/validation_plan/final_current/selected_levels.json')
    assert len(current19) == 19
    current19_match = [x for x in current19 if x.get('bsu_time','').startswith('2025-01-09') and x.get('price') == 91151]
    from PIL import Image, ImageDraw, ImageFont
    image = Image.new('RGB',(1800,1100),'white')
    draw = ImageDraw.Draw(image)
    fontpath='C:/Windows/Fonts/arial.ttf'
    font=ImageFont.truetype(fontpath,18)
    small=ImageFont.truetype(fontpath,14)
    large=ImageFont.truetype(fontpath,24)
    draw.text((45,16),'Bybit linear BTCUSDT D1 — реальные OHLC-бары, UTC',font=large,fill='black')
    draw.text((45,49),'Слева: открытие; справа: закрытие. Срез 25 декабря 2025. Это не новая авторская оценка.',font=font,fill='black')
    plotted = []
    ranges = [('2024-12-25', '2025-02-07', 'Происхождение: минимум 9 января 2025', [79,104]), ('2025-11-12', '2025-12-24', 'Поздние касания до среза 25 декабря 2025', [391,403])]
    for panel, (lo, hi, title, marks) in enumerate(ranges):
        chosen = [(i,b) for i,b in enumerate(bars) if lo <= b['open_time'][:10] <= hi]
        left,right,top,bottom=100,1710,130+panel*485,515+panel*485
        ymin=min(min(b['low'] for _,b in chosen),88560.1)-1000
        ymax=max(max(b['high'] for _,b in chosen),94000)+1400
        X=lambda x:left+(x+.5)*(right-left)/len(chosen)
        Y=lambda y:bottom-(y-ymin)*(bottom-top)/(ymax-ymin)
        draw.text((left,top-33),title,font=large,fill='black')
        for price in range(int(ymin/2000)*2000,int(ymax)+1,2000):
            y=Y(price)
            if top<=y<=bottom:
                draw.line((left,y,right,y),fill='#dddddd',width=1)
                draw.text((20,y-8),str(price),font=small,fill='#555555')
        draw.rectangle((left,top,right,bottom),outline='#aaaaaa')
        for x,(idx,b) in enumerate(chosen):
            color = '#157a51' if b['close'] >= b['open'] else '#bb3b3b'
            xx=X(x)
            draw.line((xx,Y(b['low']),xx,Y(b['high'])),fill=color,width=2)
            draw.line((xx-7,Y(b['open']),xx,Y(b['open'])),fill=color,width=2)
            draw.line((xx,Y(b['close']),xx+7,Y(b['close'])),fill=color,width=2)
            if idx in marks:
                wick='high' if idx==403 else 'low'
                yy=Y(b[wick])
                draw.ellipse((xx-4,yy-4,xx+4,yy+4),fill='#142f66')
                draw.text((xx-45,yy+12 if wick=='low' else yy-45),f"{b['open_time'][5:10]}\n{wick}: {b[wick]:,.1f}",font=small,fill='#142f66')
            plotted.append(dict(index=idx,**b))
            if x%4==0:
                draw.text((xx-33,bottom+7),b['open_time'][5:10],font=small,fill='black')
        for x in range(left,right,18):draw.line((x,Y(91151),min(x+10,right),Y(91151)),fill='#235abd',width=2)
        for price in (88560.1,94000):
            draw.line((left,Y(price),right,Y(price)),fill='#999999',width=1)
            draw.text((right-100,Y(price)-18),f'{price:,.1f}',font=small,fill='#777777')
        draw.text((right-360,top+9),'91 151: точная линия 9 января',font=font,fill='#235abd')
        draw.text((right-360,top+34),'91 158,8 в журнале почти совпадает',font=small,fill='#a34a92')
    image.save(OUT/'BTC_91151_Jan9_bars.png')
    save('chart_bars.json',plotted)
    result=dict(schema='Dec25_91151_exact_origin_source_role_review_v1',
        bounded_review_complete=True, technical_source_checks_passed=True,
        all_input_checks_passed=True, passes_review=False, needs_quality_review=True,
        all_author_quality_checks_passed=False, full_Dec25_author_quality_pass=False,
        status='confirmed_same_origin_author_rejection_missing_role_resolution',
        original_author_group='LEVEL-J0057', original_price=91158.8, current_exact_wick=91151.0,
        date_UTC='2025-01-09', origin_wick='low', frames=frame,
        own_score_and_origin_evidence_unchanged=True,
        public_snapshot_same_origin_selected=True,
        current19_exact_same_origin_present=bool(current19_match),
        current19_read_only_checked_count=len(current19),
        current19_same_origin_details=[{k:x[k] for k in ('price','bsu_index','bsu_time','side')} for x in current19_match],
        source_role_conflict='Same author-rejected January 9 origin is newly selected as mirror after removal of unresolved_chop blocking. Its own origin reaction remains credited. This historical selection must not be called author-approved without source-role resolution.',
        reason_for_baseline_to_trial='baseline unresolved_chop; trial kept. Native score and own origin evidence equal; change is admission/chop policy, not stronger new reaction.',
        unknowns=['Independent later mirror-group admission must be separated from rejected original inflection origin.', 'Old averaged price derivation is arithmetically consistent but producer formula was not investigated.'],
        author_question_required_now=False,
        reason_no_repeat_question='An explicit preserved reason for this origin exists; first resolve the source-role bridge internally.',
        labels_from_91227_or_90597_transferred=False,
        candidate_or_runtime_modified=False, source_hashes=READS)
    save('report.json',result)
    manifest={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(OUT.iterdir()) if p.is_file() and p.name!='manifest.json'}
    save('manifest.json',manifest)
    print(json.dumps({'status':result['status'],'report_sha256':manifest['report.json'],'chart_sha256':manifest['BTC_91151_Jan9_bars.png']},ensure_ascii=False))


if __name__ == '__main__':
    main()
