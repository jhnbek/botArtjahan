"""Small pure group/context controls; no discovery, PN, or selector replay."""
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import ast
import hashlib
import importlib
import importlib.util
import json
import sys

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
NEW = OUT.parent
T = NEW.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
BASE = T / 'distributed_limit_group_20261022'


def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p): return json.loads(p.read_text(encoding='utf-8'))


def load(name, path, package=False):
    spec = importlib.util.spec_from_file_location(name, path,
        submodule_search_locations=[str(path.parent)] if package else None)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def main():
    helper = NEW / 'candidate/engine/level_evidence_strength.py'
    old_helper = BASE / 'candidate/engine/level_evidence_strength.py'
    new = load('_separated_group_review', helper)
    old = load('_prior_group_review', old_helper)
    sys.path[:0] = [str(ROOT), str(T/'level_chop_context_20261014'),
                   str(T/'level_causal_lineage_20261014')]
    load('_separated_native_review', NEW/'candidate/__init__.py', True)
    selection = importlib.import_module('_separated_native_review.engine.level_selection')
    geometry = importlib.import_module('_separated_native_review.engine.level_structure')
    discovery = importlib.import_module('_separated_native_review.engine.level_discovery')
    p = discovery.DiscoveryParams()
    bars = [SimpleNamespace(open_time=i*86400000, open=103., high=104., low=102., close=103.) for i in range(12)]
    for i in (1,9): bars[i] = SimpleNamespace(open_time=i*86400000,open=103.,high=104.,low=100.,close=103.)
    bars[4] = SimpleNamespace(open_time=4*86400000,open=98.,high=99.,low=97.,close=98.)
    bars[5] = SimpleNamespace(open_time=5*86400000,open=98.,high=99.,low=97.,close=98.)
    events = [dict(index=i,known_index=i,kind='L',price=100.,atr=10.,role='touch',
                   confirms_level=True,entry_context_only=False) for i in (1,9)]
    contexts = selection.stopping_contexts(bars,100.,events,p)
    args = dict(contacts=events,contexts=contexts,price=100.,bars=bars,events=events)
    before = deepcopy(args)
    group = new.dense_stopping_group(**args)
    checks = {
        'separated_actual_tail_contexts_not_clean_hold': all(c['basis']=='rejection_tail' for c in contexts.values()),
        'prior_continuous_scan_refused_interrupted_fixture': old.dense_stopping_group(**args) is None,
        'new_group_accepts_gap_and_intervening_wrong_side_bodies': bool(group and group['indices']==[1,9]),
        'separated_group_known_after_last_actual_contact': bool(group and group['known_index']==9),
        'typed_group_does_not_claim_clean_hold_or_continuous_departure': bool(group and group['holding_mode']=='separated_ordinary_confirmations' and group['held_side_verified'] is False and group['continuous_holding_required'] is False and group['one_continuous_departure_claimed'] is False),
    }
    def trial(name, mutate, expected=False):
        a=deepcopy(args);mutate(a);r=new.dense_stopping_group(**a)
        checks[name]=(r is not None)==expected
        return r
    trial('one_contact_does_not_form_group',lambda a:a.update(contacts=a['contacts'][:1]))
    trial('duplicate_same_day_does_not_form_group',lambda a:a.update(contacts=[a['contacts'][0],deepcopy(a['contacts'][0])]))
    def change_kind(a):
        a['contacts'][1]['kind']='H';a['contexts'][9,'H']=a['contexts'].pop((9,'L'))
    trial('opposite_kinds_are_not_same_side_group',change_kind)
    trial('unknown_kind_refused',lambda a:a['contacts'][1].update(kind='X'))
    for field,value,label in [('known_index',12,'future_event'),('known_index',8,'event_before_bar'),('known_index',None,'missing_clock'),('index',True,'boolean_index')]:
        trial(label+'_refused',lambda a,f=field,v=value:a['contacts'][1].update({f:v}))
    trial('future_context_refused',lambda a:a['contexts'][9,'L'].update(known_index=12))
    trial('context_precedes_event_refused',lambda a:a['contexts'][9,'L'].update(known_index=8))
    delayed=trial('closed_delayed_context_allowed',lambda a:a['contexts'][9,'L'].update(known_index=11),True)
    checks['delayed_context_sets_joint_known_clock']=bool(delayed and delayed['known_index']==11)
    trial('missing_stopping_basis_refused',lambda a:a['contexts'][9,'L'].update(basis=None))
    trial('continuation_context_refused',lambda a:a['contexts'][9,'L'].update(continuation_context={'prior_index':8}))
    for role,entry in [('false_breakout',True),('false_breakout_two_bar',True),('chop',False)]:
        trial(role+'_participant_refused',lambda a,r=role,e=entry:a['events'].append(dict(index=9,indices=[9],kind='L',role=r,entry_context_only=e)))
    trial('chop_run_participant_refused',lambda a:a.update(chop_runs=[{'indices':[8,9]}]))
    trial('intervening_chop_not_entire_interval_veto',lambda a:a.update(chop_runs=[{'indices':[4,5]}]),True)
    trial('intervening_LP_preserved_without_group_veto',lambda a:a['events'].append(dict(index=4,indices=[4],kind='L',role='false_breakout',entry_context_only=True)),True)
    trial('price_span_tolerance_unchanged',lambda a:a['contacts'][1].update(price=100.3))
    reflected=deepcopy(args)
    for b in reflected['bars']:
        b.open,b.close,b.high,b.low=200-b.open,200-b.close,200-b.low,200-b.high
    for e in reflected['contacts']:e['kind']='H'
    reflected['contexts']={(i,'H'):c for (i,k),c in reflected['contexts'].items()}
    high=new.dense_stopping_group(**reflected)
    checks['HL_reflection_preserves_group_and_score']=bool(high and {k:v for k,v in high.items() if k!='kind'}=={k:v for k,v in group.items() if k!='kind'} and high['kind']=='H')
    checks['input_immutable']=args==before
    weak=deepcopy(bars)
    for i in (1,9):weak[i].open=weak[i].close=100.5
    weak_contexts=selection.stopping_contexts(weak,100.,events,p)
    weak_profile=geometry.level_profile(weak,100.,1,'L',atrs=[10.]*len(weak))
    checks['weak_separated_ordinary_contacts_keep_limit_type']='limit_level' in weak_profile['basis_tags']
    checks['type_not_automatic_stopping_strength']=all(c['basis'] is None for c in weak_contexts.values()) and new.dense_stopping_group(events,weak_contexts,100.,bars=weak,events=events) is None
    def functions(path):
        result={}
        for n in ast.parse(path.read_text(encoding='utf-8')).body:
            if not isinstance(n,ast.FunctionDef):continue
            if n.body and isinstance(n.body[0],ast.Expr) and isinstance(n.body[0].value,ast.Constant) and isinstance(n.body[0].value.value,str):n.body=n.body[1:]
            result[n.name]=ast.dump(n,include_attributes=False)
        return result
    old_funcs,new_funcs=functions(old_helper),functions(helper)
    checks['only_dense_group_function_changed']=set(old_funcs)==set(new_funcs) and [k for k in old_funcs if old_funcs[k]!=new_funcs[k]]==['dense_stopping_group']
    checks['stopping_contexts_departures_and_mirror_geometry_unchanged']=all(sha(BASE/'candidate'/f)==sha(NEW/'candidate'/f) for f in ('engine/level_selection.py','engine/level_structure.py','engine/continuation_context.py','engine/origin_salience.py'))
    checks['v29_exact_preferences_preserved']=all(read(NEW/'source_preferences_v30.json')[k]==v for k,v in read(T/'author_origin_salience_20261022/source_preferences_v29.json').items() if k not in ('sources','parent_binding','version_note'))
    primary=ROOT/'knowledge/catalog/lectures/21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0001.md'
    lines=primary.read_text(encoding='utf-8').splitlines()
    files={Path(__file__),helper,old_helper,primary,NEW/'author_reply.json',NEW/'source_preferences_v30.json',T/'author_origin_salience_20261022/source_preferences_v29.json'}
    for prefix in (BASE,NEW):
        files.update(prefix/'candidate'/f for f in ('engine/level_selection.py','engine/level_structure.py','engine/continuation_context.py','engine/origin_salience.py'))
    for module in tuple(sys.modules.values()):
        path=Path(getattr(module,'__file__','') or '')
        if path.is_file() and path.is_relative_to(ROOT) and path.suffix=='.py':files.add(path)
    verification=read(NEW/'result/verification.json')
    files.update(NEW/'result'/name for name in ('verification.json','author_evaluation.json'))
    report=dict(schema='separated_holding_independent_pure_review_v1',all_checks_passed=all(checks.values()),checks=checks,
        scope='Pure group/context and tiny level_profile fixtures; no 598/native/PN replay or promotion decision.',
        source_hashes={p.relative_to(ROOT).as_posix():sha(p) for p in sorted(files)},
        primary_context={'path':primary.relative_to(ROOT).as_posix(),'lines':[35,55],'text':'\n'.join(lines[34:55]),
            'interpretation':'Closer and more precise contacts strengthen a limit; the source gives no universal maximum gap or obligatory uninterrupted body path. Current explicit author reply revokes that requirement.'},
        observed_group=group,weak_fixture={'basis_tags':weak_profile['basis_tags'],'contexts':[{**c,'index':i,'kind':k} for (i,k),c in weak_contexts.items()]},
        conclusions=[
            'The new route removes continuity from group strength without relabelling interrupted history clean_hold. Existing numeric price precision and density are unchanged.',
            'Distinct ordinary contacts still need independent native stopping contexts for this strength route. Two weak separated contacts remain limit_level without automatically obtaining group strength.',
            'LP/CHOP participants and continuation contexts do not contribute. Intervening LP/CHOP is preserved and no longer erases unrelated ordinary stopping contacts.',
            'Existing clean_hold remains an optional short episode with unchanged special departure semantics; mirror confirmation remains separate.',
            'The first candidate is NOT promotable: the saved full replay returns the author-rejected 120321. Removing the group continuity condition also feeds newly eligible separated participants into unchanged dense-group density/body bonuses. Unchanged arithmetic does not make that broader scoring transfer source-authorized.',
            'The helper trusts native confirms_level/context production and supplied closed bars. Its forbidden member set remains whole-bar conservative; it does not restore opposite-kind or foreign-veto participants.',
            'No universal author score formula, new numeric gap/count rule, automatic full-corpus coverage, or production readiness follows from these tests.'],
        known_limitations=['No independent new OHLC discovery or all598 replay in this review; root owns those results.','Existing clean_limit_group, held_near_contact_support, and short clean_hold retain their narrower contracts. Their optional criteria are not general level existence requirements.'],
        saved_full_result={'counts':verification['counts'],'technical_checks_passed':verification['all_checks_passed'],
            'failed_author_constraints':verification['failed_author_constraints'],
            'passes_all_author_constraints':verification['passes_all_author_constraints'],
            'independently_rerun_here':False},
        required_followup='Separate group foundation/admission evidence from any compact-group quality bonus. Review the separate typed candidate independently; these pure controls do not certify it.',
        research_promotion_assessed=True,research_candidate_update_allowed=False,production_promotion_allowed=False)
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'all_checks_passed':report['all_checks_passed'],'count':len(checks),'failed':[k for k,v in checks.items() if not v],'report_sha256':sha(OUT/'review.json')},ensure_ascii=False))
    return 0 if report['all_checks_passed'] else 1


if __name__=='__main__': raise SystemExit(main())
