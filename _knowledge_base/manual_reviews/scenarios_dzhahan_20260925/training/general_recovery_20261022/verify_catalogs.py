"""Verify every completed prefix and its immutable input/cached-output identity."""
from common import *


def main():
    inventory=read(OUT/'inventory.json');bundle=read(OUT/'catalogs.json');market=read(MARKET)
    required=inventory['required_prefix_indices'];checks={};offsets={};counts={};bindings={}
    checks['all_required_dates_exact']=set(bundle['catalogs'])=={str(i) for i in required}
    for p,h in bundle['source_hashes'].items():assert sha(ROOT/p)==h,p
    bindings.update(bundle['source_hashes'])
    prior=read(PREVIOUS/'prefix_boundaries/report.json')
    for i in required:
        folder=OUT/'prefixes'/f'prefix_{i}';summary=read(folder/'summary.json');certs=read(folder/'certificates.json')
        assert summary['all_checks_passed'] and summary['contact_index']==i
        assert summary['cutoff_ms']==market['bars'][i]['open_time_ms']
        assert certs==bundle['catalogs'][str(i)] and len(certs)==summary['certificate_count']
        for p,h in summary['source_hashes'].items():assert sha(ROOT/p)==h,p
        if summary['prior_identical_public_prefix_reused']:
            cache=PREVIOUS/'prefix_boundaries'/f'prefix_{i}'
            for name in ('snapshot.json','preselection.json','historical_PN_context.json'):
                p=cache/name;assert prior['source_hashes'][rel(p)]==sha(p)
        for q in certs:
            assert 0<=q['origin_index']<=q['known_index']<=q['verification_known_index']==i-1
            assert q['source_closed_count']==i
            assert q['proof_indices'] and all(0<=j<=q['known_index'] for j in q['proof_indices'])
            assert q['kind'] in ('H','L')
            assert market['bars'][q['origin_index']]['high' if q['kind']=='H' else 'low']==q['price']
        offsets[str(i)]=summary['working_offset'];counts[str(i)]=len(certs)
    checks.update(all_summary_indices_cutoffs_and_outputs_exact=True,
        cached_outputs_match_previously_published_hashes=True,all_origin_OHLC_and_clocks=True,
        all_bound_sources_unchanged=True,includes_nonzero_historical_window_offsets=any(offsets.values()))
    for p in (Path(__file__),OUT/'catalogs.json',PREVIOUS/'prefix_boundaries/report.json'):
        bindings[rel(p)]=sha(p)
    write(OUT/'catalog_verification.json',dict(checks=checks,all_checks_passed=all(checks.values()),
        prefix_count=len(required),certificate_count=sum(counts.values()),offsets=offsets,counts=counts,
        source_hashes=bindings))
    print(dict(checks=checks,prefix_count=len(required),certificates=sum(counts.values())),flush=True)
    assert all(checks.values())

if __name__=='__main__':main()
