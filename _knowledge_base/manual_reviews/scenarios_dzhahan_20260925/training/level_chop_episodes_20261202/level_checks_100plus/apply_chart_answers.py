"""Build dated author-reviewed views from the original charts and the answered journal."""
from collections import Counter
from hashlib import sha256
import json

from frames import HERE, STAGE, TRAINING, read, save
from knowledge_bot.scenario_market_match import price_at_y


def indexed_rows(path):
    rows = [json.loads(line) for line in path.read_text(encoding='utf-8-sig').splitlines()]
    index = {row['scenario_id']: row for row in rows}
    assert len(index) == len(rows)
    return index


def wld_view(answer):
    original = STAGE / 'ten_checks' / 'WLD_working_2024-10-30.json'
    view = read(original)
    assert view['as_of_utc'] == answer['cutoff_utc']
    nearby = answer['same_working_level_prices']
    preferred = answer['author_working_price']
    native, = (p for p in nearby if p != preferred)
    levels = view['reviewed_chart_levels']
    previous = [r['display_price'] for r in levels]
    line, = (r for r in levels if r['native_price'] == native)
    assert native == line['display_price'] and preferred not in previous
    line.update(display_price=preferred, same_working_level_prices=nearby, author_review='../questions.json#'+answer['id'])
    earlier, = (r for r in levels if r['native_price']==2.148)
    assert earlier['display_price']==2.145
    earlier['author_review'] = '../ten_checks/WLD_author.json'
    prices = [r['display_price'] for r in levels]
    assert len(set(prices)) == len(levels) == view['native_working_count']
    assert set(previous)^set(prices)=={native, preferred}
    view.update(review='../questions.json', previous_view='../ten_checks/'+original.name,
                verification='author_decision_check.json')
    save(HERE / original.name, view)
    trial, = (f for f in read(HERE/'coverage.json')['frames'] if f['frame']=='WLD')
    assert trial['cutoff'] == answer['cutoff_utc'][:10]
    by_method = {}
    for method, moves in trial['moves'].items():
        proposed = {m['native']:m['trial'] for m in moves}
        result = proposed.get(native, native)
        by_method[method] = dict(price=result, exact_author_price=result==preferred,
                                 same_author_area=result in nearby)
    return dict(native=native, preferred=preferred, same_working_level_prices=nearby,
                comparison=by_method, working_count=len(levels))


def blue_view(answer):
    collection = TRAINING.parent
    cases = indexed_rows(TRAINING/'market_v2/cases.jsonl')
    reviews = indexed_rows(collection/'visual_analysis/scenario_analysis.jsonl')
    excluded = read(TRAINING/'user_scope.json')['excluded_scenario_ids']
    assert set(cases) == set(reviews)-set(excluded)
    charts = []
    unpriced = []
    for timeframe, source in [('1D','daily'), ('1H','hourly')]:
        aligns = indexed_rows(TRAINING/f'market_{source}_alignment.jsonl')
        for sid, case in sorted(cases.items()):
            assert reviews[sid]['levels_source']=='user_blue_horizontal_lines'
            a = aligns[sid]
            fingerprint = a['fingerprint']
            filename = f'images/{timeframe}_{sid}.jpg'
            digest = sha256((collection/filename).read_bytes()).hexdigest()
            assert digest == fingerprint['source_sha256'] == case['source_images_sha256'][filename]
            assert digest == reviews[sid]['image_sha256'][filename]
            accepted = a['accepted']
            if accepted:
                assert a['symbol']==case['market_symbol'] and a['category']==case['market_category']
            else:
                unpriced.append(filename)
            ys = sorted(fingerprint['levels_y'])
            assert ys and len(ys)==len(set(ys))
            lines = [dict(y=y, role=answer['role'], price_estimate=price_at_y(a,y) if accepted else None)
                     for y in ys]
            charts.append(dict(scenario=sid, timeframe=timeframe, source=filename, image_sha256=digest,
                               market=case['market_symbol'], price_calibration=a['reason'], lines=lines))
    line_count = Counter()
    for c in charts:
        line_count[c['timeframe']] += len(c['lines'])
    view = dict(author_source='../questions.json#'+answer['id'],scope=answer['scope'],
                application='Existing blue horizontal line detections in the eligible original images. '
                            'A line is a working reference; a specific entry requires a separate setup.',
                allowed_scenarios=len(cases), excluded_scenarios=excluded, charts_checked=len(charts),
                line_occurrences=dict(line_count), charts_without_accepted_price_calibration=unpriced, charts=charts)
    save(HERE/'blue_working_levels.json', view)
    zec = {c['timeframe']:c['lines'] for c in charts if c['scenario']==answer['scenario']}
    assert len(zec['1D'])==4 and len(zec['1H'])==1
    daily = zec['1D'][-2]
    hourly, = zec['1H']
    assert daily['y']==226.5 and hourly['price_estimate']==cases[145]['level']
    closest = min(zec['1D'], key=lambda r:abs(r['price_estimate']-hourly['price_estimate']))
    assert closest==daily
    return dict(scenario=answer['scenario'],D1_second_from_bottom=daily,H1_trade_line=hourly,
                working_D1_lines=len(zec['1D']),working_H1_lines=len(zec['1H']),
                covered_charts=len(charts),line_occurrences=dict(line_count),
                occurrences_without_price=sum(l['price_estimate'] is None for c in charts for l in c['lines']))


if __name__=='__main__':
    answers = {q['id']:q for q in read(STAGE/'questions.json') if q['status']=='answered'}
    verification = dict(WLD=wld_view(answers['WLD_20241030_2460_vs_2457']),
                        scenario_charts=blue_view(answers['ZEC_145_local_or_working_D1']))
    save(HERE/'author_decision_check.json', verification)
    print(verification)
