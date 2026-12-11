"""Verify the experiment from raw OHLC and check clocks, reflection and LP protection."""
from prepare import *
import importlib,time,ast
def main():
    c,f=fixture(OUT/'candidate_chain')
    market_path=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
    market=read(market_path);trial=read(OUT/'result_chain/snapshot.json')
    api=importlib.import_module(c['d'].__package__.rsplit('.',1)[0]+'.snapshot')
    helper=importlib.import_module(c['d'].__package__+'.continuation_context')
    full=[c['d'].Bar(b['open_time_ms'],b['open'],b['high'],b['low'],b['close'],0.) for b in market['bars']
          if b['open_time_ms']+86400000<=trial['as_of_ms']]
    start=time.perf_counter();reuse='--reuse-public' in sys.argv
    if reuse:
        report=read(OUT/'result_chain/verification.json')
        assert all(sha(ROOT/p)==h for p,h in report['source_hashes'].items())
        public=read(OUT/'public_result/snapshot.json')
    else:
        public=api.discover_author_daily_levels(market['bars'],trial['as_of_ms'])
        write(OUT/'public_result/snapshot.json',public)
    # Historical regression: Aug17 body-cross -> Aug18/19 continuing closes/lows.
    index=666;price=64137.1;cross=helper.continuation_cross_index(full,index,'L',price)
    event=dict(index=index,kind='L',confirms_level=True,known_index=index)
    ctx={(index,'L'):dict(basis='rejection_tail',known_index=index)}
    simple,_=helper.separate_continuation_tail_contexts(full,price,[event],ctx)
    # An own LP anywhere in the chain must protect a known return; future evidence
    # may not alter the decision, and an unknown clock conservatively blocks it.
    own=dict(index=664,indices=[664],kind='L',role='false_breakout',entry_context_only=True,
             origin_price=price,known_index=665)
    protected,_=helper.separate_continuation_tail_contexts(full,price,[event,own],ctx)
    future,_=helper.separate_continuation_tail_contexts(full,price,[event,dict(own,known_index=667)],ctx)
    unknown,_=helper.separate_continuation_tail_contexts(full,price,[event,dict(own,known_index=None)],ctx)
    reflected=[dict(open=200000-b.open,high=200000-b.low,low=200000-b.high,close=200000-b.close) for b in full]
    prefix_checks=[]
    for row in c['rows']:
        q=row['price']
        for e in row['structure'].get('events',[]):
            if not e.get('confirms_level'):continue
            i=e['index']+c['offset'];kind=e['kind']
            got=helper.continuation_cross_index(full,i,kind,q)
            if got is not None:
                prefix_checks.append(dict(price=q,index=i,kind=kind,cross=got,
                    prefix_same=got==helper.continuation_cross_index(full[:i+1],i,kind,q),
                    known_at_contact=got<i))
    checks=dict(raw_public598_equals_saved_replay=public['selection_audit']==trial['selection_audit'],
        PN_attribution_equal=public['breakout_attribution']==trial['breakout_attribution'],
        only_closed701=public['closed_D1_count']==701 and len(full)==701<len(market['bars']),
        actual_Aug17_cross=cross==664,
        target_context_no_unproved_rejection=simple[index,'L']['basis'] is None,
        own_LP_anywhere_in_chain_protected=protected[index,'L']['basis']=='rejection_tail',
        future_LP_not_used=future==simple,
        unknown_own_LP_clock_blocks=unknown[index,'L']['basis']=='rejection_tail',
        short_reflection=helper.continuation_cross_index(reflected,index,'H',200000-price)==cross,
        all_observed_chain_prefixes_same=bool(prefix_checks) and all(r['prefix_same'] and r['known_at_contact'] for r in prefix_checks),
        active_runtime_preserved=all(sha(ROOT/p)==h for n in ('active_inputs_before.json','runtime_before.json') for p,h in read(OUT/n).items()))
    for p in OUT.rglob('*.py'):ast.parse(p.read_text(encoding='utf-8-sig'),filename=str(p))
    report=dict(checks=checks,all_checks_passed=all(checks.values()),public_seconds=None if reuse else round(time.perf_counter()-start,2),
        completed_public_result_reused_after_validation_only_fix=reuse,
        prefix_checks=prefix_checks,source_hashes={rel(market_path):sha(market_path),
            **{rel(p):sha(p) for p in (OUT/'candidate_chain').rglob('*.py')}},
        verified_research_experiment=True,active_candidate_changed=False,
        author_accumulation_detector_complete=False,production_promoted=False)
    write(OUT/'public_result/verification.json',report)
    print({'all_checks_passed':all(checks.values()),'checks':checks,'prefixes':len(prefix_checks),'seconds':report['public_seconds']},flush=True)
    assert all(checks.values())
if __name__=='__main__':main()
