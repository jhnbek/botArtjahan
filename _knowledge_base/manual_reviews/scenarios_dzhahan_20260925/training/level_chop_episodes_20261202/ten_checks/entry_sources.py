"""Cross-reference local BTC lines and the HYPE local marker with original scenario sources."""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
TRAINING = HERE.parent.parent
COLLECTION = TRAINING.parent
ROOT = next(p for p in HERE.parents if (p/'knowledge_bot').is_dir())
sys.path.insert(0,str(ROOT))
from knowledge_bot.scenario_market_match import price_at_y


def rows(path):
    with path.open(encoding='utf-8-sig') as stream:
        for line in stream:
            yield json.loads(line)


def audit():
    state = json.loads((TRAINING/'TRAINING_STATE.json').read_bytes())
    labels = TRAINING/state['latest_training_label_view']['path']
    cases = {r['scenario_id']:r for r in rows(TRAINING/'market_v2/cases.jsonl')}
    excluded = json.loads((TRAINING/'user_scope.json').read_bytes())['excluded_scenario_ids']
    assert set(cases).isdisjoint(excluded) and len(cases)==404
    btc = {i:c for i,c in cases.items() if c['market_symbol']=='BTCUSDT' and c['market_category']=='linear'}
    bounds = {i:set() for i in btc}
    for row in rows(labels):
        sid = row['scenario_id']
        if sid in btc:
            interval = row['snapshot']['sides']['long']['confirmation']['level_bounds']
            assert interval[0] <= btc[sid]['level'] <= interval[1]
            bounds[sid].add(tuple(interval))
    assert all(bounds.values())
    results = {}
    for price in (100688.,114710.):
        matches = [sid for sid, intervals in bounds.items() if any(lo<=price<=hi for lo,hi in intervals)]
        def distance(sid):
            return min(max(lo-price,price-hi,0.) for lo,hi in bounds[sid])
        nearest = min(btc,key=distance)
        results[str(int(price))] = dict(executable_line_matches=matches,nearest_scenario=nearest,
            nearest_calibrated_intervals=sorted(bounds[nearest]), gap_to_nearest_interval=distance(nearest))
    chart_lines = []
    for tf,name in [('1H','hourly'),('1D','daily')]:
        for alignment in rows(TRAINING/f'market_{name}_alignment.jsonl'):
            sid = alignment['scenario_id']
            if sid not in btc or not alignment.get('accepted') or alignment.get('symbol')!='BTCUSDT':
                continue
            image = COLLECTION/f'images/{tf}_{sid}.jpg'
            assert hashlib.sha256(image.read_bytes()).hexdigest()==alignment['fingerprint']['source_sha256']
            for y in alignment['fingerprint']['levels_y']:
                band = sorted(price_at_y(alignment,yy) for yy in (y-1,y+1))
                chart_lines.append(dict(scenario=sid,timeframe=tf,blue_y=y,one_pixel_band=band))
    for key,out in results.items():
        out['visible_chart_matches_within_one_pixel']=[r for r in chart_lines if
            r['one_pixel_band'][0]<=float(key)<=r['one_pixel_band'][1]]
    source = cases[97]
    h=next(r for r in rows(TRAINING/'market_hourly_alignment.jsonl') if r['scenario_id']==97)
    d=next(r for r in rows(TRAINING/'market_daily_alignment.jsonl') if r['scenario_id']==97)
    anchor=next(r for r in rows(COLLECTION/source['source_review_file']) if r['scenario_id']==97)
    for tf,r in [('1D',d),('1H',h)]:
        path=COLLECTION/f'images/{tf}_97.jpg'
        assert r['accepted'] and hashlib.sha256(path.read_bytes()).hexdigest()==r['fingerprint']['source_sha256']
    assert h['fingerprint']['levels_y']==[source['level_y']]
    # The dashed horizontal reference under the local arrow is read from the actual H1 chart.
    local_y=244
    h97=dict(market=source['market_symbol'],D1_date=datetime.fromtimestamp(
        source['signal_d1_open_time_ms']/1000,timezone.utc).date().isoformat(),
        original_D1='images/1D_97.jpg',original_H1='images/1H_97.jpg',source_image_sha256=source['source_images_sha256'],
        H1_local_reference_y=local_y,H1_local_estimated_price=price_at_y(h,local_y),
        H1_blue_trading_y=source['level_y'],trading_line=source['level'],source_anchor=anchor,
        label='short_after_full_bar_below_blue_line_or_one_H1_ATR',identified_as_D1_local_LP_entry=False)
    original_btc1 = {}
    for tf,name in [('1D','daily'),('1H','hourly')]:
        match=next(r for r in rows(TRAINING/f'market_{name}_alignment.jsonl') if r['scenario_id']==1)
        path=COLLECTION/f'images/{tf}_1.jpg'
        assert match['accepted'] and hashlib.sha256(path.read_bytes()).hexdigest()==match['fingerprint']['source_sha256']
        original_btc1[tf]=[dict(y=y,estimate=price_at_y(match,y),
            one_pixel_band=sorted(price_at_y(match,k) for k in (y-1,y+1))) for y in match['fingerprint']['levels_y']]
    report=dict(BTC1_original_blue_lines=original_btc1,eligible=len(cases),btc_cases=len(btc),btc_scenarios=sorted(btc),
        excluded_by_author=excluded,trading_bounds_source=state['latest_training_label_view']['path'],
        checked_blue_lines=len(chart_lines),local_lines=results,HYPE97=h97)
    (HERE/'entry_sources.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    print(len(btc),len(chart_lines),results,h97['H1_local_estimated_price'])


if __name__=='__main__':
    audit()
