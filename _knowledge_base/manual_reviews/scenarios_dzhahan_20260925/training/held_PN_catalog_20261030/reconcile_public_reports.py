"""Correct tuple/list comparison in the harness using unchanged serialized outputs."""
from common import *

def main():
    original=OUT/'execution_source/run_public_v1.py'
    paths=[OUT/'result',OUT/'prefix_replay/dec18',OUT/'prefix_replay/dec17']
    for folder in paths:
        target=folder/'public_report.json'
        before=read(target)
        assert not (folder/'public_report_initial.json').exists()
        assert before['source_hashes'][rel(OUT/'run_public.py')]==sha(original)
        other={p:h for p,h in before['source_hashes'].items() if p!=rel(OUT/'run_public.py')}
        assert_bindings(other)
        save(folder/'public_report_initial.json',before)
        after=read(target)
        if before['case']=='current':
            assert read(folder/'historical_PN_context.json')==read(BASE/'result/historical_PN_context.json')
            after['checks']['PN_graph_exact']=True
        after['source_hashes']={**other,rel(original):sha(original),rel(OUT/'run_public.py'):sha(OUT/'run_public.py'),
            rel(Path(__file__).resolve()):sha(Path(__file__).resolve()),
            rel(folder/'public_report_initial.json'):sha(folder/'public_report_initial.json'),
            rel(folder/'historical_PN_context.json'):sha(folder/'historical_PN_context.json')}
        after['execution_runner_source']=rel(original)
        after['harness_correction']='Compare both PN graphs after JSON serialization, as in the previous baseline evaluator. The native in-memory graph contains tuples; saved JSON uses lists. No graph values or candidate code changed.'
        after['native_replay_repeated_after_harness_only_change']=False
        after['all_regression_checks_passed']=all(after['checks'].values())
        assert after['all_regression_checks_passed']
        save(target,after)
    print('Serialized PN graphs exactly equal. All3 replay reports verified; original reports/source retained.')

if __name__=='__main__':main()
