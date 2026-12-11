"""Run the source-bound causal gate without overwriting the frozen review."""
import argparse
import importlib.util
from pathlib import Path
from checkpoint import OUT,ROOT,read,save,sha

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--snapshot',type=Path,required=True)
    parser.add_argument('--raw',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    module_path=OUT/'strength_review/causality_gate/evaluate.py'
    spec=importlib.util.spec_from_file_location('_source_causal_gate',module_path)
    gate=importlib.util.module_from_spec(spec);spec.loader.exec_module(gate)
    preferences=read(gate.PREFERENCES)
    case=gate.one(preferences['author_directional_reaction_attribution_reviews'],
                  lambda row:row['id']==gate.CASE_ID)
    market_path=ROOT/case['observation']['source_path']
    assert sha(gate.REPLY)==gate.REPLY_SHA
    assert sha(market_path)==case['observation']['source_sha256']
    paths=[args.snapshot.resolve(),args.raw.resolve(),gate.PREFERENCES,gate.REPLY,
           market_path,module_path,Path(__file__).resolve()]
    bindings={p.relative_to(ROOT).as_posix():sha(p) for p in paths}
    result=gate.evaluate(read(args.snapshot),read(args.raw),preferences,read(market_path))
    result.update(source_case_id=gate.CASE_ID,source_hashes=bindings,
        schema='reviewed_causal_credit_acceptance_v1',
        scope='Apr20 source-bound exclusion contract, not all reaction attribution',
        detector_or_model_modified=False)
    assert all(sha(ROOT/p)==h for p,h in bindings.items())
    save(args.output,result)
    print('PASS' if result['all_checks_passed'] else 'FAIL: reviewed causal credit remains unresolved')
    return 0 if result['all_checks_passed'] else 1

if __name__=='__main__':raise SystemExit(main())
