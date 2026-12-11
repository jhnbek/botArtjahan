"""Assemble 28 non-BTC results including certified absence of VIRTUAL's required native turn proof."""
from collections import Counter
from recent_turns import HERE,STUDY,sources,read,save,digest

def main():
    counts=Counter();sources_checked=[];trials=[];received=0;gaps={};phases=Counter();eligible=0;overrides=[]
    for j in sources():
        market=j['symbol'];full=HERE/'recent_turns'/(market+'.json')
        if full.is_file():
            r=read(full);assert digest(HERE/'market'/r['new_source'])==r['new_source_sha256']
            received+=r['received_days'];counts.update(r['counts'])
            if r['counts'].get('not_full_contiguous_window'):
                assert market=='LITUSDT'
                short=HERE/'LIT_short_native.json';supp=read(short)
                assert supp['received_days']==r['counts']['not_full_contiguous_window'] and supp['added_source_sha256']==r['new_source_sha256']
                counts.subtract({'not_full_contiguous_window':supp['received_days']})
                counts.update(supp['counts']);counts['checked_shorter_observed_prefix']+=supp['received_days']
                r['trials']+=supp['trials']
                sources_checked.append(dict(market=market,method='native_contiguous_since_listing',supplement=short.name,sha256=digest(short)))
            if r['missing_days']:gaps[market]=r['missing_days']
            eligible+=len(r['trials'])
            for t in r['trials']:
                trials.append((market,t));phases['full_selector']+=1
                overrides.extend(dict(market=market,clock=t['at'],**v) for v in t['positive'])
            if market=='LITUSDT':
                sources_checked[-1].update(original_file=full.name,original_sha256=digest(full))
            else:
                sources_checked.append(dict(market=market,method='complete_native_selection_at_eligible_clocks',source=full.name,sha256=digest(full)))
            continue
        assert market=='VIRTUALUSDT'
        plan=HERE/'recent_VIRTUAL_plan.json';native=HERE/'recent_VIRTUAL_native.json';a=read(plan);r=read(native)
        assert r['source']==a['source'] and {j['key'] for j in a['jobs']}=={j['key'] for j in r['rows']}
        assert all(v['phase']=='no_required_own_origin_proof' and not v['target_or_positive_pairs'] for v in r['rows'])
        eligible+=len(a['jobs']);received+=a['received'];counts.update(a['counts']);phases.update(v['phase'] for v in r['rows'])
        sources_checked.append(dict(market=market,method='native_required_own_turn_evidence_checked_at_every_eligible_clock',
            source=plan.name,sha256=digest(plan),native_sha256=digest(native)))
    assert len(sources_checked)==28 and received==1988 and not gaps
    result=dict(markets=len(sources_checked),received_days=received,missing_days=gaps,counts=counts,replay_clocks=eligible,
         observed_full_selector_calls=sum(q['calls'] for _,q in trials),phases=phases,overrides=overrides,
         controls=read(STUDY/'exact_turn_window_results.json')['controls'],source_checks=sources_checked)
    save(HERE/'recent_turns.json',result);print(result['received_days'],result['replay_clocks'],phases,len(overrides))
if __name__=='__main__':main()
