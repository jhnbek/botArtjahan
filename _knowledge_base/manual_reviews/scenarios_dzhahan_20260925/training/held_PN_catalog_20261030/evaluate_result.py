"""Verify public catalog coordinates separately from source coverage and selection."""
from copy import deepcopy
from datetime import datetime
import importlib.util
import math
import subprocess
import sys
from common import *

PN_SCHEMA='independent_ordinary_held_limit_under_foreign_PN_chop_v1'
OLD_SCHEMA='independent_ordinary_limit_group_under_delayed_foreign_chop_v1'


def pn_integrity(record, snapshot, rows):
    checks={}
    def ck(name,value):checks[name]=bool(value)
    def ix(i):return type(i) is int and 0<=i<len(rows)
    def ts(s):return int(datetime.fromisoformat(s).timestamp()*1000)
    def contact(e):
        return ix(e['index']) and e['kind'] in ('H','L') and ts(e['time'])==rows[e['index']]['open_time_ms'] and e['price']==rows[e['index']]['high' if e['kind']=='H' else 'low']
    try:
        cert=record['certificate']; group=cert['formation_group']; basis=cert['independent_held_limit_basis']
        members=group['indices']; known=cert['known_index']; endpoint=cert['technical_price_endpoint']
        catalog=snapshot['formation_catalog']; offset=catalog['local_window_offset']
        ck('schema_and_coordinate_namespace',cert['schema']==PN_SCHEMA and
           catalog['index_coordinates']=='original_supplied_bar_sequence' and
           cert['index_coordinates']=='inherit_containing_formation_catalog')
        ck('record_data_only',record['formation_status']=='independently_proved_group' and
           record['entry_status']=='not_authorized_catalog_only' and
           all(record.get(k) is False for k in ('entry_eligibility_evaluated','working_selection_authorized','strength_change_authorized','automatic_orders_allowed')))
        ck('certificate_data_only',cert['existence_proof_only'] is True and
           all(cert.get(k) is False for k in ('working_selection_authorized','strength_change_authorized','entry_eligibility_evaluated','automatic_orders_allowed','earliest_full_engine_availability_claimed')))
        ck('technical_endpoint_is_actual_OHLC',contact(endpoint) and endpoint['author_BSU_assignment'] is False and record['price']==cert['price']==endpoint['price'])
        ck('closed_unique_group',isinstance(members,list) and len(members)>=2 and len(set(members))==len(members)
           and all(ix(i) for i in members) and endpoint['index'] in members and ix(known)
           and max(members)<=known and group['kind']==endpoint['kind'])
        ck('ordinary_contacts_exact',len(cert['ordinary_contacts'])==len(members) and
           {e['index'] for e in cert['ordinary_contacts']}==set(members) and
           all(contact(e) and e['kind']==group['kind'] and e['role'] in ('touch','near_touch')
               and e['index']<=e['known_index']<=known for e in cert['ordinary_contacts']))
        pair=basis['limit_pair']['indices']
        contexts=cert['stopping_contexts']
        ck('held_group_keeps_native_pair',basis['basis']=='independently_confirmed_held_limit_group'
           and basis['indices']==members and len(pair)==2 and pair[1]==pair[0]+1
           and set(pair)<=set(members) and basis['fabricated_fast_reaction'] is False)
        ck('pair_has_closed_holding_evidence',len(contexts)==len(members) and
           {c['index'] for c in contexts}==set(members) and
           all(ix(c['known_index']) and c['index']<=c['known_index']<=known for c in contexts) and
           all(c['basis']=='clean_hold' and not c['formation_chop'] and not c.get('continuation_context')
               for c in contexts if c['index'] in pair))
        departure=basis['ordinary_departure']
        ck('independent_departure_clock',ix(departure['known_index']) and departure['known_index']<=known
           and math.isfinite(departure['ordinary_reaction_atr']) and departure['ordinary_reaction_atr']>0)
        owners=cert['foreign_context_evidence']
        owner_valid=[]
        for e in owners:
            i, p, pk, k=(e[n] for n in ('index','origin_index','origin_known_index','known_index'))
            owner_valid.append(all(ix(v) for v in (i,p,pk,k)) and p<=pk<i==k<=known
                and i in members and e['context_source']=='research_causally_retained_PN_subset'
                and e['role']=='chop' and e['kind']==group['kind'] and e['indices']==[i]
                and e['participating_indices']==[i] and e['event_indices']==[i]
                and e['origin_kind'] in ('H','L')
                and e['origin_price']==rows[p]['high' if e['origin_kind']=='H' else 'low']
                and ts(e['time'])==rows[i]['open_time_ms'] and ts(e['origin_time'])==rows[p]['open_time_ms']
                and e['known_at_ms']==rows[k]['open_time_ms']+DAY
                and e['origin_known_at_ms']==rows[pk]['open_time_ms']+DAY
                and bool(e['suppressed_contacts'])
                and all(contact(c) and c['index']==i and c['timestamp']==rows[i]['open_time_ms'] for c in e['suppressed_contacts']))
        ck('foreign_owner_OHLC_and_clocks',bool(owners) and all(owner_valid))
        required=max([group['known_index'],basis['known_index']]+[e['known_index'] for e in owners])
        ck('complete_proof_not_backdated',known==required and cert['known_at_ms']==rows[known]['open_time_ms']+DAY<=snapshot['as_of_ms'])
        prefix=cert['prefix_checks']
        ck('local_counts_global_indices_consistent',prefix['closed_count']==known-offset+1 and
           prefix['owner_closed_counts']==sorted({e['known_index']-offset+1 for e in owners}) and
           prefix['authoritative_full_owner_closed_counts']==sorted({e['known_index']+1 for e in owners}))
        ck('cutoff_and_chop_declaration',cert['current_evaluated_after_close_ms']==rows[-1]['open_time_ms']+DAY
           and type(record['observed_current_chop']) is bool and record['observed_current_chop']==cert['observed_current_chop'])
    except (KeyError,TypeError,ValueError,IndexError):
        ck('well_formed',False)
    return dict(all_checks_passed=all(checks.values()),checks=checks)


