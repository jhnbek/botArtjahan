"""Bounded source audit of neighbor selection; no detector, selector or state writes."""
from pathlib import Path
import hashlib
import json

OUT=Path(__file__).resolve().parent
T=OUT.parent.parent
ROOT=OUT.parents[5]
bindings={}

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def bind(p):bindings[p.relative_to(ROOT).as_posix()]=sha(p);return p
def read(p):return json.loads(bind(p).read_text(encoding='utf-8'))
def ref(p,needle):
    lines=bind(p).read_text(encoding='utf-8').splitlines()
    return dict(path=p.relative_to(ROOT).as_posix(),line=next(i for i,s in enumerate(lines,1) if needle in s))
def primary(h,u,a,b,quote,scope):
    p=ROOT/'knowledge/catalog/lectures'/h/f'source_unit-{u:04}.md'
    lines=bind(p).read_text(encoding='utf-8').splitlines()
    text='\n'.join(lines[a-1:b])
    assert quote in text
    return dict(path=p.relative_to(ROOT).as_posix(),line_start=a,line_end=b,quote=quote,scope=scope)

one=read(T/'author_one_ATR_spacing_20261026/author_confirmation.json')
reject=read(T/'author_neighbor_rejections_20261028/author_reply.json')
both=read(T/'author_neighbor_rejections_20261028/author_114710_both_neighbors.json')
only=read(T/'author_neighbor_chop_20261029/author_reply.json')
read(T/'author_neighbor_chop_20261029/period_confirmation.json')
group=read(T/'author_90025_review_20261019/author_reply.json')
pn=read(T/'origin_channel_role_20261015/author_instruction.json')
historical=read(ROOT/'_knowledge_base/manual_reviews/user_corrections_20260924/review.json')
registry=read(T/'author_correction_kb_alignment_20261007/levels/correction_registry.json')
journal_path=bind(ROOT/'_knowledge_base/user_level_feedback.jsonl')
journal=[json.loads(s) for s in journal_path.read_text(encoding='utf-8').splitlines()]
active=T/'author_neighbor_chop_20261029'
snapshot=read(active/'result/snapshot.json')
prefs=read(active/'source_preferences_v36.json')
audit={r['price']:r for r in snapshot['selection_audit']}
atr=audit[114710.0]['neighbor_ATR_postfilter']['author_ATR']

primary_evidence=[
    primary('012cef9f72cc8aa7b7279d8feafdee46645fda1f0b752fbde79a742651fc0920',1,377,469,
        'расстояние между ними, между двумя уровнями меньше одного ATR',
        'Under one calculated daily ATR, trade direction and space to the next line matter: upper boundary for long, lower for short. Both lines can exist; this passage is trade-location guidance, not a scalar strength formula.'),
    primary('0b41c9393e8bcccdc1a5964229472cab3c40de2c835ed8b41dda402de9d48f7b',1,473,503,
        'его основа это паранормальный бар, и у него есть подтверждение',
        'A confirmed PN foundation is stronger than the particular nearby local line in this example. The same context explicitly allows trading a good local line; no universal PN-over-limit or all-middle-level ban follows.'),
    primary('21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290',2,337,381,
        'Локальный уровень — это тот уровень, который зажат между двумя сильными уровнями',
        'Outer levels are identified by a substantive move and its actual stop; the interior move fails to change those extremes. The meaningful distinction is role in the movement, not an arbitrary numeric midpoint test.'),
    primary('96180da1ae560589d922c160c6bd048495cbec1fd19913ec44e499d688896d90',4,565,585,
        'это не значит, что если в середине есть уровень',
        'Many same-price or mirror touches establish a line but do not guarantee a good working location. Confirmed boundaries, room to move and absence of chop are contextual quality factors.'),
    primary('a596b3431b6f215ca6d00b62f7cc1c54fa2cca6621538e28e787fbb578eca455',2,633,679,
        'Это если есть сильное накопление',
        'A nearby next boundary can obstruct a breakout, but strong accumulation is an explicit countercontext. This prevents treating every intervening line or every nearby pair as a universal veto.')
]

