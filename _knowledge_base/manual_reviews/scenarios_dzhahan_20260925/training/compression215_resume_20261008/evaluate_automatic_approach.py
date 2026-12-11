"""Daily-ledger-only impact of the origin-frozen D1 approach rule."""
from collections import Counter
from datetime import datetime,timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

S=Path(__file__).resolve().parent
T=S.parent
ROOT=next(p for p in S.parents if (p/'knowledge_bot').is_dir())
sys.path.insert(0,str(ROOT))
sys.dont_write_bytecode=True
from knowledge_bot.align_scenario_market import COLLECTION
from knowledge_bot.train_market_scenario_models import load_prepared_cases
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.prepare_market_training import DAY
from knowledge_bot.scenario_daily_prerequisite_ledger import build_daily_prerequisite_ledger,AUTHOR_DAILY_SCALE
from knowledge_bot.scenario_prerequisite_majority import count_prerequisites


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def summary(x):return [(f['prerequisite_id'],f['direction'],f['confirmed']) for f in x['facts']]
def majority(x):
    m=count_prerequisites(x['facts'],x['context_known_at_ms'])
    return {k:m[k] for k in ('counts','chosen_direction','status')}


def main():
    p=S/'source_checkpoint/scenario_daily_prerequisite_ledger_before_automatic_approach.py'
    spec=importlib.util.spec_from_file_location('knowledge_bot._before_automatic_D1_approach',p)
    old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
    state=json.loads((T/'TRAINING_STATE.json').read_text(encoding='utf-8'))
    paths={k:T/v for k,v in state['current_context_review_inputs'].items()}
    paths['direction_prerequisite_review']=S/'direction_review_inputs.json'
    reviews={k:json.loads(v.read_text(encoding='utf-8')) for k,v in paths.items()}
    cases,_,_=load_prepared_cases(COLLECTION)
    rows=[];statuses=Counter();confirmed=[];vote_changes=[];majority_changes=[]
    for c in cases:
        sid=c['scenario_id'];d=load_case_history(COLLECTION,c,'daily')
        kwargs={k:reviews[k].get(str(sid)) for k in
            ('intraday_accumulation_review','direction_prerequisite_review','no_reaction_review')}
        kwargs.update(market_symbol=c['market_symbol'],market_category=c['market_category'],
                      daily_scale_method=AUTHOR_DAILY_SCALE)
        args=(d,c['level'],c['signal_d1_open_time_ms']+DAY,c['signal_d1_open_time_ms'])
        before=old.build_daily_prerequisite_ledger(*args,**kwargs)
        after=build_daily_prerequisite_ledger(*args,**kwargs)
        a=after['automatic_daily_uninterrupted_approach'];statuses[a['status']]+=1
        row=dict(scenario_id=sid,market_symbol=c['market_symbol'],status=a['status'],
            previous_facts=summary(before),current_facts=summary(after),
            previous_majority=majority(before),current_majority=majority(after),
            automatic_measurement={k:v for k,v in a.items() if k not in ('fact','ATR')})
        if a.get('ATR') is not None:
            row['ATR_value']=a['ATR']['value']
            row['ATR_known_at_ms']=a['ATR']['as_of_close_time_ms']
        if a['confirmed']:confirmed.append(sid)
        if row['previous_facts']!=row['current_facts']:vote_changes.append(sid)
        if row['previous_majority']!=row['current_majority']:majority_changes.append(sid)
        rows.append(row)
    source_paths=[p,Path(__file__),ROOT/'knowledge_bot/scenario_daily_uninterrupted_approach.py',
        ROOT/'knowledge_bot/scenario_daily_prerequisite_ledger.py',
        ROOT/'knowledge_bot/scenario_author_atr.py',*paths.values()]
    report=dict(schema='origin_frozen_automatic_D1_approach_daily_impact_v1',
        evaluated_at_utc=datetime.now(timezone.utc).isoformat(),cases=len(cases),
        automatic_confirmed_ids=confirmed,changed_vote_ids=vote_changes,
        changed_majority_ids=majority_changes,status_counts=dict(statuses),
        changed_selected_direction_ids=[r['scenario_id'] for r in rows
            if r['previous_majority']['chosen_direction']!=r['current_majority']['chosen_direction']],
        case262=next(r for r in rows if r['scenario_id']==262),rows=rows,
        source_sha256={str(p.relative_to(ROOT)).replace('\\','/'):sha(p) for p in source_paths},
        action_or_execution_replay_performed=False,profitability_claimed=False)
    (S/'automatic_approach_corpus_impact.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:report[k] for k in ('cases','automatic_confirmed_ids','changed_vote_ids','changed_majority_ids','status_counts','case262')}))


if __name__=='__main__':main()
