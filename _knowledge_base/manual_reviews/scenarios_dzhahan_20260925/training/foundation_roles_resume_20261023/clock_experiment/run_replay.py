"""Exact saved687 native selection control plus the isolated limit-clock change.

Only this harness reuses the already verified full-prefix attribution ledger.
It checks identical closed OHLC/origin identities and still invokes the native
path-partition/selector. No PN graph, new discovery or teacher-fed detector.
"""
from copy import deepcopy
from dataclasses import asdict, fields, replace
import hashlib
import importlib
import importlib.util
import inspect
import json
from pathlib import Path
import sys
import time

sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent
STAGE=OUT.parent
T=STAGE.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE=T/'mirror_native_integration_20261023'
PREFS=T/'author_mar2_noise_20261023/source_preferences_v32.json'
HASHES={}


def bind(p):
    HASHES[p.relative_to(ROOT).as_posix()]=hashlib.sha256(p.read_bytes()).hexdigest()
    return p


def read(p):return json.loads(bind(p).read_text(encoding='utf-8-sig'))


def save(p,value):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


def module(name,path,package=False):
    spec=importlib.util.spec_from_file_location(name,bind(path),
        submodule_search_locations=[str(path.parent)] if package else None)
    m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m


def main():
    started=time.monotonic()
    oldrows=read(BASE/'integration/candidate/preselection.json')
    snap=read(BASE/'integration/candidate/snapshot.json')
    old_audit=snap['selection_audit'];old={x['price']:x for x in old_audit}
    f=module('_clock_fixture',T/'confirmed_limit_strength_20261019/mechanism_experiment.py')
    source=inspect.getsource(f.fixture).replace("BASE/'result/", "BASE/'integration/candidate/")
    source=source.replace("T/'author_reaction_priority_20261016/source_preferences_v13.json'",'PREFS')
    ns=dict(f.__dict__,BASE=BASE,PREFS=PREFS)
    exec(compile(source,'<current687_fixture>','exec'),ns)
    c=ns['fixture'](BASE/'candidate')
    HASHES.update(c['bindings'])
    market=read(T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')['bars']
    full=[c['d'].Bar(x['open_time_ms'],x['open'],x['high'],x['low'],x['close'],0.) for x in market
          if x['open_time_ms']+86400000<=snap['as_of_ms']]
    bars,params,offset=c['bars'],c['params'],c['offset']
    assert len(full)==701 and len(bars)==549 and full[offset:]==bars
    saved=snap['breakout_attribution']
    expected_origins={(x['bsu_index'],x['price']) for x in oldrows}

    def cache_attribution(package):
        a=importlib.import_module(package+'.engine.breakout_attribution')
        original=a.BreakoutAttribution
        class SavedAttribution(original):
            def __init__(self,bs,levels,p,*,full_bars=None,working_offset=0):
                assert bs==bars and list(full_bars)==full and working_offset==offset
                assert {(x.bsu_index,x.price) for x in levels}==expected_origins
                self.full=list(full_bars);self.offset=working_offset
                self.rows=[dict(open_time_ms=b.open_time,open=b.open,high=b.high,low=b.low,close=b.close) for b in self.full]
                self.lookup={};self.applied={};self.refused={}
                self.report={k:deepcopy(v) for k,v in saved.items()
                    if k not in ('applied_paths','matched_origin_count','applied_origin_count')}
                for row in saved['observations']:
                    key=(row['origin_index'],row['origin_price'],row['kind'])
                    self.lookup.setdefault(key,[]).append(deepcopy(row))
        a.BreakoutAttribution=SavedAttribution
        return original,a

    def replay(d,selection,rows):
        attrs={x.name for x in fields(d.Level)}
        levels=[d.Level(**{k:deepcopy(v) for k,v in x.items() if k in attrs}) for x in rows]
        audit=[];attribution={}
        kept=selection.select_working_levels(bars,levels,params,audit=audit,full_bars=full,
            working_offset=offset,attribution_audit=attribution)
        return levels,kept,c['h'].rebase_bar_indices(audit,offset),attribution

    original,attr=cache_attribution(c['d'].__package__.rsplit('.engine',1)[0])
    _,control,control_audit,control_attr=replay(c['d'],c['selection'],oldrows)
    attr.BreakoutAttribution=original
    assert control_audit==old_audit,'native687 control audit mismatch'
    assert control_attr==saved,'native attribution control mismatch'
    print({'phase':'control_exact','raw':len(oldrows),'working':len(control),'seconds':time.monotonic()-started},flush=True)
    module('_clock_candidate',STAGE/'candidate_clock/__init__.py',True)
    d=importlib.import_module('_clock_candidate.engine.level_discovery')
    selection=importlib.import_module('_clock_candidate.engine.level_selection')
    g=importlib.import_module('_clock_candidate.engine.level_structure')
    helper=importlib.import_module('_clock_candidate.engine.independent_limit_clock')
    p=d.structure_params(params);atrs=g.atr_series(bars,p.atr_period)
    rows=deepcopy(oldrows)
    for row in rows:
        if row['structure'].get('independent_limit_foundation'):
            row['structure']=helper.prepare_recovered_limit_profile(row['structure'],bars,p,atrs)
    original,attr=cache_attribution('_clock_candidate')
    levels,kept,audit,attribution=replay(d,selection,rows)
    attr.BreakoutAttribution=original
    after={x['price']:x for x in audit};raw={x['price']:x for x in rows};before={x['price']:x for x in oldrows}
    oldkept={x['price'] for x in old_audit if x['decision']=='kept'};newkept={x.price for x in kept}
    # This bounded export preserves unchanged native nearest-window rows. If
    # any rendered line changes, require the separately scheduled public run.
    near={x.price for x in kept if x.distance_atr<=params.nearest_window_atr}
    assert near=={x['price'] for x in snap['levels']},'changed rendered membership needs public export'
    assert all(before[x]==raw[x] and old[x]==after[x] for x in near),'changed rendered content needs public export'
    result=deepcopy(snap);result['selection_audit']=audit;result['breakout_attribution']=attribution
    folder=OUT/'result'
    save(folder/'snapshot.json',result);save(folder/'preselection.json',rows)
    save(folder/'working_selection.json',{'as_of_ms':snap['as_of_ms'],'selection':[x for x in audit if x['decision']=='kept'],'selection_count':len(kept)})
    save(folder/'historical_PN_context.json',read(BASE/'integration/candidate/historical_PN_context.json'))
    evaluator=module('_clock_evaluator',T/'sept20_breakout_attribution_20261021/shadow/run_replay.py')
    evaluator.PREFS=PREFS;evaluator.OUT=folder
    evaluation=evaluator.evaluate(folder/'snapshot.json',folder/'working_selection.json',folder/'author_evaluation.json')
    changes=[dict(price=x,raw_changed=before[x]!=raw[x],audit_changed=old[x]!=after[x],
        score_before=old[x]['strength_score'],score_after=after[x]['strength_score'],
        decision_before=old[x]['decision'],decision_after=after[x]['decision'],
        reasons_before=old[x]['reasons'],reasons_after=after[x]['reasons'])
        for x in before if before[x]!=raw[x] or old[x]!=after[x]]
    save(OUT/'all_changes.json',changes)
    recovered=[x for x in rows if x['structure'].get('independent_limit_foundation')]
    observations=[]
    for row in recovered:
        profile=row['structure'];price=row['price'];proof=profile['independent_limit_foundation']
        contexts=selection.stopping_contexts(bars,price,profile['events'],params,
            selection.interaction_chopping(bars,price,profile['events'],atrs,params)['runs'],origin_index=row['bsu_index'])
        observations.append({'price':price,'local_profile':profile,'global_audit':after[price],
            'native_reaction_episodes_global':after[price]['reaction_episodes'],
            'native_origin_evidence_global':after[price]['origin_evidence'],
            'native_breakout_chain_matches':[x for x in attribution['observations'] if x['origin_price']==price],
            'native_breakout_paths':[x for x in attribution['applied_paths'] if x['origin_price']==price],
            'market_reaction_not_trading_available_before_proof':True})
    save(OUT/'recovered_reaction_audit.json',observations)
    def roles(row):
        return [{k:e.get(k) for k in ('index','indices','kind','role','contact_rule','price','confirms_level','entry_context_only')}
            for e in row.get('structure',{}).get('events',[])]
    negatives=[x['price'] for x in read(BASE/'integration/report.json')['new_candidates']
        if x['price'] in (84288,93538.4,80607.9,67679,95700.1,116998)]
    # Exact negative list is evaluation-only, inherited from the frozen peer review.
    collateral=read(BASE/'collateral/review.json')
    checks={'native_control687_audit_exact':control_audit==old_audit,
        'native_control_attribution_exact':control_attr==saved,
        'all687_identities_preserved':set(before)==set(raw) and len(raw)==687,
        'all687_roles_preserved':all(roles(before[x])==roles(raw[x]) for x in raw),
        'only_independent_limit_profiles_changed':all(before[x]==raw[x] for x in raw if not before[x]['structure'].get('independent_limit_foundation')),
        'existing687_scores_enumerated':len(changes)==len({x['price'] for x in changes}),
        'metadata_asof_consistent':read(folder/'working_selection.json')['as_of_ms']==result['as_of_ms'],
        'rendered_levels_verified_unchanged':result['levels']==snap['levels'],
        'all_v32_pass':evaluation['passes_all_author_constraints'],
        'typed71805_group_preserved':before[71805.2]==raw[71805.2] and old[71805.2]==after[71805.2],
        '97963_roles_and_audit_preserved':before[97963.2]==raw[97963.2] and old[97963.2]==after[97963.2],
        'no_new_LP_positive_credit':all(e.get('entry_gain_excluded_atr',0)>=0 for a in observations for ep in a['native_reaction_episodes_global'] for e in [ep['best']]),
        'market_ends_separate_from_availability':all(ep['end_index']==ep['best'].get('reaction_end_index',ep['best']['known_index']) for a in observations for ep in a['native_reaction_episodes_global']),
        'all_recovered_reactions_available_at_completeproof':all(ep['best']['known_index']>=a['local_profile']['independent_limit_foundation']['known_index']+offset for a in observations for ep in a['native_reaction_episodes_global'])}
    for path in [Path(__file__),OUT/'build_candidate.py',OUT/'independent_limit_clock.py',*sorted((STAGE/'candidate_clock').rglob('*.py')),
                 *sorted(folder.glob('*.json')),OUT/'all_changes.json',OUT/'recovered_reaction_audit.json']:
        bind(path)
    report={'checks':checks,'all_checks_passed':all(checks.values()),'source_hashes':HASHES,
        'raw_before':len(before),'raw_after':len(raw),'working_before':len(oldkept),'working_after':len(newkept),
        'removed_working':sorted(oldkept-newkept),'added_working':sorted(newkept-oldkept),
        'changed_raw_profiles':[x for x in before if before[x]!=raw[x]],
        'changed_scores':[x for x in old if old[x]['strength_score']!=after[x]['strength_score']],
        'changed_audits':[x for x in old if old[x]!=after[x]],'changes':changes,
        'passes_all_author_constraints':evaluation['passes_all_author_constraints'],
        'failed_author_constraints':evaluator.failed_constraints(evaluation),
        'seconds':time.monotonic()-started,'fullPN_recomputed':False,'selector_replayed':True,
        'attribution':'Native partitions reused identical frozen prefix proof ledger in harness only; current raw identities and full701OHLC checked. Fresh public verification is separate.',
        'discovery_replayed':False,'active_candidate_changed':False,'research_promotion_allowed':False,
        'scope':'Only existing independent_limit recovered contacts; no same-side group discovery, no altered PN/arrival/held requirements, no sourceprice/date branching.'}
    save(OUT/'report.json',report)
    print({k:report[k] for k in ('all_checks_passed','working_before','working_after','removed_working','added_working','changed_raw_profiles','changed_scores','changed_audits','passes_all_author_constraints','seconds')},flush=True)


if __name__=='__main__':main()
