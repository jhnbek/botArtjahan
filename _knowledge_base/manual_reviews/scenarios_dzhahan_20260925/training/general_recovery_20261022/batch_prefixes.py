"""Bounded parallel independent prefix computations; failures are never cached."""
from common import *
from concurrent.futures import ThreadPoolExecutor,as_completed
import argparse
import os
import subprocess
import time

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--workers',type=int,default=3)
    args=parser.parse_args();assert 1<=args.workers<=3
    inventory=read(OUT/'inventory.json');assert inventory['all_checks_passed']
    for p,h in inventory['source_hashes'].items():assert sha(ROOT/p)==h,p
    indices=inventory['required_prefix_indices'];started=time.perf_counter()
    def run(index):
        folder=OUT/'prefixes'/f'prefix_{index}';summary=folder/'summary.json'
        if summary.exists():
            saved=read(summary)
            if saved['all_checks_passed'] and all(sha(ROOT/p)==h for p,h in saved['source_hashes'].items()):
                return index,0,dict(resumed_verified_catalog=True,seconds=saved['seconds'])
        folder.mkdir(parents=True,exist_ok=True)
        cmd=[sys.executable,'-X','utf8','-B',str(OUT/'prefix_worker.py'),'--index',str(index)]
        with (folder/'worker.log').open('w',encoding='utf-8') as log:
            result=subprocess.run(cmd,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
        saved=read(summary) if result.returncode==0 else {}
        return index,result.returncode,dict(seconds=saved.get('seconds'),
            certificates=saved.get('certificate_count'),log=rel(folder/'worker.log'))
    results=[]
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures={pool.submit(run,i):i for i in indices}
        for future in as_completed(futures):
            index,code,detail=future.result()
            results.append(dict(index=index,exit_code=code,**detail))
            print(dict(done=len(results),total=len(indices),index=index,code=code,
                       seconds=round(time.perf_counter()-started,1)),flush=True)
            write(OUT/'batch_progress.json',dict(total=len(indices),completed=results,
                elapsed_seconds=time.perf_counter()-started))
    failures=[r for r in results if r['exit_code']]
    if failures:raise RuntimeError('failed_prefixes: '+str(failures))
    catalogs={};bindings={rel(OUT/'inventory.json'):sha(OUT/'inventory.json'),rel(Path(__file__)):sha(Path(__file__))}
    for index in indices:
        folder=OUT/'prefixes'/f'prefix_{index}';summary=read(folder/'summary.json')
        assert summary['all_checks_passed']
        for p,h in summary['source_hashes'].items():assert sha(ROOT/p)==h,p
        bindings.update(summary['source_hashes']);bindings[rel(folder/'summary.json')]=sha(folder/'summary.json')
        catalogs[str(index)]=read(folder/'certificates.json')
    write(OUT/'catalogs.json',dict(catalogs=catalogs,source_hashes=bindings,
        all_checks_passed=True,required_prefixes=len(indices),seconds=time.perf_counter()-started,
        scope='all_baseline_qualifying_geometric_rejection_contexts',
        missing_trial_contexts_must_be_checked=True))
    print(dict(completed=len(indices),seconds=time.perf_counter()-started),flush=True)

if __name__=='__main__':main()
