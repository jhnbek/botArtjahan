"""Independent contracts for the separate channel view, without selector rerun.

Synthetic departure/evidence providers isolate orchestration: geometry uses
the real author-luft predicate. Saved all687 review covers real providers.
"""
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import ast
import importlib
import json
import sys

OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(OUT.parent))
import common as c


def main():
    candidate=c.OUT/'candidate_final'
    m=c.package(candidate,'_independent_qualified_channel')
    s=m['engine.level_selection']
    helper=importlib.import_module('_independent_qualified_channel.engine.channel_stop_quality')
    evidence_module=importlib.import_module('_independent_qualified_channel.engine.level_evidence_strength')
    clock_module=importlib.import_module('_independent_qualified_channel.engine.reaction_minimum_clock')
    channel=importlib.import_module('_independent_qualified_channel.engine.channel_reaction_evidence')
    sources=[Path(__file__),candidate/'engine/channel_stop_quality.py',candidate/'engine/level_selection.py',
        candidate/'engine/channel_reaction_evidence.py',candidate/'engine/independent_strength.py',
        candidate/'engine/level_evidence_strength.py']
    bindings={c.rel(p):c.sha(p) for p in sources}
    checks={};cases=[]

    def bars(kind,overshoot):
        if kind=='H':
            first=SimpleNamespace(open=99.,high=100+overshoot,low=98.,close=99.5)
            rest=SimpleNamespace(open=99.5,high=100.,low=97.,close=98.)
        else:
            first=SimpleNamespace(open=101.,high=102.,low=100-overshoot,close=100.5)
            rest=SimpleNamespace(open=100.5,high=103.,low=100.,close=102.)
        return [first]+[deepcopy(rest) for _ in range(7)]

    def episode(index,kind,basis,quality=2.,known=5):
        return dict(index=index,end_index=known,best=dict(index=index,kind=kind,known_index=known,
            quality=quality,stopping_context=dict(basis=basis,known_index=known)))

    def run(kind='H',overshoot=.04,basis='incoming_stop',delayed=1,alternative=False,role=None,newgain=False):
        frame=bars(kind,overshoot);level=SimpleNamespace(price=100.,bsu_index=0)
        profile=dict(events=[dict(index=1,kind=kind,confirms_level=True)],kind=kind)
        params=SimpleNamespace();attribution=object()
        stop=dict(index=1,kind=kind,basis=basis,known_index=delayed,formation_chop=[],hold_indices=[])
        eps=[episode(1,kind,basis)]
        stops=[stop]
        if alternative:
            stops.append(dict(index=2,kind=kind,basis='clean_hold',known_index=2,formation_chop=[],hold_indices=[2,3]))
        details=dict(stopping_contacts=stops,reaction_episodes=eps,native_admission_strength_score=12.,
            origin_evidence=dict(strength_bonus=3.,valid=True),interaction_chopping=dict(runs=[]),
            independent_strength=dict(score=77.,identity='must survive'),strength_score=77.)
        if role:details[role]=8.
        before=deepcopy((profile,details));calls=[]
        def departures(*args,**kwargs):
            calls.append(dict(kind='departure',attribution_identity=kwargs['attribution'] is attribution,
                params_identity=args[3] is params,contexts=deepcopy(kwargs['contexts']),minimum_evidence=kwargs['minimum_evidence']))
            contexts=kwargs['contexts']
            if alternative and contexts[2,kind]['basis']=='clean_hold':return [episode(2,kind,'clean_hold',1.8,6)]
            return []
        def origin(*args,**kwargs):
            calls.append(dict(kind='origin',attribution_identity=kwargs['attribution'] is attribution))
            return dict(strength_bonus=10. if newgain else 1.,valid=False)
        with patch.object(s,'ordinary_departures',departures),patch.object(evidence_module,'origin_evidence',origin),patch.object(clock_module,'reaction_minimum',lambda *_:(2.,dict(source='same_closed_proof'))):
            view=helper.channel_stop_quality(frame,level,profile,details,params,attribution=attribution)
        return dict(view=view,details=details,before=before,profile=profile,calls=calls,frame=frame)

    for kind in ('H','L'):
        changed=run(kind=kind)
        view=changed['view']
        checks[f'{kind}_piercing_excludes_only_qualified_incoming_stop']=len(view['excluded_stop_contacts'])==1 and view['stopping_contacts'][0]['basis'] is None
        checks[f'{kind}_physical_records_unchanged']=(changed['profile'],changed['details'])==changed['before']
        checks[f'{kind}_same_closed_attribution_passed_to_both_providers']=len(changed['calls'])==2 and all(x['attribution_identity'] for x in changed['calls'])
        checks[f'{kind}_same_params_and_minimum_proof']=changed['calls'][0]['params_identity'] and changed['calls'][0]['minimum_evidence']==dict(source='same_closed_proof')
        for overshoot,label in ((.026,'luft'),(0.,'exact')):
            control=run(kind=kind,overshoot=overshoot)
            checks[f'{kind}_{label}_unchanged_view']=not control['view']['excluded_stop_contacts'] and control['view']['reaction_episodes']==control['details']['reaction_episodes'] and not control['calls']
        for basis in ('clean_hold','rejection_tail','confirmed_inflection',None):
            control=run(kind=kind,basis=basis)
            checks[f'{kind}_{basis}_not_incoming_no_extra_veto']=not control['view']['excluded_stop_contacts'] and not control['calls']
        alternative=run(kind=kind,alternative=True)
        checks[f'{kind}_alternative_overlapping_stop_is_reconsidered']=alternative['view']['reaction_episodes'][0]['best']['index']==2 and alternative['view']['reaction_episodes'][0]['best']['stopping_context']['basis']=='clean_hold'
        consumer=helper.channel_review_details(changed['details'],view)
        checks[f'{kind}_consumer_replaces_only_three_fields']=all(consumer[k]==v for k,v in changed['details'].items() if k not in ('reaction_episodes','origin_evidence','stopping_contacts')) and consumer['reaction_episodes']==view['reaction_episodes']
        cases.append(dict(kind=kind,view=view,alternative=alternative['view']))

    delayed=run(delayed=5)['view']
    checks['delayed_proof_not_backdated']=delayed['excluded_stop_contacts'][0]['known_index']==delayed['refusal_known_index']==5
    checks['whole_view_availability_current_cutoff_not_refusal_clock']=delayed['evaluation_known_index']==7 and delayed['earliest_historical_policy_availability_claimed'] is False and 'known_index' not in delayed
    for role in ('ordinary_strength_before_current_leg','ordinary_strength_before_channel_role'):
        v=run(role=role)['view'];checks[role+'_base_preserved']=v['original_native_admission_score']==8. and 0<=v['native_admission_score']<=8.
    gain=run(newgain=True)['view']
    checks['recalculation_cannot_add_channel_score']=gain['native_admission_score']==gain['original_native_admission_score']==12.
    profile=dict(price=100.,channels=[])
    internal=[dict(lower=90.,upper=110.,start_index=0,end_index=7)]
    checks['empty_qualified_view_cannot_escape_known_channel']=channel.weak_boundary_exception(profile,dict(channel_context=internal,reaction_episodes=[]))['reason']=='local_channel_has_no_independent_stop_witness'
    checks['no_channel_does_not_invent_rejection']=channel.weak_boundary_exception(profile,dict(reaction_episodes=[])) is None
    checks['clean_hold_keeps_existing_exception']=channel.weak_boundary_exception(profile,dict(channel_context=internal,reaction_episodes=[episode(2,'H','clean_hold')])) is None
    checks['two_independent_reactions_keep_existing_exception']=channel.weak_boundary_exception(profile,dict(channel_context=internal,reaction_episodes=[episode(1,'H','rejection_tail'),episode(3,'H','rejection_tail')])) is None
    checks['reaction_outside_channel_keeps_existing_exception']=channel.weak_boundary_exception(profile,dict(channel_context=internal,reaction_episodes=[episode(9,'H','rejection_tail')])) is None
    selector_source=(candidate/'engine/level_selection.py').read_text(encoding='utf-8')
    tree=ast.parse(selector_source)
    calls=[n for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name)]
    relevant=[n for n in calls if n.func.id in ('mirror_group_reinforcement','limit_group_reinforcement','weak_boundary_exception')]
    checks['all_five_channel_exception_consumers_use_qualified_details']=len(relevant)==5 and all(isinstance(n.args[-1],ast.Name) and n.args[-1].id=='quality_details' for n in relevant)
    checks['channel_membership_keeps_physical_timestamps']="and any(start<=e['best']['index']<=end for e in details['reaction_episodes'])" in selector_source
    checks['both_boundaries_and_child_use_same_qualified_score']="base_scores={price:channel_views[price]['native_admission_score'] for price in scores}" in selector_source
    checks['independent_strength_source_unchanged']=c.sha(candidate/'engine/independent_strength.py')==c.sha(c.BASE/'candidate/engine/independent_strength.py')
    checks['sources_unchanged_during_checks']=all(c.sha(c.ROOT/path)==digest for path,digest in bindings.items())
    report=dict(schema='qualified_channel_consumer_independent_contracts_v1',all_checks_passed=all(checks.values()),checks=checks,
        case_outputs=cases,delayed_clock=delayed,source_hashes=bindings,
        scope='Provider orchestration/geometry/consumer contracts; synthetic providers isolate the wrapper. Saved all687 review independently verifies real production-provider outputs.',
        selector_runs=0,PN_runs=0,candidate_changed=False,active_promotion_authorized=False)
    c.save(OUT/'helper_contracts.json',report)
    print(json.dumps(dict(all_checks_passed=report['all_checks_passed'],count=len(checks),failed=[k for k,v in checks.items() if not v])))


if __name__=='__main__':main()
