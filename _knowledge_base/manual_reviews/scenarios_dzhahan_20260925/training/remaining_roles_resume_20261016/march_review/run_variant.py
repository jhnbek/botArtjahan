"""Full isolated March-own-role replay with frozen before/after verification."""
from trace import *
from copy import deepcopy
from dataclasses import asdict
import subprocess
from hashlib import sha256

def main():
    started=monotonic()
    package='_march_full_variant'
    dest=OUT.parent/'candidate_march'
    spec=importlib.util.spec_from_file_location(package,dest/'__init__.py',submodule_search_locations=[str(dest)])
    module=importlib.util.module_from_spec(spec);sys.modules[package]=module;spec.loader.exec_module(module)
    snapshot=importlib.import_module(package+'.snapshot')
    selection=importlib.import_module(package+'.engine.level_selection')
    context=importlib.import_module(package+'.engine.historical_PN_context')
    before=json.loads((BASE/'result/snapshot.json').read_text(encoding='utf-8'))
    captured={};build=context.build_historical_PN_context;select=selection.select_working_levels
    def capture_context(*args,**kwargs):
        result=build(*args,**kwargs);captured['context']=deepcopy(result);return result
    def capture_selection(bars,levels,p,audit=None):
        captured['preselection']=[asdict(x) for x in deepcopy(levels)]
        return select(bars,levels,p,audit=audit)
    context.build_historical_PN_context=capture_context
    selection.select_working_levels=capture_selection
    try:new=snapshot.discover_author_daily_levels(raw,before['as_of_ms'])
    finally:context.build_historical_PN_context=build;selection.select_working_levels=select
    result_dir=OUT.parent/'march_result';result_dir.mkdir(exist_ok=True)
    def write(name,value):(result_dir/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    write('snapshot.json',new);write('preselection.json',captured['preselection']);write('historical_PN_context.json',captured['context'])
    a={r['price']:r for r in before['selection_audit']};b={r['price']:r for r in new['selection_audit']}
    keep=lambda rows:{p for p,r in rows.items() if r['decision']=='kept'}
    protected=[107432.6,123742.2,125849.7,94000,81787,117896.7,58042.6]
    proc=subprocess.run([sys.executable,'-X','utf8','-B',str(BASE/'evaluate_preferences.py'),'--snapshot',str(result_dir/'snapshot.json')],capture_output=True,text=True,encoding='utf-8',cwd=ROOT)
    if proc.returncode:raise RuntimeError(proc.stderr)
    pairs=json.loads(proc.stdout);write('author_pairs.json',pairs)
    role_changes=[dict(price=p,before=a[p]['confirmed_inflection'],after=r['confirmed_inflection'],witness=r.get('own_channel_origin_evidence')) for p,r in b.items() if a[p]['confirmed_inflection']!=r['confirmed_inflection']]
    checks=dict(all597_identities_unchanged=len(a)==len(b)==597 and a.keys()==b.keys() and all((r['bsu_time'],r['bsu_index'])==(a[p]['bsu_time'],a[p]['bsu_index']) for p,r in b.items()),
        preselection_equal=captured['preselection']==json.loads((BASE/'result/preselection.json').read_text(encoding='utf-8')),
        PN_context_equal=json.loads(json.dumps(captured['context']))==json.loads((BASE/'result/historical_PN_context.json').read_text(encoding='utf-8')),
        seven_protected_unchanged=all(p in keep(b) and b[p]['bsu_time']==a[p]['bsu_time'] and b[p]['confirmed_inflection']==a[p]['confirmed_inflection'] for p in protected),
        six_rejected_neighbors_still_rejected=not keep(b).intersection([119844.9,120321,117374.5,116998,76200.9,108955.5]),
        exact_preferences_pass=pairs['passes_author_selection_constraints'],
        no_reaction_episode_changes=all(r['reaction_episodes']==a[p]['reaction_episodes'] for p,r in b.items()),
        admission_originally_independent=all(r.get('origin_evidence_before_channel_role',r.get('origin_evidence_before_current_leg',r['origin_evidence']))['valid']==a[p].get('origin_evidence_before_current_leg',a[p]['origin_evidence'])['valid'] for p,r in b.items()))
    summary=dict(schema='March_selector_own_role_full_replay_v1',checks=checks,all_checks_passed=all(checks.values()),before_count=len(keep(a)),after_count=len(keep(b)),
        selected_added=sorted(keep(b)-keep(a)),selected_removed=sorted(keep(a)-keep(b)),role_changes=role_changes,
        changed_scores=[dict(price=p,before=a[p]['strength_score'],after=r['strength_score']) for p,r in b.items() if r['strength_score']!=a[p]['strength_score']],
        no_promotion=True,elapsed_seconds=monotonic()-started)
    write('summary.json',summary);print(json.dumps(summary,ensure_ascii=False,indent=2),flush=True)

if __name__=='__main__':main()
