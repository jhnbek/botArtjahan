"""Complete the existing full-D1 plan across underrepresented markets first, using its original snapshot entry point."""
from argparse import ArgumentParser
from collections import Counter
from candidate_validation import HERE, read, jobs, digest
from december_selection import algorithm, run, publish_record
from snapshot_runtime_check import cached_geometry


def plan():
    original=read(HERE/"december_full_replay_plan.json")
    keys=set(original["possible"]+original["negative_controls"]+original["named"])
    by_symbol=lambda key:key.partition("_")[0]
    def arms(key):
        return [arm for arm in ("base","trial") if (HERE/"december_full"/arm/(key+".json")).is_file()]
    labels=jobs()
    possible=set(original["possible"])
    tests={key for key, row in labels.items() if any(v["split"]=="test" for v in row["labels"])}
    available={key:arms(key) for key in keys}
    paired=[k for k in keys if len(available[k])==2]
    counts=Counter(map(by_symbol,paired))
    remaining=keys-set(paired)
    ordered=[]
    while remaining:
        def priority(key):
            return counts[by_symbol(key)],-len(available[key]),key not in tests,key not in possible,key
        key=min(remaining,key=priority)
        ordered.append(key)
        counts[by_symbol(key)]+=1
        remaining.remove(key)
    return paired,ordered


def main(args):
    paired,queue=plan()
    if args.count is not None:queue=queue[:args.count]
    folder=HERE/"full_scope_runtime"
    folder.mkdir(exist_ok=True)
    for key in queue:
        for arm in ("base","trial"):
            path=HERE/"december_full"/arm/(key+".json")
            if path.exists():continue
            fn,version,_=algorithm(arm)
            with cached_geometry(fn) as counts:
                result=run((key,"full",arm))
            f=read(path)
            assert f["configuration"]["key"]==key and f["configuration"]["code"]==version
            assert set(f["public"])<=set(f["working"])
            publish_record(folder/(key+"_"+arm+".json"),dict(market_date=key,arm=arm,
                algorithm=version,normal_result_sha256=digest(path),pure_function_cache=dict(counts),
                parameters=digest(HERE/"snapshot_runtime_check.py"),runner=digest(HERE/"remaining_full_scope.py")))
            print(result,flush=True)


if __name__=="__main__":
    p=ArgumentParser()
    p.add_argument("--count",type=int)
    args=p.parse_args()
    main(args)
