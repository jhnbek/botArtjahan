"""Rebuild the author's chart view for the five saved BTC D1 research frames."""
from pathlib import Path
import hashlib
import json
from review_boundaries import reviewed_boundaries

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in T.parents if (p / 'knowledge_bot').is_dir())
MARKET = dict(exchange='bybit', market='linear', symbol='BTCUSDT', interval='1d')


def read(path):
    return json.loads(path.read_bytes())


def bound(path, digest):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f'Changed evidence {path.name}')
    return json.loads(data)


def main():
    previous = read(T/'catalog_neighbor_contrasts_20261130/frames.json')
    prefs = read(OUT/'source_preferences_v49.json')
    alias = prefs['author_same_level_representatives'][-1]
    observed = alias['observed']
    source = observed['market_source']
    bars = bound(ROOT/source['path'],source['sha256'])['bars']
    answer = prefs['sources'][alias['source_id']]
    assert bound(ROOT/answer['path'],answer['sha256'])['quote'] == answer['quote']
    seed = bars[int(source['json_pointer'].rsplit('/',1)[1])]
    assert seed['open_time_ms']==observed['open_time_ms'] and seed[observed['wick']]==observed['price']
    channel_ref = read(OUT/'author_reply.json')['channel_source']
    channels = bound(ROOT/channel_ref['path'],channel_ref['sha256'])['channels']
    channel = next(c for c in channels if c['id']==alias['boundary'].split('.')[0])
    assert channel['lower']==alias['canonical_price']
    prior = read(T/'author_86113_neighbor_20261130/reviewed_selection.json')
    local = prior['excluded_from_working'][0]
    lower = channel['lower']
    upper = prior['preferred_working_reference']['observed_group_price']
    spacing = prefs['author_asset_spacing_rules'][0]
    assert spacing['comparison']=='strictly_less_than' and spacing['threshold_ATR']==1.0
    frames = {}
    for day, history in previous['frames'].items():
        def evidence(field):
            name = history[field]
            return bound(ROOT/name,previous['sources'][name])
        snapshot = evidence('catalog_source')
        native = evidence('working_audit_source')
        audit = native if isinstance(native,list) else native['selection_audit']
        kept = {r['price']:r for r in audit if r['decision']=='kept'}
        assert list(kept)==history['native_working']
        catalog = {r['price']:r['certificate'] for r in snapshot['formation_catalog']['proved_formation_records']}
        rows = []
        omitted = []
        for price in history['experimental_working']:
            row = kept.get(price)
            if row is None:
                certificate = catalog[price]
                assert certificate['known_at_ms'] <= history['as_of_ms']
                ep = certificate['technical_price_endpoint']
                row = dict(price=price, bsu_index=ep['index'], bsu_time=ep['time'])
            if (row['price'],row['bsu_time'])==(local['price'],local['origin']):
                omitted.append(dict(price=local['price'],role=local['role'],source=local['author_source']))
            else:
                rows.append(row)
        levels = reviewed_boundaries(rows,prefs['author_same_level_representatives'],MARKET,
                                    bars=bars,cutoff_ms=history['as_of_ms'])
        known_upper = upper in kept or upper in catalog and catalog[upper]['known_at_ms']<=history['as_of_ms']
        gap = abs(lower-upper)
        available = {r['display_price'] for r in levels}
        ratio = gap/history['atr']
        needs_choice = known_upper and lower in available and gap < history['atr']
        frames[day] = dict(as_of_ms=history['as_of_ms'],earlier_experiment=history['experimental_working'],
            reviewed_chart_levels=levels,previously_excluded_local=omitted,
            historical_channel_bounds=[channel['lower'],channel['upper']],
            reviewed_working_in_channel=(None if needs_choice else
                [price for price in (lower,upper) if price in available]),
            market_upper_reference=upper,upper_observed_by_cutoff=known_upper,
            ATR=history['atr'],gap_points=gap,gap_ATR=ratio,
            working_comparison_needed=needs_choice,
            winner_between_distinct_boundaries=None)
    dec=frames['2025-12-25']
    native_row=next(r for r in dec['reviewed_chart_levels'] if r['display_price']==lower)
    assert native_row['observations']==[dict(observed_price=82055.6,observed_bar='2025-02-26T00:00:00+00:00',author_alias=alias['id'])]
    assert dec['working_comparison_needed'] and dec['previously_excluded_local'][0]['price']==86113.6
    assert not frames['2025-12-17']['upper_observed_by_cutoff'] and frames['2025-12-18']['upper_observed_by_cutoff']
    jan=frames['2026-01-14']
    assert {lower,upper} <= {r['display_price'] for r in jan['reviewed_chart_levels']} and not jan['working_comparison_needed']
    sep=frames['2026-09-23']
    assert [r['display_price'] for r in sep['reviewed_chart_levels']]==sep['earlier_experiment'] and len(sep['reviewed_chart_levels'])==19
    # Both native quotes may coexist. Keep provenance, show one author price.
    def view(rows, market=MARKET):
        return reviewed_boundaries(rows,[alias],market,bars=bars,cutoff_ms=sep['as_of_ms'])
    def row(i,price):
        return dict(price=price,bsu_index=i,bsu_time=bars[i]['open_time'])
    duplicate = view([row(127,82055.6),row(560,81787)])
    assert len(duplicate)==1 and len(duplicate[0]['observations'])==2
    assert view([row(127,82055.6)],dict(MARKET,symbol='ETHUSDT'))[0]['display_price']==82055.6
    assert view([row(127,82055.5)])[0]['display_price']==82055.5
    assert view([row(128,82055.6)])[0]['display_price']==82055.6
    (OUT/'reviewed_frames.json').write_text(json.dumps(dict(scope='retrospective_author_chart_view',frames=frames),
                                          ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('Verified author chart on five frames, exact identity, deduplication and spacing.')


if __name__=='__main__':
    main()
