"""One bounded weak-local hypothesis; saved598 selector replay, no PN discovery.

Writes experiment.json and proposal/level_selection_experiment.py only.
"""
from copy import deepcopy
from dataclasses import fields
import hashlib
import importlib
import importlib.util
import json
from pathlib import Path
import sys

sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
T=ROOT/'_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training'
BASE=T/'author_90025_review_20261019'
RAW=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
bindings={}
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def bind(p): bindings[p.relative_to(ROOT).as_posix()]=sha(p);return p
def read(p): return json.loads(bind(p).read_text(encoding='utf-8-sig'))
def load(name,path,package=False):
    spec=importlib.util.spec_from_file_location(name,path,
        submodule_search_locations=[str(path.parent)] if package else None)
    module=importlib.util.module_from_spec(spec);sys.modules[name]=module;spec.loader.exec_module(module)
    return module
def main():
    rows=read(BASE/'result/preselection.json');snapshot=read(BASE/'result/snapshot.json')
    market=read(RAW)['bars'];lineage=read(BASE/'result/historical_PN_context.json')
    prefs=read(BASE/'source_preferences_v15.json')
    oldprefs=read(T/'author_reaction_priority_20261016/source_preferences_v13.json')
    read(T/'author_local_strength_20261019/author_reply.json')
    sys.path[:0]=[str(ROOT),str(T/'level_chop_context_20261014'),str(T/'level_causal_lineage_20261014')]
    name='_weak_local_bounded_replay';load(name,BASE/'candidate/__init__.py',True)
    d=importlib.import_module(name+'.engine.level_discovery')
    h=importlib.import_module(name+'.engine.level_history')
    selector=importlib.import_module(name+'.engine.level_selection')
    full=[d.Bar(x['open_time_ms'],x['open'],x['high'],x['low'],x['close'],0.)
          for x in market if x['open_time_ms']+86400000<=snapshot['as_of_ms']]
    bars,history=h.daily_level_history(full,interval='1d',as_of_ms=snapshot['as_of_ms'])
    capture={}
    class Stop(Exception):pass
    def intercept(bars,preferred,params):
        capture['params']=sys._getframe(1).f_locals['p'];raise Stop()
    original=d.discover_strong_levels;d.discover_strong_levels=intercept
    try:d._discover_levels_in_window(bars,d.DiscoveryParams(),historical_PN_context=lineage)
    except Stop:pass
    finally:d.discover_strong_levels=original
    params=capture['params'];keys={f.name for f in fields(d.Level)}
    def replay(fn):
        levels=[d.Level(**{k:deepcopy(v) for k,v in row.items() if k in keys}) for row in rows]
        audit=[];selected=fn(bars,levels,params,audit=audit)
        return selected,audit
    baseline_levels,baseline=replay(selector.select_working_levels)
    assert h.rebase_bar_indices(baseline,history['start_index'])==snapshot['selection_audit']
    helper=load('_weak_local_hypothesis',OUT/'proposal/weak_local_origin.py')
    text=bind(BASE/'candidate/engine/level_selection.py').read_text(encoding='utf8')
    marker="    eligible = [v for v in eligible if records[v.price]['decision'] != 'rejected']"
    assert text.count(marker)==1
    text=text.replace(marker,"    eligible = mark_weak_local_origins(bars, eligible, records, profiles)\n"+marker)
    proposal=OUT/'proposal/level_selection_experiment.py';proposal.write_text(text,encoding='utf8')
    namespace=dict(selector.__dict__);namespace['mark_weak_local_origins']=helper.mark_weak_local_origins
    exec(compile(text,str(proposal),'exec'),namespace)
    selected,audit=replay(namespace['select_working_levels'])
    old={a['price']:a for a in baseline};new={a['price']:a for a in audit}
    before={x.price for x in baseline_levels};after={x.price for x in selected}
    targets=[]
    for pref in oldprefs['preferences']:
        if not pref.get('exact_origin_learning_eligible'):continue
        a=pref['preferred']['reference_price'];b=pref['disfavored']['reference_price']
        targets.append({'id':pref['id'],'preferred_price':a,'other_price':b,
                        'entire_audits_unchanged':old.get(a)==new.get(a) and old.get(b)==new.get(b)})
    def compact(a):
        return {k:deepcopy(a[k]) for k in ('price','bsu_index','bsu_time','decision','reasons','strength_score',
            'representative_price','stronger_price','weak_local_origin_hypothesis') if k in a}
    changed=[{'price':price,'before':compact(old[price]),'after':compact(new[price])}
             for price in new if old[price]!=new[price]]
    flagged=[compact(a) for a in audit if a.get('weak_local_origin_hypothesis')]
    checks=[{'name':'saved598_baseline_audit_exact','passed':len(rows)==598},
        {'name':'all10_exact_constraints_entire_audits_unchanged',
         'passed':len(targets)==10 and all(x['entire_audits_unchanged'] for x in targets)},
        {'name':'90025_remains_selected','passed':90025. in after},
        {'name':'83774_raw_origin_preserved','passed':83774.3 in new},
        {'name':'all_strength_scores_unchanged','passed':all(old[p]['strength_score']==new[p]['strength_score'] for p in old)},
        {'name':'LP_and_stopping_roles_unchanged','passed':all(old[p]['stopping_contacts']==new[p]['stopping_contacts']
                 and old[p]['reaction_episodes']==new[p]['reaction_episodes'] for p in old)},
        {'name':'input_hashes_unchanged','passed':all(sha(ROOT/p)==digest for p,digest in bindings.items())}]
    for p in [Path(__file__),OUT/'proposal/weak_local_origin.py',proposal,
              BASE/'candidate/engine/level_evidence_strength.py',BASE/'candidate/engine/level_structure.py']:
        bind(p)
    primary=bind(ROOT/'knowledge/catalog/lectures/21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0002.md')
    target_origin=next(row for row in rows if row['price']==83774.3)
    target_bar=bars[target_origin['bsu_index']]
    report={'schema':'bounded_weak_local_origin_hypothesis_v1','status':'experimental_not_promoted',
        'scope':'Current closed-cutoff saved598 native selector replay; no full PN or new discovery.',
        'checks':checks,'all_technical_checks_passed':all(x['passed'] for x in checks),
        'counts':{'raw':len(rows),'baseline_selected':len(before),'experiment_selected':len(after),'initially_eligible_flagged':len(flagged),'audit_rows_changed':len(changed)},
        'selected_removed':sorted(before-after),'selected_added':sorted(after-before),
        'flagged_local_indices':flagged,'audit_changes_local_indices':changed,'old10_constraints':targets,
        'target_83774_excluded':83774.3 not in after,'target_83774_raw_preserved':83774.3 in new,
        '90025_selected':90025. in after,'85211_1_selected':85211.1 in after,
        'unanswered_84244_newly_selected':84244. in after-before,
        'newly_selected_identities':[{'price':p,'bsu_index':new[p]['bsu_index'],
            'bsu_time':new[p]['bsu_time'],'strength_score':new[p]['strength_score'],
            'origin_evidence':new[p]['origin_evidence'],'reaction_episodes':new[p]['reaction_episodes']}
            for p in sorted(after-before)],
        'Apr6_bar_geometry':{'open':target_bar.open,'high':target_bar.high,'low':target_bar.low,'close':target_bar.close,
            'origin_quote_inside_83518_88560_channel':83518.5<target_bar.high<88560.1,
            'entire_bar_inside_that_channel':target_bar.low>=83518.5 and target_bar.high<=88560.1,
            'close_exits_below_that_channel':target_bar.close<83518.5,
            'interpretation':'The feature describes the quoted High, not a whole candle contained in chop.'},
        'primary_scope':{'path':primary.relative_to(ROOT).as_posix(),'lines':[449,499],
            'supports':'A weak local interior can remain local after later confirmations; clear channel boundaries matter.',
            'does_not_support':'A universal ban on every interior quote or every mirror without own reaction; local continuation outside channel chop is expressly allowed.'},
        'conclusion':'Do not integrate this gate from this result alone. It removes the supervised Apr6 identity but selects nearby Dec1/83755.3, leaves85211.1 rejected, and changes two unrelated working identities. It does not establish the requested general distinction between weak local response and the author channel boundary.',
        'formula':'After unchanged existing channel scoring: no own foundation/stop/PN/turn/held-limit/channel; all strength episodes strictly later and not clean_hold; origin quote strictly inside retrospectively available channel with two independently eligible boundaries. No price/date or author labels enter the helper.',
        'limitations':['The author Feb25-Mar21 prewindow reaction context is not yet independently proven by this gate.',
            'Existing channel at current cutoff is not claimed available at origin or at every historical reaction.',
            'Origin quote inside a channel is not proof the entire origin bar is inside chop: Apr6 closes below its observed channel lower boundary.',
            'Replacing Apr6 by the Dec1 low reanchors its late reaction and does not demonstrate author channel85211 preference.',
            '85211.1 is an observed robot wick near manual85211, not a newly assigned author BSU.',
            'Unknown newly selected lines require review; raw existence is preserved for every candidate.',
            'This gate is a conservative engineering hypothesis, not a universal interpretation of every local mirror.'],
        'promotion_allowed':False,'production_promotion_allowed':False,'source_hashes':bindings}
    (OUT/'experiment.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps({k:report[k] for k in ('counts','selected_removed','selected_added','all_technical_checks_passed','unanswered_84244_newly_selected')}))
if __name__=='__main__':main()
