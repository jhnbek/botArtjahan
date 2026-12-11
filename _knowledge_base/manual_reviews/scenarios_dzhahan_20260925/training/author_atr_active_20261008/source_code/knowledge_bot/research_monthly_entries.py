"""Causal continuous-history research adapter for the current entry candidate.

Level discovery and minute-open sampling are explicit experiment conventions.
This is not a claim that the complete author's strategy has been identified.
"""
from __future__ import annotations

import argparse
from bisect import bisect_right
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / '_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training/portfolio_aug_sep_2026'
START, END = 1785542400000, 1790812800000
DAY, HOUR, MINUTE = 86400000, 3600000, 60000
SYMBOLS = ('BTCUSDT', 'ETHUSDT', 'SOLUSDT', 'BNBUSDT', 'XRPUSDT')


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n', encoding='utf-8')
    temporary.replace(path)


def load_bars(symbol, interval):
    path = OUT / 'data' / f'{symbol}_{interval}.json'
    data = json.loads(path.read_text(encoding='utf-8'))
    if data['symbol'] != symbol or data['interval'] != interval or data['category'] != 'linear':
        raise ValueError('history_identity_mismatch')
    if not data['coverage_complete'] or data['exchange_snapshot_ms'] < END:
        raise ValueError('incomplete_requested_history')
    bars = data['bars']
    duration = {'1d': DAY, '1h': HOUR, '1m': MINUTE}[interval]
    for i, b in enumerate(bars):
        if b['close_time_ms'] != b['open_time_ms']+duration or (i and b['open_time_ms'] != bars[i-1]['close_time_ms']):
            raise ValueError('non_contiguous_history')
        if b['low'] > min(b['open'], b['close']) or b['high'] < max(b['open'], b['close']) or b['low'] <= 0:
            raise ValueError('invalid_history_geometry')
    if bars[-1]['close_time_ms'] != END:
        raise ValueError('requested_period_end_not_observed')
    return bars


def discover_day(job):
    symbol, permission, source_sha = job
    # Legacy discovery modules use local absolute imports.
    sys.path.insert(0, str(ROOT / 'knowledge_bot'))
    from level_discovery import discover_levels, DiscoveryParams
    from scn002_strict_kb_backtest import Bar
    raw = load_bars(symbol, '1d')
    # Discover before the signal daily candle opens. Neither that candle nor
    # the subsequent trading day may manufacture its own reference level.
    cutoff = permission-DAY
    bars = [Bar(b['open_time_ms'], b['open'], b['high'], b['low'], b['close'], b['volume'])
            for b in raw if b['close_time_ms'] <= cutoff]
    levels = discover_levels(bars, DiscoveryParams(), as_of_ms=cutoff, interval='1d')
    result = dict(symbol=symbol, permission_ms=permission, level_information_cutoff_ms=cutoff,
                  source_sha256=source_sha, daily_history_sha256=digest(OUT/'data'/f'{symbol}_1d.json'),
                  closed_daily_count=len(bars), levels=[asdict(x) for x in levels],
                  manual_review_levels_traded=False, uses_historical_manual_exclusions=False)
    write(OUT/'levels'/f'{symbol}_{permission}.json', result)
    return symbol, permission, len(levels), sum(x.kb_status == 'pass' for x in levels)


def discover_all(workers=3):
    names = ('level_discovery.py', 'level_structure.py', 'level_history.py', 'level_origin_context.py',
             'level_evidence_strength.py', 'detector_prototype.py', 'research_monthly_entries.py')
    hashes = {name:digest(ROOT/'knowledge_bot'/name) for name in names}
    source_sha = hashlib.sha256(json.dumps(hashes, sort_keys=True).encode()).hexdigest()
    jobs=[]
    for symbol in SYMBOLS:
        source=digest(OUT/'data'/f'{symbol}_1d.json')
        for permission in range(START, END, DAY):
            path=OUT/'levels'/f'{symbol}_{permission}.json'
            old=json.loads(path.read_text(encoding='utf-8')) if path.exists() else {}
            if old.get('source_sha256')==source_sha and old.get('daily_history_sha256')==source:
                continue
            jobs.append((symbol,permission,source_sha))
    write(OUT/'level_run_sources.json',dict(code_sha256=hashes,source_sha256=source_sha,jobs=len(jobs)))
    with ProcessPoolExecutor(max_workers=workers) as pool:
        futures=[pool.submit(discover_day,j) for j in jobs]
        for n,future in enumerate(as_completed(futures),1):
            print(json.dumps(dict(completed=n,total=len(jobs),result=future.result())),flush=True)


