"""Combine technical availability with the unchanged, source-bound J0242 gate."""
import hashlib
import json
from pathlib import Path
from datetime import datetime, timezone

OUT=Path(__file__).resolve().parent
ROOT=next(p for p in OUT.parents if (p/'knowledge/catalog').is_dir())
STAGE=OUT.parent
T=STAGE.parent
HASHES={}

def read(path):
    HASHES[path.relative_to(ROOT).as_posix()]=hashlib.sha256(path.read_bytes()).hexdigest()
    return json.loads(path.read_text('utf-8-sig'))

def main():
    technical=read(OUT/'historical_availability_review.json')
    market=read(T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')['bars']
    records=[]
    for date in ('2025-12-17','2025-12-25'):
        gate=read(OUT/('J0242_'+date+'.json'))
        snapshot=read(STAGE/'historical_availability'/date/'snapshot.json')
        conflicts=[]
        for conflict in gate['selected_historical_group_conflicts']:
            row=next(r for r in snapshot['selection_audit']
                if r['price']==conflict['price'] and r['bsu_time']==conflict['bsu_time'])
            group=row['origin_evidence'].get('independent_mirror_group_admission',{}).get('formation_group',{})
            known=group.get('known_index')
            reaction_clocks=[]
            for episode in row['reaction_episodes']:
                best=episode['best'];index=best['known_index']
                reaction_clocks.append({'reaction_contact_index':best['index'],
                    'reaction_contact_date':datetime.fromtimestamp(market[best['index']]['open_time_ms']/1000,timezone.utc).date().isoformat(),
                    'reaction_basis':best['stopping_context']['basis'],
                    'proof_known_index':index,'proof_known_at_ms':market[index]['open_time_ms']+86400000,
                    'closed_by_requested_asof':market[index]['open_time_ms']+86400000<=snapshot['as_of_ms']})
            conflicts.append({'price':row['price'],'origin_global_index':row['bsu_index'],
                'origin_date_UTC':row['bsu_time'][:10],
                'matched_dated_core_and_mirror':conflict['all_source_core_wicks_present'] and conflict['same_explicit_mirror_pair'],
                'source_core_wicks':conflict['source_core_wicks'],'source_mirror_pair':conflict['source_mirror_pair'],
                'support_delta':conflict['support_delta'],
                'current_admission_group':group,
                'current_admission_known_at_ms':None if known is None else market[known]['open_time_ms']+86400000,
                'current_admission_closed_by_requested_asof':known is not None and market[known]['open_time_ms']+86400000<=snapshot['as_of_ms'],
                'native_reaction_clocks':reaction_clocks,
                'new_support_materiality_proved':False,
                'interpretation':'The old dated root group is selected again under another exact representative. The later October reaction is causally closed at these December cutoffs, but is not a new observation relative to the reviewed market. The changed September own-role classification does not itself resolve the author quality refusal.',
                'not_concluded':['all nearby prices are the same group','all future formations are forever excluded','historical deployed behavior','a new user explanation is required for the already reviewed root group'],
                'followup':'Review the historical selection consumer and evidence of independent support using the preserved author reason; do not add a price blacklist or erase physical contacts.'})
        records.append({'date_UTC':date,'evaluator_input_checks_passed':gate['all_input_checks_passed'],
            'passes_current_review_gate':gate['passes_current_review_gate'],
            'selected_historical_group_conflicts':conflicts,
            'other_mirror_evidence_unresolved':gate['selected_unresolved_mirror_evidence']})
        for path,expected in gate['source_hashes'].items():
            assert hashlib.sha256((ROOT/path).read_bytes()).hexdigest()==expected,path
            HASHES[path]=expected
    technical_pass=technical['all_checks_passed'] and all(r['evaluator_input_checks_passed'] for r in records)
    semantic_pass=all(r['passes_current_review_gate'] for r in records)
    result={'schema':'two_closed_prefix_semantic_review_v1',
        'technical_checks_passed':technical_pass,
        'J0233_four_representatives_not_selected_at_both_dates':technical['four_representatives_claim']['all_not_selected_at_reviewed_dates'],
        'known_group_semantic_checks_passed':semantic_pass,
        'all_checks_passed':technical_pass and semantic_pass,
        'overall_quality_status':'unresolved_historical_known_group_conflict' if not semantic_pass else 'bounded_review_passed',
        'records':records,'source_hashes':HASHES,
        'current_18_working_selection_changed':False,
        'all_other_historical_selected_groups_author_reviewed':False,
        'other_historical_group_108455_1_status':'No exact dated-origin journal decision found in the separate 246-record scan; not classified by price proximity. Parent archive review remains separate.',
        'engine_runs':0,'runtime_filter_added':False,'new_author_question':None,
        'scope':'Technical closed-history validity and J0233 availability are satisfied. Whole historical selection quality is not marked PASS because the existing J0242 coverage gate fails on 115749 at both requested dates.'}
    result['source_hashes'][Path(__file__).relative_to(ROOT).as_posix()]=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    path=OUT/'historical_semantic_review.json'
    path.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n','utf-8')
    print(json.dumps({'technical_checks_passed':technical_pass,'known_group_semantic_checks_passed':semantic_pass,
        'all_checks_passed':result['all_checks_passed'],'selected_conflicts':[[x['price'] for x in r['selected_historical_group_conflicts']] for r in records]}))

if __name__=='__main__':main()
