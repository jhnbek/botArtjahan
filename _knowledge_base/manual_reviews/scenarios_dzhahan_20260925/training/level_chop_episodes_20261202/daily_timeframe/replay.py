"""Compare the active executor with the frozen public 404-scenario replay at identical observations."""
from collections import Counter
import argparse
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
TRAINING = HERE.parent.parent
ROOT = next(p for p in TRAINING.parents if (p/'knowledge_bot').is_dir())
sys.path.insert(0,str(ROOT))
from knowledge_bot.active_scenario_model import predict_active_scenario
from knowledge_bot.align_scenario_market import COLLECTION
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history


def read(path):
    return json.loads(path.read_bytes())


def rows(path):
    with path.open(encoding='utf-8-sig') as source:
        for line in source:
            yield json.loads(line)


def main(output, all_as_conditional_local=False):
    frozen = TRAINING/'LP_runtime_guard_20261014'
    history = read(frozen/'public_predictions.json')
    state = read(frozen/'source_checkpoint/TRAINING_STATE.json')
    expected_model = read(TRAINING/'ACTIVE_SCENARIO_MODEL.json')['model_sha256']
    reviews={k:read(TRAINING/v) for k,v in state['current_context_review_inputs'].items()}
    cases={c['scenario_id']:c for c in rows(TRAINING/'market_v2/cases.jsonl')}
    bounds={(s['scenario_id'],s['cutoff_ms']):s['snapshot']['sides']['long']['confirmation']['level_bounds']
            for s in rows(TRAINING/state['latest_training_label_view']['path'])}
    assert len(history)==len(bounds)==2433 and len(cases)==404
    changes = []
    independent_entries = []
    observed=Counter()
    by_scenario={}
    last_sid=None
    for old in history:
        sid, cutoff=old['scenario_id'],old['cutoff_ms']
        case=cases[sid]
        if sid!=last_sid:
            daily,hourly=(load_case_history(COLLECTION,case,tf) for tf in ('daily','hourly'))
            last_sid=sid
        result=predict_active_scenario(daily,hourly,case['level'],cutoff,case['signal_d1_open_time_ms'],
            level_bounds=bounds[sid,cutoff], price_event=old['price_event'],
            market_symbol=case['market_symbol'],market_category=case['market_category'],
            conditional_local_level=all_as_conditional_local,
            **{k:m.get(str(sid)) for k,m in reviews.items()})
        before=old['current']
        assert result['active_model']['model_sha256']==expected_model
        assert result['setup_cycle']==before['setup_cycle'] and result['setup_expiry']==before['setup_expiry']
        assert not result['automatic_order_execution_allowed']
        observed['previous_signals']+=before['execution_signal']
        observed['current_signals']+=result['execution_signal']
        stats=by_scenario.setdefault(sid,dict(states=0,previous=0,current=0))
        stats['states']+=1
        stats['previous']+=before['execution_signal']
        stats['current']+=result['execution_signal']
        guard = result.get('daily_chop_guard') or {}
        if guard.get('independent_setup'):
            independent_entries.append(dict(scenario=sid,cutoff_ms=cutoff,action=result['action'],
                setup=result['selected_setup'],trigger=result['execution_condition']['trigger'],
                evidence=guard['independent_setup']))
        if result['action']!=before['action']:
            assert before['execution_signal'] and not result['execution_signal'] and result.get('daily_chop_guard')
            changes.append(dict(scenario=sid,cutoff_ms=cutoff,label=old['label'],previous=before['action'],
                setup=before['selected_setup'],reason=result['reason'],evidence=result['daily_chop_guard']))
    result=dict(states=len(history),scenarios=len(by_scenario),source=frozen.relative_to(ROOT).as_posix(),
                source_sha256=hashlib.sha256((frozen/'public_predictions.json').read_bytes()).hexdigest(),
                counts=dict(observed),changed_actions=changes,summaries=by_scenario,
                independent_entries=independent_entries, all_as_conditional_local=all_as_conditional_local)
    output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(result['counts'],len(changes),Counter(c['label'] for c in changes),flush=True)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path, nargs='?', default=HERE/'corpus_current.json')
    parser.add_argument('--all-as-conditional-local', action='store_true')
    args = parser.parse_args()
    main(args.output, args.all_as_conditional_local)