def candidate_quote(base, snapshot, price, previous):
    """Conservative prefilter only; the actual API must confirm any candidate."""
    if base['execution_signal']:
        return True
    rule = base.get('execution_condition') or {}
    side=base['predicted_direction']; sign=1 if side=='long' else -1
    if base['selected_setup'] in ('daily_false_breakout','daily_breakout_continuation'):
        if rule.get('status')=='wait_full_H1_after_prior_ATR_and_chop':
            return False
        zone=rule.get('entry_zone')
        if zone and rule.get('status') != 'near_D1_full_H1_or_one_ATR':
            return zone['lower'] <= price <= zone['upper']
        target=rule.get('one_atr_price')
        return target is not None and sign*(price-target)>=0
    if base['selected_setup']=='full_bar_confirmation':
        zone=rule.get('entry_zone')
        # Compare the same price bounds as the execution API. Converting back
        # to a percentage can round an exact endpoint outside the closed band.
        return zone is None or zone['lower'] <= price <= zone['upper']
    if base['selected_setup'] in ('post_chop_retouch','breakout_after_half_ATR_body','short_approach_first_breakout'):
        return sign*(previous-snapshot['level'])<0 <= sign*(price-snapshot['level'])
    return False


def scan_symbol(symbol):
    from .unified_setup_pipeline import build_inputs
    from .scenario_entry_execution import execution_from_inputs, consume_once
    from .scenario_prior_atr_chop import apply_prior_atr_chop
    daily, hourly, minutes=(load_bars(symbol,i) for i in ('1d','1h','1m'))
    model=json.loads((OUT.parent/'unified_setup_candidate/model.json').read_text(encoding='utf-8'))
    hcloses=[b['close_time_ms'] for b in hourly]
    dcloses=[b['close_time_ms'] for b in daily]
    minute_map={b['open_time_ms']:b for b in minutes}
    emissions=[]; audit=[]; assessed=0
    for permission in range(START,END,DAY):
        level_path=OUT/'levels'/f'{symbol}_{permission}.json'
        discovered=json.loads(level_path.read_text(encoding='utf-8'))
        levels=[x for x in discovered['levels'] if x['kb_status']=='pass']
        d=daily[:bisect_right(dcloses,permission)]
        for lv in levels:
            level=lv['price']; memory=None
            for cutoff in range(permission,permission+DAY,HOUR):
                # Keep the same full July-onward prefix for approach memory.
                h=hourly[:bisect_right(hcloses,cutoff)]
                features,snapshot=build_inputs(d,h,level,cutoff,permission-DAY)
                base=execution_from_inputs(d,h,level,cutoff,permission-DAY,model,features,snapshot)
                base=apply_prior_atr_chop(base,h,level,cutoff,permission-DAY)
                assessed+=1
                previous=minute_map.get(cutoff-MINUTE,{}).get('open',h[-1]['close'])
                for at in range(cutoff,cutoff+HOUR,MINUTE):
                    price=minute_map[at]['open']
                    if candidate_quote(base,snapshot,price,previous):
                        event=dict(price=price,previous_price=previous,observed_at_ms=at)
                        result=execution_from_inputs(d,h,level,cutoff,permission-DAY,model,features,snapshot,price_event=event)
                        result=apply_prior_atr_chop(result,h,level,cutoff,permission-DAY)
                        final,memory=consume_once(result,memory)
                        if final['execution_signal']:
                            emissions.append(dict(symbol=symbol,observed_at_ms=at,entry=price,
                                direction=final['action'],level=level,setup=final['selected_setup'],
                                permission_ms=permission,signal_id=f'{symbol}:{final["setup_cycle"]}',
                                condition=final['execution_condition'],
                                source_refs=[str(level_path.relative_to(ROOT)),
                                             'knowledge_bot/scenario_entry_execution.py',
                                             'knowledge_bot/scenario_prior_atr_chop.py'],
                                level_information_cutoff_ms=discovered['level_information_cutoff_ms']))
                            break
                    previous=price
                if memory and memory['emitted_cycles']:
                    break
        audit.append(dict(permission_ms=permission,working_levels=len(levels),all_levels=len(discovered['levels'])))
        print(json.dumps(dict(symbol=symbol,permission_ms=permission,signals=len(emissions),assessed=assessed)),flush=True)
    write(OUT/'signals'/f'{symbol}.json',dict(symbol=symbol,signals=emissions,day_audit=audit,
          hourly_states=assessed,minute_open_sampling=True,minute_extremes_used_for_entry=False,
          stops_attached=False,complete_strategy_claimed=False))
    return emissions


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase',choices=('levels','signals'))
    parser.add_argument('--workers',type=int,default=3)
    parser.add_argument('--symbol',choices=SYMBOLS)
    args=parser.parse_args()
    if args.phase=='levels': discover_all(args.workers)
    else:
        for symbol in ([args.symbol] if args.symbol else SYMBOLS): scan_symbol(symbol)


if __name__=='__main__': main()