records=[]
for price in [114710.0,111968.0,117896.7,88560.1,90025.0]:
    row=audit[price];ev=row['origin_evidence']
    records.append(dict(price=price,technical_coordinate_time=row['bsu_time'],decision=row['decision'],
        reasons=row['reasons'],score=row['strength_score'],original_foundation_valid=ev['original_foundation_valid'],
        confirmed_PN=ev['confirmed_PN_research_route'],dense_group=ev.get('dense_group'),
        separated_group=ev.get('separated_stopping_group'),own_reaction_count=len(ev.get('own_reactions',[])),
        held_limit=row.get('independent_held_limit_basis')))
comparisons=[dict(subject=p,neighbor=q,gap=abs(p-q),current_D1_ATR_gap=abs(p-q)/atr,
                  under_confirmed_one_ATR=abs(p-q)<atr,subject_score=audit[p]['strength_score'],
                  neighbor_score=audit[q]['strength_score'])
             for p,q in [(114710.0,111968.0),(114710.0,117896.7),(88560.1,90025.0)]]
registry_by_id={r['id']:r for r in registry}
L15=next(r for r in historical['levels'] if r['id']=='L15')
C01=next(r for r in historical['channels'] if r['id']=='C01')

checks=dict(
    exact_both_working_exclusions=all(d['working_selection'] is False for d in reject['decisions'])
        and {d['price'] for d in reject['decisions']}=={114710.0,88560.1},
    both_neighbors_explicit=both['resolved_interpretation']['compare_both_neighboring_levels']
        and both['resolved_interpretation']['lower_neighbor']==111968.0
        and both['resolved_interpretation']['upper_neighbor']==117896.7,
    only90025_neighbor_explicit=only['neighbour_resolution']['retained_comparison_price']==90025
        and only['neighbour_resolution']['compare_only_this_neighbour'] is True
        and only['neighbour_resolution']['comparison_to_85211_confirmed'] is False,
    exact_one_ATR_rule_preserved=one['rule']['threshold_ATR']==1 and one['rule']['comparison']=='strictly_less_than'
        and one['rule']['action']=='exclude_strictly_weaker_neighbor',
    no_new_ATR_reference_in_answers=reject['ATR_reference_date_specified'] is False
        and both['resolved_interpretation']['ATR_reference_date_supplied'] is False
        and only['new_ATR_formula_or_reference_date_supplied'] is False,
    all_three_current_gaps_exceed_one_ATR=all(not r['under_confirmed_one_ATR'] for r in comparisons),
    scalar_order_not_equal_author_preference=audit[90025]['strength_score']<audit[88560.1]['strength_score']
        and audit[117896.7]['strength_score']<audit[114710]['strength_score'],
    current19_and_114710_residual=len([r for r in audit.values() if r['decision']=='kept'])==19
        and audit[114710]['decision']=='kept' and audit[88560.1]['decision']=='rejected',
    author90025_group_explicit=all(x in group['exact_user_answer'] for x in ['90 025','27-28-29 ноября 2025','12 января 2026']),
    PN_channel_comparison_is_exact_old119844_case=pn['preferred']['price']==117896.7
        and pn['disfavored']['price']==119844.9,
    accepted111968_area_preserved=L15['price_approx']==111968 and C01['lower']==111968,
    old111968_negative_reviews_are_specific_bar_relations=all(
        registry_by_id[x]['target']['scope']=='bar_wick_level_relation' for x in ['LEVEL-J0143','LEVEL-J0144'])
        and journal[142]['price']==111968 and journal[143]['price']==111968,
    primary_passages_verified=len(primary_evidence)==5,
    existence_not_deleted=reject['geometric_existence_rejected'] is False and reject['contact_roles_relabelled'] is False)

direct_refs=[
    ref(T/'author_neighbor_rejections_20261028/author_reply.json','"verbatim"'),
    ref(T/'author_neighbor_rejections_20261028/author_114710_both_neighbors.json','"verbatim"'),
    ref(T/'author_neighbor_chop_20261029/author_reply.json','"verbatim"'),
    ref(T/'author_one_ATR_spacing_20261026/author_confirmation.json','"verbatim"'),
    ref(T/'author_90025_review_20261019/author_reply.json','"exact_user_answer"'),
    ref(T/'origin_channel_role_20261015/author_instruction.json','"exact_text"')]
