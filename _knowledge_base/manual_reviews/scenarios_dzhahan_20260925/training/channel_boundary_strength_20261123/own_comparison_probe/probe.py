"""Four-origin diagnostic of the frozen stop helper on saved independent views."""
from pathlib import Path
from copy import deepcopy
from dataclasses import replace
import hashlib, importlib, importlib.util, json, sys

OUT=Path(__file__).resolve().parent
T=OUT.parent.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE=T/'author_90422_rejection_20261123'
PREFIX=T/'level_group_coverage_20261123/historical_availability/2025-12-17'
MARKET=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
HASHES={}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):
    HASHES[p.relative_to(ROOT).as_posix()]=sha(p)
    return json.loads(p.read_text('utf-8-sig'))
def save(name,obj):(OUT/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n','utf-8')

def main():
    snapshot=read(PREFIX/'snapshot.json');raw=read(PREFIX/'preselection.json')
    market=read(MARKET)['bars'];records={r['price']:r for r in snapshot['selection_audit']}
    raw_by_price={r['price']:r for r in raw}
    path=BASE/'candidate';name='_own_stop_comparison_probe'
    sys.path[:0]=[str(ROOT),str(T/'level_chop_context_20261014'),str(T/'level_causal_lineage_20261014')]
    spec=importlib.util.spec_from_file_location(name,path/'__init__.py',submodule_search_locations=[str(path)])
    pkg=importlib.util.module_from_spec(spec);sys.modules[name]=pkg;spec.loader.exec_module(pkg)
    d=importlib.import_module(name+'.engine.level_discovery')
    h=importlib.import_module(name+'.engine.channel_stop_quality')
    observed=[b for b in market if b['open_time_ms']+86400000<=snapshot['as_of_ms']]
    bars=[d.Bar(b['open_time_ms'],b['open'],b['high'],b['low'],b['close'],0.) for b in observed]
    rows=[];unchanged=[]
    for price in (115749.,115750.,111950.,123742.2):
        record=records[price];own=deepcopy(record['independent_strength']);before=deepcopy(own)
        level=d.Level(**deepcopy(raw_by_price[price]))
        level.structure=deepcopy(own['profile'])
        level.basis_tags=list(level.structure['basis_tags'])
        if own['confirmed_inflection']:
            level.basis_tags.append('inflection')
            if record.get('own_current_leg_evidence'):
                level.inflection_check={**record['own_current_leg_evidence'],'scope':'own_role_only_no_foreign_veto'}
            elif own.get('own_channel_origin_evidence'):
                level.inflection_check=deepcopy(own['own_channel_origin_evidence'])
        else: level.inflection_check={}
        params=replace(d.DiscoveryParams(working_selection=True),automatic_origin_events=(),
            automatic_origin_exclusions=(),research_PN_lineage_origins=tuple(own['own_PN_lineage_evidence']),
            own_current_leg_evidence=(),working_breakout_attribution=False)
        details={'native_admission_strength_score':own['score'],
            'reaction_episodes':deepcopy(own['reaction_episodes']),
            'origin_evidence':deepcopy(own['origin_strength_evidence']),
            'stopping_contacts':deepcopy(own['stopping_contexts']),
            'interaction_chopping':deepcopy(own['interaction_chopping'])}
        level_before=deepcopy(level);details_before=deepcopy(details)
        result=h.channel_stop_quality(bars,level,level.structure,details,params,attribution=None)
        unchanged.append(own==before and level==level_before and details==details_before)
        rows.append({'price':price,'origin_index':record['bsu_index'],'origin_time':record['bsu_time'],
            'native_admission_score':record['native_admission_strength_score'],
            'native_channel_view':record.get('channel_standalone_stop_quality'),
            'own_score_before':own['score'],'own_stop_view_score_after':result['native_admission_score'],
            'own_episodes_before':own['reaction_episodes'],'own_stop_view':result,
            'own_origin_evidence_before':own['origin_strength_evidence'],
            'manual_constraints_retained_by_saved_own_view':own['manual_constraints_retained'],
            'parameters_manual_exclusions':{'excluded_contacts':params.excluded_contacts,'excluded_level_prices':params.excluded_level_prices},
            'foreign_attribution_used':False,'own_PN_lineage_evidence':own['own_PN_lineage_evidence']})
    indexed={r['price']:r for r in rows}
    expected={115749.:10.86655050901764,115750.:10.866179050806993,
              111950.:15.452776378099212,123742.2:8.721130732121804}
    checks={'closed421':len(bars)==421,'all_inputs_unmodified':all(unchanged),
        'four_previous_observations_reproduced':all(abs(indexed[p]['own_stop_view_score_after']-x)<1e-10 for p,x in expected.items()),
        'subject_still_stronger_than_upper':indexed[115749.]['own_stop_view_score_after']>indexed[123742.2]['own_stop_view_score_after'],
        'subject_retains_two_own_episodes':len(indexed[115749.]['own_stop_view']['reaction_episodes'])==2,
        'no_entry_admission_authorized':all(records[p]['independent_strength']['working_admission_authorized'] is False for p in indexed)}
    for p in sorted(path.rglob('*.py')): HASHES[p.relative_to(ROOT).as_posix()]=sha(p)
    HASHES[Path(__file__).relative_to(ROOT).as_posix()]=sha(Path(__file__))
    checks['bound_sources_unchanged']=all(sha(ROOT/p)==v for p,v in HASHES.items())
    save('report.json',{'schema':'four_origin_frozen_own_stop_comparison_probe_v1',
        'as_of_ms':snapshot['as_of_ms'],'observed_closed_count':len(bars),'rows':rows,
        'checks':checks,'all_checks_passed':all(checks.values()),
        'conclusion':'Symmetric use of the existing stop-quality exclusion does not close the historical J0242 gap:115749 remains10.86655 versus the upper boundary123742.2 at8.72113 and keeps two own episodes. Mixing native subject score with independent boundary scores has not been justified by this probe.',
        'limitations':[
            'No discovery/PN rerun, no selector run, no replacement channel, no source/event/own-score mutation. Four saved closed-prefix independent views only.',
            'The frozen helper computes origin_evidence in its default native PN-body mode; independent strength originally uses independent_PN_body_strength=True. These four numerical observations are not a proof of a general PN-safe own-view adapter. The unchanged123742.2 path does not recompute origin evidence.',
            'An own chop termination rule has not been implemented or applied. Its scope is awaiting the author clarification. Physical reactions, entry-quality and native admission remain unchanged.',
            'These numerical diagnostic identities are not a price/date blacklist or a production rule. No profitability or whole-corpus validation claimed.'
        ],'engine_discovery_runs':0,'source_hashes':HASHES})
    print(json.dumps({'checks':checks,'scores':[{k:r[k] for k in ('price','own_score_before','own_stop_view_score_after')}for r in rows]}))

if __name__=='__main__':main()
