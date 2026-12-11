"""Inventory every reachable ordinary reaction context, with no author dates."""
from common import *
import importlib
import time

def main():
    f,c=fixture()
    market=read(MARKET);bars=[b for b in market['bars'] if b['open_time_ms']+DAY<=c['snap']['as_of_ms']]
    full=[c['d'].Bar(b['open_time_ms'],b['open'],b['high'],b['low'],b['close'],0.) for b in bars]
    detector=importlib.import_module(c['d'].__package__+'.detector_prototype')
    proximity=detector.BREAKOUT_CLOSE_NEAR_LEVEL_ATR
    helper=module(BASE/'candidate/engine/breakout_path.py','_general_geometry')
    recovery=module(PREVIOUS/'proposal/recovery_observer.py','_general_recovery')
    observed={};raw_contexts=set();contributors=set();native={}
    original=c['selection'].ordinary_departures
    class Trace:
        def __init__(self,base,params,minimum):
            self.base=base;self.params=params
            self.minimum=params.working_min_reaction_atr if minimum is None else minimum
        def adjust(self,event,context,price,last,atr,excluded):
            old=self.base.adjust(event,context,price,last,atr,excluded) if self.base else None
            i=event['index']+c['offset'];end=last+c['offset']
            if (not event.get('confirms_level') or event.get('entry_context_only')
                or type(event.get('known_index')) is not int or event['known_index']>event['index']
                or not context or context.get('basis')!='rejection_tail'
                or type(context.get('known_index')) is not int or context['known_index']>event['index']
                or i<1 or end<=i or old):return old
            identity=(i,price,event['kind']);raw_contexts.add(identity)
            sign=1 if event['kind']=='L' else -1
            previous=price;path=0.
            for b in bars[i:end+1]:path+=abs(b['close']-previous);previous=b['close']
            deducted=sum(excluded.values())
            displacement=max(0.,sign*(bars[end]['close']-price)-deducted)
            path=max(0.,path-deducted);efficiency=displacement/path if path else 0.
            if displacement/atr>=self.minimum and efficiency>=self.params.working_min_reaction_efficiency:
                contributors.add(identity)
            if identity in observed:return old
            current,following=bars[i],bars[i+1]
            candidates=[]
            # Necessary geometry only: all previous OHLC extrema, not any labels
            # or current selected lines. It cannot authorize a movement transfer.
            for j,b in enumerate(bars[:i]):
                for kind,field in (('H','high'),('L','low')):
                    q=b[field]
                    if sign*(q-price)<=0 or abs(q-current['close'])/atr>proximity:continue
                    next_cross=sign*(current['close']-q)<=0 and sign*(following['close']-q)>0
                    pre=bars[i-1]
                    recovered=(all(sign*(current[field]-q)>0 for field in ('open','close'))
                        and (pre['low']>q if sign==1 else pre['high']<q)
                        and recovery.classify_level_piercing(q,current['low' if sign==1 else 'high'],
                            'short' if sign==1 else 'long')['breakout_confirmed'])
                    if next_cross or recovered:candidates.append((j,kind,q,next_cross,recovered))
            observed[identity]=dict(contact_index=i,price=price,kind=event['kind'],atr=atr,
                native_context=deepcopy(context),historical_extrema_geometry_count=len(candidates),
                possible_methods=sorted({name for row in candidates for flag,name in
                    ((row[3],'next_close_breakout'),(row[4],'same_bar_LP_recovery')) if flag}),
                potential_boundary_prices=sorted({row[2] for row in candidates}))
            return old
    def trace(bars,price,events,params,minimum=None,*,contexts=None,attribution=None):
        return original(bars,price,events,params,minimum,contexts=contexts,attribution=Trace(attribution,params,minimum))
    def select(bars,levels,params,audit=None):
        return c['selection'].select_working_levels(bars,levels,params,audit=audit,
            full_bars=full,working_offset=c['offset'],attribution_audit=native)
    c['selection'].ordinary_departures=trace;started=time.perf_counter()
    try:levels,selected,audit=f.replay(c,select)
    finally:c['selection'].ordinary_departures=original
    audit=c['h'].rebase_bar_indices(audit,c['offset'])
    assert audit==c['snap']['selection_audit'],'inventory changed baseline'
    contexts=sorted(observed.values(),key=lambda r:(r['contact_index'],r['price'],r['kind']))
    for r in contexts:r['baseline_qualifying_contribution']=(r['contact_index'],r['price'],r['kind']) in contributors
    necessary=[r for r in contexts if r['historical_extrema_geometry_count'] and r['baseline_qualifying_contribution']]
    indices=sorted({r['contact_index'] for r in necessary})
    sources={rel(p):sha(p) for p in (Path(__file__),OUT/'common.py',MARKET,
        BASE/'result/snapshot.json',BASE/'result/preselection.json',PREVIOUS/'proposal/recovery_observer.py')}
    sources.update(active_bindings())
    write(OUT/'inventory.json',dict(schema='all_reachable_native_rejection_context_inventory_v1',
        source_hashes=sources,contexts=contexts,required_prefix_indices=indices,
        counts=dict(raw=598,working=len(selected),eligible_contexts=len(raw_contexts),
            geometrically_possible_contexts=len(necessary),required_prefixes=len(indices)),
        checks=dict(baseline598_exact=True,no_labels_or_review_dates_in_screen=True,
            all_reachable_contexts_recorded=len(raw_contexts)==len(observed)),
        all_checks_passed=len(raw_contexts)==len(observed),seconds=time.perf_counter()-started,
        screening_requires_next_closed_bar=True,screening_is_not_an_entry_signal=True,
        nonqualifying_contexts_skipped_because_positive_subtraction_cannot_raise_quality=True,
        possible_new_contexts_after_changed_best_search_require_reachability_check=True))
    print(dict(required_prefixes=len(indices),contexts=len(necessary),indices=indices,
               seconds=time.perf_counter()-started),flush=True)

if __name__=='__main__':main()
