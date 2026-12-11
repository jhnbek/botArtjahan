"""Real-data regression guards around isolated selector interpretation."""
from trace import *
from copy import deepcopy
from types import SimpleNamespace
from hashlib import sha256

def main():
    package='_march_role_checks';dest=OUT.parent/'candidate_march'
    spec=importlib.util.spec_from_file_location(package,dest/'__init__.py',submodule_search_locations=[str(dest)])
    module=importlib.util.module_from_spec(spec);sys.modules[package]=module;spec.loader.exec_module(module)
    fn=importlib.import_module(package+'.engine.channel_origin_role').channel_origin_role
    sp=s.StructureParams();p=d.DiscoveryParams();atrs=s.atr_series(bars,p.atr_period)
    rows=json.loads((BASE/'result/preselection.json').read_text(encoding='utf-8'))
    by_price={r['price']:r for r in rows}
    def calculate(row,profile=None,params=sp,observed=bars):
        return fn(observed,SimpleNamespace(price=row['price'],bsu_index=row['bsu_index']),
                  profile or row['structure'],p,params,atrs[:len(observed)])
    passes=[r['price'] for r in rows if calculate(r)]
    march=by_price[74900];role=calculate(march)
    checks={}
    def check(name,value):
        checks[name]=bool(value)
        assert value,name
    check('all597_hypothesis_only_March_and_already_native_Aug13',set(passes)=={74900,123742.2})
    rejected=[64935.7,94550,111950,117239.5,108955.5,119844.9]
    controls=[dict(price=price,status='not_represented' if price not in by_price else 'present_no_new_role',
        bsu_time=by_price.get(price,{}).get('bsu_time'),
        wick=by_price.get(price,{}).get('structure',{}).get('kind')) for price in rejected]
    check('five_present_comparison_origins_do_not_gain_role',all(calculate(by_price[price]) is None for price in rejected if price in by_price))
    future=deepcopy(march['structure'])
    for channel in future['channels']:channel['known_time']='2099-01-01T00:00:00+00:00'
    check('future_channel_cannot_supply_role',calculate(march,future) is None)
    weak=deepcopy(march['structure']);weak['strong']=False
    check('missing_independent_structure_cannot_be_waived',calculate(march,weak) is None)
    excluded=replace(sp,excluded_contacts=((bars[march['bsu_index']].open_time,'H',74900),))
    check('explicit_origin_exclusion_not_waived',calculate(march,params=excluded) is None)
    check('no_March_role_before_April_profile_is_known',calculate(march,observed=bars[:dates.index('2026-04-12')+1]) is None)
    check('March_LP_gain_removed',role['ordinary_departure']['LP_positive_gain_excluded']>990)
    check('full_native_reversal_threshold_preserved',role['ordinary_departure']['ordinary_reaction_atr']>=p.inflection_move_atr==2.5)
    check('role_does_not_backdate_current_context',role['confirmation_index']==len(bars)-1 and role['known_at_ms']==bars[-1].open_time+86400000)
    old={str(x.relative_to(BASE/'candidate')):sha256(x.read_bytes()).hexdigest() for x in (BASE/'candidate').rglob('*.py')}
    new={str(x.relative_to(dest)):sha256(x.read_bytes()).hexdigest() for x in dest.rglob('*.py')}
    check('only_selector_changed_and_one_new_module',set(new)-set(old)=={'engine\\channel_origin_role.py'} and [f for f in old if old[f]!=new[f]]==['engine\\level_selection.py'])
    result=dict(schema='March_real_data_guard_checks_v1',checks=checks,all_checks_passed=all(checks.values()),
        controls=controls,full597_checked=True,role=role,production_changed=False,
        tested_asof_ms=accepted_asof,closed_bar_count=len(bars),last_closed_D1=dates[-1])
    (OUT/'focused_checks.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(checks,indent=2))

if __name__=='__main__':main()
