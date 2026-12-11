"""Verify the sole selected author-ATR model under the corrected active runtime.

Reuses frozen causal replay helpers, not their historical model choices.
Old code bindings resolve to the archived pre-activation code when necessary.
"""
import gzip
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

OUT=Path(__file__).resolve().parent;T=OUT.parent
Q=T/'d1_tie260_quarantine_20261008';BASE=T/'compression215_resume_20261008'
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
sys.path.insert(0,str(ROOT));sys.dont_write_bytecode=True
spec=importlib.util.spec_from_file_location('active_replay_helpers',BASE/'evaluate_models_and_rules.py')
prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior);p=prior.p
from knowledge_bot.unified_setup_pipeline import AUTHOR_ATR_SCHEMA
from knowledge_bot.active_scenario_model import load_active_model, predict_active_scenario


def write(name,value):
    with (OUT/name).open('x',encoding='utf8') as stream:
        json.dump(value,stream,ensure_ascii=False,indent=2,allow_nan=False);stream.write('\n')


class Replay(prior.Replay):
    def __init__(self):
        self.sources={};self.historical_resolutions={}
        self.code={v.relative_to(ROOT).as_posix():p.digest(v) for v in (ROOT/'knowledge_bot').glob('*.py')}
        self.record(BASE/'evaluate_models_and_rules.py')
        self.checkpoint=self.read(OUT/'source_checkpoint/TRAINING_STATE.json')
        for name,expected in self.checkpoint['artifacts_sha256'].items():
            path=OUT/'source_checkpoint'/name if name=='NEXT_MODEL_TASKS.json' else T/name
            assert p.digest(path)==expected,name
        for name,expected in self.checkpoint['latest_continuation_code_sha256'].items():self.verify_historical(name,expected)
        for report_name in ('fitting_verification.json','verification.json'):
            report=self.read(Q/report_name);assert report['all_checks_passed']
            for group in ('source_sha256','code_sha256','original_models_sha256'):
                for name,expected in report.get(group,{}).items():self.verify_historical(name,expected)
            for group in ('artifacts_sha256','outputs_sha256'):
                for name,expected in report.get(group,{}).items():assert p.digest(self.record(Q/name))==expected,name
        self.manifest=OUT/'staged_active_model.json'
        self.record(self.manifest)
        self.models={'author_refit':load_active_model(self.manifest)}
        self.record(Q/'model.json')
        assert self.models['author_refit']['feature_schema']==AUTHOR_ATR_SCHEMA
        assert 260 not in self.models['author_refit']['fitted_scenario_ids']
        self.cases={c['scenario_id']:c for c in p.load_prepared_cases(p.COLLECTION)[0]}
        self.states=[json.loads(line) for line in self.record(Q/'training_states.jsonl').read_bytes().splitlines()]
        with gzip.open(self.record(BASE/'author_ATR_feature_states.jsonl.gz'),'rt',encoding='utf8') as stream:
            self.author={(r['scenario_id'],r['cutoff_ms']):r for r in map(json.loads,stream)}
        for row in self.states:self.author[row['scenario_id'],row['cutoff_ms']]['label']=row['label']
        assert len(self.states)==len(self.author)==2433 and len(self.cases)==404
        assert all(r['label']=='unlabelled' for r in self.states if r['scenario_id']==260)
        self.reviews={k:self.read(T/v) for k,v in self.checkpoint['current_context_review_inputs'].items()}
        assert set(self.reviews['daily_direction_review'])=={'307'}
        for values in self.reviews.values():
            for review in values.values():
                if review.get('source_ref'):
                    ref=Path(review['source_ref']);source=ROOT/ref
                    if not source.is_file() and ref.parts[0]=='training':source=p.COLLECTION/ref
                    assert p.digest(self.record(source))==review['source_sha256']
        self.hist,self.bounds,self.ledgers,self.counts={},{},{},{}
        self.parity=[]
        for state in self.states:self.bounds.setdefault(state['scenario_id'],state['snapshot']['sides']['long']['confirmation']['level_bounds'])
        self.previous={(r['scenario_id'],r['cutoff_ms']):r['decisions']['author_refit'] for r in self.read(Q/'boundary_predictions.json')}

    def verify_historical(self,name,expected):
        path=ROOT/name
        if p.digest(path)!=expected:
            path=OUT/'source_code'/name
            assert p.digest(path)==expected,('missing_exact_historical_code',name)
            self.historical_resolutions[name]=path.relative_to(ROOT).as_posix()
        self.record(path)

    def verify_public(self,sid,cutoff,event,method,result):
        c,h=self.cases[sid],self.hist[sid]
        actual=predict_active_scenario(h['daily'],h['hourly'],c['level'],cutoff,c['signal_d1_open_time_ms'],
            manifest_path=self.manifest,level_bounds=self.bounds[sid],price_event=event,**self.context(sid))
        # Loader provenance may be additional; all executor fields must match exactly.
        assert {k:actual[k] for k in result}==result,(sid,cutoff,'active_executor_parity')
        assert actual['automatic_order_execution_allowed'] is False
        self.parity.append(dict(scenario_id=sid,cutoff_ms=cutoff,observed_at_ms=event['observed_at_ms']))


