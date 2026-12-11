"""Read-only five-case contrast; no discovery, selector, parameter or label writes."""
from pathlib import Path
import hashlib
import json
import math

ROOT = Path(r'C:/Projects/bot_treiding/botArtjahan')
T = ROOT / '_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training'
OUT = Path(__file__).resolve().parent
BASE = T / 'full_contact_context_20261026'
DAY = 86400000
bindings = {}


def bind(path):
    path = Path(path)
    bindings[path.relative_to(ROOT).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return path


def read(path):
    return json.loads(bind(path).read_text(encoding='utf-8'))


def source(path, first, last, interpretation):
    p = bind(ROOT / path)
    return dict(path=path, line_start=first, line_end=last,
                text='\n'.join(p.read_text(encoding='utf-8').splitlines()[first-1:last]),
                interpretation=interpretation)


raw = read(BASE / 'result/preselection.json')
snapshot = read(BASE / 'result/snapshot.json')
working = read(BASE / 'result/working_selection.json')
pn = read(BASE / 'result/historical_PN_context.json')
market = read(T / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')
bars = market['bars'][:snapshot['closed_D1_count']]
prefs = read(T / 'author_62810_accumulation_20261026/source_preferences_v34.json')
dec_reply = read(T / 'confirmed_limit_strength_20261019/author_reply.json')
may_reply = read(T / 'local_level_revision_20261020/author_reply.json')
sep_reply = read(T / 'foreign_contact_scope_20261014/author_instruction.json')
journal_path = bind(ROOT / '_knowledge_base/user_level_feedback.jsonl')
journal = [json.loads(x) for x in journal_path.read_text(encoding='utf-8').splitlines()]
bind(T / 'author_correction_kb_alignment_20261007/levels/correction_registry.json')

code_refs = [
    ('level_selection.py', 105, 153, 'A tail >= existing0.2ATR supplies rejection_tail without a required positive approach; existing own chop may refuse it.'),
    ('level_selection.py', 204, 297, 'Reaction starts at subject quote, accumulates close path and ends at chosen best close; own LP gains excluded, full foreign metadata not consumed.'),
    ('level_evidence_strength.py', 173, 222, 'An exact own ordinary contact plus structural support OR own reaction suffices for original_foundation_valid.'),
    ('level_evidence_strength.py', 21, 53, 'One body counted once even when justified by both ordinary_reaction and price_origin; body magnitude ignores direction.'),
    ('level_evidence_strength.py', 231, 281, 'Reaction enables stopped-arrival evidence and body strength; these are additional ranking terms, not independent causal witnesses.'),
    ('origin_salience.py', 81, 105, 'Original-valid/PN paths bypass the narrow mirror-only salience refusal.'),
    ('level_discovery.py', 118, 124, 'Existing reaction window10, ordinary minimum2ATR, tail0.2ATR; audit does not modify them.'),
]
code = []
for file, first, last, meaning in code_refs:
    path = bind(BASE / 'candidate/engine' / file)
    code.append(dict(path=path.relative_to(ROOT).as_posix(), line_start=first, line_end=last, meaning=meaning))


def ohlc(i):
    b = bars[i]
    return dict(full_bar_ordinal=i, date=b['open_time'][:10],
                **{k:b[k] for k in ('open','high','low','close')},
                open_time_ms=b['open_time_ms'], closed_at_ms=b['open_time_ms']+DAY)


cases = []
for price in (88560.1, 83755.3, 100688.0, 85211.1, 94000.0):
    level = next(x for x in raw if x['price'] == price)
    audit = next(x for x in snapshot['selection_audit'] if x['price'] == price)
    profile = level['structure']
    offset = audit['bsu_index'] - level['bsu_index']
    foreign = profile['historical_foreign_contact_context']['associations']
    origin = audit['bsu_index']
    event_by_id = {(e['index']+offset,e['kind']):e for e in profile['events'] if e.get('confirms_level')}
    decompositions = []
    for episode in audit['reaction_episodes']:
        best = episode['best']; i = best['index']; end = best.get('reaction_end_index',best['known_index'])
        event = event_by_id[i,best['kind']]; atr = event['atr']; direction = 1 if best['kind']=='L' else -1
        closes = [price] + [bars[j]['close'] for j in range(i,end+1)]
        first = bars[i]; net = direction*(closes[-1]-price)
        path = sum(abs(y-x) for x,y in zip(closes,closes[1:]))
        owners = []
        for association in foreign:
            c,o,e = association['contact'],association['owner'],association['event']
            if c['full_bar_ordinal'] != i or c['kind'] != best['kind']:continue
            boundary = o['price']; distance = direction*(boundary-price)
            beyond = [max(0.0,direction*(c-boundary)) for c in closes]
            positive_beyond = sum(max(0.0,y-x) for x,y in zip(beyond,beyond[1:]))
            owners.append(dict(parent=o,event=e,
                contact_relation=c['relation_to_technical_origin'],
                boundary_between_subject_and_end=0<distance<net,
                own_quote_to_boundary_ATR=distance/atr,
                signed_open_beyond_boundary_ATR=direction*(first['open']-boundary)/atr,
                signed_close_beyond_boundary_ATR=direction*(first['close']-boundary)/atr,
                first_closed_bar_beyond_boundary=next((j for j in range(i,end+1) if direction*(bars[j]['close']-boundary)>0),None),
                origin_body_crosses_boundary_in_reaction_direction=(direction*(first['open']-boundary)<0<direction*(first['close']-boundary)),
                net_end_beyond_boundary_ATR=direction*(closes[-1]-boundary)/atr,
                close_path_positive_gain_beyond_boundary_ATR=positive_beyond/atr,
                attribution_authorized=False,
                caveat='Geometric partition of the native quote-to-close polyline, not proven movement ownership or intrabar chronology. Keep every owner; do not sum their overlapping portions.'))
        decompositions.append(dict(start_full_ordinal=i,end_full_ordinal=end,known_full_ordinal=best['known_index'],
            kind=best['kind'],contact_ATR=atr,context=best['stopping_context'],
            native_best=best,quote_to_first_close_ATR=direction*(first['close']-price)/atr,
            first_close_to_end_close_net_ATR=direction*(closes[-1]-first['close'])/atr,
            net_total_ATR=net/atr,absolute_close_path_ATR=path/atr,reproduced_efficiency=net/path,
            direction_of_contact_body=direction*(first['close']-first['open'])/atr,
            native_body_bonus_uses_absolute_size=True,foreign_partitions=owners,
            bars=[ohlc(j) for j in range(max(0,i-3),end+1)]))
    known_foundations = []
    for name, proof in [('dense_group',audit['origin_evidence'].get('dense_group')),
                        ('separated_stopping_group',audit['origin_evidence'].get('separated_stopping_group')),
                        ('independent_held_limit_basis',audit.get('independent_held_limit_basis'))]:
        if proof and type(proof.get('known_index')) is int:
            k=proof['known_index'];known_foundations.append(dict(type=name,known_full_ordinal=k,
                known_after_bar_close_ms=bars[k]['open_time_ms']+DAY,known_bar_date=bars[k]['open_time'][:10],
                available_by_technical_origin_close=k<=origin))
    if audit['origin_evidence'].get('confirmed_PN_research_route'):
        k=audit['origin_evidence']['PN_route_known_index']
        known_foundations.append(dict(type='confirmed_PN_route',known_full_ordinal=k,
            known_after_bar_close_ms=bars[k]['open_time_ms']+DAY,known_bar_date=bars[k]['open_time'][:10],
            available_by_technical_origin_close=k<=origin))
    cases.append(dict(price=price,technical_origin=ohlc(origin),kind=profile['kind'],
        offset=offset,native_decision=audit['decision'],native_reasons=audit['reasons'],
        native_working_score=audit['strength_score'],origin_evidence=audit['origin_evidence'],
        independent_held_limit_basis=audit.get('independent_held_limit_basis'),
        stopping_contacts=audit['stopping_contacts'],foundation_clocks=known_foundations,decompositions=decompositions,
        all_foreign_associations=foreign,
        ordinary_contacts=[dict(full_bar_ordinal=e['index']+offset,kind=e['kind'],price=e['price'],
            role=e['role'],known_full_ordinal=e.get('known_index',e['index'])+offset,
            native_geometric_reaction_ATR=e.get('reaction_atr')) for e in profile['events'] if e.get('confirms_level')],
        supporting_bars=[ohlc(i) for i in sorted({origin-1,origin,origin+1} | {c['index'] for c in audit['stopping_contacts']})]))

primary = [
    source('knowledge/catalog/lectures/70ed711006c5d8f5a994be9450227b5e47ba37417760d0a24e7be5c841b35777/source_unit-0001.md',557,607,
           'Long LP tail and later extra touch are alternative permissions to draw a line. No rule assigning all post-parent-boundary movement exclusively to that parent; no mandatory late strong reaction.'),
    source('knowledge/catalog/lectures/59bd9099ece6a803e2f1460c815f6c98c1efb10611fa54e0dbfb7dd89a368ed4/source_unit-0002.md',273,287,
           'Later repeated attempts/rejections show holding despite old chop; extra confirmation can validate an LP tail. No scalar reaction-allocation formula.'),
    source('knowledge/catalog/lectures/21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0002.md',337,381,
           'Working strength depends on meaningful movement/stopping and balance change; local internal lines can be noisy. Does not ban every internal/local level, nor establish a numerical parent cap.'),
]
by_price={c['price']:c for c in cases}
first=[by_price[x]['decompositions'][0] for x in (88560.1,83755.3,100688.0)]
checks={
 'source_snapshot_has_701_closed_bars':len(bars)==701 and all(b['open_time_ms']+DAY<=snapshot['as_of_ms'] for b in bars),
 'native_687_raw_20_working':len(raw)==687 and len(working['selection'])==20,
 'working_asof_matches':working['as_of_ms']==snapshot['as_of_ms'],
 'all_five_exact_technical_quotes_match_actual_wicks':all(c['technical_origin']['high' if c['kind']=='H' else 'low']==c['price'] for c in cases),
 'all_local_to_global_offsets_152':all(c['offset']==152 for c in cases),
 'all_native_best_distances_reproduced':all(math.isclose(d['net_total_ATR'],d['native_best']['distance_atr'],abs_tol=1e-10) for c in cases for d in c['decompositions']),
 'all_native_best_efficiencies_reproduced':all(math.isclose(d['reproduced_efficiency'],d['native_best']['efficiency'],abs_tol=1e-10) for c in cases for d in c['decompositions']),
 'decomposition_adds_to_native_distance':all(math.isclose(d['quote_to_first_close_ATR']+d['first_close_to_end_close_net_ATR'],d['net_total_ATR'],abs_tol=1e-10) for c in cases for d in c['decompositions']),
 'every_foreign_role_causally_known_by_contact_close':all(a['owner']['known_at_ms']<=a['contact']['closed_at_ms'] and a['event']['known_at_ms']<=a['contact']['closed_at_ms']<=snapshot['as_of_ms'] for c in cases for a in c['all_foreign_associations']),
 'all_three_LP_origin_reactions_have_original_valid':all(by_price[x]['origin_evidence']['original_foundation_valid'] for x in (88560.1,83755.3,100688.0)),
 'all_three_origin_to_foreign_boundary_distances_below_existing2ATR':all(0<o['own_quote_to_boundary_ATR']<2 for d in first for o in d['foreign_partitions']),
 'accepted100688_retains_independent_later_native_episode':any(d['start_full_ordinal']==242 and d['kind']=='L' and d['net_total_ATR']>2 for d in by_price[100688.0]['decompositions']),
 'accepted85211_has_held_route_without_fast_episode':by_price[85211.1]['independent_held_limit_basis'] is not None and not by_price[85211.1]['decompositions'],
 'accepted94000_has_confirmedPN_and_later_cleanhold':by_price[94000.0]['origin_evidence']['confirmed_PN_research_route'] and by_price[94000.0]['decompositions'][0]['context']['basis']=='clean_hold',
 'J53_and_J146_exact_primary_identity':journal[52]['price']==88560.1 and journal[52]['bsu']['index']==162 and journal[145]['human_bsu_date']==dict(year=2025,month=4,day=22),
}
bind(Path(__file__))
report=dict(schema='bounded_foundation_quality_contrast_v1',all_checks_passed=all(checks.values()),checks=checks,
 scope=dict(read_only_saved_native_audit=True,selection_replayed=False,PN_recomputed=False,source_subset_not_exhaustive=True,
    exact_five_case_evaluation_quotes_not_detector_inputs=True,active_code_labels_state_unchanged=True,
    local_offset=152,current_closed_count=701,actual_earliest_historical_working_availability_claimed=False),
 cases=cases,primary_contexts=primary,code_paths=code,
 author_evidence={'J53':dict(journal_line=53,record=journal[52]),'94000':dict(journal_line=146,record=journal[145]),
    'Dec1_and_85211':dec_reply,'local100688':may_reply,'Sep18_countercontrol':sep_reply},
 findings=[
    'J53/Dec1 are currently rejected only by same-area representatives. Their own origin reaction independently sets original_foundation_valid; narrow mirror-only salience is bypassed. Moving salience earlier cannot repair this quality distinction.',
    'The same origin movement supplies episode quality, positive arrival if present, and one absolute-body bonus. Body is deduplicated once; the evidence sources are not independent causal observations.',
    'J53 is a causal old-parent LP2 return with body crossing85007.7 downward. Dec1 and accepted100688 are old-parent LP1 wick recoveries, with opens/closes already on the recovered side. Their closes lie very near their parents; this geometry alone does not separate rejection from local acceptance.',
    'J53/Dec1 have no later native strong episode or clean-hold witness;100688 has a later Low21Jun episode2.368ATR (also foreignCHOP),85211 has held group without any fast episode,94000 has own PN/limit and later mirror clean-hold. These are contrasts, not universal required-late-reaction rules.',
    'J53 does have a current separated_stopping_group[162,429], completedDec25; it is not erased here and was unavailableApr2. The85211 held group is knownDec17close, so cannot serve as a known working parent for the earlierDec1 event. Current historical quality and historical admission are separate claims.',
    'The Apr2 high88560.1 is above author channel upper85211, so it cannot honestly be called geometrically inside that channel solely to reproduce J53 reason. The journal permits the broader channel/noise contextual interpretation.',
 ],
 proposed_bounded_consumer_hypothesis=dict(status='unconfirmed_engineering_hypothesis_not_implementation',
    pattern='At an exact technical-origin contact with a causally known foreign LP1/LP2, separate quote-to-parent recovery from close-path continuation beyond that parent; preserve raw existence, all own contacts and later independent episodes.',
    current_data_result='All three inspected origin-to-parent distances are below the existing2ATR ordinary threshold, including accepted local100688. Its later Low21Jun remains independent under this origin-only scope. No selector result is claimed.',
    required_before_scoring=['Independently justify competing parent quality/ownership; retainedPN is not working approval.','Keep all causal parents; Dec1 has two overlapping partitions, not two deductible gains.','Specify net-displacement/path allocation symmetrically, preserving negative and already excluded ownLP steps.','Keep long-tail existence alternative, local100688, later Sep18 confirmation,85211 held route and94000 own PN/mirror controls.','Replay full native evidence and selection before judging effects; do not subtract one score term.'],
    source_confirms_general_cap=False,source_confirms_mandatory_late_strong_reaction=False,
    source_confirms_blanket_foreignLP_veto=False,activation_allowed=False),
 unresolved=dict(code_gap='Own native reaction quality currently carries no separately validated causal ownership certificate relative to an old foreign boundary. The new full ledger establishes role/provenance, not parent working quality or ownership of all later displacement.',
    numerical_veto_ready=False,new_bar_question_required_now=False,
    rationale='The reviewed bars already have author decisions. The missing general attribution rule should not be inferred from one negative and one local positive; first test the explicitly labelled engineering hypothesis with positive controls rather than repeat those answers.'),
 source_hashes=bindings)
assert report['all_checks_passed'],checks
OUT.mkdir(parents=True,exist_ok=True)
(OUT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(dict(all_checks_passed=True,checks=len(checks),source_hashes=len(bindings),cases=len(cases),report_sha256=hashlib.sha256((OUT/'report.json').read_bytes()).hexdigest()),ensure_ascii=False))
