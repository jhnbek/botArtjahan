"""Check explicit author working-selection pairs individually, not by totals."""
from pathlib import Path
from prepare import OUT, ROOT, BASE, PREVIOUS, read, write, sha


def assess(snapshot_path):
    preferences=read(OUT/'source_preferences_v13.json')
    snapshot=read(snapshot_path)
    rows=snapshot['selection_audit']
    comparisons=[]
    for pair in preferences['preferences']:
        if not pair['exact_origin_learning_eligible']:
            continue
        for source_id in pair['author_source_ids']:
            source=preferences['sources'][source_id]
            if sha(ROOT/source['path'])!=source['sha256']:
                raise ValueError('author_pair_source_hash_mismatch:'+source_id)
        endpoints={}
        for side in ('preferred','disfavored'):
            ident=pair[side]['observed_OHLC_identity']
            source=ROOT/ident['source_path']
            if sha(source)!=ident['source_sha256']:
                raise ValueError('pair_OHLC_source_hash_mismatch')
            raw=read(source)['bars']
            index=int(ident['json_pointer'].rsplit('/',1)[-1])
            if raw[index]['open_time_ms']!=ident['open_time_ms'] or raw[index][ident['wick']]!=ident['observed_wick_price']:
                raise ValueError('pair_wick_binding_mismatch')
            matches=[r for r in rows if r['price']==ident['observed_wick_price']
                     and r['bsu_index']==index and r['bsu_time'][:10]==ident['bar_open_UTC'][:10]]
            if len(matches)>1:raise ValueError('duplicate_pair_origin')
            row=matches[0] if matches else None
            endpoints[side]=dict(identity=ident,candidate_present=row is not None,
                selected=bool(row and row['decision']=='kept'),
                score=row.get('strength_score') if row else None)
        first,second=endpoints['preferred'],endpoints['disfavored']
        if first['selected'] and second['selected']:
            status='violates_author_choice_both_retained'
        elif second['selected']:
            status='violates_author_choice_disfavored_retained'
        elif first['selected'] and second['candidate_present']:
            status='represented_pair_matches_selection'
        elif first['selected']:
            status='preferred_selected_other_origin_absent_not_a_complete_pair_test'
        else:
            status='unresolved_preferred_not_selected'
        comparisons.append(dict(id=pair['id'],scope=pair['relation_scope'],status=status,**endpoints))
    violations=[r['id'] for r in comparisons if r['status'].startswith('violates_')]
    unresolved=[r['id'] for r in comparisons if r['status'].startswith('unresolved_')]
    return dict(schema='explicit_author_level_selection_pair_check_v1',
        input_bindings={p.relative_to(ROOT).as_posix():sha(p) for p in [snapshot_path,OUT/'source_preferences_v13.json']},
        comparisons=comparisons,selection_violations=violations,unresolved_preferred=unresolved,
        passes_author_selection_constraints=not violations and not unresolved,
        absent_endpoint_is_not_a_negative_training_label=True,
        no_aggregate_count_can_cancel_individual_violation=True,
        candidate_modified=False,model_retrained=False)


def main():
    import argparse,json
    parser=argparse.ArgumentParser();parser.add_argument('--snapshot',type=Path)
    args=parser.parse_args()
    if args.snapshot:
        print(json.dumps(assess(args.snapshot.resolve()),ensure_ascii=False,indent=2));return
    result={name:assess(path) for name,path in [
        ('accepted_research',BASE/'candidate_checks/baseline_snapshot.json'),
        ('previous_PN_variant',PREVIOUS/'mirror_result/snapshot.json')]}
    write('automatic_pair_assessment.json',result)
    print({k:dict(violations=r['selection_violations'],unresolved=r['unresolved_preferred']) for k,r in result.items()},flush=True)


if __name__=='__main__':main()
