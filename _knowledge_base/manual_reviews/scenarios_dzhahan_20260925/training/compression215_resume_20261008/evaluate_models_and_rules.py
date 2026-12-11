"""Compare three frozen models on identical author-corrected rules and labels.

Hourly labels are annotation checks, not trade outcomes. The five recorded M1
windows are replayed separately; low/high ranges never fabricate a fill.
"""
from collections import Counter
import gzip
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
sys.path.insert(0, str(ROOT)); sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('replay_helpers', T/'early_entry260_and_chart307_20261007/check_260_revision.py')
p = importlib.util.module_from_spec(spec); spec.loader.exec_module(p)
from knowledge_bot.scenario_automatic_confirmation_zone import select_automatic_confirmation_policy, apply_automatic_confirmation_selection
from knowledge_bot.scenario_reviewed_h1_lp_veto import apply_reviewed_h1_lp_veto
from knowledge_bot.scenario_author_daily_atr import predict_with_author_daily_atr
from knowledge_bot.scenario_daily_prerequisite_ledger import AUTHOR_DAILY_SCALE
from knowledge_bot.scenario_reviewed_confirmation_zone import apply_reviewed_confirmation_zone
from knowledge_bot.scenario_daily_direction_guard import apply_daily_direction_guard
from knowledge_bot.unified_setup_pipeline import SCHEMA, AUTHOR_ATR_SCHEMA, CLASSES, action_probabilities


def write(name, value):
    (OUT/name).write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n', encoding='utf8')


