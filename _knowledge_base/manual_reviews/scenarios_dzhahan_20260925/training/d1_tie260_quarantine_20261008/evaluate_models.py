"""Replay models refitted without case260 supervision, with unchanged active rules.
Derived from the frozen replay implementation; withdrawn260 LONG binding is absent.
All404 cases remain diagnostic, case260 is unscored, original data is preserved.
"""
import ast
from collections import Counter
import gzip
import importlib.util
import json
from pathlib import Path
import sys

OUT=Path(__file__).resolve().parent;T=OUT.parent
BASE=T/'compression215_resume_20261008'
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
sys.path.insert(0,str(ROOT));sys.dont_write_bytecode=True
spec=importlib.util.spec_from_file_location('verified_ATR_replay',BASE/'evaluate_models_and_rules.py')
prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
p=prior.p
from knowledge_bot.unified_setup_pipeline import SCHEMA,AUTHOR_ATR_SCHEMA,action_probabilities


def write(name,value):
    (OUT/name).write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf8')


class Replay(prior.Replay):
    def __init__(self):
        import hashlib
        self.sources={}
        self.code={v.relative_to(ROOT).as_posix():p.digest(v) for v in (ROOT/'knowledge_bot').glob('*.py')}
        self.record(BASE/'evaluate_models_and_rules.py')
        self.record(T/'direction_readiness_resume_20261008/evaluate_direction_resume.py')
        self.checkpoint=self.read(OUT/'source_checkpoint/TRAINING_STATE.json')
        for name,expected in self.checkpoint['artifacts_sha256'].items():
            path=OUT/'source_checkpoint'/name if name=='NEXT_MODEL_TASKS.json' else T/name
            assert p.digest(path)==expected,name
        for name,expected in self.checkpoint['latest_continuation_code_sha256'].items():
            assert p.digest(ROOT/name)==expected,name
        previous=self.read(BASE/'verification.json')
        assert previous['all_checks_passed']
        for name,expected in previous['outputs_sha256'].items():
            assert p.digest(self.record(BASE/name))==expected,name
        for name,expected in previous['code_sha256'].items():assert p.digest(ROOT/name)==expected,name
        self.cases={c['scenario_id']:c for c in p.load_prepared_cases(p.COLLECTION)[0]}
        self.models={'accepted':self.read(T/'unified_setup_candidate/model.json'),
            'legacy_refit':self.read(OUT/'model_legacy_refit.json'),
            'author_refit':self.read(OUT/'model.json')}
        assert p.digest(T/'unified_setup_candidate/model.json')=='519fe364caf607d4803540511b3f7afced20e41d925aeeb10cc3e16dc32013bd'
        fitting=self.read(OUT/'fitting_verification.json');assert fitting['all_checks_passed']
        for group in ('source_sha256','code_sha256','original_models_sha256'):
            for name,expected in fitting[group].items():assert p.digest(self.record(ROOT/name))==expected,name
        for name,expected in fitting['artifacts_sha256'].items():assert p.digest(self.record(OUT/name))==expected,name
        self.states=[json.loads(line) for line in self.record(OUT/'training_states.jsonl').read_bytes().splitlines()]
        label_check=self.read(OUT/'label_verification.json')
        assert p.digest(OUT/'training_states.jsonl')==label_check['output_sha256']
        assert len(self.states)==2433 and len(self.cases)==404
        assert all(r['label']=='unlabelled' for r in self.states if r['scenario_id']==260)
        with gzip.open(self.record(BASE/'author_ATR_feature_states.jsonl.gz'),'rt',encoding='utf8') as stream:
            author=list(map(json.loads,stream))
        self.author={(r['scenario_id'],r['cutoff_ms']):r for r in author}
        assert len(self.author)==len(author)==len(self.states)
        effective=[]
        for row in sorted(self.states,key=lambda r:(r['scenario_id'],r['cutoff_ms'])):
            key=row['scenario_id'],row['cutoff_ms'];new=self.author[key]
            assert new['feature_schema']==AUTHOR_ATR_SCHEMA
            exempt={'features','snapshot','feature_schema','label'}
            assert {k:v for k,v in row.items() if k not in exempt}=={k:v for k,v in new.items() if k not in exempt}
            self.author[key]={**new,'label':row['label']}
            effective.append((row['scenario_id'],row['cutoff_ms'],row['group'],row['split'],row['label']))
        self.effective_label_sha=hashlib.sha256(json.dumps(effective,separators=(',',':')).encode()).hexdigest()
        assert self.effective_label_sha==fitting['effective_label_keymap_sha256']
        for name,model in self.models.items():
            schema=AUTHOR_ATR_SCHEMA if name=='author_refit' else SCHEMA
            assert model['feature_schema']==schema
            if name!='accepted':
                assert 260 not in model['fitted_scenario_ids'] and model['fitting_states']==427
                assert model['provenance']['effective_label_keymap_sha256']==self.effective_label_sha
            first=self.states[0]
            features=self.author[first['scenario_id'],first['cutoff_ms']]['features'] if name=='author_refit' else first['features']
            action_probabilities(features,model)
        self.input_bindings_verified=True
        self.previous={(r['scenario_id'],r['cutoff_ms']):r['decisions']['accepted'] for r in self.read(BASE/'boundary_predictions.json')}
        inputs=self.checkpoint['current_context_review_inputs']
        assert inputs['daily_direction_review']==BASE.name+'/reviewed_daily_direction_inputs.json'
        self.reviews={k:self.read(T/v) for k,v in inputs.items()}
        assert set(self.reviews['daily_direction_review'])=={'307'}
        for values in self.reviews.values():
            for review in values.values():
                if review.get('source_ref'):
                    reference=Path(review['source_ref']);source=ROOT/reference
                    if not source.is_file() and reference.parts[0]=='training':source=p.COLLECTION/reference
                    assert source.resolve().is_relative_to(ROOT)
                    assert p.digest(self.record(source))==review['source_sha256']
        self.test_review_ids={name:sorted(int(sid) for sid in reviews if int(sid) in self.cases and self.cases[int(sid)]['split']=='test')
            for name,reviews in self.reviews.items()}
        self.hist,self.bounds,self.ledgers,self.counts={},{},{},{}
        self.parity=[]
        for state in self.states:self.bounds.setdefault(state['scenario_id'],state['snapshot']['sides']['long']['confirmation']['level_bounds'])


