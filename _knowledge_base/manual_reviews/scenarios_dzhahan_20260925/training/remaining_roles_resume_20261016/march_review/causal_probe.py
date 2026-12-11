"""Replay actual closed prefixes with full temporal PN/external constraints."""
from witness_probe import *
context=importlib.import_module(name+'.engine.historical_PN_context')

def main():
    started=monotonic()
    full=[d.Bar(x['open_time_ms'],x['open'],x['high'],x['low'],x['close'],0) for x in raw]
    full_dates=[datetime.fromtimestamp(x.open_time/1000,timezone.utc).date().isoformat() for x in full]
    outputs=[]
    for last in ['2026-04-12','2026-04-13']:
        end=full_dates.index(last)+1; prefix=full[:end]
        p=d.DiscoveryParams()
        # Full history is already inside the eighteen-month lifetime at these cutoffs.
        recent,history=d.daily_level_history(prefix,interval='1d',as_of_ms=prefix[-1].open_time+86400000)
        assert history['start_index']==0 and len(recent)==len(prefix)
        ctx=context.build_historical_PN_context(prefix,prefix,history,p)
        external=ctx['external_origin_events']
        events=[*external,*ctx['events']]
        constraints=tuple(sorted({(c['timestamp'],c['kind'],c['price']) for e in events for c in e.get('suppressed_contacts',[])}))
        p=replace(p,research_PN_lineage_origins=tuple(ctx['retained_origins']),automatic_origin_events=tuple(events),automatic_origin_exclusions=constraints)
        sp=d.structure_params(p)
        profiles=s.discover_strong_levels(prefix,p=sp)
        target=next((x for x in profiles if x['price']==74900),None)
        result=dict(last_closed_D1=last,as_of_ms=prefix[-1].open_time+86400000,PN_diagnostics=ctx['diagnostics'],
            target=compact_profile(target) if target else None,
            witness=witness(target,prefix,sp) if target else [],
            own_origin_events=[e for e in events if any(c['timestamp']==prefix[510].open_time and c['kind']=='H' and abs(c['price']-74900)<400 for c in e.get('suppressed_contacts',[]))],
            no_future_input=True,all_selected_origins_author_approved=False)
        outputs.append(result)
        print(last,'profiles',len(profiles),'target',bool(target),'witness',[(w['passes'],w['checks']) for w in result['witness']],flush=True)
    result=dict(schema='closed_prefix_March_channel_witness_v1',scope='Research prototype with actual full temporal PN/external constraints. Does not modify algorithm, scores, selection or native roles.',results=outputs,elapsed_seconds=monotonic()-started)
    (OUT/'causal_probe.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

if __name__=='__main__':main()
