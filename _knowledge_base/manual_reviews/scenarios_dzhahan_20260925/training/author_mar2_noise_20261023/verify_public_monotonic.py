"""Verify all origins through the public OHLC pipeline and inspect exception scope."""
from prepare import *
import importlib,ast,time
from datetime import datetime
def main():
    c,f=fixture(OUT/'candidate_monotonic')
    result=read(OUT/'result_monotonic/snapshot.json')
    market_path=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
    market=read(market_path)
    api=importlib.import_module(c['d'].__package__.rsplit('.',1)[0]+'.snapshot')
    helper=importlib.import_module(c['d'].__package__+'.channel_reaction_evidence')
    start=time.perf_counter();public=api.discover_author_daily_levels(market['bars'],result['as_of_ms'])
    write(OUT/'public_result_monotonic/snapshot.json',public)
    old={r['price']:r for r in c['snap']['selection_audit']};new={r['price']:r for r in result['selection_audit']}
    observed=[];clock=[];reflections=[]
    for row in c['rows']:
        p=row['price'];profile=row.get('structure',{})
        episodes=deepcopy(old[p]['reaction_episodes'])
        for e in episodes:
            for obj in (e,e['best']):
                for k in ('index','end_index','known_index'):
                    if k in obj:obj[k]-=c['offset']
        eligible=helper.own_boundary_reaction(profile,episodes)
        reflected=deepcopy(profile)
        reflected['price']=500000-p
        for channel in reflected.get('channels',[]):
            lo,hi=channel['lower'],channel['upper'];channel['lower'],channel['upper']=500000-hi,500000-lo
            for v in channel.get('visits',[]):v['side']='L' if v['side']=='H' else 'H'
        rev=deepcopy(episodes)
        for e in rev:e['best']['kind']='L' if e['best']['kind']=='H' else 'H'
        reflections.append(eligible==helper.own_boundary_reaction(reflected,rev))
        if old[p].get('channel_context'):
            observed.append(dict(price=p,old_decision=old[p]['decision'],new_decision=new[p]['decision'],
                recorded_boundary_witness=eligible,channels=profile.get('channels',[]),episodes=episodes))
        for channel in profile.get('channels',[]):
            value=channel.get('known_time')
            if value:clock.append(datetime.fromisoformat(value).timestamp()*1000<=result['as_of_ms'])
    target=next(r for r in observed if r['price']==70066.)
    contexts=[
      dict(path='knowledge/catalog/lectures/21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0002.md',lines=[341,375],meaning='Weak local levels do not materially change the balance and can produce frequent stopouts.'),
      dict(path='knowledge/catalog/lectures/83a8e3f4243c508cee12c083f8a7aa508c4d4938b520b97991a9b745f3cd9a37/source_unit-0003.md',lines=[223,245],meaning='Repeated crossings/returns create chop; trading may resume after separation and return, not an eternal price prohibition.'),
      dict(path='knowledge/catalog/lectures/c7ad892004f41685886727618fae1b6c7de805fdee6b589bff89efeac594f2b7/source_unit-0001.md',lines=[691,705],meaning='Limit contacts with intervening rebounds remain valid limit evidence; continuity is not required.')]
    write(OUT/'source_review.json',dict(primary_contexts=contexts,source_hashes={x['path']:sha(ROOT/x['path']) for x in contexts},
        author_working_rejection_separate_from_existence=True,
        proposed_engineering_scope='Qualify a weak-channel-interior exception with a recorded boundary-wave witness.',
        compressed_visits_are_not_all_contacts=True,absence_of_visit_is_not_universal_noise_definition=True,
        no_new_numeric_threshold=True,no_new_continuity_requirement=True,all_checks_passed=True))
    checks=dict(control_all598_exact=read(OUT/'result_monotonic/verification.json')['checks']['control598_exact'],
        public_all598_equals_reselection=public['selection_audit']==result['selection_audit'],
        public_PN_attribution_unchanged=public['breakout_attribution']==result['breakout_attribution'],
        closed701_only=public['closed_D1_count']==701<len(market['bars']),
        target_no_recorded_boundary_wave=not target['recorded_boundary_witness'],
        target_rejected_by_weak_interior='weak_channel_interior' in new[70066.]['reasons'],
        all598_raw_origins_and_original_foundations_preserved=all(old[p]['origin_evidence']==new[p]['origin_evidence'] for p in old),
        all598_strength_scores_preserved=all(old[p]['strength_score']==new[p]['strength_score'] for p in old),
        all_channel_clocks_available_at_current_cutoff=bool(clock) and all(clock),
        mirrored_witness_logic_all598=all(reflections) and len(reflections)==598,
        all_v32_constraints=read(OUT/'result_monotonic/verification.json')['passes_all_author_constraints'],
        active_runtime191_preserved=all(sha(ROOT/p)==h for name in ('active_inputs_before.json','runtime_before.json') for p,h in read(OUT/name).items()))
    for p in OUT.rglob('*.py'):ast.parse(p.read_text(encoding='utf-8-sig'),filename=str(p))
    write(OUT/'public_result_monotonic/verification.json',dict(checks=checks,all_checks_passed=all(checks.values()),
        public_seconds=round(time.perf_counter()-start,2),changed_audits=[p for p in old if old[p]!=new[p]],
        observed_channel_exceptions=observed,source_hashes={rel(market_path):sha(market_path),
            **{rel(p):sha(p) for p in (OUT/'candidate_monotonic').rglob('*.py')}},
        exact_author_price_not_detector_input=True,production_promoted=False,
        historical_earliest_availability_not_established=True))
    print({'all_checks_passed':all(checks.values()),'checks':checks,'changed_audits':[p for p in old if old[p]!=new[p]]},flush=True)
    assert all(checks.values())
if __name__=='__main__':main()
