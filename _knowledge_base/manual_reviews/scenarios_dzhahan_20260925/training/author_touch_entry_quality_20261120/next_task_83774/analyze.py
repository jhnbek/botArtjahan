"""Bounded own-line diagnostic; saved outputs and pure geometry only."""
from pathlib import Path
from types import SimpleNamespace
from datetime import datetime, timezone
import hashlib, importlib.util, json

OUT=Path(__file__).resolve().parent
T=OUT.parents[1]
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE=T/'own_reaction_quality_20261120'
DAY=86400000
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(p):return p.relative_to(ROOT).as_posix()
def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def save(name,value):(OUT/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

def main():
    assert not (OUT/'evidence.json').exists(),'Do not overwrite completed evidence'
    snapshot=read(BASE/'public_result/snapshot.json')
    market=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
    rows=[r for r in read(market)['bars'] if r['open_time_ms']+DAY<=snapshot['as_of_ms']]
    bars=[SimpleNamespace(open_time=r['open_time_ms'],**{k:r[k]for k in ('open','high','low','close')})for r in rows]
    credit=module('_own_83774_credit',BASE/'candidate/engine/reaction_credit_context.py')
    continuation=module('_own_83774_continuation',BASE/'candidate/engine/continuation_context.py')
    cases=[(83774.3,180,'L'),(74900.,510,'H'),(74900.,554,'L'),(74900.,693,'L'),(74900.,694,'L'),
           (71805.2,504,'H'),(71805.2,517,'H'),(85211.1,398,'L'),(85211.1,420,'L'),(85211.1,421,'L')]
    observations=[];checks={}
    def describe(price,i,kind,context):
        direction=1 if kind=='L' else -1;b=bars[i];previous=bars[i-1]
        return dict(price=price,index=i,date=rows[i]['open_time'][:10],kind=kind,
            open=b.open,high=b.high,low=b.low,close=b.close,previous_close=previous.close,
            open_on_held_side=direction*(b.open-price)>=0,
            previous_close_on_held_side=direction*(previous.close-price)>=0,
            signed_open_distance=direction*(b.open-price),signed_previous_close_distance=direction*(previous.close-price),
            signed_close_distance=direction*(b.close-price),
            signed_current_body_away=direction*(b.close-b.open),
            signed_previous_close_step_away=direction*(previous.close-bars[i-2].close),
            signed_current_wick_step_away=direction*(getattr(b,'low'if kind=='L'else'high')-getattr(previous,'low'if kind=='L'else'high')),
            context=context,
            own_only_descriptive_screen=bool(context.get('basis')=='rejection_tail' and context.get('arrival_atr',0)<=0
              and direction*(b.close-b.open)>0 and direction*(previous.close-bars[i-2].close)>0))
    for price,i,kind in cases:
        row=next(r for r in snapshot['selection_audit']if r['price']==price)
        own=row['independent_strength'];profile=own['profile']
        event=next(e for e in profile['events']if e['index']==i and e['kind']==kind)
        context=next(c for c in own['stopping_contexts']if c['index']==i and c['kind']==kind)
        item=describe(price,i,kind,context)
        item.update(event=event,subject_origin_index=row['bsu_index'],subject_origin_time=row['bsu_time'],
            current_score=own['score'],current_selected=row['decision']=='kept',
            current_own_episodes=[r for r in own['reaction_episodes']if r['best']['index']==i],
            independent_held_limit_basis=own['independent_held_limit_basis'],
            clean_limit_group=profile['clean_limit_group'],
            separated_stopping_group=own['origin_strength_evidence'].get('separated_stopping_group'),
            immediate_body_cross_continuation=continuation.body_cross_continuation(bars,i,kind,price),
            earlier_monotone_body_cross=credit.continuation_cross_index(bars,i,kind,price),
            current_credit_exclusion=credit.excluded_reaction_credit(bars,price,event,profile['events'],context),
            observed_own_OHLC=[dict(index=j,date=rows[j]['open_time'][:10],
                **{k:rows[j][k]for k in ('open','high','low','close')},
                signed_close_change_away=(1 if kind=='L'else-1)*(bars[j].close-bars[j-1].close))for j in range(i-5,min(i+3,len(bars)))])
        observations.append(item)
        checks[f'{price}_{i}_event_closed']=i<=event['known_index']<len(bars)
    april=observations[0]
    checks['Apr20_both_open_and_prior_close_on_held_side']=april['open_on_held_side'] and april['previous_close_on_held_side']
    checks['Apr20_existing_own_continuation_guards_do_not_match']=not april['immediate_body_cross_continuation'] and april['earlier_monotone_body_cross'] is None and april['current_credit_exclusion'] is None
    checks['Apr20_current_low_is_new_pullback_not_monotone_wick']=april['signed_current_wick_step_away']<0
    checks['Apr20_old_positive_credit_still_present']=len(april['current_own_episodes'])==1 and april['current_own_episodes'][0]['best']['quality']==4.
    # Inspect only already saved selected episodes, not a recomputed population.
    hits=[]
    for row in snapshot['selection_audit']:
        if row['decision']!='kept':continue
        for episode in row['independent_strength']['reaction_episodes']:
            best=episode['best'];item=describe(row['price'],best['index'],best['kind'],best['stopping_context'])
            if item['own_only_descriptive_screen']:
                hits.append(dict(**item,quality=best['quality'],author_reaction_label_not_inferred=True))
    old=read(T/'own_strength_selection_20261120/causal_credit_acceptance.json')
    decision=read(T/'qualified_boundary_20261120/final_decision.json')
    checks['old_causal_gate_remains_explicit_FAIL']=old['causal_credit_passed'] is False
    checks['qualified_boundary_trial_not_promoted']=decision['promote_research_candidate'] is False
    checks['selected_screen_not_a_new_selector_run']=sum(r['decision']=='kept'for r in snapshot['selection_audit'])==21
    paths=[Path(__file__),BASE/'public_result/snapshot.json',market,
      BASE/'candidate/engine/continuation_context.py',BASE/'candidate/engine/reaction_credit_context.py',
      BASE/'candidate/engine/level_selection.py',BASE/'candidate/engine/independent_strength.py',
      T/'own_strength_selection_20261120/causal_credit_acceptance.json',
      T/'qualified_boundary_20261120/final_decision.json',T/'qualified_boundary_20261120/mechanism_review/report.json',
      T/'qualified_boundary_20261120/candidate/engine/boundary_qualification.py',
      T/'qualified_boundary_20261120/candidate/engine/late_contact_attribution.py',
      T/'late_contact_attribution_20261030/mechanism_review/regression_diagnosis.json',
      T/'breakout_strength_attribution_20261020/author_reply.json',
      T/'author_74900_quality_20261120/author_independent_strength.json',
      T/'author_74900_quality_20261120/author_instruction.json',
      T/'author_71805_mirror_20261023/author_reply.json',
      OUT.parent/'author_answers.json',OUT.parent/'lp_entry_confirmation.json']
    result=dict(schema='own_only_83774_continuation_scope_diagnostic_v1',all_checks_passed=all(checks.values()),checks=checks,
      scope='Read saved own profiles; ten targeted own contact geometries and cheap screen of already saved21working episodes. No comparator, selector, PN, OHLC rewriting or candidate changes.',
      runtime_behavior_changed=False,model_issue_resolved=False,old_causal_gate_passed=False,
      full_closed_bars=len(bars),as_of_ms=snapshot['as_of_ms'],observations=observations,
      other_current_selected_descriptive_screen_hits=hits,
      numerical_rule_or_veto_proposed=False,
      source_hashes={rel(p):sha(p)for p in paths})
    save('evidence.json',result)
    print(json.dumps(dict(all_checks_passed=result['all_checks_passed'],checks=len(checks),
      other_selected_screen_hits=[(x['price'],x['date'])for x in hits]),ensure_ascii=False))
    assert result['all_checks_passed']

if __name__=='__main__':main()
