"""Revise only known full-H1-close labels contradicted by the new author rule.

Uses labelled side and closed market bars, never candidate predictions. Original
states, features, folds, weights and source annotations are preserved separately.
"""
from copy import deepcopy
import importlib.util
import json
import math
from pathlib import Path
import sys

OUT=Path(__file__).resolve().parent
T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
sys.path.insert(0,str(ROOT))
spec=importlib.util.spec_from_file_location('label_helpers',T/'early_entry260_and_chart307_20261007/check_260_revision.py')
p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
from knowledge_bot.scenario_prior_atr_chop import assess_prior_atr_chop
from knowledge_bot.prepare_market_training import closed_prefix


def main():
    original=T/'confirmation_distance_20261002/training_states.jsonl'
    states=[json.loads(line) for line in original.read_bytes().splitlines()]
    cases,_,_=p.load_prepared_cases(p.COLLECTION);cases={c['scenario_id']:c for c in cases}
    histories={};changes=[];result=[];sources={}
    for state in states:
        revised=deepcopy(state);side=state['label']
        if side not in ('long','short'):
            result.append(revised);continue
        sid=state['scenario_id'];c=cases[sid];cutoff=state['cutoff_ms'];permission=c['signal_d1_open_time_ms']+p.DAY
        if sid not in histories:
            histories[sid]={tf:p.load_case_history(p.COLLECTION,c,tf) for tf in ('daily','hourly')}
            for tf in ('daily','hourly'):
                path=p.COLLECTION/c[f'source_{tf}_cache']
                digest=p.digest(path);assert digest==c[f'source_{tf}_cache_sha256']
                sources[path.relative_to(ROOT).as_posix()]=digest
        h=histories[sid]
        bounds=state['snapshot']['sides']['long']['confirmation']['level_bounds'];level=c['level']
        daily=closed_prefix(h['daily'],permission,p.DAY)[-1]
        crossing=(daily['open']<bounds[0] and daily['close']>bounds[1]) if side=='long' else (daily['open']>bounds[1] and daily['close']<bounds[0])
        if crossing:
            prior=assess_prior_atr_chop(h['hourly'],level,cutoff,c['signal_d1_open_time_ms'],side,level_bounds=bounds)
            if prior['applies'] and prior['release_side']=='outgoing' and prior['released_at_ms']==cutoff:
                bar=closed_prefix(h['hourly'],cutoff,p.HOUR)[-1]
                distance=(1 if side=='long' else -1)*(bar['close']/level-1)
                if distance>.003 and not math.isclose(distance,.003,abs_tol=1e-12):
                    assert state['snapshot']['last_closed_price']==bar['close']
                    revised['label']='wait'
                    changes.append(dict(scenario_id=sid,split=state['split'],cutoff_ms=cutoff,utc=p.utc(cutoff),
                        previous_label=side,effective_label='wait',direction_unchanged=side,level=level,
                        first_full_H1_close=bar['close'],distance_fraction=distance,
                        prior_context=prior,author_source='author_rule.json',author_source_sha256=p.digest(OUT/'author_rule.json'),
                        reason='new_general_author_rule_prohibits_immediate_distant_first_full_H1_entry',
                        derived_without_candidate_predictions=True))
        result.append(revised)
    # The rule is geometric, not ID-based. This assertion audits the measured
    # effect of this frozen corpus; new sources require a new reviewed result.
    assert len(changes)==1 and changes[0]['scenario_id']==103 and changes[0]['split']=='train',changes
    for old,new in zip(states,result):
        assert {k:v for k,v in old.items() if k!='label'}=={k:v for k,v in new.items() if k!='label'}
    target=OUT/'training_states.jsonl'
    target.write_text(''.join(json.dumps(r,ensure_ascii=False,separators=(',',':'))+'\n' for r in result),encoding='utf-8')
    report=dict(status='latest_author_rule_effective_labels_not_fit_to_model',states=len(states),changes=changes,
        source_state_sha256=p.digest(original),effective_state_sha256=p.digest(target),
        author_source_sha256=p.digest(OUT/'author_rule.json'),script_sha256=p.digest(Path(__file__)),
        features_splits_weights_unchanged=True,heldout_labels_changed=False,models_retrained=False,
        original_labels_preserved=True,source_sha256=sources)
    (OUT/'label_revision.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(states=len(states),changed_states=len(changes),changed_ids=[r['scenario_id'] for r in changes])))


if __name__=='__main__':main()