score=prior.score


def main():
    replay = Replay(); rows = []; changes = []
    for i,state in enumerate(sorted(replay.states,key=lambda r:(r['scenario_id'],r['cutoff_ms']))):
        sid,cutoff = state['scenario_id'],state['cutoff_ms']; replay.ensure(sid)
        event = dict(price=state['snapshot']['last_closed_price'],observed_at_ms=cutoff)
        decisions = {'previous':replay.previous[sid,cutoff]}
        for method in replay.models:
            row = replay.author[sid,cutoff] if method=='author_refit' else state
            raw = replay.predict(sid,cutoff,event,(row['features'],row['snapshot']),method)
            decisions[method] = p.describe(raw)
            if raw['execution_signal'] or sid in (215,260,262,307) or raw.get('daily_direction_guard',{}).get('blocked_existing_signal'):
                replay.verify_public(sid,cutoff,event,method,raw)
        result = dict(scenario_id=sid,cutoff_ms=cutoff,utc=p.utc(cutoff),label=state['label'],split=state['split'],decisions=decisions)
        rows.append(result)
        if decisions['accepted'] != decisions['previous']:changes.append(result)
        if (i+1)%500==0:print(f'Boundary replay {i+1}/{len(replay.states)}',flush=True)
    write('boundary_predictions.json',rows)
    write('boundary_report.json',dict(states=len(rows),cases=len(replay.cases),
        scores={m:score(rows,m) for m in ('previous',*replay.models)},accepted_rule_changes=changes,
        action_change_ids=sorted({r['scenario_id'] for r in changes if r['decisions']['accepted']['action']!=r['decisions']['previous']['action']}),
        model_action_change_ids_against_same_rules_accepted={m:sorted({r['scenario_id'] for r in rows
            if r['decisions'][m]['action']!=r['decisions']['accepted']['action']}) for m in ('legacy_refit','author_refit')},
        excluded_supervision_ids=[260],case260_retained_unscored_diagnostic=True,author_vs_same_label_legacy_action_change_ids=sorted({r['scenario_id'] for r in rows
            if r['decisions']['author_refit']['action']!=r['decisions']['legacy_refit']['action']}),
        comparison_scope=dict(previous='historical accepted model and prior rule version, scored against current labels',
            accepted='historical model and unchanged rules; same reduced supervision for fair comparison; old weights include260',
            legacy_refit='case260-excluded refit with historical features; active rules unchanged',
            author_refit='case260-excluded refit with author-ATR features; active rules unchanged'),
        split_interpretation='Train and validation contributed to final refit; historical test was previously observed and author corrections may affect its rule inputs.',
        test_source_bound_review_ids=replay.test_review_ids,
        fresh_independent_test=False,profitability_evaluated=False,annotation_check_not_blind_strategy_accuracy=True))
    write('daily_ledgers.json',[dict(scenario_id=sid,ledger=l,counts=replay.counts[sid]) for sid,l in replay.ledgers.items()])
    continuous=[]
    archived_impact = replay.read(BASE/'before_source_bound_approach_promotion/automatic_approach_corpus_impact.json')
    exploratory_direction_ids = sorted(r['scenario_id'] for r in archived_impact['rows']
        if r['previous_majority']['chosen_direction'] != r['current_majority']['chosen_direction'])
    assert exploratory_direction_ids == archived_impact['changed_selected_direction_ids']
    rule_changed_ids = sorted({r['scenario_id'] for r in changes if r['decisions']['accepted']['action']!=r['decisions']['previous']['action']})
    selected_ids=sorted({215,262,185,260,264,307}|set(rule_changed_ids)|set(exploratory_direction_ids))
    write('continuous_scope.json',dict(scenario_ids=selected_ids,active_rule_action_changed_ids=rule_changed_ids,
        archived_exploratory_direction_changed_ids=exploratory_direction_ids,
        archived_automatic_votes_are_not_active=True,
        scope='Current active rules only; 31 hourly close observations from original D1 close through expiry. Archived diagnostic IDs widen coverage without activating their exploratory votes.',
        signal_is_not_order_or_position=True))
    for sid in selected_ids:
        c,h=replay.cases[sid],replay.hist[sid]; memories={m:None for m in replay.models};signals={m:[] for m in memories}; observations=[]
        for hour in range(31):
            at=c['signal_d1_open_time_ms']+p.DAY+hour*p.HOUR
            price=next(b['close'] for b in h['hourly'] if b['close_time_ms']==at)
            event=dict(price=price,observed_at_ms=at);decisions={}
            old=replay.inputs(sid,at,'accepted');new=replay.inputs(sid,at,'author_refit')
            for method in memories:
                raw=replay.predict(sid,at,event,new if method=='author_refit' else old,method)
                if raw['execution_signal'] or hour in (0,30) or raw.get('daily_direction_guard',{}).get('blocked_existing_signal'):replay.verify_public(sid,at,event,method,raw)
                emitted,memories[method]=p.consume_once(raw,memories[method])
                decisions[method]=p.describe(emitted)
                if emitted['execution_signal']:signals[method].append(dict(utc=p.utc(at),price=price,decision=p.describe(emitted)))
                if hour==30:assert emitted['action']=='wait' and emitted['setup_expiry']['expired']
            observations.append(dict(utc=p.utc(at),price=price,decisions=decisions))
        continuous.append(dict(scenario_id=sid,signals=signals,observations=observations))
        if len(continuous)%10==0:print(f'Continuous H1 cases {len(continuous)}/{len(selected_ids)}',flush=True)
    write('continuous_30h.json',continuous)
    specs={185:('direction_entry_260_307_20261007/minutes/185.json',2,4),260:('direction_entry_260_307_20261007/minutes/260.json',5,7),
           264:('no_reaction_264_20261006/minutes/264.json',2,3),307:('direction_entry_260_307_20261007/minutes/307.json',3,7),
           215:(BASE.name+'/minutes/215.json',9,13)}
    minutes=[]
    for sid,(name,start_hour,end_hour) in specs.items():
        c,h=replay.cases[sid],replay.hist[sid]
        source=p.verify_minutes(replay.record(T/name),c,h['hourly']);replay.record(source['cache_path'])
        permission=c['signal_d1_open_time_ms']+p.DAY;start=permission+start_hour*p.HOUR;end=permission+end_hour*p.HOUR
        bars=[b for b in source['bars'] if start<=b['open_time_ms'] and b['close_time_ms']<=end]
        assert len(bars) == (end-start)//60_000
        events=sorted([(b['open_time_ms'],1,b['open']) for b in bars]+[(b['close_time_ms'],0,b['close']) for b in bars])
        memories={m:None for m in replay.models};signals={m:[] for m in memories};observations=[];cache={}
        prior=next(b['close'] for b in h['hourly'] if b['close_time_ms']==start)
        for at,quote_order,price in events:
            quote_kind='historical_M1_close' if quote_order==0 else 'historical_M1_open'
            cutoff=at//p.HOUR*p.HOUR;event=dict(price=price,previous_price=prior,observed_at_ms=at);decisions={}
            for method in memories:
                family='author_refit' if method=='author_refit' else 'accepted'
                if (family,cutoff) not in cache:cache[family,cutoff]=replay.inputs(sid,cutoff,family)
                raw=replay.predict(sid,cutoff,event,cache[family,cutoff],method)
                if raw['execution_signal'] or raw.get('daily_direction_guard',{}).get('blocked_existing_signal'):replay.verify_public(sid,cutoff,event,method,raw)
                emitted,memories[method]=p.consume_once(raw,memories[method]);decisions[method]=p.describe(emitted)
                if emitted['execution_signal']:signals[method].append(dict(utc=p.utc(at),observed_at_ms=at,quote_kind=quote_kind,price=price,decision=p.describe(emitted)))
            observations.append(dict(utc=p.utc(at),observed_at_ms=at,quote_kind=quote_kind,price=price,decisions=decisions));prior=price
        minutes.append(dict(scenario_id=sid,observations=len(observations),signals=signals,decisions=observations,
            coverage_start_utc=p.utc(start),coverage_end_utc=p.utc(end),
            source_manifest=name,source_manifest_sha256=p.digest(T/name),
            first_signal_is_only_first_in_saved_slice=True,
            consume_once_scope='per-side original D1/level cycle; memory starts empty at slice start',
            earlier_quotes_outside_slice_not_replayed=True))
        print(f'Minute replay {sid}: '+json.dumps({m:len(v) for m,v in signals.items()}),flush=True)
    write('minute_replay.json',dict(observations=sum(v['observations'] for v in minutes),results=minutes,
        exact_fill_claimed=False,signal_is_not_order_or_position=True,
        scope='Historical M1 open/close observations in stated windows; not the entire D1 or all intraminute paths.'))
    for name,expected in {**replay.sources,**replay.code}.items():assert p.digest(ROOT/name)==expected,name
    write('public_parity.json',replay.parity)
    outputs = {name:p.digest(OUT/name) for name in ('boundary_predictions.json','boundary_report.json',
        'daily_ledgers.json','continuous_scope.json','continuous_30h.json','minute_replay.json',
        'public_parity.json','training_states.jsonl')}
    write('verification.json',dict(all_checks_passed=True,cases=len(replay.cases),states=len(rows),source_sha256=replay.sources,
        outputs_sha256=outputs,
        code_sha256=replay.code,script_sha256=p.digest(Path(__file__)),D1_future_poison_checks=len(replay.ledgers),
        public_parity_checks=len(replay.parity),minute_observations=sum(v['observations'] for v in minutes),
        continuous_H1_observations=31*len(continuous),labels_corrected=[260],reviewed_D1_direction_added=[],excluded_supervision_ids=[260],baseline_model_unchanged=True,
        fitted_model_and_prepared_feature_bindings_verified=replay.input_bindings_verified,
        effective_label_keymap_sha256=replay.effective_label_sha,
        test_source_bound_review_ids=replay.test_review_ids,fresh_independent_test=False,
        profitability_recomputed=False,model_promoted=False))
    print(json.dumps({m:score(rows,m) for m in ('previous',*replay.models)},ensure_ascii=False),flush=True)


if __name__=='__main__':main()
