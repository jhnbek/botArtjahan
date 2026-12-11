"""Read-only diagnosis of neighboring reanchors and historical author scope."""
from datetime import datetime
import hashlib
import json
from pathlib import Path

OUT=Path(__file__).resolve().parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
T=ROOT/'_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training'
BASE=T/'author_90025_review_20261019'
hashes={}
def bind(path):
    hashes[path.relative_to(ROOT).as_posix()]=hashlib.sha256(path.read_bytes()).hexdigest()
    return path
def read(path): return json.loads(bind(path).read_text(encoding='utf-8-sig'))
def main():
    experiment=read(OUT/'experiment.json')
    snapshot=read(BASE/'result/snapshot.json')
    raw={x['price']:x for x in read(BASE/'result/preselection.json')}
    baseline={x['price']:x for x in snapshot['selection_audit']}
    journal=bind(ROOT/'_knowledge_base/user_level_feedback.jsonl').read_text(encoding='utf8').splitlines()
    record=json.loads(journal[15])
    offset=baseline[83774.3]['bsu_index']-raw[83774.3]['bsu_index']
    new={x['price']:x for x in experiment['newly_selected_identities']}
    transitions=[]
    for price in experiment['selected_removed']:
        replacement=min(experiment['selected_added'],key=lambda p:abs(p-price))
        a,b=baseline[price],new[replacement]
        old_reactions={(e['best']['index'],e['best']['kind']) for e in a['reaction_episodes']}
        new_reactions={(e['best']['index']+offset,e['best']['kind']) for e in b['reaction_episodes']}
        shared=sorted(old_reactions&new_reactions)
        transitions.append({'old_price':price,'new_price':replacement,'absolute_price_gap':abs(price-replacement),
            'gap_percent_of_lower_price':100*abs(price-replacement)/min(price,replacement),
            'old_origin_UTC':a['bsu_time'],'new_origin_UTC':b['bsu_time'],
            'old_global_origin_index':a['bsu_index'],'new_global_origin_index':b['bsu_index']+offset,
            'shared_best_reaction_bars':[{'global_index':index,'kind':kind} for index,kind in shared],
            'new_reaction_set_is_subset_of_old':new_reactions<=old_reactions,
            'exact_origin_changed':a['bsu_time']!=b['bsu_time'],
            'interpretation':'Near-price representative changed while already-known reaction evidence was reused. This alone neither validates nor rejects the new origin.'})
    checks=[{'name':'journal16_exact_hidden_robot_quote','passed':record['action']=='hide_robot_level'
             and record['price']==83755.3 and record['label']=='human_rejected'},
        {'name':'journal16_has_no_unique_BSU_assignment','passed':not any(k in record for k in ('bsu_index','bsu_time','bsu_date','origin_date'))},
        {'name':'all_three_replacements_reuse_old_best_reaction_evidence','passed':len(transitions)==3
             and all(x['shared_best_reaction_bars'] and x['new_reaction_set_is_subset_of_old'] for x in transitions)},
        {'name':'83755_is_working_replacement_of83774','passed':any(x['old_price']==83774.3 and x['new_price']==83755.3 for x in transitions)},
        {'name':'experiment_remains_not_promoted','passed':experiment['promotion_allowed'] is False}]
    assert all(x['passed'] for x in checks)
    bind(Path(__file__))
    result={'schema':'weak_local_experiment_reanchor_provenance_v1','status':'diagnostic_rejected_candidate',
        'transitions':transitions,'historical_author_record':{'journal_id':'J16','line':16,'record':record},
        'historical_source_scope':[
            'J16 explicitly hides robot quote83755.3 for few contacts and no strong reaction.',
            'It is not a manual-line drawing record and contains no BSU date; do not create an exactDec1-origin negative label.',
            'Selecting this previously hidden quote cannot be presented as an established author-quality improvement.',
            'Current Apr6 existence/weak-working label remains separate; this audit does not widen it into a price-zone blacklist.'],
        'generic_audit_feature':{'name':'nearby_representative_change_with_reused_reaction_evidence',
            'inputs':'selected set difference, raw origin identity, existing reaction index and kind',
            'effect':'review annotation only; zero score/rejection effect',
            'threshold_added':False,'pairing':'nearest added price for each removed price, reported with exact distance; not a new same-area rule'},
        'next_required_evidence':'Resolve attribution of Dec1 reaction and independently validate full prewindow response/channel context before another selection formula.',
        'author_labels_changed':False,'candidate_changed':False,'production_promotion_allowed':False,
        'checks':checks,'all_checks_passed':all(x['passed'] for x in checks),'source_hashes':hashes}
    (OUT/'experiment_provenance.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps({'checks':len(checks),'all_passed':True,'transitions':len(transitions)}))
if __name__=='__main__':main()