def main():
    r=Replay();rows=[];changes=[]
    for i,state in enumerate(sorted(r.states,key=lambda x:(x['scenario_id'],x['cutoff_ms']))):
        sid,at=state['scenario_id'],state['cutoff_ms'];r.ensure(sid)
        event=dict(price=state['snapshot']['last_closed_price'],observed_at_ms=at)
        features=r.author[sid,at]
        raw=r.predict(sid,at,event,(features['features'],features['snapshot']),'author_refit')
        current=p.describe(raw)
        if raw['execution_signal'] or sid in (185,215,260,262,307) or raw.get('daily_direction_guard',{}).get('blocked_existing_signal'):
            r.verify_public(sid,at,event,'author_refit',raw)
        row=dict(scenario_id=sid,cutoff_ms=at,utc=p.utc(at),split=state['split'],label=state['label'],
            decisions={'previous':r.previous[sid,at],'author_refit':current})
        rows.append(row)
        if current!=r.previous[sid,at]:changes.append(row)
        if (i+1)%500==0:print(f'Active boundaries {i+1}/{len(r.states)}',flush=True)
    write('boundary_predictions.json',rows)
    write('boundary_report.json',dict(states=len(rows),diagnostic_cases=404,excluded_supervision_ids=[260],
        scores={m:prior.score(rows,m) for m in ('previous','author_refit')},changed_decisions=changes,
        action_change_ids=sorted({x['scenario_id'] for x in changes if x['decisions']['previous']['action']!=x['decisions']['author_refit']['action']}),
        comparison='Same author-ATR model before/after removing remaining active legacy-ATR dispatch',
        fresh_independent_test=False,profitability_evaluated=False,readiness_proxies_are_not_exact_execution_targets=True))
    continuous=[]
    for original in r.read(Q/'continuous_30h.json'):
        sid=original['scenario_id'];c,h=r.cases[sid],r.hist[sid];memory=None;signals=[];observations=[]
        for point in original['observations']:
            at=p.DAY+c['signal_d1_open_time_ms']+len(observations)*p.HOUR
            event=dict(price=point['price'],observed_at_ms=at)
            raw=r.predict(sid,at,event,r.inputs(sid,at,'author_refit'),'author_refit')
            if raw['execution_signal'] or len(observations) in (0,30) or raw.get('daily_direction_guard',{}).get('blocked_existing_signal'):
                r.verify_public(sid,at,event,'author_refit',raw)
            emitted,memory=p.consume_once(raw,memory)
            desc=p.describe(emitted)
            if emitted['execution_signal']:signals.append(dict(utc=p.utc(at),price=point['price'],decision=desc))
            if len(observations)==30:assert emitted['action']=='wait' and emitted['setup_expiry']['expired']
            observations.append(dict(utc=p.utc(at),price=point['price'],previous=point['decisions']['author_refit'],current=desc))
        continuous.append(dict(scenario_id=sid,signals=signals,previous_signals=original['signals']['author_refit'],observations=observations))
        if len(continuous)%10==0:print(f'Active H1 cases {len(continuous)}/40',flush=True)
    write('continuous_30h.json',continuous)
    minutes=[]
    for original in r.read(Q/'minute_replay.json')['results']:
        sid=original['scenario_id'];c,h=r.cases[sid],r.hist[sid]
        source=p.verify_minutes(r.record(T/original['source_manifest']),c,h['hourly']);r.record(source['cache_path'])
        memory=None;signals=[];observations=[];cache={}
        first=original['decisions'][0]['observed_at_ms'];last_price=next(b['close'] for b in h['hourly'] if b['close_time_ms']==first)
        for point in original['decisions']:
            at,price=point['observed_at_ms'],point['price'];cutoff=at//p.HOUR*p.HOUR
            event=dict(price=price,previous_price=last_price,observed_at_ms=at)
            if cutoff not in cache:cache[cutoff]=r.inputs(sid,cutoff,'author_refit')
            raw=r.predict(sid,cutoff,event,cache[cutoff],'author_refit')
            if raw['execution_signal'] or raw.get('daily_direction_guard',{}).get('blocked_existing_signal'):
                r.verify_public(sid,cutoff,event,'author_refit',raw)
            emitted,memory=p.consume_once(raw,memory);desc=p.describe(emitted)
            if emitted['execution_signal']:signals.append(dict(utc=p.utc(at),price=price,decision=desc))
            observations.append(dict(utc=p.utc(at),price=price,previous=point['decisions']['author_refit'],current=desc));last_price=price
        minutes.append(dict(scenario_id=sid,signals=signals,previous_signals=original['signals']['author_refit'],observations=observations))
        print(f'Active minutes {sid}: {len(signals)} signals',flush=True)
    write('minute_replay.json',dict(results=minutes,observations=sum(len(v['observations']) for v in minutes),
        source='Same verified historical M1 open/close windows as Q; not fills or full intrabar paths',
        diagnostic_excluded_case260_retained=True))
    write('public_parity.json',r.parity)
    for name,expected in {**r.sources,**r.code}.items():assert p.digest(ROOT/name)==expected,name
    action_changes=lambda group:sum(o['previous']['action']!=o['current']['action'] or
        o['previous']['execution_signal']!=o['current']['execution_signal'] for row in group for o in row['observations'])
    write('verification.json',dict(all_checks_passed=True,cases=404,states=2433,
        continuous_H1_observations=sum(len(x['observations']) for x in continuous),
        minute_observations=sum(len(x['observations']) for x in minutes),public_parity_checks=len(r.parity),
        boundary_action_changes=sum(x['decisions']['previous']['action']!=x['decisions']['author_refit']['action'] for x in rows),
        continuous_action_changes=action_changes(continuous),minute_action_changes=action_changes(minutes),
        model_sha256=p.digest(Q/'model.json'),source_sha256=r.sources,code_sha256=r.code,
        historical_code_resolutions=r.historical_resolutions,script_sha256=p.digest(Path(__file__)),
        outputs_sha256={n:p.digest(OUT/n) for n in ('boundary_predictions.json','boundary_report.json','continuous_30h.json','minute_replay.json','public_parity.json')},
        no_legacy_model_loaded=True,all_D1_future_poison_checks=len(r.ledgers),
        observed_original_30h_expiry_preserved=True,profitability_recomputed=False))
    print('Active author-ATR verification complete',flush=True)


if __name__=='__main__':main()
