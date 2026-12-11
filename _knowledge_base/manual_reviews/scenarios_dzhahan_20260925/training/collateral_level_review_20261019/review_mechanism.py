"""Bounded attribution trace of five collateral removals; no discovery or PN."""
from copy import deepcopy
from datetime import datetime,timezone
import hashlib
import importlib
import importlib.util
import json
from pathlib import Path
import sys
from types import SimpleNamespace
sys.dont_write_bytecode=True

HERE=Path(__file__).resolve().parent
ROOT=next(p for p in HERE.parents if (p/'knowledge_bot').is_dir())
T=HERE.parent
BASE=T/'author_90025_review_20261019'
TRIAL=T/'confirmed_limit_strength_20261019'
PRICES=(68839.,80092.3,88539.9,100688.,104203.9)
bindings={}
def read(p):
    bindings[p.relative_to(ROOT).as_posix()]=hashlib.sha256(p.read_bytes()).hexdigest()
    return json.loads(p.read_text(encoding='utf-8-sig'))
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def date(ms):return datetime.fromtimestamp(ms/1000,timezone.utc).isoformat()
def main():
    snap=read(BASE/'result/snapshot.json');trial=read(TRIAL/'result/snapshot.json')
    raw=read(BASE/'result/preselection.json');full=read(BASE/'result/historical_PN_context.json')['full_history_resolution']
    market=read(T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')['bars']
    before={a['price']:a for a in snap['selection_audit']};after={a['price']:a for a in trial['selection_audit']}
    rawby={a['price']:a for a in raw};offset=before[PRICES[0]]['bsu_index']-rawby[PRICES[0]]['bsu_index']
    sys.path[:0]=[str(ROOT),str(T/'level_chop_context_20261014'),str(T/'level_causal_lineage_20261014')]
    pkg='_collateral_structure_readonly'
    spec=importlib.util.spec_from_file_location(pkg,BASE/'candidate/__init__.py',submodule_search_locations=[str(BASE/'candidate')])
    mod=importlib.util.module_from_spec(spec);sys.modules[pkg]=mod;spec.loader.exec_module(mod)
    structure=importlib.import_module(pkg+'.engine.level_structure')
    fullbars=[SimpleNamespace(open_time=b['open_time_ms'],**{k:b[k] for k in ('open','high','low','close')}) for b in market
              if b['open_time_ms']+86400000<=snap['as_of_ms']]
    atrs=structure.atr_series(fullbars,14)
    observer_path=HERE/'proposal/foreign_context_observer.py'
    spec=importlib.util.spec_from_file_location('_collateral_observer',observer_path)
    observer=importlib.util.module_from_spec(spec);spec.loader.exec_module(observer)
    def bar(i):
        b=market[i]
        return {'index':i,'open_time_UTC':date(b['open_time_ms']),
                'closed_known_at_UTC':date(b['open_time_ms']+86400000),
                **{k:b[k] for k in ('open','high','low','close')}}
    cases=[]
    for price in PRICES:
        b,a,r=before[price],after[price],rawby[price]
        diag=a['full_history_isolated_reaction_strength'];origin=b['bsu_index'];contacts=[]
        for endpoint in diag['blocked_ordinary_endpoints']:
            i,k=endpoint['index'],endpoint['kind'];local=i-offset
            native=[deepcopy(e) for e in r['structure']['events'] if e['index']==local and e['kind']==k]
            matched=[x for x in diag['matching_full_context'] if any(e['index']==i and e['kind']==k for e in x['endpoints'])]
            episodes=[e for e in b['reaction_episodes'] if any(x['index']==i and x['kind']==k for x in e.get('contacts',[]))
                      or (e['best']['index']==i and e['best']['kind']==k)]
            own_side=1 if k=='L' else -1
            ownruns=structure.chopping_runs(fullbars[:i+1],price,structure.StructureParams(),atrs[:i+1])
            ownrecent=[x for x in ownruns if i-5<=x['indices'][-1]<=i]
            contacts.append({'index':i,'kind':k,'position_relative_to_origin':'before' if i<origin else 'own' if i==origin else 'later',
                'bar':bar(i),'preceding_bar':bar(i-1),
                'quoted_line':price,'previous_open_on_own_side':own_side*(market[i-1]['open']-price)>=0,
                'previous_close_on_own_side':own_side*(market[i-1]['close']-price)>=0,
                'this_open_on_own_side':own_side*(market[i]['open']-price)>=0,
                'this_close_on_own_side':own_side*(market[i]['close']-price)>=0,
                'native_events_local_indices':native,
                'native_stopping_context':[e for e in b['stopping_contacts'] if e['index']==i and e['kind']==k],
                'same_quote_full_prefix_recent_chop_runs':ownrecent,
                'full_prefix_chop_scope':'Unchanged native geometry at this exact quote using closed bars only through contact. Five-bar recency is the existing working_formation_chop_bars value, not a new author threshold.',
                'working_episodes':episodes,
                'full_roles':[{'role':x['source']['role'],'known_index':x['source']['known_index'],
                    'known_at_UTC':date(x['source']['known_at_ms']),
                    'parent_price':x['source']['origin_price'],'parent_kind':x['source']['origin_kind'],
                    'parent_origin_index':x['source']['origin_index'],
                    'parent_origin_bar':bar(x['source']['origin_index']),
                    'parent_known_index':x['source']['origin_known_index'],
                    'parent_known_at_UTC':date(x['source']['origin_known_at_ms']),
                    'parent_known_before_contact_open':x['source']['origin_known_at_ms']<=market[i]['open_time_ms'],
                    'prior_closed_author_ATR':atrs[i],
                    'parent_to_contact_wick_distance_ATR':abs(x['source']['origin_price']-market[i]['high' if k=='H' else 'low'])/atrs[i],
                    'parent_to_contact_wick_gt_half_ATR':abs(x['source']['origin_price']-market[i]['high' if k=='H' else 'low'])>.5*atrs[i],
                    'source_endpoint_ledger':x['source']['suppressed_contacts'],
                    'parent_is_current_line':x['source']['origin_price']==price} for x in matched]})
        e=b['origin_evidence']
        frozen_inputs=deepcopy((r['structure']['events'],full))
        observation=observer.observe_foreign_contact_roles(fullbars[offset:],price,origin-offset,r['structure']['events'],full,offset)
        assert (r['structure']['events'],full)==frozen_inputs
        cases.append({'price':price,'origin':bar(origin),'origin_kind':r['structure']['kind'],
            'working_score_before':b['strength_score'],'working_score_after':a['strength_score'],
            'decision_before':b['decision'],'decision_after':a['decision'],'reasons_after':a['reasons'],
            'ordinary_raw_identity_preserved':r['price']==price and price in after,
            'native_foundation':{k:deepcopy(e[k]) for k in ('valid','original_foundation_valid','own_mirror_research_route',
                'own_mirror_witness','confirmed_PN_research_route','PN_route_known_index','dense_group','own_reactions')},
            'raw_clean_limit_group':r['structure'].get('clean_limit_group'),
            'independent_held_limit_basis':b.get('independent_held_limit_basis'),
            'raw_channels_local_indices':r['structure'].get('channels'),
            'reaction_episodes_before':b['reaction_episodes'],'reaction_episodes_after':a['reaction_episodes'],
            'blocked_contacts':contacts,
            'safe_readonly_observer':observation,
            'native_unblocked_contacts_global_indices':[{'index':e['index']+offset,'kind':e['kind'],'price':e.get('price'),
                'known_index':e.get('known_index',e['index'])+offset,'role':e.get('role'),
                'stopping_context':next((x for x in b['stopping_contacts'] if x['index']==e['index']+offset and x['kind']==e['kind']),None)}
                for e in r['structure']['events'] if e.get('confirms_level') and not any(x['index']==e['index']+offset and x['kind']==e['kind'] for x in diag['blocked_ordinary_endpoints'])],
            'author_status':'unknown_pending_separate_author_history_audit'})
    findings={
        68839.:{'assessment':'foreign_chop_strength_veto_not_established',
            'reason':'The source origin is Feb8. Its scored Aug20 Low667 is a later ordinary reaction with quality4.0 and native rejection_tail; the foreign chop belongs to69256.7. No recent same-quote chop run exists on the full closed prefix. A role at the other price does not alone establish failure of this later confirmation.',
            'limitation':'This does not approve the working line or prove that one later reaction is sufficient.'},
        80092.3:{'assessment':'isolated_own_short_LP_strength_restriction_has_stronger_source_basis',
            'reason':'The only scored reaction starts on its own Sep20 Low698, a preknown foreign LP1 at80267.8; distance from parent to wick is0.071384 authorATR. No later exact ordinary contact is present by the supplied cutoff. Earlier held contacts564/565 remain distinct historical evidence.',
            'limitation':'Zero LP-bar strength is better supported than the blanket chop rule; historical price support and final working exclusion still need independent assessment. This is not an author negative.'},
        88539.9:{'assessment':'historical_LP_attribution_and_current_origin_quality_must_be_separated',
            'reason':'The Dec20 High424 has no own stopping basis. The single scored reaction starts at Apr2 High162, an LP2 endpoint, long before this origin. Nov19 Low393 foreign chop also predates the origin. Removing old LP-derived strength does not demonstrate that the December bar itself is an LP, nor erase later ordinary contacts.',
            'limitation':'The Apr2 parent-to-wick gap is1.305262ATR. The lecture long-tail exception concerns drawing a level and is not an automatic LP2 score waiver. Earliest actual discovery is not inferred.'},
        100688.:{'assessment':'long_tail_admission_exception_and_later_plain_confirmation_require_separate_consumers',
            'reason':'Own May12 Low202 is a foreign LP1, but the parent-to-wick gap is0.997446authorATR, exceeding the explicit lecture half-ATR long-tail exception. June21 Low242 is a separate later ordinary rejection/departure at this quote; its foreign chop at102742.4 does not coincide with a native same-quote formation chop. The blanket mask removes both sources.',
            'limitation':'The long-tail exception permits a line; it does not guarantee working strength or restore the whole LP movement. With only LP excluded the June21 episode survives yet the line loses spacing to101333.'},
        104203.9:{'assessment':'foreign_chop_is_not_proof_of_absent_later_own_price_holding',
            'reason':'Nov6/Nov7 High380/381 form a native clean_hold at this quote; Nov13 High387 supplies the scored ordinary rejection/departure. The full ledger labels Nov7/Nov13 High as chop relative to102742.4. Same-quote full-prefix recent chop is absent, so transferring that role as an automatic veto is insufficiently grounded.',
            'limitation':'The author question is pending. Restoring native evidence is not approval of this working line.'}}
    for c in cases:c['mechanism_assessment']=findings[c['price']]
    checks=[{'name':'five_originally_selected_and_removed','passed':all(c['decision_before']=='kept' and c['decision_after']!='kept' for c in cases)},
        {'name':'all_raw_prices_remain','passed':all(c['ordinary_raw_identity_preserved'] for c in cases)},
        {'name':'matching_full_parents_preknown','passed':all(role['parent_known_before_contact_open'] for c in cases for x in c['blocked_contacts'] for role in x['full_roles'])},
        {'name':'all_parent_origins_are_prewindow','passed':all(role['parent_origin_index']<offset for c in cases for x in c['blocked_contacts'] for role in x['full_roles'])},
        {'name':'same_quote_recent_chop_absent_on_each_full_prefix','passed':all(not x['same_quote_full_prefix_recent_chop_runs'] for c in cases for x in c['blocked_contacts'])},
        {'name':'readonly_observer_reproduces_matching_endpoint_context','passed':all(
            {(x['contact_global_index'],x['kind']) for x in c['safe_readonly_observer']['matches']}==
            {(x['index'],x['kind']) for x in c['blocked_contacts']} for c in cases)},
        {'name':'readonly_observer_never_changes_strength_or_selection','passed':all(
            c['safe_readonly_observer']['strength_score_delta']==0 and not c['safe_readonly_observer']['strength_consumer_enabled']
            and not c['safe_readonly_observer']['changes_native_contacts'] and not c['safe_readonly_observer']['changes_selection'] for c in cases)}]
    ablation=read(HERE/'proposal/no_foreign_chop_ablation.json')
    primary=[
        ('5acffb0221301ca34485e8864a41661db8fda1964de2e242c9d72e5f691b0515','source_unit-0001.md','93-99',
         'A later touch can permit moving a level to an old LP tail; historical context still matters.'),
        ('59bd9099ece6a803e2f1460c815f6c98c1efb10611fa54e0dbfb7dd89a368ed4','source_unit-0002.md','275-287',
         'Later precise holding can establish the relevant level despite older LP/chop; the old role is not an eternal own-price ban.'),
        ('c61484c519b74cfad7c64cf72cbb222abf04b08471e1d585495271b6ac5af9e1','source_unit-0001.md','563-581',
         'Additional same-price touches can confirm a former LP wick; this concerns line choice, not a score formula.'),
        ('70ed711006c5d8f5a994be9450227b5e47ba37417760d0a24e7be5c841b35777','source_unit-0001.md','583-633',
         'Two exceptions permit a level at an LP wick: parent-level-to-wick distance greater than half ATR, or a later additional touch. This does not grant full positive LP strength.')]
    sources=[]
    for lecture,unit,lines,meaning in primary:
        p=ROOT/'knowledge/catalog/lectures'/lecture/unit
        bindings[p.relative_to(ROOT).as_posix()]=hashlib.sha256(p.read_bytes()).hexdigest()
        sources.append({'path':p.relative_to(ROOT).as_posix(),'lines':lines,'supports':meaning})
    for p in [observer_path,HERE/'proposal/no_foreign_chop_ablation.py',
              TRIAL/'candidate/engine/isolated_reaction_strength.py',BASE/'candidate/engine/level_selection.py',
              BASE/'candidate/engine/level_structure.py',BASE/'candidate/engine/level_discovery.py',BASE/'candidate/author_scale.py']:
        bindings[p.relative_to(ROOT).as_posix()]=hashlib.sha256(p.read_bytes()).hexdigest()
    bindings[Path(__file__).relative_to(ROOT).as_posix()]=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    result={'schema':'collateral_strength_role_attribution_review_v1','checks':checks,'all_checks_passed':all(x['passed'] for x in checks),
        'cases':cases,'offset':offset,'full_PN_recomputed':False,'native_discovery_rerun':False,
        'full_prefix_timing_scope':'Each same-quote chop calculation uses OHLC only through the contact close, conditional on the quote supplied by the current saved598. This does not claim that the quote or its eventual BSU was already discovered at that earlier time.',
        'primary_source_scope':sources,
        'overall_conclusion':'Foreign LP/chop classification is a valid fact about the retained parent line. It does not automatically define ordinary confirmation or comparative strength at a different quote. The frozen broad strength consumer should remain disabled pending a supported attribution rule.',
        'sufficient_vs_insufficient_scope':{
            'stronger_basis':'Exclude positive movement belonging to an isolated short own LP bar, preserving raw historical evidence.80092 is the clearest among these five, without assigning an author negative.',
            'insufficient_basis':'Delete a later own-price ordinary holding/reaction solely because its endpoint belongs to chop of a different retained parent; delete all later motion from an LP-origin episode without considering allowed independent foundations.',
            'drawing_level_vs_working_strength':'The long-tail and later-confirmation exceptions permit a foundation; neither is a guarantee of working selection.'},
        'scope_ablation':{k:ablation[k] for k in ('selected_count','removed_from_baseline','added_to_baseline',
            'restored_relative_to_restricted_trial','known_author_negative_checks','accepted_fix')},
        'ablation_conclusion':'LP-only plus held priority restores68839/104203 but also violates known Apr6 andJ237 negatives.100688 retains its laterJune21 episode but loses spacing to101333. Therefore simply removing foreign-chop masking is not a complete corrected selector.',
        'author_label_boundary':'Correcting an unsupported cause of exclusion is not automatic author approval of68839 or104203. The shorter isolated LP restriction for80092 has stronger source support but remains unlabelled at this exact identity.',
        'safe_code_proposal':{'path':observer_path.relative_to(ROOT).as_posix(),
            'behavior':'Return separate exact-endpoint foreign-role metadata only; strength consumption is unconditionally disabled, score delta0, native contacts/admission/selection unchanged.',
            'integration_status':'standalone_proposal_not_integrated','runtime_changed':False},
        'next_mechanism_requirement':'Keep own-price holding, old foreign roles, permitted LP-tail foundations, LP-bar positive movement and later ordinary departures as separate evidence. Test any future consumer against Apr6/Apr5/Dec1/J237, old10,90025 and the five exact unassessed identities; do not tune named prices or promote on restored counts.',
        'candidate_or_runtime_modified':False,'promotion_allowed':False,'source_hashes':bindings}
    dump(HERE/'mechanism_review.json',result)
    for c in cases:
        print(json.dumps({'price':c['price'],'origin':c['origin']['open_time_UTC'],'kind':c['origin_kind'],
            'score':[c['working_score_before'],c['working_score_after']],
            'episodes':[(x['best']['index'],x['best']['kind'],x['best']['known_index'],x['best']['quality']) for x in c['reaction_episodes_before']],
            'after_episodes':[(x['best']['index'],x['best']['kind']) for x in c['reaction_episodes_after']],
            'blocked':[(x['index'],x['kind'],x['position_relative_to_origin'],[(r['role'],r['parent_price']) for r in x['full_roles']]) for x in c['blocked_contacts']],
            'unblocked':[(x['index'],x['kind'],x['stopping_context']['basis'] if x['stopping_context'] else None) for x in c['native_unblocked_contacts_global_indices']],
            'own_recent_chop':[(x['index'],[r['indices'] for r in x['same_quote_full_prefix_recent_chop_runs']]) for x in c['blocked_contacts']],
            'parent_gapATR':[(x['index'],[(r['role'],r['parent_to_contact_wick_distance_ATR']) for r in x['full_roles']]) for x in c['blocked_contacts']]}))
if __name__=='__main__':main()
