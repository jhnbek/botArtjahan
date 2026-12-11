"""Native held-pair route without a strong stopping context at its seed."""
import json
from verify import setup, save


def main():
    m,_,_,_=setup();p=m['level_discovery'].DiscoveryParams();q=m['boundary_qualification'].qualify_boundary
    checks={};cases=[]
    for kind in ('H','L'):
        bars=[]
        for i in range(41):
            o,h,l,c=1100.,1150.,1050.,1100.
            if i==20:o,h,l,c=1195.,1200.,1100.,1110.
            if i in (21,22):o,h,l,c=1000.,1050.,850.,900.
            if i in (35,36):o,h,l,c=1190.,1200.,1120.,1190.
            if i>36:o,h,l,c=1190.,1195.,1150.,1190.
            if kind=='L':o,h,l,c=2200-o,2200-l,2200-h,2200-c
            bars.append(m['level_discovery'].Bar(i*86400000,o,h,l,c,0.))
        price=1200. if kind=='H' else 1000.
        result=q(bars,price,20,kind,p,as_of_ms=len(bars)*86400000)
        native_held=[x for x in result['evidence'] if x['kind']=='native_independent_held_limit_basis']
        checks[kind+'_seed_basis_is_none']=result['own_origin_stopping_context']['basis'] is None
        checks[kind+'_held_pair_route_qualifies']=bool(native_held)
        checks[kind+'_held_pair_actual_indices']=bool(native_held) and native_held[0]['native_basis'].get('limit_pair',{}).get('indices')==[35,36]
        prefix=q(bars[:36],price,20,kind,p,as_of_ms=36*86400000)
        checks[kind+'_no_future_adjacent_pair_admitted']=not any(x['kind']=='native_independent_held_limit_basis'for x in prefix['evidence'])
        no_pair=list(bars)
        b=no_pair[36]
        no_pair[36]=m['level_discovery'].Bar(b.open_time,1100.,1150.,1050.,1100.,0.)
        absent=q(no_pair,price,20,kind,p,as_of_ms=len(no_pair)*86400000)
        checks[kind+'_removed_pair_not_fabricated']=not any(x['kind']=='native_independent_held_limit_basis'for x in absent['evidence'])
        cases.append(dict(kind=kind,result=result,before_pair=prefix,without_pair=absent))
    report=dict(all_checks_passed=all(checks.values()),checks=checks,cases=cases,
                scope='Native numerical predicates unchanged; seed None is allowed by existing held basis. No foreign mask is released.')
    save('held_controls.json',report)
    print(json.dumps(dict(all_checks_passed=report['all_checks_passed'],checks=checks),ensure_ascii=False))
    return 0 if report['all_checks_passed'] else 1


if __name__=='__main__':raise SystemExit(main())
