"""Apply exact author-reviewed aliases to a research selection, preserving native origins."""
from datetime import datetime, timezone


def reviewed_boundaries(rows, aliases, market, *, bars, cutoff_ms):
    """Return one display price per reviewed boundary and keep its observed prices as provenance."""
    index = {}
    for label in aliases:
        if any(label[k] != market[k] for k in ('exchange', 'market', 'symbol', 'interval')):
            continue
        observed = label['observed']
        key = (observed['price'], observed['open_time_ms'], observed['wick'])
        if key in index and index[key]['canonical_price'] != label['canonical_price']:
            raise ValueError('Conflicting author prices for one observed bar')
        index[key] = label
    boundaries = {}
    for row in rows:
        bar = bars[row['bsu_index']]
        stamp = datetime.fromisoformat(row['bsu_time'])
        if stamp.tzinfo is None or int(stamp.astimezone(timezone.utc).timestamp()*1000) != bar['open_time_ms']:
            raise ValueError('Selection row and daily bar disagree')
        if bar['open_time_ms'] + 86_400_000 > cutoff_ms:
            raise ValueError('Origin has not closed')
        matches = [index[key] for wick in ('low','high')
                   if bar[wick] == row['price']
                   and (key := (row['price'],bar['open_time_ms'],wick)) in index]
        if len({item['canonical_price'] for item in matches}) > 1:
            raise ValueError('Ambiguous observed wick')
        label = next(iter(matches), None)
        price = label['canonical_price'] if label else row['price']
        origins = boundaries.setdefault(price, [])
        origins.append(dict(observed_price=row['price'], observed_bar=row['bsu_time'],
                            author_alias=label['id'] if label else None))
    return [dict(display_price=price, observations=origins) for price, origins in boundaries.items()]
