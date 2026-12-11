"""Saved catalog equivalence and bounded offset/clock controls; no discovery."""
from copy import deepcopy
import hashlib
import importlib.util
import json
from pathlib import Path

OUT=Path(__file__).resolve().parent
T=OUT.parent.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
OLD=T/'same_bar_recovery_20261021/prefix_boundaries'
HASHES,CHECKS={},{}


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def bind(p):HASHES[p.relative_to(ROOT).as_posix()]=sha(p);return p
def read(p):return json.loads(bind(p).read_text(encoding='utf-8-sig'))
def check(name,value):CHECKS[name]=bool(value)


def main():
    bind(Path(__file__))
    spec=importlib.util.spec_from_file_location('_pure_foundation',bind(OUT/'foundation_certificates.py'))
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    enumerate_certs=module.enumerate_foundation_certificates
    expected=read(OLD/'certificates.json')
    market=read(T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')
    counts={}
    for n in (180,331,405):
        prefix=OLD/f'prefix_{n}'
        snap=read(prefix/'snapshot.json');raw=read(prefix/'preselection.json')
        pn=read(prefix/'historical_PN_context.json')
        inputs=(snap,raw,pn,market['bars'][:n]);before=deepcopy(inputs)
        actual=enumerate_certs(snap,raw['levels'],pn,inputs[3],working_offset=raw['working_offset'])
        check(f'prefix{n}_entire_catalog_exact',actual==expected[str(n)])
        check(f'prefix{n}_inputs_immutable',inputs==before)
        counts[str(n)]=len(actual)
    current=T/'native_breakout_attribution_20261021/result'
    current_snapshot=read(current/'snapshot.json');current_raw=read(current/'preselection.json')
    current_PN=read(current/'historical_PN_context.json')
    current_bars=[b for b in market['bars'] if b['open_time_ms']+86400000<=current_snapshot['as_of_ms']]
    current_certs=enumerate_certs(current_snapshot,current_raw,current_PN,current_bars,working_offset=152)
    check('actual598_offset152_certificate_identities_and_clocks_valid',len(current_raw)==598
        and len(current_bars)==701 and bool(current_certs) and all(
        152<=r['origin_index']<=r['known_index']<701 and r['kind'] in ('H','L')
        and current_bars[r['origin_index']]['high' if r['kind']=='H' else 'low']==r['price'] for r in current_certs))
    raw_by_identity={(r['price'],r['bsu_index']+152):r for r in current_raw}
    check('actual_current_inflection_clocks_shift_exactly152',all(
        proof['known_index']==raw_by_identity[r['price'],r['origin_index']]['inflection_check']['confirmation_index']+152
        for r in current_certs for proof in r['individual_foundation_proofs']
        if proof['route']=='confirmed_own_inflection'))
    day=86400000
    bars=[dict(open_time_ms=i*day,open=150+i,high=200+i,low=100+i,close=160+i) for i in range(10)]
    row=dict(price=106.,bsu_index=6,decision='rejected',reasons=['too_close_to_stronger_level'],strength_score=3.,
        origin_evidence=dict(original_foundation_valid=True,own_reactions=[dict(index=6,end_index=7,
            best=dict(index=6,kind='L',known_index=7))]),
        independent_held_limit_basis=dict(indices=[6,7],known_index=8,
            ordinary_departure=dict(known_index=8)))
    raw=[dict(price=106.,bsu_index=2,structure={},inflection_check=dict(status='confirmed',
        confirmation_index=4,held_retests=[dict(index=3,known_index=4)]))]
    snapshot=dict(closed_D1_count=10,as_of_ms=10*day,selection_audit=[row])
    parent=dict(index=6,price=106.,kind='L',known_index=7,known_at_ms=8*day,
        evidence=dict(confirmation=dict(index=7)))
    pn=dict(full_history_resolution=dict(closed_count=10,as_of_ms=10*day,
        blocked_external_late_reclassification=False,retained_origins=[parent]))
    initial=deepcopy((snapshot,raw,pn,bars))
    actual=enumerate_certs(snapshot,raw,pn,bars,working_offset=4)
    proof=actual[0]
    check('nonzero_offset_all_four_routes_global',len(actual)==1 and proof['origin_index']==6
        and proof['known_index']==8 and proof['verification_known_index']==9 and proof['kind']=='L'
        and proof['proof_indices']==[6,7,8] and len(proof['quality_certificate']['types'])==4)
    anchor=next(p for p in proof['individual_foundation_proofs'] if p['route']=='confirmed_own_inflection')
    check('raw_inflection_nested_indices_rebased_only_once',anchor['evidence']['confirmation_index']==8
        and anchor['evidence']['held_retests']==[dict(index=7,known_index=8)])
    globalraw=deepcopy(raw);globalraw[0]['bsu_index']=6
    globalraw[0]['inflection_check']=deepcopy(anchor['evidence'])
    check('equivalent_global_and_local_raw_representations_identical',
        enumerate_certs(snapshot,globalraw,pn,bars,working_offset=0)==actual)
    check('global_audit_and_PN_evidence_not_double_shifted',
        next(p for p in proof['individual_foundation_proofs'] if p['route']=='confirmed_own_PN')['evidence']==parent
        and next(p for p in proof['individual_foundation_proofs'] if p['route']=='closed_ordinary_own_reaction')['evidence']==row['origin_evidence']['own_reactions'][0])
    check('synthetic_all_inputs_immutable',(snapshot,raw,pn,bars)==initial)
    def rejected(s=snapshot,r=raw,p=pn,b=bars,offset=4):
        try:enumerate_certs(s,r,p,b,working_offset=offset)
        except ValueError:return True
        return False
    check('already_global_raw_with_nonzero_offset_refused',rejected(r=globalraw))
    check('future_bars_beyond_snapshot_refused',rejected(b=bars+[dict(bars[-1],open_time_ms=10*day)]))
    badpn=deepcopy(pn);badpn['full_history_resolution']['as_of_ms']+=day
    check('wrong_full_PN_cutoff_refused',rejected(p=badpn))
    badpn=deepcopy(pn);badpn['full_history_resolution']['blocked_external_late_reclassification']=True
    check('unresolved_full_PN_refused',rejected(p=badpn))
    badsnap=deepcopy(snapshot);badsnap['as_of_ms']=9*day
    check('unfinished_bar_in_prefix_refused',rejected(s=badsnap))
    # Isolate each route, then give it future or internally inconsistent clocks.
    def isolated(route):
        s=deepcopy(snapshot);r=deepcopy(raw);p=deepcopy(pn)
        if route!='reaction':s['selection_audit'][0]['origin_evidence']['own_reactions']=[]
        if route!='held':s['selection_audit'][0].pop('independent_held_limit_basis')
        if route!='inflection':r[0]['inflection_check']={}
        if route!='PN':p['full_history_resolution']['retained_origins']=[]
        return s,r,p
    for route in ('reaction','held','inflection','PN'):
        s,r,p=isolated(route)
        check(route+'_isolated_valid',len(enumerate_certs(s,r,p,bars,working_offset=4))==1)
        if route=='reaction':s['selection_audit'][0]['origin_evidence']['own_reactions'][0]['best']['known_index']=10
        if route=='held':s['selection_audit'][0]['independent_held_limit_basis']['indices'].append(9)
        if route=='inflection':r[0]['inflection_check']['confirmation_index']=6
        if route=='PN':p['full_history_resolution']['retained_origins'][0]['known_at_ms']=0
        check(route+'_future_or_inconsistent_proof_refused',not enumerate_certs(s,r,p,bars,working_offset=4))
    s,r,p=isolated('reaction');s['selection_audit'][0]['origin_evidence']['own_reactions'][0]['best']['kind']='H'
    check('opposite_kind_own_reaction_not_used',not enumerate_certs(s,r,p,bars,working_offset=4))
    s,r,p=isolated('reaction');s['selection_audit'][0]['origin_evidence']['own_reactions']=[]
    check('original_valid_flag_alone_not_certificate',not enumerate_certs(s,r,p,bars,working_offset=4))
    check('all_bound_inputs_unchanged',all(sha(ROOT/k)==h for k,h in HASHES.items()))
    report=dict(schema='pure_generic_foundation_certificate_review_v1',all_checks_passed=all(CHECKS.values()),
        checks=CHECKS,source_hashes=HASHES,exact_saved_catalog_counts=counts,
        current_saved598_offset152_certificate_count=len(current_certs),
        API='enumerate_foundation_certificates(snapshot, raw_levels, full_PN_context, bars, *, working_offset=0) -> list',
        coordinate_contract=dict(snapshot_audit='global',raw_levels='local preselection',
            full_PN_context='global full_history_resolution',bars='entire actual closed prefix',
            only_raw_inflection_evidence_rebased=True),
        metadata_differences_from_old_three_catalogs=False,
        implementation_limits=['Pure enumeration consumes actual prefix provenance supplied by its caller; it does not produce or cryptographically authenticate the public snapshot.',
            'No new price/date/teacher rules, no mirror-only or original_valid-only qualification.',
            'No expensive prefix, PN, full discovery or selector rerun was performed.',
            'Structural certificates alone do not authorize ownership of later movement or working selection.'],
        production_promotion_allowed=False,research_activation_allowed=False)
    (OUT/'foundation_certificates_review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(dict(all_checks_passed=all(CHECKS.values()),checks=len(CHECKS),
        failed=[k for k,v in CHECKS.items() if not v],counts=counts)))
    assert all(CHECKS.values())


if __name__=='__main__':main()
