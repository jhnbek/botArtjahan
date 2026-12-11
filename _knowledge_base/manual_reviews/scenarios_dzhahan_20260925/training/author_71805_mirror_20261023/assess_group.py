"""Compare group roles to isolated code output without choosing a sole BSU."""
from record_author_reply import *

def main():
    target=read(OUT/'group_supervision.json')
    pair=read(OUT/'mirror_experiment/source_pair_evaluation.json')['author_named_pair_certificate_global']
    later=read(OUT/'confirmation_evidence/verification.json')
    observed=pair['formation_group']
    expected={(x['global_index'],x['kind'],x['wick_price']) for x in target['formation_members']}
    actual={(x['index'],x['kind'],x['price']) for x in observed['contacts']}
    checks=dict(exact_author_pair_independently_observed=expected==actual,
        formation_does_not_demand_unique_author_origin=observed['unique_formative_bar_required'] is False,
        pair_available_at_second_close=observed['known_at_ms']==target['earliest_closed_pair_clock_ms'],
        later_events_not_used_for_formation=pair['future_reinforcement_used_for_formation'] is False)
    confirmations=[]
    for expected_event in target['confirmations']:
        identity=expected_event['identity']
        kind=('ordinary_confirmation' if expected_event['role']=='ordinary_level_reinforcement'
              else 'existing_level_false_breakout_validation')
        results=[x['result_global_indices'] for x in later['real_observations']['prefix_results']
                 if x['last_closed_global_index']==identity['global_index']]
        matching=[e for result in results for e in result['evidence']
                  if e['index']==identity['global_index'] and e['kind']==identity['kind'] and e['type']==kind]
        valid=len(matching)==1 and matching[0]['known_at_ms']==identity['actual_close_time_ms']
        checks['confirmation_'+identity['date_UTC']]=valid
        confirmations.append(dict(author_role=expected_event['role'],identity=identity,
            observed=matching,role_matches_at_own_close=valid,
            successful_trade_author_label=expected_event.get('successful_entry_author_confirmed'),
            successful_trade_automatically_computed=False))
    snapshot=read(BASE/'result/snapshot.json')
    native=[r for r in snapshot['selection_audit'] if r['price']==target['computational_reference_price']]
    checks['source_and_runtime_unchanged']=all(sha(ROOT/p)==h for name in ('runtime_before.json','active_inputs_before.json') for p,h in read(OUT/name).items())
    assert all(checks.values()),checks
    paths=[OUT/'group_supervision.json',OUT/'author_reply.json',
        OUT/'mirror_experiment/source_pair_evaluation.json',OUT/'confirmation_evidence/verification.json',
        BASE/'result/snapshot.json']
    write(OUT/'group_assessment.json',dict(schema='author_mirror_group_role_assessment_v1',
        checks=checks,all_checks_passed=True,
        isolated_module_roles_match=True,formation=observed,confirmations=confirmations,
        active_native_candidate_present=bool(native),active_native_working_selected=any(r['decision']=='kept' for r in native),
        native_group_integration_complete=False,new_author_binary_origin_labels_created=False,
        source_hashes={rel(p):sha(p) for p in paths},overall_training_complete=False))
    print(dict(isolated_group_roles_match=True,native_integration_complete=False,checks=len(checks)))

if __name__=='__main__':main()
