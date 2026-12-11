"""Tick sizes for historical sensitivity tests. Metadata retrieval is public and read-only."""
import argparse
import json
from datetime import datetime, timezone
from decimal import Decimal
from urllib.parse import urlencode
from urllib.request import urlopen
from levels import HERE, OLD, TRAINING, digest, read, save

FILES = (TRAINING/'automatic_reaction_context_20261008/retry_data/instruments.json',
         TRAINING/'portfolio_aug_sep_2026/data/instruments.json')


def main(fetch):
    markets = {j['symbol'] for f in (OLD/'combined_plan.json', HERE/'plan.json') for j in read(f)['jobs']}
    specs = {}
    for f in FILES:
        for symbol, v in read(f)['instruments'].items():
            if symbol not in markets:
                continue
            tick=v['priceFilter']['tickSize']
            prior=specs.get(symbol)
            if prior is not None:
                assert Decimal(prior['tick'])==Decimal(tick)
            specs[symbol]=dict(tick=tick, symbol=symbol, source=f.relative_to(TRAINING).as_posix(), sha256=digest(f))
    remote = HERE/'public_linear_instrument_filters.json'
    if not remote.exists() and fetch:
        # Public GET. Persist just required fields and cursor provenance for this study.
        remaining=markets-specs.keys()
        cursor=''
        pages=[]
        found={}
        while remaining:
            args={'category':'linear','limit':1000}
            if cursor:args['cursor']=cursor
            url='https://api.bybit.com/v5/market/instruments-info?'+urlencode(args)
            with urlopen(url,timeout=20) as r:
                page=json.load(r)
            assert page['retCode']==0 and page['result']['category']=='linear'
            for raw in page['result']['list']:
                s=raw['symbol']
                if s in remaining and raw['contractType']=='LinearPerpetual' and raw['quoteCoin']=='USDT':
                    assert Decimal(raw['priceFilter']['tickSize'])>0
                    found[s]=dict(symbol=s, tick=raw['priceFilter']['tickSize'], status=raw['status'],
                                  launch_time_ms=int(raw['launchTime']))
                    remaining.remove(s)
            pages.append(dict(url=url,exchange_time_ms=page['time'],items=len(page['result']['list'])))
            next_cursor=page['result'].get('nextPageCursor')
            if not next_cursor:break
            assert next_cursor!=cursor
            cursor=next_cursor
        save(remote,dict(retrieved_utc=datetime.now(timezone.utc).isoformat(),records=found,
                         pages=pages,unavailable=sorted(remaining)))
    if remote.exists():
        for symbol, raw in read(remote)['records'].items():
            specs[symbol]=dict(**raw, source=remote.name, sha256=digest(remote))
    save(HERE/'level_tick_sources.json',dict(markets=sorted(markets),instruments=specs,
         unavailable=sorted(markets-specs.keys()),historical_metadata=False,
         use='Previously archived or currently retrieved public contract filters. Historical tick sizes '
             'are assumed equal to this observation. Do not infer missing exchange tick sizes from candle decimals.'))
    print('available',len(specs),'of',len(markets),'missing',sorted(markets-specs.keys()))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--fetch',action='store_true')
    main(p.parse_args().fetch)