def run_evaluators():
    result=OUT/'result'
    commands=[
        [T/'remaining_strength_review_20261020/evaluate_working_targets.py','--preferences',PREFERENCES,
         '--preselection',result/'preselection.json','--snapshot',result/'snapshot.json',
         '--working-selection',result/'working_selection.json','--symbol','BTCUSDT','--interval','1d',
         '--output',result/'author_evaluation.json'],
        [T/'foundation_roles_resume_20261023/evaluate_known_roles.py','--snapshot',result/'snapshot.json',
         '--preselection',result/'preselection.json','--working-evaluation',result/'author_evaluation.json',
         '--output-dir',OUT/'role_evaluation'],
        [PREVIOUS/'evaluate_causal_credit.py','--snapshot',result/'snapshot.json','--raw',result/'preselection.json',
         '--output',OUT/'causal_credit_acceptance.json']]
    exits=[]
    for command in commands:
        completed=subprocess.run([sys.executable,'-X','utf8','-B',*map(str,command)],cwd=ROOT,
            capture_output=True,text=True,encoding='utf-8')
        assert completed.returncode in (0,1),completed.stderr
        exits.append(completed.returncode)
        print(completed.stdout[-800:],flush=True)
    assert exits==[0,0,1],exits
    return commands


def main():
    commands=run_evaluators()
    source_api=BASE/'evaluate_catalog_coverage.py'
    spec=importlib.util.spec_from_file_location('_old_catalog_source_eval',source_api)
    api=importlib.util.module_from_spec(spec);spec.loader.exec_module(api)
    source,fixture,mechanism=read(api.SOURCE),read(api.FIXTURE),read(api.MECHANISM)
    for artifact in (source,mechanism):assert_bindings(artifact['source_hashes'])
    market=read(MARKET);contract=api.source_contract(source,read(api.PRIMARY),fixture,market)
    current=read(OUT/'result/snapshot.json')
    coverage=api.evaluate(source,current,market,contract)
    coverage.update(scope_note='The legacy M08 source contract maps only its reviewed delayed-origin group. New PN-held certificates receive separate integrity validation and no new author area label; not matching M08 does not reject another formation.',
                    full_snapshot_path=rel(OUT/'result/snapshot.json'))
    save(OUT/'catalog_coverage.json',coverage)
    reviews=[];reports=[];controls={}
    for case,path in [('current',OUT/'result'),('dec18',OUT/'prefix_replay/dec18'),('dec17',OUT/'prefix_replay/dec17')]:
        snapshot=read(path/'snapshot.json');reports.append(read(path/'public_report.json'))
        rows=[r for r in market['bars'] if r['open_time_ms']+DAY<=snapshot['as_of_ms']]
        for record in snapshot['formation_catalog']['proved_formation_records']:
            schema=record['certificate']['schema']
            assert schema in (OLD_SCHEMA,PN_SCHEMA)
            if schema!=PN_SCHEMA:continue
            result=pn_integrity(record,snapshot,rows)
            reviews.append(dict(case=case,record_id=record['record_id'],price=record['price'],**result))
            if case=='dec18' and record['price']==85211.1:
                mutations=[('backdated_known',lambda r:r['certificate'].update(known_index=420)),
                    ('wrong_parent_price',lambda r:r['certificate']['foreign_context_evidence'][0].update(origin_price=1.0)),
                    ('missing_group_member',lambda r:r['certificate']['ordinary_contacts'].pop()),
                    ('incorrect_global_rebase',lambda r:r['certificate']['technical_price_endpoint'].update(index=246)),
                    ('entry_permission',lambda r:r.update(automatic_orders_allowed=True))]
                for name,change in mutations:
                    bad=deepcopy(record);change(bad);controls[name]=not pn_integrity(bad,snapshot,rows)['all_checks_passed']
    checks=dict(public_regressions_all_pass=all(r['all_regression_checks_passed'] for r in reports),
        v38_pass=read(OUT/'result/author_evaluation.json')['passes_all_author_constraints'],
        role_checks_pass=all(read(OUT/'role_evaluation/report.json')['checks'].values()),
        historical_catalog_areas_preserved=coverage['all_author_areas_represented_in_catalog'],
        new_PN_proof_integrity_pass=bool(reviews) and all(r['all_checks_passed'] for r in reviews),
        adversarial_integrity_controls_pass=len(controls)==5 and all(controls.values()),
        Apr20_known_gap_preserved=not read(OUT/'causal_credit_acceptance.json')['causal_credit_passed'])
    assert_bindings(read(OUT/'protected_inputs.json'));assert_bindings(read(OUT/'runtime_before.json'))
    checks.update(frozen_sources_unchanged=True,runtime194_unchanged=True)
    paths=[Path(__file__),OUT/'common.py',source_api,api.SOURCE,api.FIXTURE,api.MECHANISM,api.PRIMARY,MARKET,PREFERENCES,
           *(Path(c[0]) for c in commands),*(OUT/'candidate').rglob('*.py'),OUT/'catalog_coverage.json',OUT/'causal_credit_acceptance.json',
           OUT/'result/author_evaluation.json',OUT/'role_evaluation/report.json']
    for path in [OUT/'result',OUT/'prefix_replay/dec18',OUT/'prefix_replay/dec17']:
        paths.extend([path/'snapshot.json',path/'preselection.json',path/'public_report.json'])
    save(OUT/'verification.json',dict(all_integration_checks_passed=all(checks.values()),checks=checks,
        PN_record_reviews=reviews,negative_controls=controls,source_hashes={rel(p):sha(p) for p in paths},
        all_semantic_quality_gaps_resolved=False,working_selection_changed=False,
        model_retrained=False,profitability_recalculated=False))
    print('Integration checks:',checks,flush=True)
    return 0 if all(checks.values()) else 1

if __name__=='__main__':raise SystemExit(main())
