"""Settle only VIRTUAL signals that already existed at the September level comparison."""
from argparse import ArgumentParser
from collections import Counter
from decimal import Decimal
from pathlib import Path

import virtual_entries as inputs
from btc_may_neighbor_capacity import main as simulate_accounts
from candidate_validation import HERE, digest, read
from december_selection import publish_record

PRICES = (0.6603, 0.6724)
MARKET = 'VIRTUALUSDT'
PREFIX = 'VIRTUAL_Sep28'
SOURCE = HERE / 'virtual_entries.json'


def settlement():
    inputs.set_inputs()
    original = read(SOURCE)
    at = inputs.stamp(original['cutoff'])
    history_end = inputs.stamp('2026-12-08')
    hours, hour_ref = inputs.data.history(MARKET, '1h', at, history_end)
    settled = []
    for row in original['signals']:
        if row['price'] not in PRICES:
            continue
        assert inputs.stamp(row['utc']) < at
        exits = {}
        for variant, previous in row['exits'].items():
            if previous['result'] != 'open':
                exits[variant] = previous
                continue
            assert inputs.stamp(previous['known_utc']) == at
            stop, target = (Decimal(str(previous[key])) for key in ('stop', 'target'))
            for bar in hours:
                hit = inputs.replay.barrier(bar, stop, target, row['direction'])
                if hit is None:
                    continue
                assert hit in ('stop', 'target'), 'Ambiguous H1 requires minute history'
                exits[variant] = dict(previous, result=hit, from_utc=inputs.utc(bar['open_time_ms']),
                    known_utc=inputs.utc(bar['close_time_ms']), sources=[*previous['sources'],hour_ref])
                break
            else:
                exits[variant] = dict(previous, known_utc=inputs.utc(history_end), sources=[*previous['sources'],hour_ref])
        settled.append({**row, 'exits':exits})
    counts = {str(price):{variant:Counter(r['exits'][variant]['result'] for r in settled if r['price']==price)
                          for variant in inputs.replay.STOP_VARIANTS} for price in PRICES}
    old = read(inputs.REVIEW / 'entry_results.json')
    ref = {r['signal']['utc']:r for r in old['signals'] if r['signal']['level']==0.6724 and r['signal']['observed_at_ms']<at}
    for row in settled:
        if row['price']==0.6724:
            for variant, outcome in row['exits'].items():
                reference = ref[row['utc']]['exits'][variant]
                assert (outcome['result'],outcome.get('known_utc'))==(reference['result'],reference.get('known_utc'))
    output = dict(level_decision_cutoff=original['cutoff'],first_scenario_permission=original['from_utc'],
                  original_counts={str(q):original['counts'][str(q)] for q in PRICES}, settled_counts=counts,
                  signals=settled, archive_until=inputs.utc(history_end),hour_source=hour_ref,
                  sources={SOURCE.name:digest(SOURCE),'entry_results.json':digest(inputs.REVIEW/'entry_results.json'),
                           Path(__file__).name:digest(Path(__file__))},
                  scope='Equal fixed-price permissions. Entry cohort frozen at the September 28 decision. Subsequent hours only settle previously open positions.')
    publish_record(HERE/'VIRTUAL_Sep28_closed_signal_outcomes.json',output)
    return output


def portfolio():
    final = settlement()
    start = inputs.stamp(final['first_scenario_permission'])
    end = max(inputs.stamp(row['known_utc']) for signal in final['signals'] for row in signal['exits'].values()
              if row.get('known_utc'))
    assert not any(outcome['result']=='open' for row in final['signals'] for outcome in row['exits'].values())
    minutes, ref = inputs.data.history(MARKET, '1m', start, end)
    hours, _ = inputs.data.history(MARKET, '1h', start, end)
    assert len(minutes)==60*len(hours) and all(bar['close_time_ms']<=end for bar in hours)
    for index, bar in enumerate(hours):
        block = minutes[60*index:60*(index+1)]
        assert (block[0]['open'],max(x['high'] for x in block),min(x['low'] for x in block),block[-1]['close'])==tuple(bar[k] for k in ('open','high','low','close'))
    proposals = []
    for row in final['signals']:
        at=inputs.stamp(row['utc'])
        assert minutes[(at-start)//inputs.MINUTE]['open']==row['entry']
        proposals.append(dict(signal=dict(level=row['price'],direction=row['direction'],entry=row['entry'],
            utc=row['utc'],observed_at_ms=at),exits=row['exits']))
    cutoff = inputs.stamp(final['level_decision_cutoff'])
    original = read(SOURCE)
    original_exits = {(r['price'],r['utc']):r['exits'] for r in original['signals']}
    past = [dict(signal=item['signal'], exits=original_exits[item['signal']['level'],item['signal']['utc']])
            for item in proposals]
    for name, until, signals, counts in (
            (PREFIX+'_at_decision', cutoff, past, final['original_counts']),
            (PREFIX, end, proposals, final['settled_counts'])):
        publish_record(HERE/(name+'_fixed_price_utility.json'), dict(
            market=MARKET, from_utc=inputs.utc(start),cutoff_exclusive=inputs.utc(until),
            last_scenario_permission_exclusive=final['level_decision_cutoff'],market_sources=[final['hour_source'],ref],
            target_R=3,counts=counts,signals=signals,
            source=digest(HERE/'VIRTUAL_Sep28_closed_signal_outcomes.json')))
        simulate_accounts(prefix=name)


if __name__ == '__main__':
    parser = ArgumentParser()
    parser.add_argument('--portfolio', action='store_true')
    if parser.parse_args().portfolio:
        portfolio()
    else:
        print(settlement()['settled_counts'])
