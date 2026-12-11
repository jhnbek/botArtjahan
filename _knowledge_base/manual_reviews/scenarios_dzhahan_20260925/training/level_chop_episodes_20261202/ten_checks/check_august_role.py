"""Ablate the disputed role of the exact Aug 2 origin without deleting its level."""
from dataclasses import replace
import json
from unittest.mock import patch
from dated_levels import DAY, HERE, JOURNAL, MARKET, discover_author_daily_levels
from candidate.engine import channel_origin_role, level_selection


def main():
    baseline = json.loads((HERE/'111968.json').read_bytes())
    instruction = json.loads(JOURNAL.read_bytes().splitlines()[97])
    assert instruction['review_mode']=='inflection' and instruction['price']==111950.
    origin=instruction['bsu']['time'][:10]
    bars=[b for b in json.loads(MARKET.read_bytes())['bars'] if b['open_time'][:10]<'2025-08-22']
    at=bars[-1]['open_time_ms']+DAY
    observed={}
    def target(lv):
        return lv.price==instruction['price'] and lv.bsu_time[:10]==origin
    select=level_selection.select_working_levels
    channel=channel_origin_role.channel_origin_role
    def with_review(series,levels,params,*args,**kwargs):
        lv,=[lv for lv in levels if target(lv)]
        observed['native_tags']=list(lv.basis_tags)
        observed['original_turn_status']=(lv.inflection_check or {}).get('status')
        observed['validated_own_turns']=[a['index'] for a in params.own_current_leg_evidence
                                        if a['price']==lv.price and a['index']==lv.bsu_index]
        lv.inflection_check={}
        lv.basis_tags=[tag for tag in lv.basis_tags if tag!='inflection']
        params=replace(params,own_current_leg_evidence=tuple(a for a in params.own_current_leg_evidence
                          if not (a['price']==lv.price and a['index']==lv.bsu_index)))
        return select(series,levels,params,*args,**kwargs)
    def with_channel(series,lv,*args,**kwargs):
        return None if target(lv) else channel(series,lv,*args,**kwargs)
    original=discover_author_daily_levels(bars,at)
    with patch.object(level_selection,'select_working_levels',with_review),patch.object(
            channel_origin_role,'channel_origin_role',with_channel):
        reviewed=discover_author_daily_levels(bars,at)
    def selection(snap):
        return sorted(r['price'] for r in snap['selection_audit'] if r['decision']=='kept')
    def row(snap):
        r,=[r for r in snap['selection_audit'] if r['price']==instruction['price'] and r['bsu_time'][:10]==origin]
        group=r['origin_evidence'].get('separated_stopping_group') or {}
        return dict(confirmed_turn=r['confirmed_inflection'],decision=r['decision'],reasons=r['reasons'],
                    group_dates=[bars[i]['open_time'][:10] for i in group.get('indices',[])])
    before,after=row(original),row(reviewed)
    assert before['confirmed_turn'] and not after['confirmed_turn']
    assert before['group_dates']==after['group_dates']
    assert set(selection(original)).intersection(baseline['group_prices'])=={111950.}
    delta=dict(removed=sorted(set(selection(original))-set(selection(reviewed))),
               added=sorted(set(selection(reviewed))-set(selection(original))))
    report=dict(scope='retrospective isolated role ablation using J0098; not a blind predictor',
        cutoff=baseline['frames'][1]['cutoff_utc'],source_line=98,quote=instruction['note'],
        original=before,reviewed_role=after,observed=observed,working_delta=delta)
    (HERE/'111950_role.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(report)


if __name__=='__main__':
    main()
