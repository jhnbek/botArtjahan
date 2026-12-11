"""Three real prefixes for the new resolver; no full working-level discovery."""
from copy import deepcopy
import importlib.util
import json
import sys
from time import monotonic
import diagnose as source

OUT=source.OUT
path=OUT.parent/'candidate/engine/historical_PN_lineage.py'
spec=importlib.util.spec_from_file_location('_historical_PN_real_prefix_test',path)
m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m)

def main():
    started=monotonic();checks=[];summaries=[]
    def check(name,ok):
        checks.append(dict(name=name,passed=bool(ok)))
        if not ok:raise AssertionError(name)
    for last in (569,573,700):
        bars=source.full[:last+1];origins,events=source.external_context(bars)
        result=m.discover_PN_lineage(bars,as_of_ms=bars[-1].open_time+m.DAY,external_origin_events=events)
        node=next(n for n in result['nodes'] if n['origin']['index']==127 and n['origin']['kind']=='L')
        check(f'{last}_reconciled_without_proposed_graph',not result['blocked_external_late_reclassification']
            and not result['proposed_retained_origins_if_combined_blocked'])
        if last==569:
            check('admission569_kept_on_its_real_prefix',node['status']=='retained' and node['accepted_known_index']==569)
            check('no_early_withdrawal',not result['resolved_late_role_withdrawals'])
        else:
            check(f'{last}_confirmation_withdrawn_not_origin_negative',node['status']=='pending' and not node['active_parent'])
            check(f'{last}_retained_interval569_to573',node['admission_history'][0]['known_index']==569
                and node['admission_history'][0]['valid_until_index']==573)
            check(f'{last}_no_current_events_from_revoked127',not any(e['origin_index']==127 and e['origin_kind']=='L' for e in result['events']))
        active={o['lineage_node_id'] for o in result['retained_origins']}
        check(f'{last}_relations_only_current_supported_parents',all(e['parent_scope']=='external_market_producer'
            or e['parent_id'] in active for e in result['relations']))
        check(f'{last}_all_admission_intervals_causal',all(
            a['known_index']>=a['original_option_known_index'] and
            (a['valid_until_index'] is None or a['valid_until_index']>=a['known_index'])
            for n in result['nodes'] for a in n['admission_history']))
        check(f'{last}_finite_attempt_bound',result['replay_contact_attempts']<=result['diagnostics']['finite_bound']['contact_attempts_at_most'])
        source.write(f'stream_prefix_{last}.json',result)
        summaries.append(dict(last_closed_index=last,node127_status=node['status'],
            retained=len(active),withdrawals=len(result['resolved_late_role_withdrawals']),
            counts=result['diagnostics']['counts'],ledger_events=len(result['causal_state_ledger']),
            dependency_to127=[e for e in result['relations'] if e['parent_id']==node['id']]))
        print(last,node['status'],len(active),'withdrawals',len(result['resolved_late_role_withdrawals']),flush=True)
    source.write('real_prefix_verification.json',dict(checks=checks,results=summaries,
        seconds=monotonic()-started,module_SHA256=source.sha(path),
        source_SHA256=source.sha(source.SOURCE),working_selection_not_executed=True,
        old_runtime_and_Q_unchanged=True,semantics_is_engineering_hypothesis=True))

if __name__=='__main__':main()
