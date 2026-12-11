"""Compare source-reviewed roles with automatic outputs, without injecting them.

The displayed nearest-price snapshot is incomplete. Use the complete selection
audit and preselection profile. Unknown evidence is never a negative author
label; an observed candidate failure does not rewrite the supervised target.
"""
from pathlib import Path
import importlib.util
from prepare import OUT, T, ROOT, BASE, PREVIOUS, read, write, sha


def assess(supervision, snapshot_path, preselection_path):
    target=read(supervision)
    source=ROOT/target['source_binding']['path']
    if sha(source)!=target['source_binding']['sha256']:
        raise ValueError('author_source_hash_mismatch')
    ident=target['origin']
    market_source=ROOT/ident['source_path']
    if sha(market_source)!=ident['source_sha256']:
        raise ValueError('market_source_hash_mismatch')
    raw=read(market_source)['bars']
    for identity in [ident,*(c['identity'] for c in target['confirmations'])]:
        bar=raw[identity['global_index']]
        if (bar['open_time_ms']!=identity['open_time_ms'] or
                bar['high' if identity['wick']=='H' else 'low']!=identity['wick_price']):
            raise ValueError('exact_author_identity_mismatch')
    snapshot=read(snapshot_path)
    history_path=BASE/'candidate_own/engine/level_history.py'
    spec=importlib.util.spec_from_file_location('_review_closed_history_window',history_path)
    history=importlib.util.module_from_spec(spec);spec.loader.exec_module(history)
    closed=[r for r in raw if r['open_time_ms']+86400000<=snapshot['as_of_ms']]
    if len(closed)!=snapshot['closed_D1_count']:
        raise ValueError('snapshot_closed_history_mismatch')
    _,window=history.daily_level_history(closed,interval='1d',as_of_ms=snapshot['as_of_ms'])
    candidates=[r for r in snapshot['selection_audit'] if r['price']==target['level_price']
                and r['bsu_time'][:10]==ident['date_UTC'] and r['bsu_index']==ident['global_index']]
    profiles=[r for r in read(preselection_path) if r['price']==target['level_price']
              and r['bsu_time'][:10]==ident['date_UTC'] and r['structure']['kind']==ident['wick']]
    if len(candidates)>1 or len(profiles)>1:
        raise ValueError('ambiguous_exact_origin')
    candidate=candidates[0] if candidates else None
    profile=profiles[0] if profiles else None
    observed_types=sorted(set(profile.get('basis_tags',[]) if profile else [])|
                          set((candidate or {}).get('type_confluence',{}).get('types',[])))
    required=target['required_origin_types']
    individual_types={kind:(kind in observed_types if profile is not None else None) for kind in required}
    own_inflection=None
    contact_results=[]
    if profile:
        offset=ident['global_index']-profile['bsu_index']
        if offset!=window['start_index'] or profile['structure']['bsu_index']!=profile['bsu_index']:
            raise ValueError('preselection_history_offset_mismatch')
        if profile['structure']['bsu_time'][:10]!=ident['date_UTC']:
            raise ValueError('profile_origin_date_mismatch')
        inflection=profile.get('inflection_check') or {}
        reinforcement=inflection.get('reinforcing_bsu')
        own_current_leg=(candidate or {}).get('own_current_leg_evidence') or {}
        native=bool(inflection.get('status')=='confirmed' and inflection.get('price')==ident['wick_price']
            and (inflection.get('kind',ident['wick'])==ident['wick'])
            and (inflection.get('index',profile['bsu_index'])+offset==ident['global_index'])
            and type(inflection.get('confirmation_index')) is int
            and profile['bsu_index']<=inflection['confirmation_index']<len(closed)-offset
            and (reinforcement is None or (reinforcement.get('index',-1)+offset==ident['global_index']
                and reinforcement.get('price')==ident['wick_price']
                and reinforcement.get('time','')[:10]==ident['date_UTC'])))
        # A merged same-price record without its own identity is insufficient.
        if native and inflection.get('coincident_inflection_evidence') and 'index' not in inflection:
            native=None
        current_leg=bool(own_current_leg.get('index')==ident['global_index']
            and own_current_leg.get('kind')==ident['wick']
            and own_current_leg.get('price')==ident['wick_price']
            and own_current_leg.get('status')=='confirmed'
            and type(own_current_leg.get('confirmation_index')) is int
            and ident['global_index']<=own_current_leg['confirmation_index']<len(closed))
        own_inflection=True if current_leg or native is True else None if native is None else False
    for confirmation in target['confirmations']:
        observed=[]
        if profile:
            for event in profile['structure'].get('events',[]):
                indices=event.get('indices',[event.get('index')])
                if event.get('kind')==confirmation['identity']['wick'] and any(
                    type(index) is int and index+offset==confirmation['identity']['global_index'] for index in indices):
                    if event.get('time') and event['time'][:10]!=confirmation['identity']['date_UTC']:
                        raise ValueError('confirmation_event_date_mismatch')
                    if type(event.get('known_index')) is int and event['known_index']+offset>=len(closed):
                        raise ValueError('confirmation_evidence_not_closed')
                    if event.get('price')!=confirmation['identity']['wick_price']:
                        raise ValueError('confirmation_wick_price_mismatch')
                    observed.append(event)
        contact_results.append(dict(identity=confirmation['identity'],expected_confirms_level=True,
            observed_confirms_level=(any(e.get('confirms_level') is True and not e.get('entry_context_only')
                and e.get('role') not in ('false_breakout','false_breakout_two_bar','chop')
                for e in observed) if profile else None),
            observed_events=observed,
            status='profile_observed' if profile else 'unknown_no_exact_profile'))
    all_types=all(value is True for value in individual_types.values())
    all_contacts=all(c['observed_confirms_level'] is True for c in contact_results)
    return dict(schema='exact_origin_and_contact_role_assessment_v1',
        input_bindings={p.relative_to(ROOT).as_posix():sha(p) for p in [supervision,snapshot_path,preselection_path]},
        author_expected=dict(origin=ident,types=required,one_selection_fact_only=target['selection_fact_id']),
        exact_origin_candidate_present=candidate is not None,
        selected=bool(candidate and candidate['decision']=='kept'),
        complete_profile_available=profile is not None,
        observed_types=observed_types,individual_required_types=individual_types,
        all_required_types_observed=all_types,own_origin_inflection_observed=own_inflection,
        confirmations=contact_results,
        matches_all_reviewed_roles=bool(candidate and all_types and own_inflection and all_contacts),
        author_labels_modified=False,manual_level_injected=False,automatic_threshold_changed=False,
        no_profitability_or_blind_accuracy_claim=True)


def main():
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument('--snapshot',type=Path)
    p.add_argument('--preselection',type=Path)
    args=p.parse_args()
    if bool(args.snapshot)!=bool(args.preselection):p.error('Supply both snapshot and complete preselection.')
    targets=OUT/'role_supervision.json'
    if args.snapshot:
        import json
        print(json.dumps(assess(targets,args.snapshot.resolve(),args.preselection.resolve()),ensure_ascii=False,indent=2))
        return
    results={
        'validated_baseline':assess(targets,BASE/'own_origin/snapshot.json',BASE/'own_origin/preselection.json'),
        'rejected_parent_removal':assess(targets,PREVIOUS/'shadow_removal/snapshot.json',PREVIOUS/'shadow_removal/preselection.json')}
    write('automatic_role_assessment.json',results)
    for name,r in results.items():
        print(name,{'candidate_present':r['exact_origin_candidate_present'],'types':r['individual_required_types'],
              'own_inflection':r['own_origin_inflection_observed'],
              'Nov13_confirmation':r['confirmations'][0]['observed_confirms_level'],
              'all_roles_match':r['matches_all_reviewed_roles']},flush=True)


if __name__=='__main__':main()
