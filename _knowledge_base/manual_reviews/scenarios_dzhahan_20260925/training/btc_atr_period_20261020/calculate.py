"""Historical BTC ATR averages; a calculation, not a spacing-rule change."""
import csv
from datetime import datetime, timezone
from decimal import Decimal
import hashlib
import json
from pathlib import Path
from statistics import mean
import sys

OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
sys.path.insert(0, str(ROOT))
from knowledge_bot.scenario_author_atr import closed_author_atr, SOURCE_PATH, SOURCE_SHA256

DAY = 86400000
RAW = OUT.parent/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def date(ms):
    return datetime.fromtimestamp(ms/1000, timezone.utc).date().isoformat()


def main():
    raw = json.loads(RAW.read_text(encoding='utf-8-sig'))
    bars = [dict(open_time_ms=b['open_time_ms'], close_time_ms=b['open_time_ms']+DAY,
                 **{k:b[k] for k in ['open','high','low','close']}) for b in raw['bars']]
    selected = [b for b in bars if '2025-10-11' <= date(b['open_time_ms']) <= '2025-11-02']
    assert len(selected) == 23
    assert all(b['open_time_ms']-a['open_time_ms'] == DAY for a,b in zip(selected,selected[1:]))
    assert sha(ROOT/SOURCE_PATH) == SOURCE_SHA256
    daily = []
    traces = []
    for bar in selected:
        current = closed_author_atr(bars, bar['close_time_ms'], interval_ms=DAY)
        prior = closed_author_atr(bars, bar['open_time_ms'], interval_ms=DAY)
        assert current['evaluated_bar_open_time_ms'] == bar['open_time_ms']
        assert all(t <= bar['open_time_ms'] for t in current['source_history_open_times_ms'])
        assert all(t < bar['open_time_ms'] for t in prior['source_history_open_times_ms'])
        move = float(Decimal(str(bar['close']))*Decimal('0.04'))
        daily.append(dict(date_UTC=date(bar['open_time_ms']), close_USD=bar['close'],
            ATR_at_close_USD=current['value'], ATR_at_open_USD=prior['value'],
            four_percent_of_close_USD=move,
            four_percent_in_ATR_at_close=move/current['value'],
            four_percent_in_ATR_at_open=move/prior['value']))
        traces.append(dict(date_UTC=date(bar['open_time_ms']), at_close=current, at_open=prior))
    summary = dict(days=len(daily), mean_close_USD=mean(r['close_USD'] for r in daily),
        mean_author_D1_ATR_at_close_USD=mean(r['ATR_at_close_USD'] for r in daily),
        mean_four_percent_of_close_USD=mean(r['four_percent_of_close_USD'] for r in daily),
        mean_daily_four_percent_in_ATR=mean(r['four_percent_in_ATR_at_close'] for r in daily),
        min_daily_four_percent_in_ATR=min(r['four_percent_in_ATR_at_close'] for r in daily),
        max_daily_four_percent_in_ATR=max(r['four_percent_in_ATR_at_close'] for r in daily),
        mean_prior_D1_ATR_at_open_USD=mean(r['ATR_at_open_USD'] for r in daily),
        mean_four_percent_close_in_prior_ATR=mean(r['four_percent_in_ATR_at_open'] for r in daily))
    summary['four_percent_mean_price_divided_by_mean_ATR'] = (
        summary['mean_four_percent_of_close_USD']/summary['mean_author_D1_ATR_at_close_USD'])
    report = dict(symbol='BTCUSDT', exchange='bybit', interval='1d',
        start_date_UTC='2025-10-11', end_date_UTC='2025-11-02', inclusive=True,
        primary_method='Arithmetic mean of author-script ATR evaluated after each D1 closes; movement base is that same daily closing price.',
        two_aggregations='Mean of daily 4%-to-ATR ratios and ratio of period means are reported separately.',
        comparison_at_open='Prior-closed ATR is included only to compare the previous answer convention; same-day close is retrospective, not a trading input at open.',
        source_timestamp_policy='Actual D1 close is UTC opening plus one day; saved source close_time_ms is not used.',
        ATR_uses_pre_period_warmup=True, summary=summary, daily=daily,
        spacing_rule_changed=False, active_BTC_spacing_minimum_percent=3.5,
        model_or_candidate_changed=False,
        source_hashes={p.relative_to(ROOT).as_posix():sha(p) for p in
                      [RAW,ROOT/SOURCE_PATH,ROOT/'knowledge_bot/scenario_author_atr.py',Path(__file__)]})
    (OUT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (OUT/'ATR_trace.json').write_text(json.dumps(traces,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    with (OUT/'daily.csv').open('w',encoding='utf-8-sig',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(daily[0]))
        writer.writeheader()
        writer.writerows(daily)
    print(json.dumps(summary,ensure_ascii=False,indent=2))


if __name__ == '__main__':
    main()
