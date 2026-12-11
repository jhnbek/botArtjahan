"""Run the existing two pure priority helpers on saved closed profiles, no selector."""
from pathlib import Path
import ast,math,sys,copy
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import *
HERE=Path(__file__).resolve().parent
def main():
    path=BASE/'candidate/engine/level_structure.py';selection=BASE/'candidate/engine/level_selection.py'
    tree=ast.parse(path.read_text(encoding='utf-8'))
    selected=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ('same_price_zone','profile_priority')]
    scope={'isfinite':math.isfinite};exec(compile(ast.Module(body=selected,type_ignores=[]),str(path),'exec'),scope)
    cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='StructureParams')
    merge=next(ast.literal_eval(n.value) for n in cls.body if isinstance(n,ast.AnnAssign) and n.target.id=='merge_atr')
    selector=ast.parse(selection.read_text(encoding='utf-8'))
    caller=next(n for n in selector.body if isinstance(n,ast.FunctionDef) and n.name=='select_working_levels')
    constructors=[n for n in ast.walk(caller) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='StructureParams']
    assert len(constructors)==1 and not any(k.arg=='merge_atr' for k in constructors[0].keywords)
    snapshot_path=COVERAGE/'historical_availability/2025-12-17/snapshot.json'
    snap=read(snapshot_path);records={r['price']:r for r in snap['selection_audit']}
    rows=[records[p] for p in (115583.,115749.)]
    profiles=[r['independent_strength']['profile'] for r in rows];before=copy.deepcopy(profiles)
    priorities=[scope['profile_priority'](p,comparison_strength=r['strength_score']) for p,r in zip(profiles,rows)]
    first=next(i for i,(a,b) in enumerate(zip(*priorities)) if a!=b)
    mirror=profiles[1]['precise_mirror'];width=mirror['formation_atr']
    same=scope['same_price_zone'](profiles[0],profiles[1],SimpleNamespace(merge_atr=merge))
    ordinary=[{(e['index'],e['kind'],e['price']) for e in p['events'] if e.get('confirms_level')} for p in profiles]
    checks=dict(active_caller_uses_existing_merge_default=True,same_area=same,
        winner_priority_before_score=first==5 and priorities[1]<priorities[0],
        local_does_not_have_precise_mirror=not profiles[0].get('precise_mirror'),
        winner_mirror_known_before_asof=mirror['known_index']<snap['closed_D1_count'],
        actual_representative_matches=rows[0]['representative_price']==115749.,
        own_profiles_unchanged=profiles==before,
        both_profiles_already_contain_Oct26=(369,'H',115583.) in ordinary[0]&ordinary[1],
        current_leg_override_absent=not rows[0].get('own_current_leg_evidence'))
    report=dict(schema='same_area_local_reference_priority_diagnostic_v1',
        as_of_ms=snap['as_of_ms'],rows=[dict(price=r['price'],origin_date=r['bsu_time'],score=r['strength_score'],
            priority=[v if not isinstance(v,float) or math.isfinite(v) else 'infinity' for v in pr],
            precise_mirror=p.get('precise_mirror'),decision=r['decision'],reasons=r['reasons']) for r,p,pr in zip(rows,profiles,priorities)],
        price_gap=abs(rows[0]['price']-rows[1]['price']),existing_merge_atr=merge,formation_atr=width,merge_distance=merge*width,
        first_priority_difference_index=first,shared_ordinary_wicks=sorted(ordinary[0]&ordinary[1]),
        local_only_wicks=sorted(ordinary[0]-ordinary[1]),winner_only_wicks=sorted(ordinary[1]-ordinary[0]),
        conclusion='Representative selection ranks exact mirror before numeric own score; the Oct26 event already exists in both own profiles. No evidence was transferred by these pure helpers. The source branch only writes representative/decision metadata; it does not merge contact or reaction arrays.',
        implementation_changed=False,engine_discovery_runs=0,full_selector_runs=0,
        author_local_permission_is_not_working_priority=True,J0242_fixed=False,
        checks=checks,all_checks_passed=all(checks.values()),
        source_hashes={rel(p):sha(p) for p in [path,selection,snapshot_path,PREFS,Path(__file__)]})
    save(HERE/'report.json',report);assert report['all_checks_passed']
    print(json.dumps(dict(pass_=True,checks=len(checks),first_priority_difference=first,merger_changed=False)))
if __name__=='__main__':main()
