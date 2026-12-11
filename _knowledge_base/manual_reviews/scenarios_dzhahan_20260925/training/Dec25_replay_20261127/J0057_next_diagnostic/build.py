"""Bound saved source/credit observations. No candidate execution or mutation."""
from pathlib import Path
import hashlib
import json

OUT=Path(__file__).resolve().parent
S=OUT.parent
T=S.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
B=T/'author_Aug29_neighbor_20261127/candidate/engine'
sources={}
def bind(p):
    sources[p.relative_to(ROOT).as_posix()]=hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):
    bind(p)
    return json.loads(p.read_text(encoding='utf-8-sig'))
def save(name,x):
    (OUT/name).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

prior=read(S/'collateral_91151/report.json')
bridge=read(S/'collateral_91151/source_bridge.json')
selected=read(S/'selection/trial/selector_selected_levels.json')
lv=next(x for x in selected if x['price']==91151 and x['bsu_index']==79)
row=lv['selection'];own=row['independent_strength']
bars=read(S/'capture/closed_bars.json')
p=read(S/'selection/trial/selection_params.json')['params']
assert prior['passes_review'] is False and prior['all_input_checks_passed']
assert lv['structure']['mirror_pair']==[79,403]
assert not lv['structure'].get('independent_mirror_formation')
assert row['origin_evidence']['original_foundation_valid']
assert not p['excluded_contacts'] and not p['excluded_level_prices']
call_path=[
    ('level_structure.py',585,666,'level_profile','Ordinary contacts form mirror_pair [79,403], tags mirror_level and qualified_index403. A qualified mirror pair is separate from evidence that the January endpoint stopped the movement.'),
    ('level_selection.py',105,182,'stopping_contexts','Jan9/L79 receives rejection_tail because lower tail0.357506ATR passes the existing threshold; arrival1.887718ATR, known_index79, no formation_chop. No author-source role is supplied.'),
    ('level_selection.py',204,331,'ordinary_departures','This physical ordinary-reaction scan produces Jan9→Jan18 (79→88), distance3.522886ATR, quality3.191015. One LP does not terminate the old episode: lines259–269 remove only positive close-to-close LP gain and terminate after >1 entry pattern unless clean_hold.'),
    ('level_evidence_strength.py',224,275,'origin_evidence','Exact ordinary origin own + own_reactions sets original_foundation_valid=true at258, then valid at275. Independent mirror existence route at272–275 is an alternative and must not restore rejected origin-reaction credit.'),
    ('level_evidence_strength.py',284,343,'origin_evidence','Same Jan9 episode supplies stopped_movements arrival1.887718, body source ordinary_reaction and price_origin (weight0.765976); these enter strength_bonus. Preserve observed physical event separately from qualified strength credit.'),
    ('independent_strength.py',78,157,'IndependentStrengthComparator.calculate','Recomputes own ordinary geometry without foreign automatic context, then episodes124, origin_evidence126, strength139. Jan9 remains credited here too, alongside Feb3/L104; fixing native admission alone would leave comparative credit unchanged.'),
    ('independent_strength.py',50,60,'strength_score','Sums top reaction qualities, episode count, contact/mirror structure and origin evidence strength_bonus. This is the exact numeric consumer, not the place to add a price/date-specific veto.'),
    ('level_selection.py',442,574,'select_working_levels','Native episodes472/evidence475 drive weak_price_origin/no_fast_strong_reaction; exact excluded_level_prices483 is empty. Independent own score replaces comparison score564–574. Source-grade guard currently absent in supplied public inputs.'),
    ('level_selection.py',334,368,'unresolved_chopping/chop_end_index','Trial recognizes the end of chop without requiring a new touch. This correctly authorized policy removes baseline unresolved_chop; it did not create a new Jan9 reaction. Do not reinstate the revoked new-touch requirement to hide J0057.'),
    ('mirror_group_admission.py',62,76,'known_formation','Typed independently certified mirror formation is accepted only with exact endpoint and closed known_at. Not present on this Dec25 line: do not falsely claim an independent certificate merely from mirror_pair.'),
    ('level_evidence_strength.py',325,330,'origin_evidence return','Separate original_foundation_valid from independent_mirror_group_admission and mirror_group_supplies_body_credit=false. This provides the existing separation contract to preserve/extend.'),
    ('mirror_confirmation_evidence.py',105,134,'existing_level_confirmation_evidence','Later confirmation is qualitative only; creates_formation/native_roles_modified/strength_change_authorized/working_selection_authorized false. Keep LP confirmations and physical contacts; do not turn them into old-origin stop credit.'),
]
locations=[]
for filename,start,end,fn,meaning in call_path:
    path=B/filename;bind(path)
    locations.append(dict(path=path.relative_to(ROOT).as_posix(),function=fn,line_start=start,line_end=end,meaning=meaning))
for name in ('reaction_termination.py','reaction_credit_context.py','level_discovery.py'):
    bind(B/name)
