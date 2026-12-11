"""Assess the source's historical-mirror role separately from ordinary contact.

The existing evaluator and its false ordinary-contact result are preserved.
No label, detector input, tolerance, price, score or trading rule is changed.
"""
import argparse
import json
from pathlib import Path
from prepare import ROOT,ROLES,RAW,read,sha


def assess(snapshot_path,legacy_path):
    supervision_path=ROLES/'role_supervision.json'
    target=read(supervision_path);snapshot=read(snapshot_path);legacy=read(legacy_path)
    assert legacy['input_bindings'].get(snapshot_path.relative_to(ROOT).as_posix())==sha(snapshot_path),'legacy_snapshot_binding_mismatch'
    source=ROOT/target['source_binding']['path']
    assert sha(source)==target['source_binding']['sha256'],'author_source_changed'
    assert sha(RAW)==target['origin']['source_sha256'],'OHLC_source_changed'
    bars=read(RAW)['bars'];origin=target['origin'];assessed=[]
    for ident in [origin,*[c['identity'] for c in target['confirmations']]]:
        bar=bars[ident['global_index']]
        assert bar['open_time_ms']==ident['open_time_ms']
        assert bar['high' if ident['wick']=='H' else 'low']==ident['wick_price']
    closed=[r for r in bars if r['open_time_ms']+86400000<=snapshot['as_of_ms']]
    assert len(closed)==snapshot['closed_D1_count']
    relations=snapshot.get('historical_mirror_relations',[])
    for expected in target['confirmations']:
        old=expected['identity']
        matches=[r for r in relations if r.get('role')=='historical_mirror_price_association'
                 and r.get('accepted_relation') is True
                 and r.get('old_index')==old['global_index'] and r.get('old_kind')==old['wick']
                 and r.get('old_price')==old['wick_price']
                 and r.get('origin_index')==origin['global_index'] and r.get('origin_kind')==origin['wick']
                 and r.get('quoted_price')==origin['wick_price']]
        assert len(matches)<=1,'duplicate_exact_historical_relation'
        relation=matches[0] if matches else None
        known=relation.get('known_index') if relation else None
        temporal=bool(relation and type(known) is int and known==len(closed)-1
            and origin['global_index']<=known
            and relation.get('known_at_ms')==closed[known]['open_time_ms']+86400000
            and relation['known_at_ms']<=snapshot['as_of_ms']
            and relation.get('availability_policy')=='current_closed_asof_no_earliest_claim'
            and relation.get('first_actual_full_engine_availability_known') is False)
        observation_only=bool(relation and relation.get('strength_bonus')==0.0
            and relation.get('ordinary_contact_at_quoted_price_granted') is False
            and relation.get('positive_LP_strength_granted') is False
            and relation.get('foundation_or_PN_admission_changed') is False
            and relation.get('entry_or_selection_changed') is False)
        supported_type=expected['role']=='author_confirmed_historical_mirror_contact'
        assessed.append(dict(identity=old,source_role=expected['role'],historical_relation_observed=bool(relation),
            closed_availability_valid=temporal,observation_only=observation_only,
            source_typed_role_satisfied=bool(supported_type and relation and temporal and observation_only),
            relation=relation,legacy_ordinary_contact_result=next((c['observed_confirms_level']
                for c in legacy['confirmations'] if c['identity']['global_index']==old['global_index']),None)))
    return dict(schema='source_typed_historical_mirror_assessment_v1',
        semantic_basis='Preserved supervision explicitly names author_confirmed_historical_mirror_contact. '
            'A typed historical association does not grant ordinary same-price trading-contact validity.',
        origin=origin,required_types=target['required_origin_types'],confirmations=assessed,
        exact_origin_candidate_present=legacy['exact_origin_candidate_present'],selected=legacy['selected'],
        own_origin_inflection_observed=legacy['own_origin_inflection_observed'],
        all_required_types_observed=legacy['all_required_types_observed'],
        matches_source_typed_roles=bool(legacy['exact_origin_candidate_present']
            and legacy['all_required_types_observed'] and legacy['own_origin_inflection_observed']
            and all(c['source_typed_role_satisfied'] for c in assessed)),
        legacy_ordinary_assessment_pass=legacy['matches_all_reviewed_roles'],legacy_evaluator_changed=False,
        author_labels_modified=False,positive_LP_strength_granted=False,score_or_selection_changed=False,
        earliest_actual_availability_claimed=False,
        checked_bindings={p.relative_to(ROOT).as_posix():sha(p) for p in
            [snapshot_path,legacy_path,supervision_path,source,RAW,Path(__file__).resolve()]})


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--snapshot',type=Path,required=True)
    parser.add_argument('--legacy-assessment',type=Path,required=True)
    args=parser.parse_args()
    print(json.dumps(assess(args.snapshot.resolve(),args.legacy_assessment.resolve()),ensure_ascii=False,indent=2))
