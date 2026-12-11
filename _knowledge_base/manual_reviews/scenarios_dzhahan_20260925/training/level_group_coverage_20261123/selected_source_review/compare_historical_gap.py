"""Bounded snapshot comparison for J0242; no discovery rerun or code mutation."""
from pathlib import Path
import hashlib,json

OUT=Path(__file__).resolve().parent
ROOT=next(p for p in OUT.parents if (p/'knowledge/catalog').is_dir())
T=OUT.parent.parent
BASE=T/'author_90422_rejection_20261123'
HASHES={}
def read(p):
    HASHES[p.relative_to(ROOT).as_posix()]=hashlib.sha256(p.read_bytes()).hexdigest()
    return json.loads(p.read_text('utf-8-sig'))

def view_score(r):
    if r.get('channel_standalone_stop_quality'):
        return r['channel_standalone_stop_quality']['native_admission_score']
    return r.get('ordinary_strength_before_current_leg',r.get('ordinary_strength_before_channel_role',r['native_admission_strength_score']))

def main():
    contexts={}
    for label,folder in [('Dec17',OUT.parent/'historical_availability/2025-12-17'),
                         ('Dec25',OUT.parent/'historical_availability/2025-12-25'),
                         ('current',BASE/'public_result')]:
        s=read(folder/'snapshot.json');p=read(folder/'preselection.json')
        contexts[label]={'snapshot':s,'records':{r['price']:r for r in s['selection_audit']},
            'raw':{r['price']:r for r in p},'offset':s['breakout_attribution']['working_offset']}
    rows=[]
    for label,c in contexts.items():
        for price in (115749.,115750.,111950.,111945.2,123742.2,123733.9,111968.,117896.7):
            r=c['records'][price];raw=c['raw'][price]
            channels=[]
            for q in raw['structure'].get('channels',[]):
                channels.append({**q,'start_global':q['start_index']+c['offset'],
                    'end_global':q['end_index']+c['offset']})
            rows.append({'context':label,'price':price,'decision':r['decision'],'reasons':r['reasons'],
                'origin_global_index':r['bsu_index'],'native_admission_score':r['native_admission_strength_score'],
                'own_comparison_score':r['strength_score'],'relational_channel_score':view_score(r),
                'ordinary_strength_before_current_leg':r.get('ordinary_strength_before_current_leg'),
                'native_reaction_episodes':r['reaction_episodes'],
                'channel_context':r.get('channel_context'),
                'recorded_own_channels':channels,
                'May22_native_events':[e for e in raw['structure']['events'] if e.get('time','').startswith('2025-05-22')],
                'neighbor_ATR_postfilter':r.get('neighbor_ATR_postfilter')})
    subject_equal={}
    for price in (115749.,115750.):
        early=contexts['Dec17']['records'][price];late=contexts['current']['records'][price]
        subject_equal[str(price)]={k:early[k]==late[k] for k in (
            'reaction_episodes','native_admission_strength_score','strength_score','origin_evidence','interaction_chopping')}
    # Retain the literal difference and explain its producer frame explicitly.
    old_origin=contexts['Dec17']['records'][115749.]['origin_evidence']
    new_origin=contexts['current']['records'][115749.]['origin_evidence']
    normalized_origin=json.loads(json.dumps(new_origin))
    old_count=old_origin['independent_mirror_group_admission']['prefix_checks'][0]['closed_count']
    new_count=new_origin['independent_mirror_group_admission']['prefix_checks'][0]['closed_count']
    normalized_origin['independent_mirror_group_admission']['prefix_checks'][0]['closed_count']+=contexts['current']['offset']
    origin_difference={'path':'/independent_mirror_group_admission/prefix_checks/0/closed_count',
        'historical':old_count,'current':new_count,'current_working_offset':contexts['current']['offset'],
        'all_other_origin_evidence_exact':old_origin==normalized_origin,
        'interpretation':'Prefix counts are local to the working frame;356 equals204+152. Absolute known indices/times remain the same.'}
    # Exact existing consumer arithmetic, using the channels each snapshot records.
    comparisons=[]
    for label,lo,hi in [('Dec17',111950.,123742.2),('Dec17',111945.2,123733.9),
                        ('Dec25',111950.,123742.2),('current',111945.2,123742.2)]:
        r=contexts[label]['records'];sub=view_score(r[115749.]);low=view_score(r[lo]);high=view_score(r[hi])
        comparisons.append({'context':label,'lower':lo,'upper':hi,'subject_score':sub,
            'lower_score':low,'upper_score':high,'existing_strict_min_comparison_passes':sub<min(low,high),
            'note':'Arithmetic of the existing prerequisite only; no counterfactual engine execution or full admission proof.'})
    for name in ('level_selection.py','channel_stop_quality.py','level_history.py'):
        p=BASE/'candidate/engine'/name
        HASHES[p.relative_to(ROOT).as_posix()]=hashlib.sha256(p.read_bytes()).hexdigest()
    result={'schema':'historical_J0242_selection_gap_diagnosis_v1','observations':rows,
        'subject_native_facts_exact_across_earlier_and_current_asof':subject_equal,
        'origin_evidence_coordinate_difference':origin_difference,
        'existing_channel_comparison_arithmetic':comparisons,
        'conclusions':[
            '115749 keeps the same Oct26->Nov4 native reaction, native score7.27962755 and independent score12.32940128 in both December prefixes and current full output. The subject did not gain or lose future reaction evidence.',
            'Current output rejects115749/115750 through weak_channel_interior. December selects115749;115750 loses only to its same-area representative.',
            'The physical channel spans Jul31-Oct28 in all compared records, but its chosen endpoints differ: December123742.2 uses111950; December111945.2 uses123733.9. Current views use111945.2/123742.2.',
            'The channel policy tests subject score against the weaker boundary. December111950 uses ordinary score3.631857 before its own-current-leg bonus, below subject7.279628. The other December upper123733.9 has zero native admission and is ineligible. Current111945.2 scores10.602491 and123742.2 scores8.721131, so the subject is weaker than both.',
            'Historical working offset is0; current offset152. May22 support of111945.2 is historically masked as chop by Jan20 origin109951.7/global90, but current cropped working context excludes that older origin and retains May22 touch/reaction. These are different contexts, not evidence of a same-input nondeterminism.',
            'The observation supports a working-window/neighbor-evidence mechanism for the gate gap. No engine counterfactual was run, so this does not prove that dropping the old origin alone is the sole cause of every endpoint change.',
            'In December the one-ATR postfilter additionally removes117896.7 in favor of115749 (gap0.652ATR). That is a downstream consequence of the unresolved quality ordering, not a source-based approval of115749.'
        ],
        'strict_same_closed_context_paradox_proved':False,
        'future_subject_reaction_used':False,
        'root_group_semantic_gap_remains':True,
        'next_step':'Bounded closed-prefix regression for the existing channel/neighbor consumer: preserve the real Jan20 foreign context and compare independent group foundations for the Jul31-Oct28 channel. Verify why lower-boundary support uses the context-masked ordinary score while selection uses independent strength; test a generic evidence-consistent comparison with accepted mirror/limit controls. Do not transplant the September channel backwards, erase own LP/chop, impose a mandatory PN/BSU, or blacklist the price.',
        'new_author_question_required':False,
        'source_reason_already_known':'J0242 weak local/chopped group; accepted PN July10 foundation and rejection of local chop edge were already explained.',
        'engine_runs':0,'production_mutations':False,'source_hashes':HASHES}
    result['source_hashes'][Path(__file__).relative_to(ROOT).as_posix()]=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    (OUT/'gap_review.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n','utf-8')
    print(json.dumps({'subject_same':subject_equal,'comparisons':comparisons,'new_author_question_required':False}))

if __name__=='__main__':main()
