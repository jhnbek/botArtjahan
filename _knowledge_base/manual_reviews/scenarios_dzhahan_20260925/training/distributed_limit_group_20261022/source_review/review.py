"""Bounded primary-source/own-contact audit. No candidate imports or execution."""
import hashlib
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p/'knowledge/catalog/lectures').is_dir())
T = ROOT/'_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training'
BASE = T/'native_breakout_attribution_20261021'
bindings = {}
DAY = 86400000


def bind(path):
    path = Path(path)
    bindings[path.relative_to(ROOT).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return path


def read(path):
    return json.loads(bind(path).read_text(encoding='utf-8-sig'))


def primary(ident, lecture, unit, start, end, meaning):
    p = bind(ROOT/'knowledge/catalog/lectures'/lecture/unit)
    lines = p.read_text(encoding='utf-8').splitlines()
    return {'id':ident, 'path':p.relative_to(ROOT).as_posix(), 'lines':[start,end],
            'expanded_context':'\n'.join(lines[start-1:end]), 'supported_meaning':meaning}


contexts = [
    primary('DISTRIBUTED_LIMIT_DEFINITION', 'c7ad892004f41685886727618fae1b6c7de805fdee6b589bff89efeac594f2b7',
            'source_unit-0001.md',627,711,
            'Two hits can establish the limit type. Clearer/more hits and fewer intervening bars strengthen it. Returns after intervening distant bars are explicitly still a limit; adjacency is not a universal existence prerequisite.'),
    primary('NONADJACENT_LIMIT_EXAMPLE', '86d7d1424431851a9554d4ab731f287d9e708c3a8149943e8312192f55cbb1b8',
            'source_unit-0003.md',83,139,
            'The example remains a limit despite intervening bars and underreach. Precision increases strength. The quoted50–100-dollar differences are an example, not a general numeric tolerance; the final passage distinguishes underreach from bars overstepping one another.'),
    primary('TYPE_SPECIFIC_CONFIRMATION', '21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290',
            'source_unit-0001.md',35,95,
            'Mirror opposite-side precision and limit holding are distinct types; smaller gaps strengthen a limit, and later own contacts can reinforce an existing line. This passage does not decide cross-line LP conflicts.'),
    primary('FOUNDATION_THEN_CONFIRMATION', '06ca3887841f9e2265955874739ec0eb31b333e5984d93298a019b65f5fba6ce',
            'source_unit-0001.md',455,495,
            'A historical foundation is followed by later confirmation. Older statements that LP strengthens its own line do not authorize transferring positive LP strength to an unrelated line under later author restrictions.'),
    primary('CHOP_AND_FRESH_CONFIRMATION', '83a8e3f4243c508cee12c083f8a7aa508c4d4938b520b97991a9b745f3cd9a37',
            'source_unit-0003.md',209,245,
            'Repeated same-line penetrations restrict immediate trading; a separated full bar and a later return can renew confirmation. This is not permanent deletion of the line or permission to relabel chop as an ordinary contact.'),
    primary('ORDINARY_WICK_CAN_FORM_MIRROR', '44e0b8805b580f9c7690c0397623355cddbcf4bab9a964e030f03bc4846592a8',
            'source_unit-0003.md',69,91,
            'A previously ordinary bar/wick can become a strong mirror after an opposite-side touch. No all-mirror or all-small-bar prohibition follows from the latest Dec20 rejection.'),
    primary('CURRENT_LIMIT_WITH_OTHER_HISTORICAL_TYPES', 'c7ad892004f41685886727618fae1b6c7de805fdee6b589bff89efeac594f2b7',
            'source_unit-0002.md',7,85,
            'Current limit holding and previous different types at the same price can coexist. The worked limit has gaps and is not especially strong by itself; historical recurrence adds evidence. This is not one uninterrupted same-side held group over the entire history.'),
]
manual = read(ROOT/'_knowledge_base/manual_reviews/strong_levels_review_20260923/review.json')
comparison = read(ROOT/'_knowledge_base/manual_reviews/anchor_size_review_20260925/review.json')
jp = bind(ROOT/'_knowledge_base/user_level_feedback.jsonl')
journal = [json.loads(s) for s in jp.read_text(encoding='utf-8-sig').splitlines() if s.strip()]
j104 = journal[103]
l05 = next(x for x in manual['levels'] if x['id']=='L05')
prefs = read(T/'author_origin_salience_20261022/source_preferences_v29.json')
pref = next(x for x in prefs['preferences'] if x['id']=='P67293_67679')
foreign = read(T/'foreign_contact_scope_20261014/author_instruction.json')
foreign_question = read(T/'own_stop_selection_20261014/foreign_LP_question_context.json')
salience = read(T/'author_origin_salience_20261022/author_reply.json')
dec1 = read(T/'confirmed_limit_strength_20261019/author_reply.json')
held90025 = read(T/'author_90025_review_20261019/author_reply.json')
snapshot = read(BASE/'result/snapshot.json')
raws = read(BASE/'result/preselection.json')
market = read(T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')
bars = [b for b in market['bars'] if b['open_time_ms']+DAY<=snapshot['as_of_ms']]
raw = next(x for x in raws if x['price']==67307.3)
audit = next(x for x in snapshot['selection_audit'] if x['price']==raw['price'])
offset = audit['bsu_index']-raw['bsu_index']
events = raw['structure']['events']
code = {}
for rel in ('engine/level_selection.py','engine/level_structure.py','engine/level_discovery.py','author_scale.py'):
    p=bind(BASE/'candidate'/rel);code[rel]=p.read_text(encoding='utf-8')
bind(Path(__file__))


def brief(e):
    i=e['index']+offset;k=e.get('known_index',e['index'])+offset
    return {'index':i,'kind':e['kind'],'role':e['role'],'confirms_level':e.get('confirms_level'),
            'entry_context_only':e.get('entry_context_only'),'price':e['price'],'atr':e['atr'],
            'known_index':k,'known_at_ms':bars[k]['open_time_ms']+DAY,
            'context_source':e.get('context_source'),'foreign_parent_price':e.get('origin_price')}


dates = sorted(set(x['date'] for x in l05['touches']) | {'2026-03-23','2026-02-19'})
table=[]
for date in dates:
    i=next(i for i,b in enumerate(bars) if b['open_time'].startswith(date))
    ev=[e for e in events if e['index']+offset==i]
    kind=ev[0]['kind'];extreme=bars[i]['low' if kind=='L' else 'high'];atr=ev[0]['atr']
    geometries=[]
    for name,price in [('current_native_quote',raw['price']),('stored_manual_quote',j104['price']),('approximate_review_reference',67293.0)]:
        # Re-express the already configured 0.03% penetration and close-wick bounds.
        # Geometry alone does not remove own/foreign event or formation exclusions.
        penetration=max(0.0,(price-extreme if kind=='L' else extreme-price))
        gap=abs(extreme-price)
        geometries.append({'quote_role':name,'price':price,'extreme':extreme,
            'penetration_percent':penetration/price*100,'absolute_gap_percent':gap/price*100,
            'gap_ATR':gap/atr,
            'within_existing_ordinary_geometry':penetration/price<=0.0003+1e-14 and gap<=min(0.08*atr,0.0015*price)+1e-8,
            'geometry_only_not_admitted_event':True})
    table.append({'date':date,'global_index':i,'kind':kind,
        'OHLC':{k:bars[i][k] for k in ('open','high','low','close')},
        'listed_in_J104':date in {x['date'] for x in l05['touches']},
        'native_events':[brief(e) for e in ev],'quote_conditioned_geometry':geometries})
foreign_roles=[]
for e in raw['automatic_origin_exclusions']:
    if e['index']+offset in (516,517):
        foreign_roles.append({k:e[k] for k in ('role','origin_price','origin_kind','origin_status','origin_known_at_ms','scope_complete_for_all_foundation_types')}
                             | {'event_index':e['index']+offset,'event_known_index':e['known_index']+offset,
                                'parent_origin_index':e['origin_index']+offset,'parent_known_index':e['origin_known_index']+offset})
ordinary=[brief(e) for e in events if e.get('confirms_level')]
by_date={r['date']:r for r in table}
own_geometry=lambda date:by_date[date]['quote_conditioned_geometry'][0]['within_existing_ordinary_geometry']
source_hashes_valid=all(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h for p,h in bindings.items())
checks={
 'closed701_raw598_offset152':len(bars)==701 and len(raws)==598 and offset==152,
 'J104_exact_manual_identity_and_positive':j104['price']==67276.00066598372 and j104['label']=='human_accepted' and j104['review_case_id']=='L05',
 'L05_matches_J104_six_dates':l05['touches']==j104['human_confirmation_bars'] and len(l05['touches'])==6,
 'comparison_disfavored67679_not_manual_preferred':pref['disfavored']['reference_price']==67679 and pref['preferred']['reference_price']==67293,
 'no_exact_author_BSU_assignment':pref['preferred']['author_explicitly_assigned_this_BSU'] is False and pref['exact_origin_learning_eligible'] is False,
 'native_ordinary_indices_reproduced':[x['index'] for x in ordinary]==[473,485,498,522,601],
 'Mar22_own_geometry_valid_but_foreign_LP':own_geometry('2026-03-22') and all(e['role']=='false_breakout' and not e['confirms_level'] for e in by_date['2026-03-22']['native_events']),
 'Feb16_own_penetration_and_Mar23_underreach_not_restored':not own_geometry('2026-02-16') and not own_geometry('2026-03-23'),
 'foreign_parent_clocks_strictly_earlier':len(foreign_roles)==4 and all(x['parent_known_index']<x['event_index']<=x['event_known_index'] for x in foreign_roles),
 'no_native_clean_group_or_held_basis':raw['structure']['clean_limit_group'] is None and audit.get('independent_held_limit_basis') is None,
 'primary_directly_retains_nonadjacent_limit':'Но это тоже лимит' in contexts[0]['expanded_context'] and 'Но все равно это лимит' in contexts[1]['expanded_context'],
 'Sep18_author_confirms_existing_line_under_foreign_LP_question':foreign['identity']['confirmed_level']==117896.7 and '117374.5' in foreign_question['question'] and 'повторно подтвердил' in foreign['exact_user_answer'],
 'latest_author_group_days_not_exclusive_PN':'например пн бар' in salience['verbatim'] and 'на разных днях' in salience['verbatim'],
 'same_side_defence_and_historical_types_read':'не пускает ниже' in contexts[0]['expanded_context'] and 'не перебивают друг друга' in contexts[1]['expanded_context'] and 'неважно, какой уровень' in contexts[6]['expanded_context'],
 'bound_sources_unchanged':source_hashes_valid,
}
report={
 'schema':'distributed_limit_group_primary_scope_review_v1',
 'scope':{'read_only':True,'engine_import_or_execution':False,'selector_or_PN_replay':False,
          'new_labels':False,'new_numeric_thresholds':False,'manual_quotes_are_evaluation_only':True,
          'no_active_or_old_file_edits':True,'exhaustive_repository_search_claimed':False},
 'conclusion':'A distributed limit group is source-supported without compulsory adjacent contacts. Current native group recognition is a narrower engineering subset. J104 already approves the manual line; it does not select67307.3 as its exact BSU or make all listed dates native ordinary contacts. Foreign LP is not a universal reason to cancel another own-line confirmation, but extending the Sep18 exception beyond its existing independently confirmed foundation remains an engineering step.',
 'primary_contexts':contexts,
 'direct_author_sources':{
    'J104':{k:j104[k] for k in ('price','label','note','human_price_approx','human_confirmation_bars','review_id','review_case_id')},
    'L05':l05,'P67293_67679':pref,'comparative_original_case':comparison['examples'][3],
    'Sep18':{'question':foreign_question['question'],'answer':foreign['exact_user_answer'],
             'identity':foreign['identity'],'not_author_confirmed':foreign['not_author_confirmed'],
             'existing_implementation_scope_not_author_universal_rule':foreign['candidate_scope']},
    'latest_salience':salience['verbatim'],'Dec1_vs_group':dec1['exact_user_answer'],
    '90025_group':held90025['exact_user_answer']},
 'current_native_line':{'price':raw['price'],'origin_index':audit['bsu_index'],'kind':raw['structure']['kind'],
     'working_decision':audit['decision'],'score':audit['strength_score'],
     'ordinary_contacts':ordinary,'own_mirror_witness':audit['origin_evidence']['own_mirror_witness'],
     'clean_limit_group':raw['structure']['clean_limit_group'],'independent_held_basis':audit.get('independent_held_limit_basis'),
     'stopping_contacts':audit['stopping_contacts'],'reaction_episodes':audit['reaction_episodes']},
 'author_dates_and_quote_scopes':table,'foreign_roles':foreign_roles,
 'facts_and_limits':[
    'The manual quote67276.00066598372, approximate67293 reference and native67307.3 are different identities. Their differences do not define a new permissible band. The comparative67679 rejection supports a better historical neighbor, with no exact BSU assigned to that neighbor.',
    'J104 lists mixed low-side and high-side limit-or-mirror touches across months; it does not label every date as a same-kind hold or specify each role. The Feb7/Mar4/Mar22/Mar23 comparison is a separate source; Mar23 is absent from L05/J104.',
    'Current native ordinary contacts are Feb7L,Feb19H,Mar4L,Mar28H,Jun15H. Feb19 is additional native mirror evidence, not a date supplied in J104.',
    'Mar22L67300.1 fits the existing quote-conditioned geometry of67307.3, but retained foreignPN parents67652.2/67739.5 suppress it as LP1. Both parents were known at global501 before event516. Their retained structural status is not an author working selection.',
    'Feb16L67243.6 penetrates67307.3 beyond0.03% and is own chop; it must not be restored merely because J104 names the date. Mar23L67412.7 is beyond the existing0.15% underreach price cap at67307.3 as well as foreign chop. Removing only foreign masks therefore cannot turn every named date into an ordinary group.',
    'The native clean group requires3 confirming same-kind contacts, an exact earliest quoted wick, an adjacent pair and an ordinary reaction. stopping_contexts normally requires same-kind contacts within3 bars and held-side bodies, or separately validated held_contact_support. These are current implementation conditions, not universal primary definitions.',
    'The own mirror certificate is known afterFeb19(global485); a group usingMar22 cannot be known before its actual close(global516). LaterJun15 departure evidence must carry its later known index611, not be backdated toFebruary orMarch.',
    'The accepted Sep18 case proves foreignLP and ordinary confirmation of another own line can coexist. It does not approve all foreignLP,LP2,chop or weak mirrors. Foreign-role provenance, own geometry, independent causal foundation and movement strength remain separate checks.',
    'Current author salience examples PN/group are not exclusive. Primary ordinary-to-strong-mirror examples remain controls, and older LP-positive-strength prose does not supersede later scope-specific no-LP-credit restrictions.'
 ],
 'group_type_strength_selection_separation':{
    'type':'The lecture calls two hits at the same defended price sufficient to identify the limit type. That is a type statement, not a minimum-count sufficient condition for working admission.',
    'same_side_subseries':'The limit examples defend one side: price returns and rebounds without driving through the defended extremum. Same-kind participants are a defensible representation of that holding episode; the texts do not require the complete historical line to remain on one side forever.',
    'mirror_and_history':'Opposite-side contacts are separately typed mirror/history evidence. J104 explicitly lists limit_or_mirror and does not assign individual types. Do not merge all6 participants into an uninterrupted same-kind hold or discard the whole line when a later mirror changes side.',
    'strength':'Clearer repeated stops at the same boundary, actual rebounds, more defended days, smaller intervening gaps, significant departure and additional historical types support quality. The cited example with separated hits is explicitly weaker than a tight sequence while still being a limit.',
    'selection':'Working selection additionally needs salience, reaction attribution and neighbor/context comparison; neither any2 nor any3 arbitrary contacts are established as sufficient. No new universal reaction ATR, time gap, price spread or count cutoff is supplied.',
    'suggested_observation_schema':['same-kind held subseries with participant identities','separate mirror/history edges between subseries','event-local own geometry and foreign-role provenance','known index of each completed proof','departure/stop evidence without LP positive-credit transfer','current comparative quality distinct from type/existence']},
 'bounded_next_step':{
    'source_supported':'Represent dispersed, same-price own confirmation/holding with explicit participant roles and known clocks; treat spacing and precision as quality rather than universal adjacency eligibility.',
    'engineering_decisions_not_resolved_by_sources':['Exact quote/origin selection for the accepted manual region without manual seeds.',
       'A causal own-line admission contract for the Mar22 ordinary geometry while retaining the separate foreignLP1 event.',
       'When nonadjacent, mixed limit/mirror evidence sufficiently distinguishes a working line; no new numeric count/gap cutoff is supplied here.'],
    'preserve':['ownLP/LP2/chop restrictions','foreign event ledger','existing piercing and underreach tolerances','source dates as evaluation only','accepted Sep18/117896 and90025/104203 holding controls','original raw foundation vs current working selection distinction'],
    'not_authorized':['blanket foreign-role removal','all listed author dates counted as exact contacts','manual67307 positive label','new fixed price band','two arbitrary touches automatically become a strong selected level'],
    'repeat_author_question_required':False,'candidate_change_or_promotion_approved_by_this_review':False},
 'checks':checks,'all_checks_passed':all(checks.values()),'source_hashes':bindings,
}
(OUT/'review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'all_checks_passed':report['all_checks_passed'],'checks':len(checks),'bindings':len(bindings),
    'report_sha256':hashlib.sha256((OUT/'review.json').read_bytes()).hexdigest()},ensure_ascii=False))