jan13=next(e for e in lv['structure']['events'] if e['index']==83)
assert jan13['role']=='false_breakout' and jan13['entry_context_only']
native=row['origin_evidence']
evidence=dict(
    native_origin_evidence=native,
    independent_origin_strength_evidence=own['origin_strength_evidence'],
    native_reaction_episodes=row['reaction_episodes'],
    independent_reaction_episodes=own['reaction_episodes'],
    stopping_contacts=row['stopping_contacts'],
    late_mirror=dict(pair=[79,403],first=bars[79],second=bars[403],
        qualified_index=lv['structure']['qualified_index'],qualified_time=lv['structure']['qualified_time'],
        formation_available_after_close_ms=bars[403]['open_time_ms']+86400000,
        independent_mirror_formation_present=False,
        endpoint_does_not_equal_sole_formative_bar=True),
    manual_runtime_constraints=dict(excluded_contacts=p['excluded_contacts'],excluded_level_prices=p['excluded_level_prices']),
    January_LP=jan13,
    LP_close_step=bars[83]['close']-bars[82]['close'],
    positive_LP_step_subtracted=max(0,bars[83]['close']-bars[82]['close']),
    maximum_close_displacement_before_LP_ATR=max(b['close']-91151 for b in bars[79:83])/3794.9,
    configured_min_reaction_ATR=p['working_min_reaction_atr'],
    configured_start_ATR=p['working_reaction_start_atr'],
    hypothesis='The large credited departure matures after Jan13 LP, while its close step is negative (-1.8) and therefore contributes zero positive LP displacement to subtract. The existing scan retains all later growth as the Jan9 episode. This is a candidate attribution mechanism to contrast, not proof that every first LP must terminate every origin reaction.',
    future_rule_or_threshold_approved=False)
save('credit_evidence.json',evidence)
plan=[
    'Use J0057 as a preserved source-bound negative origin-quality contrast. Do not inject 91151,91158.8,2025-01-09 or the author journal into live discovery and do not broaden the label by price proximity.',
    'First separate observed physical reactions from strength-qualified ownership. Diagnose whether an unconfirmed ordinary stop acquires its first strong departure only after a distinct own LP; contrast with an already established stop or separated held group surviving an LP. No universal first-LP veto is approved.',
    'Review the same qualified-credit predicate in both native origin_evidence and IndependentStrengthComparator.calculate. Preserve original raw profiles, ordinary contact roles, LP/LP2 observations, and their closed clocks; recalculate only eligible credit/evidence, then score/admission consumers.',
    'Keep the late mirror pair [79,403] and dated confirmations as a separate formation path. Determine its independent existence and admissibility with closed-prefix evidence; a retained mirror contact may not restore Jan9 original_foundation_valid or body/arrival credit by itself.',
    'Run focused contrasts before another full Dec25 replay; then recompute the full eligible set and every postfilter, retaining collateral output differences. The current19 set lacks this exact origin and must remain independently checked.'
]
contrasts=[
    dict(case='J0057 Jan9 BTC Low91151 / old quote91158.8',expected='Cannot call rejected original stop author-approved; preserve physical facts and diagnose late mirror separately.'),
    dict(case='Same source identity with wrong market, date, side, or another origin at close price',expected='No source-label transfer; 91227/Nov17 and90597 remain separate cases.'),
    dict(case='Jan9→Jan13→Jan18 closed prefixes',expected='No future LP/late-mirror knowledge at an earlier prefix; distinguish pre-LP weak departure from later credited growth.'),
    dict(case='BTC Aug29 2025 Low107432.6 and subsequent Sep1 LP',expected='Preserve separately author-confirmed stop/turn and qualifying later LP; no all-first-LP invalidation.'),
    dict(case='Author71805 mirror/group and88560 accepted contact group',expected='A unique strong founding bar is not mandatory; retain independently valid group formation without fabricating original-body/arrival credit.'),
    dict(case='Qualified clean held series with later LP; new ordinary contact after entry',expected='Retain documented series/retest route, clocks and independent new contact. Do not require continuous holding across separated confirmation days.'),
    dict(case='Ended chop with no new touch',expected='Preserve approved chop-end rule; resolving source-quality conflict must not restore revoked touch/rebound requirement.'),
    dict(case='No source-role constraint and unrelated nearby competitor',expected='Own strength stays independent of other level existence; no foreign-line suppression or date/price hardcode.'),
]
report=dict(schema='J0057_next_general_credit_diagnostic_v1',all_input_checks_passed=True,
    diagnostic_complete=True,passes_quality_review=False,needs_quality_review=True,
    status='plan_only_no_algorithm_fix_applied',source_bridge='collateral_91151/source_bridge.json',
    code_locations=locations,credit_facts='credit_evidence.json',next_general_fix_plan=plan,required_contrasts=contrasts,
    source_conflict_resolved=False,independent_later_mirror_approved=False,
    candidate_runtime_or_frozen_files_changed=False,heavy_replay_executed=False,new_author_rule_created=False,
    source_hashes=sources)
save('report.json',report)
save('manifest.json',{x.name:hashlib.sha256(x.read_bytes()).hexdigest() for x in sorted(OUT.iterdir()) if x.is_file() and x.name!='manifest.json'})
print(json.dumps({'report_sha256':hashlib.sha256((OUT/'report.json').read_bytes()).hexdigest(),'directory':str(OUT),'final_bytes':True}))
