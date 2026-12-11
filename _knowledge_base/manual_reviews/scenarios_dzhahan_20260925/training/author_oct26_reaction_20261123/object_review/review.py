"""Source-bound saved-output review of two dated BTC origins; no engine run."""
from pathlib import Path
from datetime import datetime,timezone
from math import isclose
import hashlib,json

OUT=Path(__file__).resolve().parent
STAGE=OUT.parent;T=STAGE.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE=T/'author_90422_rejection_20261123'
DEC=T/'level_group_coverage_20261123/historical_availability/2025-12-17'
CURRENT=BASE/'public_result'
HASHES={}
AUTHOR_QUOTE='не особо понял твой вопрос. Но можно сказать что хаи 26 октября являются уровнем, от которого пошел откат вниз до лоёв 4 ноября'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):
    HASHES[p.relative_to(ROOT).as_posix()]=sha(p)
    return json.loads(p.read_text('utf-8-sig'))
def bind(p):HASHES[p.relative_to(ROOT).as_posix()]=sha(p)
def save(name,v):(OUT/name).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n','utf-8')
def boundary_summary(b):
    return {k:b.get(k) for k in ('price','origin_index','origin_kind','known_index','known_at_ms',
        'source_field','source_closed_count','verification_known_index','evaluated_for_contact_index','working_selection_proved')}
def episode_summary(e,market):
    b=e['best'];end=b.get('reaction_end_index',e['end_index'])
    return dict(origin_index=e['index'],origin_date=market[e['index']]['open_time'],end_index=end,
        end_date=market[end]['open_time'],known_index=b['known_index'],kind=b['kind'],
        distance_atr=b['distance_atr'],efficiency=b['efficiency'],quality=b['quality'],
        stopping_context=b.get('stopping_context'),entry_gain_excluded_atr=b.get('entry_gain_excluded_atr'))
