"""Exhaustive M1 checks in selected hours; future-bar poison checks."""
from pathlib import Path
from bisect import bisect_right
import json
import time
import scan_current as m

def main():
    proofs=[]
    for symbol in m.SYMBOLS:
        data,model,sources=m.load_sources(symbol)
        samples=[]
        path=m.STAGE/'signals'/f'{symbol}.json'
        if path.exists():
            samples=[(s['permission_ms'],s['level'],s['observed_at_ms']//m.HOUR*m.HOUR)
                for s in json.loads(path.read_text('utf8'))['signals'][:2]]
        for permission in (m.START,m.START+14*m.DAY):
            levels=json.loads((m.STAGE/'levels'/f'{symbol}_{permission}.json').read_text('utf8'))['levels']
            valid=[x['price'] for x in levels if x['kb_status']=='pass']
            if valid:samples.append((permission,valid[0],permission+2*m.HOUR))
        minute={b['open_time_ms']:b['open'] for b in data['1m']}
        for number,(permission,level,cutoff) in enumerate(samples):
            d=[b for b in data['1d'] if b['close_time_ms']<=cutoff]
            h=[b for b in data['1h'] if b['close_time_ms']<=cutoff]
            ledger=m.build_daily_prerequisite_ledger(d,level,cutoff,permission-m.DAY,
                market_symbol=symbol,market_category='linear',daily_scale_method=m.AUTHOR_DAILY_SCALE)
            assessment=m.count_prerequisites(ledger['facts'],permission)
            features,snapshot=m.build_inputs(d,h,level,cutoff,permission-m.DAY)
            atr=m.closed_hourly_atr(h,cutoff)['value']
            negatives=set(); skipped=0; public_count=0
            for at in range(cutoff,cutoff+m.HOUR,m.MINUTE):
                event=dict(price=minute[at],previous_price=minute[at-m.MINUTE],observed_at_ms=at)
                key=m.quote_predicates(level,atr,cutoff,event)
                actual=m.execute_cached(d,h,level,cutoff,permission-m.DAY,model,features,snapshot,ledger,assessment,event)
                if key in negatives:
                    assert not actual['execution_signal'],(symbol,at,'missed_signal')
                    skipped+=1
                if not actual['execution_signal']:negatives.add(key)
                if number==0 or at in (cutoff,cutoff+59*m.MINUTE):
                    public=m.predict_active_scenario(d,h,level,cutoff,permission-m.DAY,
                        price_event=event,market_symbol=symbol,market_category='linear')
                    public.pop('active_model')
                    assert public==actual,(symbol,at,[k for k in public if public[k]!=actual.get(k)])
                    public_count+=1
            # Closed contexts must ignore a deliberately extreme unclosed next bar.
            event=dict(price=minute[cutoff],previous_price=minute[cutoff-m.MINUTE],observed_at_ms=cutoff)
            expected=m.predict_active_scenario(d,h,level,cutoff,permission-m.DAY,
                price_event=event,market_symbol=symbol,market_category='linear')
            future_h={**h[-1],'open_time_ms':cutoff,'close_time_ms':cutoff+m.HOUR,
                'open':level,'close':level,'high':level*100,'low':level/100}
            d_open=cutoff//m.DAY*m.DAY
            future_d={**d[-1],'open_time_ms':d_open,'close_time_ms':d_open+m.DAY,
                'open':level,'close':level,'high':level*100,'low':level/100}
            poisoned=m.predict_active_scenario(d+[future_d],h+[future_h],level,cutoff,permission-m.DAY,
                price_event=event,market_symbol=symbol,market_category='linear')
            assert poisoned==expected,(symbol,cutoff,'future_changed_output')
            proofs.append(dict(symbol=symbol,permission_ms=permission,level=level,cutoff_ms=cutoff,
                all_60_minutes_evaluated=True,cache_skips_verified=skipped,public_parity_quotes=public_count,
                future_unclosed_D1_H1_poison_unchanged=True))
            print(json.dumps(proofs[-1]),flush=True)
    m.write(m.STAGE/'quote_verification.json',dict(checks=proofs,all_pass=True,
        total_minute_evaluations=60*len(proofs),total_public_parity_quotes=sum(x['public_parity_quotes'] for x in proofs)))

if __name__=='__main__':main()
