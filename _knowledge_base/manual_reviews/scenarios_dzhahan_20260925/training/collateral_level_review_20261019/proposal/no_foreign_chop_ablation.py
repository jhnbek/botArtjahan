"""One scope ablation: retain LP restrictions/held comparison, omit foreign chop.

Diagnostic only. No threshold tuning, source edits, full discovery or PN graph.
"""
from copy import deepcopy
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
NEW=HERE.parent
T=NEW.parent
OLD=T/'confirmed_limit_strength_20261019'
spec=importlib.util.spec_from_file_location('_collateral_frozen_harness',OLD/'mechanism_experiment.py')
m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m)

def main():
    c=m.fixture()
    fn,diagnostics,edges,_=m.experiment_selector(c,False,True)
    levels,selected,audit=m.replay(c,fn)
    after={x['price']:x for x in audit};kept={x.price for x in selected}
    original={x['price']:x for x in c['snap']['selection_audit']};oldkept={p for p,x in original.items() if x['decision']=='kept'}
    restricted=json.loads((OLD/'result/working_selection.json').read_text(encoding='utf8'))
    restrictedkept={x['price'] for x in restricted['selection']}
    old10=[]
    for pref in c['prefs']['preferences']:
        if pref.get('exact_origin_learning_eligible'):
            x=pref['preferred']['reference_price'];y=pref['disfavored']['reference_price']
            old10.append({'id':pref['id'],'passes':x in kept and y not in kept})
    targets=(68839.,80092.3,88539.9,100688.,104203.9,83774.3,84244.,83755.3,85211.1,90025.,95700.1)
    observations={str(p):{'selected':p in kept,'score':after[p]['strength_score'],'reasons':after[p]['reasons'],
        'reaction_endpoints':[(x['best']['index']+c['offset'],x['best']['kind']) for x in after[p]['reaction_episodes']]} for p in targets}
    checks=[{'name':'raw598_profiles_preserved','passed':len(levels)==598 and all(l.structure==r['structure'] for l,r in zip(levels,c['rows']))},
        {'name':'old10_preserved','passed':len(old10)==10 and all(x['passes'] for x in old10)},
        {'name':'90025_preserved','passed':90025. in kept},
        {'name':'85211_held_boundary_selected','passed':85211.1 in kept}]
    paths=[Path(__file__),OLD/'mechanism_experiment.py',OLD/'proposal/isolated_reaction_strength.py',OLD/'result/working_selection.json']
    bindings=deepcopy(c['bindings']);bindings.update({p.relative_to(m.ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in paths})
    report={'schema':'foreign_chop_scope_ablation_v1','scope':'omit_foreign_chop_only_keep_exact_LP_and_held_comparison',
        'checks':checks,'all_technical_checks_passed':all(x['passed'] for x in checks),'raw_count':len(levels),'selected_count':len(kept),
        'removed_from_baseline':sorted(oldkept-kept),'added_to_baseline':sorted(kept-oldkept),
        'restored_relative_to_restricted_trial':sorted(kept-restrictedkept),
        'removed_relative_to_restricted_trial':sorted(restrictedkept-kept),
        'old10':old10,'observations':observations,
        'known_author_negative_checks':{'Apr6_absent':83774.3 not in kept,'Apr5_absent':84244. not in kept,
            'Dec1_absent':83755.3 not in kept,'J237_May3_absent':95700.1 not in kept},
        'full_PN_recomputed':False,'full_native_discovery_rerun':False,
        'selection_promotion_allowed':False,'accepted_fix':False,
        'interpretation':'This isolates the scope of foreign chop; restored lines are not author approvals. Any known negative becoming selected blocks this ablation as a final correction.',
        'source_hashes':bindings}
    m.write(HERE/'no_foreign_chop_ablation.json',report)
    m.write(HERE/'no_foreign_chop_audit_global.json',c['h'].rebase_bar_indices(audit,c['offset']))
    print(json.dumps({k:report[k] for k in ('all_technical_checks_passed','selected_count','removed_from_baseline','added_to_baseline','restored_relative_to_restricted_trial','known_author_negative_checks','observations')}))
if __name__=='__main__':main()
