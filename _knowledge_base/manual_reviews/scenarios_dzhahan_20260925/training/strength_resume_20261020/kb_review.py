"""Bounded primary-source review; writes only sibling kb_review.json.

No discovery, PN graph, candidate edits, scoring experiment or author relabel.
"""
import hashlib
import json
from pathlib import Path
import sys
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
ROOT=next(p for p in HERE.parents if (p/'knowledge_bot').is_dir())
T=HERE.parent
bindings={}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def bind(p):bindings[p.relative_to(ROOT).as_posix()]=sha(p)
def read(p):bind(p);return json.loads(p.read_text(encoding='utf-8-sig'))
def excerpt(path,a,b,meaning,limit):
    p=ROOT/path;bind(p);lines=p.read_text(encoding='utf-8-sig').splitlines()
    return dict(path=path,sha256=sha(p),line_start=a,line_end=b,
        exact_context='\n'.join(lines[a-1:b]),supports=meaning,does_not_establish=limit)

def main():
    corpus=read(T/'collateral_level_review_20261019/source_review.json')
    apr=read(T/'author_local_strength_20261019/author_reply.json')
    dec=read(T/'confirmed_limit_strength_20261019/author_reply.json')
    stop=read(T/'author_origin_stop_20261014/author_instruction.json')
    counter=read(T/'countertrend_origin_20261014/author_instruction.json')
    old23=read(T/'collateral_level_review_20261019/proposal/no_foreign_chop_ablation.json')
    native=read(T/'author_90025_review_20261019/result/snapshot.json')
    raw=read(T/'author_90025_review_20261019/result/preselection.json')
    fullctx=read(T/'confirmed_limit_strength_20261019/full_history_context.json')
    prior_limit=read(T/'confirmed_limit_strength_20261019/limit_priority_review.json')
    source_defs=[
        ('knowledge/catalog/lectures/06ca3887841f9e2265955874739ec0eb31b333e5984d93298a019b65f5fba6ce/source_unit-0001.md',455,503,
         'The historical foundation and later confirming event are distinct. A PN designation alone is not the explanation: an actual accumulation exit or stopped fall matters. LP can confirm and strengthen the existing line it actually probes.',
         'Does not authorize erasing all LP confirmation, crediting every LP tail as a new strong origin, or attributing a neighboring line reaction without independent role evidence.'),
        ('knowledge/catalog/lectures/44e0b8805b580f9c7690c0397623355cddbcf4bab9a964e030f03bc4846592a8/source_unit-0002.md',593,661,
         'A genuine inflection stops the incoming move and produces meaningful opposite movement; one reversed bar or a small pause is not enough. PN and inflection can coexist as distinct roles. Close failure distinguishes a later LP tail from the earlier origin.',
         'No three-bar horizon, arrival>0 rule, mandatory ATR magnitude or fixed duration is prescribed. Do not confuse a confirmed broader inflection with a short arrival proxy.'),
        ('knowledge/catalog/lectures/44e0b8805b580f9c7690c0397623355cddbcf4bab9a964e030f03bc4846592a8/source_unit-0003.md',47,99,
         'Two opposite-side contacts can form a mirror even when the earlier endpoint was only an ordinary wick. Breaking across and then touching from the other side are separate acts.',
         'No-own-reaction is not a universal mirror veto. A crossing alone is not the described opposite-side touch; the source does not make every geometric mirror the preferred working line.'),
        ('knowledge/catalog/lectures/21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0001.md',35,95,
         'Limit strength is reinforced by precise repeated contacts; additional same-price confirmation can strengthen any level. Historical origin and current role need not be identical.',
         'No universal numerical touch weight or dominance of touch-count over every other foundation is supplied; ordinary holding must be established at this line.'),
        ('knowledge/catalog/lectures/70ed711006c5d8f5a994be9450227b5e47ba37417760d0a24e7be5c841b35777/source_unit-0001.md',583,633,
         'Drawing at an LP tail is exceptional: this passage allows a sufficiently long tail or a later separate same-price contact. The ordinary LP tail and the parent line remain distinct.',
         'Permission to draw is not proof of comparative working strength. The historical50% wording is not adopted as a new threshold or used to override the direct Dec1 rejection.'),
    ]
    primary=[excerpt(*d) for d in source_defs]
    cases={}
    for price in (83774.3,83755.3,85211.1,97963.2,117896.7):
        a=next(x for x in native['selection_audit'] if x['price']==price)
        r=next(x for x in raw if x['price']==price)
        e=a['origin_evidence']
        cases[str(price)]=dict(price=price,bsu_index_global=a['bsu_index'],bsu_time=a['bsu_time'],decision=a['decision'],strength_score=a['strength_score'],
            raw_basis_tags=r['basis_tags'],raw_inflection_check=r.get('inflection_check'),confirmed_inflection=a.get('confirmed_inflection'),
            original_foundation_valid=e['original_foundation_valid'],confirmed_PN_research_route=e['confirmed_PN_research_route'],PN_route_known_index=e['PN_route_known_index'],
            own_mirror_research_route=e['own_mirror_research_route'],own_mirror_witness=e['own_mirror_witness'],
            own_reactions=e['own_reactions'],reaction_episodes=a['reaction_episodes'],
            body_strength_evidence=e['body_strength_evidence'],stopped_movements=e['stopped_movements'],independent_held_limit_basis=a.get('independent_held_limit_basis'))
    weak=cases['83774.3'];lp=cases['83755.3'];held=cases['85211.1']
    # Source and factual assertions only; no claimed performance test of a proposal.
    checks={
        'baseline_raw_and_audit598':len(raw)==len(native['selection_audit'])==598,
        'Apr6_exists_selected_but_has_no_own_reaction_or_independent_PN_route':weak['decision']=='kept' and not weak['own_reactions'] and not weak['original_foundation_valid'] and not weak['confirmed_PN_research_route'] and weak['own_mirror_research_route'],
        'Apr6_bare_PN_tag_is_not_confirmed_own_PN_or_inflection_proof':'paranormal_bar' in weak['raw_basis_tags'] and not weak['raw_inflection_check'] and not weak['confirmed_inflection'],
        'Dec1_original_valid_depends_on_same405_reaction':lp['original_foundation_valid'] and [r['index'] for r in lp['own_reactions']]==[405] and lp['independent_held_limit_basis'] is None,
        'Apr6_has_two_scored_episodes_not_only_Dec1':{r['index'] for r in weak['reaction_episodes']}=={180,405},
        'Apr20_tail_episode_has_negative_short_arrival':next(r for r in weak['reaction_episodes'] if r['index']==180)['best']['stopping_context']['arrival_atr']<0,
        '85211_has_independent_held_group_without_fast_episode':held['independent_held_limit_basis']['indices']==[398,420,421] and not held['reaction_episodes'],
        '97963_confirmed_inflection_has_broader_evidence':cases['97963.2']['raw_inflection_check'].get('status')=='confirmed' and cases['97963.2']['raw_inflection_check'].get('incoming_atr',0)>0,
        '117896_has_confirmed_own_PN_route':cases['117896.7']['confirmed_PN_research_route'] and cases['117896.7']['PN_route_known_index']==291,
    }
    inherited=corpus.get('source_hashes',{})
    compared=[p for p in primary if p['path'] in inherited]
    checks['reused_primary_bindings_match_previous_review']=all(p['sha256']==inherited[p['path']] for p in compared)
    for p in [T/'author_90025_review_20261019/candidate/engine/level_selection.py',T/'author_90025_review_20261019/candidate/engine/level_evidence_strength.py',Path(__file__)]:bind(p)
    report=dict(schema='bounded_strength_credit_primary_source_review_v1',review_date='2026-10-20',all_checks_passed=all(checks.values()),checks=checks,
        outcome='Sources justify testing separation of actual stopping/holding evidence from isolated tail geometry and cross-level LP attribution. They do not yet prove a general numeric rejection rule or a complete repair of Apr6 selection.',
        authoritative_answers=dict(Apr6=apr,Apr5_Dec1_held85211=dec,own_origin_stop=stop,countertrend_distinction=counter),
        primary_contexts=primary,baseline_cases=cases,
        reused_corpus=dict(path='collateral_level_review_20261019/source_review.json',reported_prior_file_count=len(corpus.get('scope',{}).get('corpus_paths_actually_read',[])),source_hashes_carried_by_prior_report=len(inherited),reused_primary_binding_count=len(compared),full224file_search_repeated=False,limitation='Prior corpus scan is reused as bounded provenance; historical unknown findings are not new negative labels.'),
        actionable_findings=[
            'Apr6 admits an own-participating ordinary mirror, but has no own stopping reaction. Keep that raw foundation; do not promote its bare PN tag into independent strong-origin evidence.',
            'The Dec1 reaction405 is a known foreign LP in the retained-history context. Its own foundation_valid flag is generated by that same reaction, so testing it as an independent exemption would be circular. Match exact endpoint kind and known parent; preserve native and historical event ledgers.',
            'The hypothesis that Apr6 has only foreign-LP positive gain is factually false: Apr20 episode180 is also quality4. The previous LP-only ablation already left Apr6 selected. Do not present Dec1 correction alone as a complete solution.',
            'A distinct isolated-tail hypothesis is source-motivated: a wick near price plus later travel is insufficient evidence that this bar stopped incoming movement. Inspect actual incoming direction, within-bar rejection and separate held-side confirmations before crediting stopping/rejection strength.',
            'Negative arrival_atr from three previous closes is a diagnostic proxy, not an author law. It can disagree with incoming movement inside the contact bar or broader confirmed inflection. Do not convert arrival>0 into a universal rule or negate close-based LP/inflection definitions.',
            'The confirmed85211 held group398/420/421 supports real independent same-line holding even without a fast reaction episode. Compare its evidence with an isolated later tail; do not remove held contacts merely because the full ledger calls them chop relative to a different parent.',
            'PN protection must bind to a confirmed own-origin witness and causal known time, not a tag. Inflection protection must bind to its own verified broader arrival/reversal. Such protection preserves the independent role; it does not retrospectively convert every LP into ordinary strength.',
        ],
        minimal_research_contract=dict(
            no_threshold_selected=True,
            first_step='Expose separately ordinary-contact identity, event-specific incoming-move evidence, independently held same-line support, and any exact foreign LP attribution. Never infer independent support from the score currently being questioned.',
            candidate_scope='A separately reviewed strength-only experiment may test isolated rejection-tail credit lacking verified arrival or independent held support. Start by auditing each affected episode and its score provenance, not by banning origins or mirrors.',
            exclusions=['Do not mask foreign chop.','Do not alter raw origins, contact tolerance, mirror admission, LP ledgers or PN graph.','Do not use price/date labels as detector conditions.','Do not rewrite actual confirmed own PN/inflection into absence of reaction merely because the short arrival proxy fails.','Do not restore3.5% or substitute another numerical spacing rule.'],
            causal_requirements=['Source parent and event must already be known at the episode cutoff.','A later holding witness may justify current-cutoff classification only after its own close; do not backdate it.','Score protection must be independent of the same candidate episode.'],
            required_controls=['All10 exact author strength pairs remain distinct from existence.','90025 independent fresh retest and held support.','Apr6 raw existence remains; working negative is tested.','Apr5 and Dec1 working negatives preserved.','97963.2 genuine own inflection and historical zero-strength mirror.','117896.7 own PN with later confirmation.','125849.7 and59081.4 own-origin controls.','104203.9 permitted optional mirror and ordinary held-side support; no negative label invented.'],
            current_selection_success_claimed=False),
        code_evidence=[dict(path='author_90025_review_20261019/candidate/engine/level_selection.py',lines=[106,167],meaning='Current stopping context permits rejection_tail separately from arrival and clean_hold; the short arrival metric is engineering.'),dict(path='author_90025_review_20261019/candidate/engine/level_selection.py',lines=[364,371],meaning='Existing confirmed-inflection branch expressly protects the broader incoming/reversal proof from the three-bar shortcut.'),dict(path='author_90025_review_20261019/candidate/engine/level_evidence_strength.py',lines=[153,174],meaning='original_foundation_valid can arise from own_reactions; it is not automatically independent evidence. ConfirmedPN and mirror admission are separate routes.')],
        source_hashes=bindings,runtime_changed=False,candidate_changed=False,selection_replayed=False,full_PN_or_discovery_run=False,new_author_labels_created=False,numeric_rule_added=False,revoked_spacing_restored=False,research_promotion_allowed=False,production_promotion_allowed=False)
    (HERE/'kb_review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(dict(all_checks_passed=report['all_checks_passed'],checks=len(checks),failed=[k for k,v in checks.items() if not v],sha256=sha(HERE/'kb_review.json'))))

if __name__=='__main__':main()
