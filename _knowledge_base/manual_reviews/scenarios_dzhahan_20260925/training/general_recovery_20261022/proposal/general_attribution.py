"""Closed-prefix attribution experiment, independent of author prices/dates.

Catalog coverage is checked at each qualifying native path before any change.
All alternative parent partitions are reported; nearest is a hypothesis only.
"""
from copy import deepcopy


class GeneralAttribution:
    def __init__(self, native, *, bars, offset, subjects, catalogs, baseline_ids,
                 params, minimum, proximity, recovery, breakout, report,
                 policy='nearest'):
        self.native=native; self.bars=bars; self.offset=offset
        self.subjects=subjects; self.catalogs=catalogs; self.baseline_ids=baseline_ids
        self.params=params; self.minimum=params.working_min_reaction_atr if minimum is None else minimum
        self.proximity=proximity; self.recovery=recovery; self.breakout=breakout
        self.report=report; self.policy=policy

    def geometrically_possible(self,i,kind,price,atr):
        key=(i,kind,price,atr)
        cache=self.report['geometry_cache']
        if key in cache:return cache[key]
        sign=1 if kind=='L' else -1
        current,following,pre=self.bars[i],self.bars[i+1],self.bars[i-1]
        for b in self.bars[:i]:
            for field in ('high','low'):
                q=b[field]
                if sign*(q-price)<=0 or abs(q-current['close'])/atr>self.proximity:continue
                cross=sign*(current['close']-q)<=0 and sign*(following['close']-q)>0
                recovered=(all(sign*(current[f]-q)>0 for f in ('open','close'))
                    and (pre['low']>q if sign==1 else pre['high']<q)
                    and self.recovery.classify_level_piercing(q,current['low' if sign==1 else 'high'],
                        'short' if sign==1 else 'long')['breakout_confirmed'])
                if cross or recovered:cache[key]=True;return True
        cache[key]=False;return False

    def adjust(self,event,context,price,last,atr,excluded):
        old=self.native.adjust(event,context,price,last,atr,excluded) if self.native else None
        i=event['index']+self.offset;end=last+self.offset
        if (not event.get('confirms_level') or event.get('entry_context_only')
            or type(event.get('known_index')) is not int or event['known_index']>event['index']
            or not context or context.get('basis')!='rejection_tail'
            or type(context.get('known_index')) is not int or context['known_index']>event['index']
            or i<1 or end<=i or old):return old
        identity=(i,price,event['kind']); key=(*identity,end,self.minimum)
        sign=1 if event['kind']=='L' else -1;previous=price;path=0.
        for b in self.bars[i:end+1]:path+=abs(b['close']-previous);previous=b['close']
        deducted=sum(excluded.values())
        displacement=max(0.,sign*(self.bars[end]['close']-price)-deducted)
        path=max(0.,path-deducted)
        qualifies=displacement/atr>=self.minimum and (displacement/path if path else 0.)>=self.params.working_min_reaction_efficiency
        if qualifies and self.geometrically_possible(i,event['kind'],price,atr):
            row=dict(contact_index=i,price=price,kind=event['kind'],minimum=self.minimum,
                     covered=str(i) in self.catalogs,baseline_identity=identity in self.baseline_ids)
            self.report['coverage'][(*identity,self.minimum)]=row
            if not row['covered']:
                self.report['missing'][(*identity,self.minimum)]=row
                return old
        certs=self.catalogs.get(str(i))
        if certs is None:return old
        own=[x for x in certs if (x['price'],x['origin_index'],x['kind'])==(price,*self.subjects[price])]
        if own:
            self.report['protected'][identity]=dict(price=price,contact_index=i,kind=event['kind'],
                reason='independent_own_foundation_already_proved',own_certificates=own)
            return old
        supplied={j+self.offset:v for j,v in excluded.items()}
        options=[]
        for method,rows in (
            ('same_bar_LP_recovery',self.recovery.observe_recovery(self.bars[:end+1],i,event['kind'],price,atr,certs,self.proximity)),
            ('next_close_breakout',self.breakout.observe_next_close_cross(self.bars[:end+1],i,event['kind'],price,atr,certs,self.proximity))):
            for row in rows:
                if not row['eligible_for_attribution_review']:continue
                fn=self.recovery.partition_after_recovery if method=='same_bar_LP_recovery' else self.breakout.breakout_path_partition
                result=fn(self.bars,i,end,event['kind'],price,atr,row,supplied)
                if result['applied']:options.append((method,row,result))
        if not options:return old
        nearest=lambda x:(x[1].get('distance_close_to_boundary_ATR',x[1].get('distance_close_to_boundary_atr')),
                          x[1]['boundary']['price'],x[1]['boundary']['origin_index'])
        if self.policy=='nearest':chosen=min(options,key=nearest)
        elif self.policy=='least_subtraction':chosen=min(options,key=lambda x:(-x[2]['adjusted_displacement'],nearest(x)))
        else:raise ValueError('unknown_research_parent_policy')
        method,row,result=chosen
        alternatives=[dict(method=m,price=r['boundary']['price'],origin_index=r['boundary']['origin_index'],
                           known_index=r['boundary']['known_index'],quality=r['boundary']['quality_certificate'],
                           adjusted_displacement=p['adjusted_displacement'],adjusted_path=p['adjusted_path'])
                      for m,r,p in options]
        distinct={(round(x['adjusted_displacement'],8),round(x['adjusted_path'],8)) for x in alternatives}
        self.report['partitions'][key]=dict(price=price,contact_index=i,kind=event['kind'],last_index=end,
            atr=atr,minimum=self.minimum,baseline_qualifying=qualifies,method=method,observation=row,
            partition=result,native_context=deepcopy(context),alternatives=alternatives,
            numerically_distinct_parent_outcomes=len(distinct),policy=self.policy,
            independent_own_foundation_not_established=True)
        return result


def diagnostics():
    return {name:{} for name in ('geometry_cache','coverage','missing','protected','partitions')}
