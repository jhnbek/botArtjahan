"""Bounded primary-source and code-contract review; no detector execution."""
import ast
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
T=OUT.parent.parent
BASE=T/'weak_68839_continuation_20261020'
HASHES={}


def bind(path):
    path=Path(path)
    if not path.is_absolute():path=ROOT/path
    HASHES[path.relative_to(ROOT).as_posix()]=hashlib.sha256(path.read_bytes()).hexdigest()
    return path


def read(path):
    return json.loads(bind(path).read_text(encoding='utf-8-sig'))


def passage(path,start,end,supports,limits):
    path=bind(path);lines=path.read_text(encoding='utf-8-sig').splitlines()
    return dict(path=path.relative_to(ROOT).as_posix(),start_line=start,end_line=end,
        exact_context='\n'.join(lines[start-1:end]),supports=supports,does_not_establish=limits)


def function(path,name,scope):
    path=bind(path);text=path.read_text(encoding='utf-8-sig')
    node=next(n for n in ast.parse(text).body if isinstance(n,ast.FunctionDef) and n.name==name)
    return dict(path=path.relative_to(ROOT).as_posix(),function=name,
        start_line=node.lineno,end_line=node.end_lineno,reviewed_contract=scope),text


def main():
    bind(Path(__file__))
    answer=read(OUT.parent/'author_reply.json')
    prefs=read(OUT.parent/'source_preferences_v28.json')
    quote=answer['verbatim'];annotation=answer['interpretation']
    prior=read(T/'post_PN_continuation_20261020/source_review.json')
    h1_rule=read(T/'automatic_reaction_context_20261008/author_general_chop_rule.json')
    index=read(T/'automatic_reaction_context_20261008/source_scope.json')
    market=read(T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')
    snap=read(BASE/'result/snapshot.json')
    lecture='knowledge/catalog/lectures/'
    primary=[
        passage(lecture+'01119c2a773e33bc22201b1b3aa9e35449d3ab56a43f49320281a6b1dd8785f6/source_unit-0001.md',141,163,
            'Lack of expected pullback after an upward PN move is a continuation premise in the surrounding context.',
            'The two-day/half-bar example does not establish a universal two-day timer, half-PN retracement cutoff or zero-red-bar requirement.'),
        passage(lecture+'13e08c14172fffa52f4a71dbbf49c1aee059a4b7a69a754834ded7958ee646ec/source_unit-0002.md',85,95,
            'No pullback after a strong/PN movement, a nearby retest and close near a boundary can support a breakout.',
            'This H1/M5 example is not a D1 strength formula and does not give every later wick independent strength.'),
        passage(lecture+'677c1629eb4471f7434e314e0bbc8251e05bf7e59cb7841b951c2b24efa75666/source_unit-0001.md',77,93,
            'No reaction to LP and nearby retest support probable breakout; once price closes beyond the line, the context is described as continuation.',
            'Probability is not a guaranteed break or permission to attribute all movement to a different nearby low.'),
        passage(lecture+'e7ef30787a3d4c3b13325935c8f114dd0cae9655fc3beb25b76403cc5d6ec399/source_unit-0003.md',223,265,
            'A return/test after no LP response and a close beyond the line may offer continuation through a later LP; the lecture distinguishes the larger context from the entry detail.',
            'The30-minute/M5/M1 execution example does not supply a new D1 timer, exact fill or automatic entry in this BTC review.'),
    ]
    for key in ('P_NO_REACTION','P_IMPORTANT_EXTREME','P_RETEST_DEPTH','P_CHOP_NOT_STRONG_RETEST'):
        entry=next(e for e in index['primary_evidence'] if e['id']==key)
        path=bind(entry['path'])
        if HASHES[entry['path']]!=entry['sha256']:raise ValueError('primary_source_hash_mismatch')
        start,end=entry['excerpts'][0]['lines']
        meaning={
            'P_NO_REACTION':'The expected strong movement opposite the failed breakout does not develop; price turns back toward the same boundary.',
            'P_IMPORTANT_EXTREME':'One structural version checks important prior extrema from which the last meaningful movement began, not an arbitrary current wick.',
            'P_RETEST_DEPTH':'The lecture gives a variant measuring retracement against a specified initial move; elapsed bars alone do not define a nearby retest.',
            'P_CHOP_NOT_STRONG_RETEST':'Repeated pressure/chopping near a line is distinct from a stronger retest after a meaningful departure.'}[key]
        primary.append(passage(path,start,end,meaning,
            'No independent algorithmic choice of impulse anchor or universal scalar gate is established by this new author reply. Existing numerical examples cannot be substituted for missing causal context.'))
    descriptions=[
        (BASE/'candidate/pn.py','paranormal_observation','Existing High-Low >=1.8 prior author ATR measurement. It classifies the closed PN bar, not subsequent no-pullback.'),
        (BASE/'candidate/engine/level_structure.py','level_events','Existing own-quote ordinary/LP/chop geometry, with known_index and shared prebar/piercing rules; no general no-response classifier.'),
        ('knowledge_bot/scenario_author_daily_geometry.py','analyze_prerequisites_with_author_atr','Closed-prefix D1/H1 LP geometry using prior author ATR and the existing0.03% rule. Same quote must remain explicit.'),
        ('knowledge_bot/scenario_lp_response_trace.py','trace_lp_response','Generic causal D1-LP to closed-H1 measurements: return-side loss, closes beyond line, touches, reclaims and excursion. No-response and nearby-retest stay unknown.'),
        ('knowledge_bot/scenario_lp_chop_context.py','observe_lp_chop_context','Generic D1/H1 closed-market observer. Return-side loss/chop does not prove no response or a nearby retest, nor grant entry.'),
        ('knowledge_bot/scenario_no_reaction_review.py','validate_no_reaction_review','Source-bound manually supervised D1-tie/near-close and first-two-H1 review validator. It is not the general D1 detector needed here.'),
        ('knowledge_bot/scenario_no_reaction_breakout.py','apply_reviewed_no_reaction_breakout','Requires that reviewed H1 context and separately observed crossing; its30h lifecycle is not a new D1 no-response timer.'),
        ('knowledge_bot/detector_prototype.py','detect_breakout_preconditions','No-LP-response is read from raw_config and retest timing from supplied bars_since_last_contact; these are not independent discovery of the qualitative family.'),
        (T/'breakout_strength_attribution_20261020/proposal/causal_breakout_observer.py','observe_next_close_cross','Read-only observation at an independently evidenced boundary with an existing close-near parameter. Does not discover or establish working quality of the boundary.'),
        (T/'breakout_strength_attribution_20261020/proposal/causal_breakout_observer.py','breakout_path_partition','Engineering close-path partition, contingent on the original independent-boundary and close-near contract. Keeps movement before the boundary and negative steps; avoids double deduction of previously excluded LP gain. Does not recompute episodes or select levels.')]
    evidence=[];code={}
    for path,name,scope in descriptions:
        item,text=function(path,name,scope);evidence.append(item);code[name]=text
    dates={'2026-09-18','2026-09-19','2026-09-20','2026-09-21'}
    chronology=[dict(date_UTC=b['open_time'][:10],global_index=i,
        observed_after_close_ms=b['open_time_ms']+86400000,
        closed_in_active_saved_snapshot=b['open_time_ms']+86400000<=snap['as_of_ms'])
        for i,b in enumerate(market['bars']) if b['open_time'][:10] in dates]
    reply_path=(OUT.parent/'author_reply.json').relative_to(ROOT).as_posix()
    reply_refs=[s for s in prefs['sources'].values() if s.get('path')==reply_path]
    checks=dict(
        exact_answer_rejects_independent_Sep20_working_level=annotation['reviewed_price']==80092.3
            and annotation['independent_working_level_rejected'] is True,
        author_explicit_PN18_LP19_no_response20_break21=all(x in quote.lower() for x in
            ('18 сентября','19 сентября','21 сентября','пн','лп','ближний ретест','81 787')),
        new_answer_does_not_supply_new_numeric_threshold=annotation['no_new_numeric_pullback_or_retest_threshold'] is True,
        v28_author_source_bound=bool(reply_refs) and all(s['sha256']==HASHES[reply_path] for s in reply_refs),
        four_named_daily_bars_closed=len(chronology)==4 and all(x['closed_in_active_saved_snapshot'] for x in chronology),
        LP_response_trace_is_measurement_not_classifier='measurement_only=True' in code['trace_lp_response']
            and 'no_reaction_confirmed=None, nearby_retest_confirmed=None' in code['trace_lp_response'],
        LP_trace_anchor_is_signal_D1_not_important_swing='source="signal_D1_only"' in code['trace_lp_response'],
        LP_chop_observer_keeps_unknown="no_reaction_classification='UNKNOWN', nearby_retest_classification='UNKNOWN'" in code['observe_lp_chop_context'],
        manual_no_response_validator_not_automatic='automatic_detector_implemented=False' in code['validate_no_reaction_review']
            and 'explicit_author_supervision' in code['validate_no_reaction_review'],
        manual_validator_H1_tie_not_general_D1='known + 2 * HOUR' in code['validate_no_reaction_review']
            and 'prior_close_near_level_confirmed' in code['validate_no_reaction_review'],
        prototype_no_response_is_input_flag='no_reaction_to_lp = bool(raw_config.get(' in code['detect_breakout_preconditions'],
        existing_boundary_observer_does_not_authorize_strength='"strength_change_authorized": False' in code['observe_next_close_cross'],
        old_H1_general_permission_not_rolled_back=h1_rule['status']=='confirmed_by_author'
            and h1_rule['confirmed_rule']['not_a_new_D1_vote'] is True,
        prior_postPN_qualitative_scope_kept=prior['recommended_precise_annotations']['general']['universal_no_pullback_size_or_duration'] is None,
        all_bound_sources_unchanged=all(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h for p,h in HASHES.items()))
    result=dict(schema='Sep20_breakout_attribution_primary_and_existing_observer_scope_v1',
        exact_author_reply=quote,scope=dict(source_and_code_contract_review_only=True,
            active_candidate=(BASE/'candidate').relative_to(ROOT).as_posix(),
            reviewed_files=list(HASHES),exhaustive_repository_review_claimed=False,
            PN_or_discovery_or_selector_execution=False,active_files_or_old_reports_modified=False),
        author_confirmed_context=dict(
            PN18=True,no_expected_pullback19_20=True,LP19=True,no_good_LP_response20=True,
            nearby_retest_through_LP=True,breakout_boundary81787=True,
            Sep21_growth_is_not_independent_strength_of_Sep20_low=True,
            Sep21_open_relatively_far=True,universal_far_open_veto=False,
            direct_raw_geometry_deletion_authorized=False,new_BSU_assigned=False),
        causal_chronology=chronology,
        causal_limits=[
            'The PN class is known only afterSep18close. Two observed post-PN days andSep20no-response context are not available beforeSep20close.',
            'The actualSep21breakout cannot be used to claim it was observed atSep20close. D1OHLC cannot identify an intrabar crossing timestamp or fill.',
            'The shared meaning of no pullback is qualitative, not zero red bars, monotone closes or a newly fixed two-day threshold.',
            'A canonical own-boundary LP and another line ordinary contact remain separate. This answer does not authorize a blanket foreign-LP strength veto.',
            'The named81787 is evaluation/source evidence. An automatic observer must receive an independently established causal boundary, not an injected author price.'
        ],primary_contexts=primary,existing_code_contracts=evidence,
        reusable_observer_finding=dict(
            generic_atomic_observers_exist=True,
            ready_general_D1_postPN_noresponse_nearretest_strength_detector_found=False,
            measurement_without_new_threshold_feasible=True,
            existing_H1_trace_requires_actual_contiguous_H1_not_synthesized_D1=True,
            no_response_and_near_retest_must_remain_unknown_without_independent_contract=True,
            source_bound_author_annotation_is_separate_from_automatic_detection=True,
            prior_H1_general_chop_rule_remains_valid_in_its_scope=True,
            obsolete_Oct8_source_report_permission_denial_not_reused=True),
        bounded_next_observation_contract=[
            'Bind a previously evidenced boundary and the original own-line LP event; retain the original quote, side, indices and known clocks.',
            'Use the existing prior-author-ATR PN observation and closed-prefix LP geometry. Measure subsequent return-side loss, whole-bar/close position, excursions and crossing; do not choose new thresholds.',
            'Keep no-pullback/no-response/near-retest author annotations separate from raw numeric observations. An important prior impulse extremum requires its own causal proof; the signal-D1extreme is not a substitute.',
            'Reuse existing closedH1 trace only with actualH1data. A D1-only trace may describe the four daily closes but cannot claim the reviewedH1family or timing.',
            'For strength attribution, a boundary-cross diagnostic is evidence for review, not automatic deletion of every lower-wick reaction. No selector consumer is added here.'
        ],narrow_short_pattern_hypothesis_scope=dict(
            status='source-compatible bounded engineering experiment; not a source-confirmed universal strength rule',
            proposed_long_pattern=[
                'A new low-origin i lies below an independently established, previously confirmed native inflection high boundary.',
                'An upward PN at i-2 uses the existing prior-author-ATR range definition; an own LP1 at that boundary at i-1 has a clear preceding bar.',
                'Bar i remains wholly below the boundary and closes at or above the PN close.',
                'The closed i+1 body crosses that same boundary upward.'
            ],
            source_supported_qualitative_context=[
                'Lack of the expected retracement after a PN move can support continuation.',
                'A failed breakout without the expected opposite response, followed by return and crossing of the same boundary, can support breakout/continuation.',
                'The new author reply assigns the later move to the prior boundary rather than independent strength of the new lower wick.'
            ],
            engineering_restrictions_not_new_author_rules=[
                'Exactly i-2/i-1/i/i+1 and fresh-origin-only scope.',
                'Requiring a native confirmed-inflection boundary rather than any independently established working boundary.',
                'Using close(i)>=close(PN) as a descriptive retained-result condition; it is not a universal no-pullback test.',
                'Requiring the intervening bar wholly below the boundary and a next-body cross rather than other source-compatible breakout sequences.',
                'The exact numerical subtraction of positive close-path gain above the boundary.'
            ],
            required_experiment_guards=[
                'Use the mirrored short/high case too; no price/date seed, manual blacklist or future-final-profile proof.',
                'The boundary foundation and its actual evidence clocks must be earlier than the PN/contact sequence. A later current confirmed profile must not backdate its foundation.',
                'Bind the original own LP1 to the same independent boundary, its one-bar participation, clear prebar and closed known-index; another line ordinary contact remains unchanged.',
                'The i+1 breakout becomes known only after i+1 closes. At a prefix ending on i, no post-breakout gain can be removed.',
                'Preserve original contacts, origin admission, roles, movement up to the boundary, same-bar wick displacement and negative path steps.',
                'After the qualifying breakout, partition the whole later positive continuation path and avoid double deduction of existing LP exclusions.',
                'Recompute episode candidates, best episode, origin evidence and native selection for all 598 saved profiles; do not replace a final score with one arithmetic subtraction.',
                'Keep exact accepted controls, including own-LP2 return at 81787 and Sep18 ordinary confirmation at 117896.7; report every changed line and all v28 failures.',
                'An empty or invalid pattern ledger must preserve every baseline profile, role, score and selection.'
            ],
            old_helper_contract='breakout_path_partition revalidates observe_next_close_cross including the existing close-near requirement. A distinct PN/LP-pattern experiment needs an explicit separate evidence contract; it must not force the old proximity parameter or claim close-near was observed.',
            geometry_and_parent_known_index_reproduction_performed_here=False,
            experiment_implementation_or_replay_performed_here=False,
            permission_for_universal_retest_veto=False,
            promotion_requires_independent_geometry_and_full_saved_profile_evaluation=True),numerical_source_scope=dict(
            existing_PN='High-Low >=1.8 prior author ATR',existing_piercing='0.03% price rule',
            new_no_pullback_duration_or_size=None,new_no_response_magnitude=None,new_near_retest_distance=None,
            primary30percent_and10bar_example='An explicitly anchored variant in the lecture; elapsed bars alone are insufficient. No automatic impulse anchor or universal new cutoff is inferred for this case.'),
        no_new_questions=True,no_manual_price_veto=True,no_foreign_LP_blanket_mask=True,
        promotion_allowed=False,checks=checks,all_checks_passed=all(checks.values()),source_hashes=HASHES)
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'review.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(all_checks_passed=result['all_checks_passed'],checks=len(checks),bindings=len(HASHES),
        failed=[k for k,v in checks.items() if not v])))
    if not result['all_checks_passed']:raise SystemExit(1)


if __name__=='__main__':main()
