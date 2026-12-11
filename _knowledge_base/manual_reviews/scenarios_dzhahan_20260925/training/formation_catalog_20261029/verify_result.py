"""Independently verify additive output, proof coordinates and unchanged trading inputs."""
from common import OUT,BASE,ACTIVE,ROOT,MARKET,read,save,sha,rel,assert_bindings

SCHEMA='independent_ordinary_limit_group_under_delayed_foreign_chop_v1'
DAY=86_400_000

def certificates(value):
    if isinstance(value,dict):
        if value.get('schema')==SCHEMA:
            yield value
        else:
            for item in value.values():yield from certificates(item)
    elif isinstance(value,list):
        for item in value:yield from certificates(item)

def main():
    public=read(OUT/'public_report.json')
    assert_bindings(public['source_hashes'])
    before=read(ACTIVE/'result/snapshot.json')
    after=read(OUT/'result/snapshot.json')
    catalog=after['formation_catalog']
    proofs=list(certificates(catalog))
    selected={(r['price'],r['bsu_index']) for r in after['selection_audit'] if r['decision']=='kept'}
    catalog_selected={(r['price'],r['bsu_index']) for r in catalog['native_working_records']}
    returned={(r['price'],r['bsu_index']) for r in after['levels']}
    market=read(MARKET)['bars']
    actual=next((p for p in proofs if p['price']==79423.5),None)
    def valid_proof(proof):
        endpoint=proof['technical_price_endpoint']
        known=proof['known_index']
        i=endpoint['index']
        if not (type(known) is int and 0<=i<=known<after['closed_D1_count']):return False
        if proof['known_at_ms']!=market[known]['open_time_ms']+DAY:return False
        if proof['known_at_ms']>after['as_of_ms']:return False
        if endpoint['price']!=market[i]['high' if endpoint['kind']=='H' else 'low']:return False
        if known<max(proof['group_known_index'],proof['foreign_known_index']):return False
        if proof['working_selection_authorized'] or proof['strength_change_authorized']:return False
        if proof['technical_price_endpoint']['author_BSU_assignment']:return False
        contacts=proof['ordinary_contacts']
        for contact in contacts:
            index=contact['index']
            if not (0<=index<=contact['known_index']<=known):return False
            if contact['role'] not in ('touch','near_touch'):return False
            # A near contact may be at its measured wick, different from the
            # technical line; exact source identities remain inspectable.
            if contact['price']!=market[index]['high' if contact['kind']=='H' else 'low']:return False
        return True
    base_sources={p.relative_to(BASE/'candidate').as_posix():sha(p)
                  for p in (BASE/'candidate').rglob('*.py')}
    new_sources={p.relative_to(OUT/'candidate').as_posix():sha(p)
                 for p in (OUT/'candidate').rglob('*.py')}
    changed=[p for p,h in base_sources.items() if new_sources.get(p)!=h]
    checks=dict(
        public_replay_pass=public['all_regression_checks_passed'],
        old_output_exact=all(after.get(k)==v for k,v in before.items()),
        existing_engine_changes_limited=set(changed)=={'snapshot.py','engine/level_discovery.py'},
        sole_new_engine_module=set(new_sources)-set(base_sources)=={'engine/formation_catalog.py'},
        native_working_catalog_exact_set=catalog_selected==selected and len(catalog['native_working_records'])==len(selected),
        nearby_catalog_flags_exact=all(r['returned_in_snapshot_levels']==((r['price'],r['bsu_index']) in returned)
            for r in catalog['native_working_records']),
        partial_catalog_does_not_promote_all_raw=catalog['partial_coverage'] is True
            and catalog['complete_formation_catalog_claimed'] is False and catalog['native_observed_count']==687,
        catalog_has_no_trade_authority=catalog['data_only'] is True and catalog['reference_only'] is True
            and catalog['entry_eligibility_evaluated'] is False and catalog['automatic_orders_allowed'] is False,
        supplemental_rows_cannot_allow_entry=all(r['working_selection_authorized'] is False
            and r['automatic_orders_allowed'] is False and r['entry_eligibility_evaluated'] is False
            and r['entry_status']=='not_authorized_catalog_only'
            for r in catalog['proved_formation_records']+catalog['pending_candidates']),
        enumeration_accounted_for=catalog['enumeration']['proposed_seed_count']
            ==len(catalog['proved_formation_records'])+len(catalog['pending_candidates']),
        frozen_proof_algorithm_unchanged=new_sources['engine/delayed_limit_group.py']==base_sources['engine/delayed_limit_group.py'],
        global_closed_proof_coordinates=bool(proofs) and all(valid_proof(p) for p in proofs),
        M08_technical_observation_recovered_in_catalog=actual is not None,
        M08_complete_clock_preserved=actual is not None and actual['known_index']==558
            and actual['known_at_ms']==1777852800000,
        M08_formation_participants_global=actual is not None
            and actual['formation_group']['indices']==[467,468,547,558],
        M08_still_not_in_trading_selection=not any(r['price']==79423.5 and r['decision']=='kept'
                                                for r in after['selection_audit']),
        current_88560_kept_and_89828_absent=(any(r['price']==88560.1 and r['decision']=='kept'
            for r in after['selection_audit']) and not any(r['price']==89828 and r['decision']=='kept'
            for r in after['selection_audit'])),
        global_trade_authority_not_enabled=after['automatic_orders_allowed'] is False
            and after['active_model_connected'] is False)
    for name in ['protected_inputs.json','runtime_before.json']:
        assert_bindings(read(OUT/name));checks[name+'_unchanged']=True
    save(OUT/'verification.json',dict(all_checks_passed=all(checks.values()),checks=checks,
        proof_count=len(proofs),proof_prices=sorted(p['price'] for p in proofs),
        changed_existing_engine_files=changed,source_hashes={rel(p):sha(p) for p in [
            OUT/'public_report.json',OUT/'result/snapshot.json',ACTIVE/'result/snapshot.json',
            MARKET,OUT/'verify_result.py',OUT/'common.py',
            OUT/'candidate/engine/formation_catalog.py',OUT/'candidate/engine/delayed_limit_group.py',
            OUT/'candidate/engine/level_discovery.py',OUT/'candidate/snapshot.py']}))
    print({'all_checks_passed':all(checks.values()),'failed':[k for k,v in checks.items() if not v],
           'catalog_proof_prices':sorted(p['price'] for p in proofs)})

if __name__=='__main__':
    main()