def main():
    market=read(T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')['bars']
    reports=[];checks={};native_own_trace=[]
    gate_paths={'Dec17':T/'level_group_coverage_20261123/selected_source_review/J0242_2025-12-17.json',
                'current':CURRENT/'group_evaluation.json'}
    for label,folder in [('Dec17',DEC),('current',CURRENT)]:
        s=read(folder/'snapshot.json');raw=read(folder/'preselection.json');v=read(folder/'verification.json')
        gate=read(gate_paths[label]);raw_by_price={r['price']:r for r in raw}
        rows={r['price']:r for r in s['selection_audit']}
        offset=s['breakout_attribution']['working_offset']
        gate_rows={r['price']:r for r in gate['candidate_results']}
        checks[label+'_producer_market_source_bound']=v['source_hashes'].get(
            (T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json').relative_to(ROOT).as_posix())==sha(T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')
        checks[label+'_reused_gate_source_bindings_valid']=all(sha(ROOT/p)==h for p,h in gate['source_hashes'].items())
        checks[label+'_reused_gate_input_checks_passed']=gate['all_input_checks_passed']
        objects=[]
        for price,index in ((115583.,369),(115749.,355)):
            r=rows[price];rawrow=raw_by_price[price];native=rawrow['structure'];own=r['independent_strength']
            ordinary=[{k:e.get(k) for k in ('index','time','kind','price','role','known_index')}
                for e in own['profile']['events'] if e.get('confirms_level')]
            own_episodes=[episode_summary(e,market) for e in own['reaction_episodes']]
            native_episodes=[episode_summary(e,market) for e in r['reaction_episodes']]
            gate_row=gate_rows[price]
            objects.append({'price':price,'origin_global_index':r['bsu_index'],'origin_date':r['bsu_time'],
                'physical_exact_high':market[index]['high'],'physical_identity_exact':r['bsu_index']==index and market[index]['high']==price,
                'raw_native_origin_global_index':native['bsu_index']+offset,'native_strong':native['strong'],
                'native_qualified_global_index':native['qualified_index']+offset,
                'native_qualified_date':market[native['qualified_index']+offset]['open_time'],
                'native_basis_tags':native['basis_tags'],'decision':r['decision'],'reasons':r['reasons'],
                'representative_price':r.get('representative_price'),'representative_origin_date':r.get('representative_bsu_time'),
                'native_admission_score':r['native_admission_strength_score'],'own_score':r['strength_score'],
                'native_reaction_episodes':native_episodes,'own_reaction_episodes':own_episodes,
                'own_profile_mirror_pair_global':own['profile']['mirror_pair'],
                'own_ordinary_contacts':ordinary,
                'source_group_evaluation':{k:gate_row.get(k) for k in ('historical_group_match','status',
                    'all_source_core_wicks_present','same_explicit_mirror_pair','missing_core_wicks','source_core_wicks','source_mirror_pair')},
                'independent_strength_does_not_authorize_working_selection':own['working_admission_authorized'] is False})
        a,b=objects
        checks[label+'_two_distinct_exact_dated_highs']=all(r['physical_identity_exact'] for r in objects) and a['origin_global_index']!=b['origin_global_index']
        checks[label+'_115583_is_separate_raw_admitted_origin']=a['native_strong'] and a['native_qualified_global_index']==372 and a['raw_native_origin_global_index']==369
        checks[label+'_115583_not_J0242_but115749_matches']=not gate_rows[115583.]['historical_group_match'] and gate_rows[115749.]['historical_group_match']
        checks[label+'_115583_native_end373_own_end378']=a['native_reaction_episodes'][0]['end_index']==373 and a['own_reaction_episodes'][0]['end_index']==378
        wrapper=next(r for r in s['breakout_attribution']['current_mirror_retrospective_quality'] if r['price']==115583. and r['origin_index']==369)
        accepted=[x['contract'] for x in wrapper['prepared'] if x.get('accepted')]
        assert len(accepted)==1
        c=accepted[0]
        applied=[{k:v for k,v in row.items() if k!='steps'} for row in wrapper['applied']]
        # Exported wrapper records are in global coordinates, including current
        # output whose raw profile is in the cropped local working frame.
        trace={'context':label,'wrapper_identity':{k:wrapper[k] for k in ('origin_index','price','kind')},
            'route':c['route'],'reason':c['reason'],'engineering_hypothesis':c['engineering_hypothesis'],
            'first_boundary':boundary_summary(c['first_boundary']),
            'second_boundary':boundary_summary(c['second_boundary']),
            'sequence':c['sequence'],'sequence_dates':{k:market[i]['open_time'] for k,i in c['sequence'].items()},
            'first_priority':{k:c['first_priority'].get(k) for k in ('status','supported','cutoff','as_of_ms','score_difference','reason')},
            'second_priority':{k:c['second_priority'].get(k) for k in ('status','supported','cutoff','as_of_ms','score_difference','reason')},
            'native_contact_geometry':{k:c['scope']['event'].get(k) for k in ('index','kind','role','confirms_level','known_index')},
            'current_evaluation_known_index':c['scope']['evaluation_known_index'],
            'own_strength_changed':c['own_strength_changed'],'formation_existence_changed':c['formation_existence_changed'],
            'contact_roles_changed':c['contact_roles_changed'],'applied_adjustments':applied}
        native_own_trace.append(trace)
        checks[label+'_saved_correction_is_foreign_second_cross_not_Oct27chop']=(c['first_boundary']['price']==108988.
            and c['sequence']=={'first_cross':373,'reclaim':374,'second_cross':377}
            and c['own_strength_changed'] is False and len(applied)==3)
        checks[label+'_all_applied_comparison_quality_below_Oct30best']=all(
            min(x['adjusted_distance_atr'],4.)*x['adjusted_efficiency']<a['native_reaction_episodes'][0]['quality'] for x in applied)
        reports.append({'context':label,'as_of_ms':s['as_of_ms'],'working_offset':offset,
            'objects':objects,'whole_snapshot_J0242_pass':gate['pass'],
            'whole_snapshot_gate_semantics':'Dec17 may fail on115749 while115583 itself is not the reviewed historical core. Do not merge these statuses.'})
    checks['own_native_episode_facts_stable_across_two_contexts']=all(
        reports[0]['objects'][i][k]==reports[1]['objects'][i][k] for i in (0,1)
        for k in ('own_reaction_episodes','native_reaction_episodes','own_score','native_admission_score','own_ordinary_contacts'))
    for name in ('level_selection.py','retrospective_current_transition.py','breakout_attribution.py','independent_strength.py'):
        bind(BASE/'candidate/engine'/name)
    bind(Path(__file__))
    answer_file=STAGE/'author_answer.json'
    author_provenance={'quote':AUTHOR_QUOTE,'source':'direct author reply relayed in current collaboration context',
        'quote_does_not_resolve_working_role':True}
    if answer_file.exists():
        source=read(answer_file)
        author_provenance['saved_source']=answer_file.relative_to(ROOT).as_posix()
        author_provenance['saved_source_json_contains_quote']=AUTHOR_QUOTE in json.dumps(source,ensure_ascii=False)
    checks['sources_unchanged']=all(sha(ROOT/p)==h for p,h in HASHES.items())
    result={'schema':'two_exact_origin_Oct26_reaction_readonly_review_v1',
        'author_statement':author_provenance,'contexts':reports,
        'physical_OHLC':[{**market[i],'global_index':i} for i in [355,*range(369,379)]],
        'foreign_attribution_diagnosis':native_own_trace,
        'conclusions':[
            '115583/High26Oct2025 and115749/High12Oct2025 are separate dated raw origins. A same-area representative selection is not proof that they are the same historically reviewed group.',
            '115583 has ordinary Jul15L/Jul30L/Sep11H/Oct26H contacts and profile mirror pairJul15L->Sep11H. The frozen J0242 contract needs Jul15L/Jul30L/Aug4H and mirrorJul15L->Aug4H;115583 lacks that Aug4 ordinary wick and does not match.115749 matches.',
            'The exact115583 independent own-level reaction already reaches4Nov, consistent with the author-described horizon. The earlier summary saying the algorithm only reaches30Oct referred to native admission quality and was incomplete without the view distinction.',
            'Native115583 keeps30Oct as its best adjusted-quality endpoint because the existing current-mirror attribution assigns positive steps after the3Nov second crossing to boundary108988/Low27Sep. The first crossing was30Oct, reclaim31Oct; own strength remains unchanged. This is not termination caused by own chop27-28Oct.',
            'Saved native episode end_index denotes the best retained quality endpoint, not necessarily the final physically observed bar of the downswing. Native qualification and own geometry still exist.',
            'The attribution contract is explicitly an engineering hypothesis, with working_selection_proved=false for108988. This diagnosis explains the calculation; it does not establish author approval of the allocation or authorize a score/rule change.'
        ],
        'subsequent_role_confirmation':{'quote':'Только локальный, при очень хорошей ТВХ',
            'source':'subsequent direct author answer relayed by parent during this review',
            'applies_to_exact_origin':{'price':115583.,'index':369,'kind':'H','date':'2025-10-26'},
            'role':'conditional_local_only','mandatory_major_working_selection':False,
            'automatic_entry_authorized':False,'historical_J0242_rejection_withdrawn':False},
        'not_decided_by_reaction_or_role_reply':['priority over115749 or other nearby levels','withdrawal of historical J0242 rejection',
            'new universal own-chop termination rule','approval or removal of foreign boundary108988 attribution',
            'any numerical threshold, reaction score or trading entry rule'],
        'pending_role_question':False,
        'checks':checks,'all_checks_passed':all(checks.values()),
        'scope':'Two exact dated objects and reused source-gate outputs only. No discovery, PN, selector or attribution recomputation; no frozen file/runtime/model edits. Technical evidence review does not approve either origin for trading.',
        'engine_runs':0,'source_hashes':HASHES}
    save('report.json',result)
    print(json.dumps({'all_checks_passed':result['all_checks_passed'],'checks':checks,
        'native115583end':373,'own115583end':378,'115583_J0242_match':False}))
if __name__=='__main__':main()
