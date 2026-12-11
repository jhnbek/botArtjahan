"""Use directly observed departures before, at and after a compared D1 origin."""
from math import isclose

class ReactionChainComparison:
    def __init__(self, bars, params, records, geometry):
        self.bars=bars
        self.params=params
        self.records=records
        self.geometry=geometry
        self.atrs=geometry.atr_series(bars,params.atr_period)
        self.memo={}

    def profile(self,price):
        if price in self.memo:
            return self.memo[price]
        row=self.records[price]
        origin=row['bsu_index']
        events=row['independent_strength']['profile']['events']
        contacts=set()
        moves=[]
        for e in events:
            if not e.get('confirms_level'):
                continue
            index=e['index']
            contacts.add(index)
            dep=self.geometry.ordinary_held_departure(self.bars,index,price,e['kind'],self.params,self.atrs)
            if dep:
                exact=price==(self.bars[index].low if e['kind']=='L' else self.bars[index].high)
                moves.append((index,max(dep['known_index'],e['known_index']),index==origin and exact))
        groups=[]
        for index,end,origin_move in sorted(moves):
            if groups and index<=groups[-1]['known_index']:
                g=groups[-1]
                g['known_index']=max(g['known_index'],end)
                g['own_origin']|=origin_move
            else:
                groups.append(dict(index=index,known_index=end,own_origin=origin_move))
        own=next((i for i,g in enumerate(groups) if g['own_origin']),None)
        complete=own is not None and 0<own<len(groups)-1
        self.memo[price]=dict(origin_index=origin,complete=complete,intervals=groups,ordinary_days=len(contacts),
                              LP_patterns=sum(e['role'] in ('false_breakout','false_breakout_two_bar') for e in events))
        return self.memo[price]

    def prefer(self,new,old,*,wider_spacing):
        a,b=self.profile(new),self.profile(old)
        if not a['complete'] or b['complete'] or len(a['intervals'])<=len(b['intervals']) or a['LP_patterns']<b['LP_patterns']:
            return None
        if wider_spacing and a['ordinary_days']<b['ordinary_days']:
            return None
        return dict(preferred_price=new,other_price=old,preferred=a,other=b,
                    context='ATR_spacing' if wider_spacing else 'same_area',
                    closed_through=self.bars[-1].open_time+86_400_000)

    def revise_spacing(self,candidates,kept,records,atr):
        if not atr:
            return kept,[]
        kept_prices={v.price for v in kept}
        options={}
        contested=set()
        for v in candidates:
            price=v.price
            if price in kept_prices:
                continue
            neighbors=[u.price for u in kept if abs(u.price-price)<atr and not isclose(abs(u.price-price),atr,rel_tol=1e-12)]
            if len(neighbors)!=1:
                continue
            old=neighbors[0]
            proof=self.prefer(price,old,wider_spacing=True)
            if proof:
                if old in options:
                    contested.add(old)
                options[old]=proof
        swaps=[v for k,v in options.items() if k not in contested]
        # Independently authorized replacements must not introduce a closer pair.
        safe=[v for v in swaps if all(u is v or abs(v['preferred_price']-u['preferred_price'])>=atr for u in swaps)]
        for proof in safe:
            new,old=proof['preferred_price'],proof['other_price']
            kept_prices.remove(old)
            kept_prices.add(new)
            for price,decision in ((new,'kept'),(old,'rejected')):
                r=records[price]
                r['neighbor_ATR_postfilter']=dict(rule='dated_own_departures_before_at_and_after_origin',
                    decision=decision,author_ATR=atr,preference=proof,prior=r['neighbor_ATR_postfilter'])
            records[new].update(decision='kept',reasons=[],own_dated_spacing=proof)
            for field in ('stronger_price','gap_percent'):
                records[new].pop(field,None)
            records[old].update(decision='rejected',reasons=['nearby_dated_own_departures'],
                stronger_price=new,gap_percent=100*abs(new-old)/min(new,old),own_dated_spacing=proof)
        return [v for v in candidates if v.price in kept_prices],safe
