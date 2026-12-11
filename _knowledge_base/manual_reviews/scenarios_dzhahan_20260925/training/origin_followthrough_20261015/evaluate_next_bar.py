"""Inventory all current origins without touching selection or score."""
from copy import deepcopy
from datetime import datetime,timezone
from next_bar_feature import next_closed_bar_followthrough,DAY
from prepare import OUT,T,ROOT,BASE,read,sha,write

def main():
    snap=read(BASE/'snapshot.json');pre=read(BASE/'preselection.json')
    daily=read(T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')['bars']
    records={r['price']:r for r in snap['selection_audit']}
    checks={}
    def check(n,v):
        assert v,n
        checks[n]=True
    corpus=[]
    for level in pre:
        stamp=int(datetime.fromisoformat(level['bsu_time']).timestamp()*1000)
        bar=next(b for b in daily if b['open_time_ms']==stamp)
        kind='H' if abs(bar['high']-level['price'])<=abs(bar['low']-level['price']) else 'L'
        feature=next_closed_bar_followthrough(daily,snap['as_of_ms'],origin_time_ms=stamp,kind=kind)
        r=records[level['price']];origin=r['bsu_index']
        attribution=[]
        for e in r['reaction_episodes']:
            best=e['best'];i=best['index'];known=best['known_index']
            attribution.append(dict(contact_index=i,known_index=known,quality=best['quality'],
                contact_time_ms=daily[i]['open_time_ms'],known_at_ms=daily[known]['open_time_ms']+DAY,
                role='own_origin' if i==origin else ('historical_confirmation' if i<origin else 'later_retest'),
                is_own_origin_reaction=i==origin,proves_main_movement_reversal=False))
        corpus.append(dict(price=level['price'],bsu_time=level['bsu_time'],basis_tags=level['basis_tags'],
            current_decision=r['decision'],current_score=r['strength_score'],feature=feature,
            working_episode_attribution=attribution,own_reactions=r['origin_evidence']['own_reactions']))
        if feature['status']=='observed':
            known=feature['known_at_ms']
            prefix=[b for b in daily if b['open_time_ms']+DAY<=known]
            assert next_closed_bar_followthrough(prefix,known,origin_time_ms=stamp,kind=kind)==feature
            poison=[deepcopy(b) if b['open_time_ms']+DAY<=known else dict(open_time_ms=b['open_time_ms'],open='FUTURE',high=None,low=-1,close={}) for b in daily]
            assert next_closed_bar_followthrough(poison,known,origin_time_ms=stamp,kind=kind)==feature
            assert next_closed_bar_followthrough(poison,known-1,origin_time_ms=stamp,kind=kind)['status']=='next_bar_not_closed'
    check('all_546_origin_vectors_exported',len(corpus)==546)
    check('all_observed_vectors_prefix_equal_and_future_poison_safe',True)
    check('no_vector_available_before_next_close',True)
    lookup={r['price']:r for r in corpus}
    may=lookup[107134.3]['feature'];aug=lookup[107432.6]['feature']
    check('May20_high_and_close_above_May19',may['both_wick_and_close_progressed'])
    check('May20_close_still_below_May19_high',not may['closed_beyond_origin_extreme'])
    check('Aug30_wick_lower_is_not_silently_erased',aug['wick_extended'] and abs(aug['wick_extension_price']-132.6)<1e-7)
    check('Aug30_close_away_from_lower_wick',aug['wick_extended_but_close_moved_away'])
    check('May19_later_retests_not_claimed_own',all(e['role']=='later_retest' for e in lookup[107134.3]['working_episode_attribution']))
    check('Aug29_prior_confirmation_not_claimed_own',all(e['role']=='historical_confirmation' for e in lookup[107432.6]['working_episode_attribution']))
    check('both_strict_own_reactions_remain_empty',not lookup[107134.3]['own_reactions'] and not lookup[107432.6]['own_reactions'])
    for price in [107134.3,107432.6]:
        f=lookup[price]['feature'];axis=400000.
        mirror=[{**b,'open':axis-b['open'],'high':axis-b['low'],'low':axis-b['high'],'close':axis-b['close']} for b in daily]
        other=next_closed_bar_followthrough(mirror,snap['as_of_ms'],origin_time_ms=f['origin_time_ms'],kind='L' if f['kind']=='H' else 'H')
        for key in ['wick_extension_price','close_progress_vs_origin_close_price','close_beyond_origin_extreme_price']:
            assert abs(other[key]-f[key])<1e-7
        for key in ['both_wick_and_close_progressed','body_held_on_reaction_side','wick_extended_but_close_moved_away']:
            assert other[key]==f[key]
    check('direction_symmetry_for_both_focus_origins',True)
    check('runtime_model_and_baseline_unchanged',all(sha(ROOT/p)==h for p,h in read(OUT/'runtime_before.json').items()) and all(sha(ROOT/p)==h for p,h in read(OUT/'source_bindings.json').items()))
    write('next_bar_corpus.json',corpus)
    write('next_bar_verification.json',dict(checks=checks,passed=len(checks),all_passed=True))
    write('next_bar_result.json',dict(candidate_count=len(corpus),focus={str(p):lookup[p] for p in [107134.3,107432.6]},
        diagnostic_only=True,selection_changed=False,score_changed=False,model_refitted=False,
        pending_author_interpretation=['August30 wick extension versus no continuation','Formation contacts versus October10 later return']))
    print('Exported546 next-bar observations;',len(checks),'checks passed; no decisions or scores changed.')
if __name__=='__main__':main()