bind(Path(__file__).resolve())
report=dict(schema='neighbor_structure_source_review_v1',all_checks_passed=all(checks.values()),checks=checks,
    direct_source_refs=direct_refs,primary_contexts=primary_evidence,
    author_confirmed=[
        'Exclude the reviewed114710 working group in comparison with BOTH111968 and117896.7.',
        'Exclude reviewed88560.1 in comparison with ONLY90025; no additional85211 comparison is authorized.',
        'For two working D1 levels strictly closer than one author ATR, exclude the weaker. This is not a guarantee of admission outside one ATR.',
        'These decisions do not erase historical geometry, foundation type, ordinary contacts or independent group existence.'
    ],
    current_observation=dict(ATR=atr,ATR_metadata=audit[114710]['neighbor_ATR_postfilter'],
        metadata_authority_note='The inherited universal_author_numeric_rule=false text predates direct Oct26 confirmation; the author rule is now confirmed. Its snapshot clock has not been newly replaced.',
        comparisons=comparisons,profiles=records),
    historical_scope_notes=[
        dict(source='user_corrections_20260924/review.json /levels/14, /channels/0',L15=L15,C01=C01,
             scope='Historical manual channel used120321 as upper boundary; later working withdrawal of120321 does not erase that historical channel. Do not relabel C01 as exactly111968–117896.7 without a fresh native interval proof.'),
        dict(source='_knowledge_base/user_level_feedback.jsonl:143–144',
             scope='These111968 records reject particular May23/Sep2 bar-to-line limit relationships, not111968 itself. They must not become a competitor-wide negative label.'),
        dict(source='origin_channel_role_20261015/author_instruction.json:3',
             scope='PN foundation117896 followed by chop versus local119844 born inside that chop is explicit. Transferring the same causal relationship to114710 requires its own evidence; PN type alone is insufficient.')
    ],
    engineering_hypotheses_not_author_rules=[
        'Replace snapshot ATR with origin ATR, expand proximity beyond1ATR, or invent an approximate-equal-distance tolerance.',
        'Always prefer PN to limit, any dense group to a long LP tail, or any outer line to every interior line.',
        'Treat scalar score as the complete author strength order despite the observed pair inversions.',
        'Treat current retained-PN parents or all-time manual channels as automatically available working neighbors at every historical contact.'
    ],
    practical_next_step='Read-only causal structural comparison: identify native known boundary intervals and whether the subject actually creates a new stopping/holding boundary or only confirms an interior oscillation. Keep neighborhood/room-to-move separate from absolute reaction score. First test both named comparisons and accepted local/mirror groups without changing thresholds or selection.',
    question=dict(status='NOT_ASKED_CONDITIONAL_ONLY',repeat_neighbor_question_needed=False,
        reason='The competitors and working exclusions are already answered. The unprovided part is a general quality priority certificate beyond the current scalar score.',
        use_only_if_native_structural_comparison_remains_ambiguous=True,
        proposed_text='У90025 вы указали удержание27–29ноября и подтверждение12января;88560,1 от2апреля исключили из-за его близости. Что именно делает90025 приоритетным в этой паре: его подтверждённое удержание или роль границы общего движения? Хочу перенести этот признак на другие соседние уровни, а не менять расстояние только для этой пары.'),
    limitations=['Only the explicitly listed direct replies, preserved manual/registry context and five primary passages were reviewed; not an exhaustive repository history audit.',
        'No new numerical strength formula, threshold, causal channel detector or working-selection change is claimed or implemented.',
        'Native stored scores are diagnostics at the current closed cutoff, not author labels or earliest historical availability.'],
    source_hashes=bindings)
(OUT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(dict(all_checks_passed=report['all_checks_passed'],checks=len(checks),source_bindings=len(bindings),
    failures=[k for k,v in checks.items() if not v],sha256=sha(OUT/'report.json')),ensure_ascii=False))
if not report['all_checks_passed']:raise SystemExit(1)