class Replay:
    def __init__(self):
        self.sources = {}
        self.code = {v.relative_to(ROOT).as_posix():p.digest(v) for v in (ROOT/'knowledge_bot').glob('*.py')}
        self.checkpoint = self.read(OUT/'source_checkpoint/TRAINING_STATE.json')
        self.cases = {c['scenario_id']:c for c in p.load_prepared_cases(p.COLLECTION)[0]}
        self.models = {'accepted':self.read(T/'unified_setup_candidate/model.json'),
                       'legacy_refit':self.read(OUT/'model_legacy_refit.json'),
                       'author_refit':self.read(OUT/'model.json')}
        assert p.digest(T/'unified_setup_candidate/model.json') == '519fe364caf607d4803540511b3f7afced20e41d925aeeb10cc3e16dc32013bd'
        fitting = self.read(OUT/'fitting_verification.json')
        assert fitting['all_checks_passed'] is True and fitting['feature_count'] == 185
        for section in ('source_sha256','code_sha256','original_models_sha256'):
            for name,expected in fitting[section].items():
                assert p.digest(self.record(ROOT/name)) == expected,('stale_fitting_binding',name)
        for name,expected in fitting['artifacts_sha256'].items():
            assert p.digest(self.record(OUT/name)) == expected,('changed_fitted_artifact',name)
        preparation = self.read(OUT/'model_features_verification.json')
        assert preparation['all_checks_passed'] is True and preparation['labels_groups_splits_preserved'] is True
        assert preparation['feature_schema'] == AUTHOR_ATR_SCHEMA and preparation['feature_count'] == 185
        for section in ('source_sha256','code_sha256'):
            for name,expected in preparation[section].items():
                assert p.digest(self.record(ROOT/name)) == expected,('stale_prepared_features',name)
        assert p.digest(self.record(OUT/'prepare_author_model_states.py')) == preparation['script_sha256']
        feature_path = self.record(ROOT/preparation['feature_states_path'])
        assert feature_path == OUT/'author_ATR_feature_states.jsonl.gz'
        assert p.digest(feature_path) == preparation['feature_states_sha256']
        old_path = self.record(T/self.checkpoint['latest_training_label_view']['path'])
        assert p.digest(old_path) == self.checkpoint['artifacts_sha256'][self.checkpoint['latest_training_label_view']['path']]
        self.states = [json.loads(line) for line in old_path.read_bytes().splitlines()]
        keys = {(r['scenario_id'],r['cutoff_ms']) for r in self.states}
        assert len(keys) == len(self.states) == preparation['states'] == fitting['states']
        assert len(self.cases) == preparation['cases'] == 404
        manifest = self.read(OUT/'label_corrections.json')
        assert manifest['schema'] == 'explicit_record_key_label_corrections_v1'
        corrections = {(r['scenario_id'],r['cutoff_ms']):r for r in manifest['records']}
        assert len(corrections) == len(manifest['records']) and corrections.keys() <= keys
        assert manifest['records'] == fitting['label_corrections']
        for r in corrections.values():
            assert p.digest(self.record(ROOT/r['source_ref'])) == r['source_sha256']
            assert r['new_label'] in (*CLASSES,'unlabelled')
        for row in self.states:
            if (fix:=corrections.get((row['scenario_id'],row['cutoff_ms']))) is not None:
                assert row['label'] == fix['old_label']
                row['label'] = fix['new_label']
        effective = [(r['scenario_id'],r['cutoff_ms'],r['group'],r['split'],r['label'])
                     for r in sorted(self.states,key=lambda r:(r['scenario_id'],r['cutoff_ms']))]
        self.effective_label_sha = hashlib.sha256(json.dumps(effective,separators=(',',':')).encode()).hexdigest()
        assert self.effective_label_sha == fitting['effective_label_keymap_sha256']
        with gzip.open(feature_path,'rt',encoding='utf8') as stream:
            author_rows = list(map(json.loads,stream))
        self.author = {(r['scenario_id'],r['cutoff_ms']):r for r in author_rows}
        assert len(self.author) == len(author_rows) == len(keys) and set(self.author) == keys
        for state in self.states:
            ident = state['scenario_id'],state['cutoff_ms']; other = self.author[ident]
            assert (state['group'],state['split']) == (self.cases[ident[0]]['group'],self.cases[ident[0]]['split'])
            assert other['feature_schema'] == AUTHOR_ATR_SCHEMA
            expected_original_label = corrections[ident]['old_label'] if ident in corrections else state['label']
            assert other['label'] == expected_original_label
            exempt = {'features','snapshot','feature_schema','label'}
            assert {k:v for k,v in state.items() if k not in exempt} == {k:v for k,v in other.items() if k not in exempt}
            self.author[ident] = {**other,'label':state['label']}
        expected_schemas = {'accepted':SCHEMA,'legacy_refit':SCHEMA,'author_refit':AUTHOR_ATR_SCHEMA}
        sample = self.states[0]
        for method,model in self.models.items():
            assert model['feature_schema'] == expected_schemas[method]
            vector = self.author[sample['scenario_id'],sample['cutoff_ms']]['features'] if method=='author_refit' else sample['features']
            action_probabilities(vector,model)  # Validate all numeric parameters, dimensions and finite scales.
            if method != 'accepted':
                assert model['provenance']['effective_label_keymap_sha256'] == self.effective_label_sha
        self.input_bindings_verified = True
        # Write the compatible label view only after every source/model binding passes.
        (OUT/'training_states.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False,separators=(',',':'))+'\n' for r in self.states),encoding='utf8')
        self.previous = {(r['scenario_id'],r['cutoff_ms']):r['decisions']['author']
                         for r in self.read(T/'daily_author_atr_20261008/boundary_predictions.json')}
        inputs = {**self.checkpoint['current_context_review_inputs'],
                  'direction_prerequisite_review':OUT.name+'/direction_review_inputs.json',
                  'confirmation_zone_review':OUT.name+'/reviewed_confirmation_zone_inputs.json',
                  'daily_direction_review':OUT.name+'/reviewed_daily_direction_inputs.json'}
        self.reviews = {k:self.read(T/v) for k,v in inputs.items()}
        self.test_review_ids = {name:sorted(int(sid) for sid in reviews
            if int(sid) in self.cases and self.cases[int(sid)]['split']=='test')
            for name,reviews in self.reviews.items()}
        for reviews in self.reviews.values():
            for review in reviews.values():
                if review.get('source_ref'):
                    # Historical review contracts use collection-relative
                    # training/... references; newer contracts bind to ROOT.
                    reference = Path(review['source_ref'])
                    source = ROOT/reference
                    if not source.is_file() and reference.parts[0]=='training':
                        source = p.COLLECTION/reference
                    assert source.resolve().is_relative_to(ROOT)
                    assert p.digest(self.record(source)) == review['source_sha256']
        self.hist, self.bounds, self.ledgers, self.counts = {}, {}, {}, {}
        self.parity = []
        for state in self.states:
            self.bounds.setdefault(state['scenario_id'],state['snapshot']['sides']['long']['confirmation']['level_bounds'])

    def record(self, path):
        path = Path(path).resolve()
        self.sources[path.relative_to(ROOT).as_posix()] = p.digest(path)
        return path

    def read(self, path):
        return p.read(self.record(path))

    def context(self, sid):
        c = self.cases[sid]
        return dict(market_symbol=c['market_symbol'],market_category=c['market_category'],
                    **{k:v.get(str(sid)) for k,v in self.reviews.items()})

    def ensure(self, sid):
        if sid in self.hist:return
        c = self.cases[sid]
        h = self.hist[sid] = {tf:p.load_case_history(p.COLLECTION,c,tf) for tf in ('daily','hourly')}
        for tf in h:
            assert p.digest(self.record(p.COLLECTION/c[f'source_{tf}_cache'])) == c[f'source_{tf}_cache_sha256']
        kw = self.context(sid)
        for k in ('reverse_lp_atr_review','h1_false_breakout_review','confirmation_zone_review','daily_direction_review'):kw.pop(k)
        args = (h['daily'],c['level'],c['signal_d1_open_time_ms']+p.DAY,c['signal_d1_open_time_ms'])
        ledger = p.build_daily_prerequisite_ledger(*args,daily_scale_method=AUTHOR_DAILY_SCALE,**kw)
        assert ledger == p.build_daily_prerequisite_ledger(args[0]+[{'close_time_ms':args[2]+p.DAY}],*args[1:],daily_scale_method=AUTHOR_DAILY_SCALE,**kw)
        self.ledgers[sid] = ledger
        self.counts[sid] = p.count_prerequisites(ledger['facts'],args[2])

    def inputs(self, sid, cutoff, method):
        c,h = self.cases[sid],self.hist[sid]
        return p.build_inputs(h['daily'],h['hourly'],c['level'],cutoff,c['signal_d1_open_time_ms'],
                              level_bounds=self.bounds[sid],feature_schema=self.models[method]['feature_schema'])

    def fast(self, sid, cutoff, event, inputs, method, policy='at_confirmation'):
        c,h = self.cases[sid],self.hist[sid]
        common = (h['hourly'],c['level'],cutoff,c['signal_d1_open_time_ms'])
        kw = dict(level_bounds=self.bounds[sid],price_event=event)
        ledger = {**self.ledgers[sid],'cutoff_ms':cutoff}; counts = self.counts[sid]
        base = p.execution_from_inputs(h['daily'],*common,self.models[method],*inputs,daily_scale_method=AUTHOR_DAILY_SCALE,**kw)
        base = p.apply_prior_atr_chop(base,*common,**kw)
        base = p.apply_entry_revision(base,*common,**kw)
        base = p.apply_confirmation_zone_policy(base,*common,entry_policy=policy,**kw)
        base = p.apply_pre_daily_reclaim(base,*common,**kw)
        base = p.apply_daily_tie_confirmation(base,ledger,counts,*common,level_bounds=self.bounds[sid])
        base = p.apply_reviewed_no_reaction_breakout(base,ledger,counts,*common,**kw)
        base = {**base,'daily_prerequisite_ledger':ledger,'majority_registry_complete':False,'candidate_promoted':False}
        base = p.apply_retained_chop_breakout(base,h['daily'],*common,entry_policy=policy,**kw)
        identity = dict(market_symbol=c['market_symbol'],market_category=c['market_category']); review = self.context(sid)
        base = p.apply_reviewed_reverse_lp_atr(base,h['daily'],*common,entry_policy=policy,reverse_lp_atr_review=review['reverse_lp_atr_review'],**identity,**kw)
        base = p.apply_full_h1_zone_tie(base,h['daily'],*common,**kw)
        return apply_reviewed_h1_lp_veto(base,h['daily'],*common,h1_false_breakout_review=review['h1_false_breakout_review'],**identity,**kw)

    def predict(self, sid, cutoff, event, inputs, method):
        c,h = self.cases[sid],self.hist[sid]
        args = (h['hourly'],c['level'],cutoff,c['signal_d1_open_time_ms'])
        kw = dict(level_bounds=self.bounds[sid],price_event=event)
        raw = self.fast(sid,cutoff,event,inputs,method)
        selection = select_automatic_confirmation_policy(raw,*args,**kw)
        selected = raw if selection['selected_policy']=='at_confirmation' else self.fast(sid,cutoff,event,inputs,method,selection['selected_policy'])
        result = apply_automatic_confirmation_selection(raw,selected,selection,*args,**kw)
        result = apply_reviewed_confirmation_zone(result,h['daily'],*args,
            confirmation_zone_review=self.context(sid)['confirmation_zone_review'],
            market_symbol=c['market_symbol'],market_category=c['market_category'],**kw)
        return apply_daily_direction_guard(result,h['daily'],c['level'],cutoff,c['signal_d1_open_time_ms'],
            daily_direction_review=self.context(sid)['daily_direction_review'],price_event=event,
            market_symbol=c['market_symbol'],market_category=c['market_category'])

    def verify_public(self, sid, cutoff, event, method, result):
        c,h = self.cases[sid],self.hist[sid]
        actual = predict_with_author_daily_atr(h['daily'],h['hourly'],c['level'],cutoff,c['signal_d1_open_time_ms'],
            self.models[method],level_bounds=self.bounds[sid],price_event=event,**self.context(sid))
        assert actual == result,(sid,cutoff,method,'public parity')
        self.parity.append(dict(scenario_id=sid,cutoff_ms=cutoff,observed_at_ms=event['observed_at_ms'],method=method))


def score(rows, method):
    result = {s:Counter() for s in ('train','validation','test')}
    for row in rows:
        value = row['decisions'][method]; label = row['label']; v = result[row['split']]
        v['states'] += 1
        if label in ('long','short'):
            v['positive_states'] += 1; v['correct'] += value['action']==label
            v['opposite'] += value['action'] not in ('wait',label)
        elif label == 'wait':
            v['verified_waits'] += 1; v['signals_on_wait'] += bool(value['execution_signal'])
        else:v['unknown_not_scored'] += 1
    return result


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
        author_vs_same_label_legacy_action_change_ids=sorted({r['scenario_id'] for r in rows
            if r['decisions']['author_refit']['action']!=r['decisions']['legacy_refit']['action']}),
        comparison_scope=dict(previous='historical accepted model and prior rule version, scored against current labels',
            accepted='same historical model with current author-corrected rules',
            legacy_refit='same-label refit using historical numerical features and current rules',
            author_refit='same-label refit using author-ATR numerical features and current rules'),
        split_interpretation='Train and validation contributed to final refit; historical test was previously observed and author corrections may affect its rule inputs.',
        test_source_bound_review_ids=replay.test_review_ids,
        fresh_independent_test=False,profitability_evaluated=False,annotation_check_not_blind_strategy_accuracy=True))
    write('daily_ledgers.json',[dict(scenario_id=sid,ledger=l,counts=replay.counts[sid]) for sid,l in replay.ledgers.items()])
    continuous=[]
    archived_impact = replay.read(OUT/'before_source_bound_approach_promotion/automatic_approach_corpus_impact.json')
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
    write('continuous_30h.json',continuous)
    specs={185:('direction_entry_260_307_20261007/minutes/185.json',2,4),260:('direction_entry_260_307_20261007/minutes/260.json',5,7),
           264:('no_reaction_264_20261006/minutes/264.json',2,3),307:('direction_entry_260_307_20261007/minutes/307.json',3,7),
           215:(OUT.name+'/minutes/215.json',9,13)}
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
        continuous_H1_observations=31*len(continuous),labels_corrected=[215],baseline_model_unchanged=True,
        fitted_model_and_prepared_feature_bindings_verified=replay.input_bindings_verified,
        effective_label_keymap_sha256=replay.effective_label_sha,
        test_source_bound_review_ids=replay.test_review_ids,fresh_independent_test=False,
        profitability_recomputed=False,model_promoted=False))
    print(json.dumps({m:score(rows,m) for m in ('previous',*replay.models)},ensure_ascii=False),flush=True)


if __name__=='__main__':main()
