"""Current scenario-only context audit; no new runtime votes or model fitting."""
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

OUT=Path(__file__).resolve().parent
T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
sys.path.insert(0,str(ROOT))
sys.dont_write_bytecode=True
from knowledge_bot.align_scenario_market import COLLECTION
from knowledge_bot.train_market_scenario_models import load_prepared_cases
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.scenario_daily_prerequisite_ledger import build_daily_prerequisite_ledger, AUTHOR_DAILY_SCALE
from knowledge_bot.scenario_prerequisite_majority import count_prerequisites
from knowledge_bot.active_scenario_model import predict_active_scenario
from knowledge_bot.prepare_market_training import DAY

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p): return json.loads(p.read_text(encoding='utf8'))
def save(name,value):
    with (OUT/name).open('x',encoding='utf8') as stream:
        json.dump(value,stream,ensure_ascii=False,indent=2,allow_nan=False)
        stream.write('\n')
def main():
    checkpoint=OUT/'source_checkpoint'
    checkpoint.mkdir()
    for p in (T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json',T/'ACTIVE_SCENARIO_MODEL.json',ROOT/'TRAINING_HANDOFF.md'):
        (checkpoint/p.name).write_bytes(p.read_bytes())
    state=read(checkpoint/'TRAINING_STATE.json')
    assert sha(T/'NEXT_MODEL_TASKS.json')==state['artifacts_sha256']['NEXT_MODEL_TASKS.json']
    save('author_scope.json',dict(author_quote_exact='теперь продолжай работать над оставшимися задачами в сценарях, которые мы делали до определения атр',
        recorded_utc=datetime.now(timezone.utc).isoformat(), scope='Scenario direction, premature and missed entries; level reanalysis remains queued. Preserve current author ATR and PN rules.',
        levels_modified=False,adhesion_reopened=False,scenario260_action_supervision_reopened=False))
    sources={}
    def record(p,expected=None):
        actual=sha(p)
        assert expected is None or actual==expected,str(p)
        sources[p.relative_to(ROOT).as_posix()]=actual
        return p
    record(Path(__file__))
    record(checkpoint/'TRAINING_STATE.json')
    record(checkpoint/'ACTIVE_SCENARIO_MODEL.json')
    manifest=read(checkpoint/'ACTIVE_SCENARIO_MODEL.json')
    record(ROOT/manifest['model_path'],manifest['model_sha256'])
    for p in (ROOT/'knowledge_bot').glob('*.py'):record(p)
    reviews={k:read(record(T/v)) for k,v in state['current_context_review_inputs'].items()}
    for mapping in reviews.values():
        for rev in mapping.values():
            if rev.get('source_ref'):
                p=ROOT/rev['source_ref']
                if not p.is_file(): p=COLLECTION/rev['source_ref']
                record(p,rev['source_sha256'])
    cases=load_prepared_cases(COLLECTION,feature_code_root=T/'paranormal_range18_20261008/source_code/knowledge_bot')[0]
    record(T/'market_v2/cases.jsonl')
    label_path=record(T/state['latest_training_label_view']['path'])
    labels=[json.loads(line) for line in label_path.read_bytes().splitlines()]
    rows=[]; public=[]; statuses=Counter(); histories={}
    selected={38,145,215,262,264,273,307}
    for c in cases:
        sid=c['scenario_id'];known=c['signal_d1_open_time_ms']+DAY
        daily=load_case_history(COLLECTION,c,'daily')
        record(COLLECTION/c['source_daily_cache'],c['source_daily_cache_sha256'])
        histories[sid]=daily
        kwargs=dict(market_symbol=c['market_symbol'],market_category=c['market_category'],daily_scale_method=AUTHOR_DAILY_SCALE)
        inputs={k:reviews[k].get(str(sid)) for k in ('intraday_accumulation_review','direction_prerequisite_review','no_reaction_review')}
        ledger=build_daily_prerequisite_ledger(daily,c['level'],known,c['signal_d1_open_time_ms'],**kwargs,**inputs)
        plain=build_daily_prerequisite_ledger(daily,c['level'],known,c['signal_d1_open_time_ms'],**kwargs)
        def facts(l):return [{k:f[k] for k in ('prerequisite_id','direction','confirmed')} for f in l['facts']]
        def majority(l):
            m=count_prerequisites(l['facts'],known)
            return {k:m[k] for k in ('counts','chosen_direction','status')}
        auto=ledger['automatic_daily_uninterrupted_approach']
        statuses[auto['status']]+=1
        candidate=auto.get('fact')
        row=dict(scenario_id=sid,split=c['split'],symbol=c['market_symbol'],level=c['level'],signal_open_ms=c['signal_d1_open_time_ms'],
            source_review_file=c['source_review_file'],current_facts=facts(ledger),without_manual_D1_facts=facts(plain),
            current_majority=majority(ledger),without_manual_D1_majority=majority(plain),
            daily_fact_context_dependency=facts(ledger)!=facts(plain),
            automatic_approach={k:v for k,v in auto.items() if k not in ('fact','ATR')})
        if auto.get('ATR'):
            row['origin_ATR']=auto['ATR']['value'];row['origin_ATR_known_ms']=auto['ATR']['as_of_close_time_ms']
        if candidate and not auto['registry_vote_applied']:
            hypothetical=count_prerequisites(ledger['facts']+[candidate],known)
            row['diagnostic_only_unreviewed_vote_counts']=hypothetical['counts']
            row['diagnostic_only_unreviewed_chosen_direction']=hypothetical['chosen_direction']
        rows.append(row)
        # Check exact full public decisions only on these previously reviewed
        # contexts; no teacher label is converted into an execution instruction.
        if sid in selected:
            hourly=load_case_history(COLLECTION,c,'hourly')
            record(COLLECTION/c['source_hourly_cache'],c['source_hourly_cache_sha256'])
            for label in [s for s in labels if s['scenario_id']==sid]:
                at=label['cutoff_ms'];context={k:v.get(str(sid)) for k,v in reviews.items()}
                callargs=(daily,hourly,c['level'],at,c['signal_d1_open_time_ms'])
                extra=dict(manifest_path=checkpoint/'ACTIVE_SCENARIO_MODEL.json',market_symbol=c['market_symbol'],market_category=c['market_category'],
                    level_bounds=label['snapshot']['sides']['long']['confirmation']['level_bounds'],
                    price_event=dict(price=label['snapshot']['last_closed_price'],observed_at_ms=at))
                current=predict_active_scenario(*callargs,**extra,**context)
                # Remove only D1 premise reviews. Keep author-selected307D1,
                # entry-zone reviews and H1 prohibitions in both variants.
                removed=dict(context)
                for key in inputs:removed[key]=None
                without=predict_active_scenario(*callargs,**extra,**removed)
                keys=('action','execution_signal','selected_setup','reason','chosen_direction')
                a={k:current.get(k) for k in keys};b={k:without.get(k) for k in keys}
                public.append(dict(scenario_id=sid,cutoff_ms=at,label=label['label'],current=a,without_manual_D1=b,
                    action_or_emission_changed=any(a[k]!=b[k] for k in ('action','execution_signal'))))
    for name,digest in sources.items(): assert sha(ROOT/name)==digest,name
    save('daily_context_inventory.json',dict(cases=len(rows),status_counts=dict(statuses),rows=rows,
        manual_D1_dependent_ids=[r['scenario_id'] for r in rows if r['daily_fact_context_dependency']],
        unreviewed_approach_candidates=[r['scenario_id'] for r in rows if r['automatic_approach']['status']=='withheld_pending_full_context_audit'],
        counterfactual_votes_applied_to_runtime=False,source_sha256=sources))
    save('reviewed_context_public_comparison.json',dict(public_calls=2*len(public),states=len(public),scenario_ids=sorted(selected),
        rows=public,changed_action_or_emission_ids=sorted({r['scenario_id'] for r in public if r['action_or_emission_changed']}),
        unchanged_D1_direction_guard_and_H1_and_zone_reviews=True,labels_changed=False,runtime_changed=False,
        source_sha256=sources,diagnostic_ablation_not_candidate_for_activation=True))
    print(json.dumps(dict(cases=len(rows),manual_dependent_ids=[r['scenario_id'] for r in rows if r['daily_fact_context_dependency']],
        statuses=dict(statuses),public_calls=2*len(public),changed_action_ids=sorted({r['scenario_id'] for r in public if r['action_or_emission_changed']}))))

if __name__=='__main__':main()
