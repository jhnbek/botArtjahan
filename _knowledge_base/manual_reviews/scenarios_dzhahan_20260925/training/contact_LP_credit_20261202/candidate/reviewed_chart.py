"""Build the reviewed working chart from native decisions and dated author annotations."""
from datetime import datetime
import json
from pathlib import Path

PREFERENCES = Path(__file__).resolve().parents[1]/'source_preferences_v53.json'
DAY = 86400000


def reviewed_working_chart(records, as_of_ms, market, daily, *, preferences=None):
    if preferences is None:
        preferences=json.loads(PREFERENCES.read_bytes())
    records=list(records)
    automatic=[r['price'] for r in records if r['decision']=='kept']
    display=list(automatic)
    closed={b['open_time_ms']:b for b in daily if b['open_time_ms']+DAY<=as_of_ms}
    candidates={r['price']:r for r in records}
    applied=[]
    for pair in preferences.get('author_contextual_working_pairs',[]):
        if (pair.get('selection_scope')!='dated_visual_exception' or pair.get('as_of_ms')!=as_of_ms
                or any(pair.get(k)!=market.get(k) for k in ('exchange','market','symbol','interval'))):
            continue
        origins=pair['origins']
        prices=[m['price'] for m in origins]
        if len(prices)!=2 or len(set(prices))!=2 or prices!=pair['chart_prices_to_keep']:
            continue
        qualifying=[]
        for m in origins:
            row=candidates.get(m['price'])
            opening=int(datetime.fromisoformat(m['bar_open_utc']).timestamp()*1000)
            bar=closed.get(opening)
            if not row or not bar or m['wick'] not in ('high','low') or bar[m['wick']]!=m['price']:
                break
            if datetime.fromisoformat(row['bsu_time'])!=datetime.fromisoformat(m['bar_open_utc']):
                break
            if row['decision']!='kept' and not (
                    row['decision']=='rejected' and row.get('reasons')==['nearby_stronger_level_within_snapshot_author_ATR']
                    and row.get('stronger_price') in prices and row['stronger_price']!=m['price']
                    and row['stronger_price'] in automatic):
                break
            qualifying.append(row['price'])
        if qualifying!=prices:
            continue
        added=[price for price in prices if price not in display]
        display.extend(added)
        applied.append(dict(source=pair['author_source_id'],reason=pair['author_reason'],added=added,
                            prices=prices,strict_pairwise_training_eligible=False))
    return dict(automatic=automatic,reviewed=display,author_exceptions=applied,
                automatic_entries_authorized=False)


def discover_reviewed_daily_levels(daily, as_of_ms, market):
    """Public research entry point for an author-reviewed chart on a specified market."""
    from .snapshot import discover_author_daily_levels
    daily=list(daily)
    native=discover_author_daily_levels(daily,as_of_ms)
    chart=reviewed_working_chart(native['selection_audit'],as_of_ms,market,daily)
    return dict(native_snapshot=native,reviewed_working_chart=chart)

