"""Source-bound same-bar recovery/ordinary-confirmation comparison, read only.

This review supplies an observer contract, not a score consumer or price rule.
"""
import hashlib
import json
from pathlib import Path
import re
import sys

sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent
T=OUT.parent.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE=T/'native_breakout_attribution_20261021'
HASHES={}
DAY=86400000
sys.path.insert(0,str(ROOT))


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def bind(path,expected=None):
    path=Path(path)
    if not path.is_absolute():path=ROOT/path
    digest=sha(path)
    if expected and expected!=digest:raise ValueError('source_hash_mismatch:'+str(path))
    HASHES[path.relative_to(ROOT).as_posix()]=digest
    return path


def read(path):return json.loads(bind(path).read_text(encoding='utf-8-sig'))


def primary(key,lecture,unit,start,end,support,limit):
    p=bind(ROOT/'knowledge/catalog/lectures'/lecture/unit)
    lines=p.read_text(encoding='utf-8-sig').splitlines()
    return dict(id=key,path=p.relative_to(ROOT).as_posix(),start_line=start,end_line=end,
        exact_context='\n'.join(lines[start-1:end]),supports=support,does_not_establish=limit)


def main():
    bind(Path(__file__))
    from knowledge_bot.paranormal_scale import prior_author_atr_observation
    from knowledge_bot.scenario_author_piercing import classify_level_piercing
    for name in ('paranormal_scale.py','scenario_author_atr.py','scenario_author_piercing.py'):
        bind(ROOT/'knowledge_bot'/name)
    prefs=read(T/'sept20_breakout_attribution_20261021/source_preferences_v28.json')
    snapshot=read(BASE/'result/snapshot.json')
    market=read(T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')
    bars=[b for b in market['bars'] if b['open_time_ms']+DAY<=snapshot['as_of_ms']]
    audit={a['price']:a for a in snapshot['selection_audit']}
    raw=read(BASE/'result/preselection.json')
    december=read(T/'december_reaction_resume_20261020/geometry/review.json')
    author={}
    for key,path in (
        ('Apr6',T/'author_local_strength_20261019/author_reply.json'),
        ('Apr20',T/'breakout_strength_attribution_20261020/author_reply.json'),
        ('Dec1',T/'confirmed_limit_strength_20261019/author_reply.json'),
        ('Sep18',T/'foreign_contact_scope_20261014/author_instruction.json')):
        data=read(path)
        author[key]=dict(path=path.relative_to(ROOT).as_posix(),exact_reply=data.get('verbatim',data.get('exact_user_answer')))
        expected=december['source_hashes'].get(path.relative_to(ROOT).as_posix())
        if expected:bind(path,expected)
    context=read(T/'own_stop_selection_20261014/foreign_LP_question_context.json')
    author['Sep18']['exact_question']=context['question']
    primary_contexts=[
        primary('HISTORICAL_FOUNDATION_AND_OWN_RETURN',
            '06ca3887841f9e2265955874739ec0eb31b333e5984d93298a019b65f5fba6ce','source_unit-0001.md',455,549,
            'The origin is the historical event on the left. A later return/reclaim confirms that existing boundary; accumulation and a close near the established boundary explain the subsequent movement context.',
            'A PN tag alone is not the causal explanation; a new wick on the right is not automatically a new strong origin. This does not assign exclusive ownership when a distinct established line is also touched.'),
        primary('TYPE_SPECIFIC_CONFIRMATION',
            '21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290','source_unit-0001.md',35,155,
            'Close mirror quotes strengthen a mirror; precise, repeated, temporally denser same-price contacts strengthen a limit. Additional contacts can strengthen an existing line of any type. D1 chopping and evidence on H1/H4 are distinct scopes.',
            'No universal touch count, age cutoff, score coefficient, mirror weakness or PN-only eligibility follows. Lower-timeframe evidence must actually exist; it cannot be synthesized from D1.'),
        primary('UNDERREACH_AND_RECOVERY',
            '21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290','source_unit-0001.md',491,609,
            'Underreach followed by turn can confirm an established level. Recovery after false breakout is described relative to that same existing line. An independent stop and trading at the line are strengthening observations, separate from the next direction alone.',
            'The older general LP-positive explanation is not permission to give every LP bar native positive strength or erase a different line ordinary confirmation. Accumulation/strength is not identical to immediate entry eligibility.'),
        primary('CHANNEL_QUALITY_COMPARISON',
            '21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290','source_unit-0001.md',611,681,
            'For a wide accumulation, select boundaries with clearer and more repeated contacts; clean repeated containment is preferable to poorly defined boundaries and repeated crossing. Later extra contact can make a former LP tail an admissible origin.',
            'This is a comparative boundary-quality description, not a new price-distance floor or instruction to delete every local line. An admission exception does not automatically establish working strength.'),
        primary('CHOP_EXISTENCE_AND_RECONFIRMATION',
            '83a8e3f4243c508cee12c083f8a7aa508c4d4938b520b97991a9b745f3cd9a37','source_unit-0003.md',209,333,
            'Repeated crossings affect immediate tradeability; after separation a new return may reconfirm. An ordinary underreach can confirm. Chopping does not mean the historical level ceases to exist, and real lower-timeframe evidence may clarify it.',
            'No lifetime chop veto or strength-counter penalty formula follows. A single detached bar is not an automatic label that every later movement belongs to the line.'),
        primary('PRIOR_STOP_AND_REPEATED_BOUNDARY_DEFENCE',
            'c0d8de62af517b2eb54558fe18bce39b8a26e2f1e363eefa0ae10f5b28b3e7f0','source_unit-0001.md',123,163,
            'A boundary that previously stopped meaningful movement and repeatedly prevented escape can support a larger subsequent breakout; weak local lines can still be drawn between major boundaries.',
            'The existence of an inner line is not an error. No fixed minimum separation or quantitative priority formula is supplied.'),
        primary('LP_REACTION_EXPLANATION',
            '86d7d1424431851a9554d4ab731f287d9e708c3a8149943e8312192f55cbb1b8','source_unit-0001.md',247,337,
            'Return through an existing line can trigger reaction through trapped participants; movement can follow the recovery itself. This explains why a low/high at the end of the wick is not automatically the unique cause.',
            'The participant explanation is qualitative, not observed order-flow proof or a numerical path-allocation equation. Relative tail-length wording is not a newly authorized cutoff.'),
        primary('BREAKOUT_PREMISES_NEED_THEIR_OWN_CONTEXT',
            '13e08c14172fffa52f4a71dbbf49c1aee059a4b7a69a754834ded7958ee646ec','source_unit-0002.md',447,515,
            'The worked case combines accumulation, a PN boundary, pressure, nearby retest and close near the boundary. Local H1 movement is distinguished from a larger D1 accumulation move.',
            'Close-near alone does not establish exclusive ownership or a D1 working-strength rule. Do not import H1 entry logic into a daily score without independent scope.'),
        primary('MANY_CONFIRMATIONS_FOR_WEAK_INTERNAL_LEVEL',
            '325c122a375e2d6e0ea48136d260d27ecad919260aa0343ae033b04d0f7f7b1a','source_unit-0002.md',67,131,
            'A wick can define a weak local line; internal-PN levels need additional confirming behaviour and good closing context to be useful in the illustrated setup.',
            'The internal-PN condition is required for that example; it is not established for every Apr6/Dec1 line and cannot be generalized into a universal confirmation-count rule.')]
    source=bind(BASE/'candidate/engine/detector_prototype.py').read_text(encoding='utf-8')
    proximity=float(re.search(r'^BREAKOUT_CLOSE_NEAR_LEVEL_ATR = ([0-9.]+)',source,re.M)[1])
    comparisons=[]
    # Named pairs are evaluation controls; this script is not a level detector.
    for date,own,other,kind in (('2025-12-01',83774.3,85211.1,'L'),('2025-09-18',117896.7,117374.5,'H')):
        i=next(j for j,b in enumerate(bars) if b['open_time'].startswith(date))
        b=bars[i];sign=1 if kind=='L' else -1
        atr=prior_author_atr_observation(bars,i,interval_ms=DAY)['value']
        extreme=b['low' if kind=='L' else 'high']
        own_piercing=classify_level_piercing(own,extreme,'short' if kind=='L' else 'long')
        foreign_piercing=classify_level_piercing(other,extreme,'short' if kind=='L' else 'long')
        preclear=bars[i-1]['low']>other if kind=='L' else bars[i-1]['high']<other
        own_record=audit[own]
        ordinary=next(e for r in raw if r['price']==own for e in r['structure']['events']
            if e['index']+152==i and e['kind']==kind)
        comparisons.append(dict(date=date,global_index=i,own_price=own,other_price=other,kind=kind,
            OHLC={k:b[k] for k in ('open','high','low','close')},prior_author_ATR=atr,
            known_after_close_ms=b['open_time_ms']+DAY,
            own_contact_role=ordinary['role'],own_contact_confirms=ordinary['confirms_level'],
            own_contact_known_index=ordinary['known_index']+152,
            own_piercing_status=own_piercing['status'],foreign_piercing_status=foreign_piercing['status'],
            foreign_prebar_clear=preclear,foreign_open_and_close_held=all(sign*(b[k]-other)>0 for k in ('open','close')),
            body_opposes_ordinary_departure=sign*(b['close']-b['open'])<0,
            close_to_other_ATR=abs(b['close']-other)/atr,close_to_own_ATR=abs(b['close']-own)/atr,
            other_within_existing_proximity=abs(b['close']-other)/atr<=proximity,
            original_foundation_valid_at_current_cutoff=own_record['origin_evidence']['original_foundation_valid'],
            own_PN_proof_known_index=own_record['origin_evidence']['PN_route_known_index'],
            own_mirror_known_index=(own_record['origin_evidence'].get('own_mirror_witness') or {}).get('known_index'),
            own_held_basis_at_current_cutoff=own_record.get('independent_held_limit_basis'),
            exclusive_foreign_ownership_inferred=False))
    dec,sep=comparisons
    hold=audit[85211.1]['independent_held_limit_basis']
    confirmed=[
        'A historical foundation and a later strengthening event are distinct. A tail is not automatically the foundation of the move that follows.',
        'Additional ordinary contact at an already established own line can remain valid even when the same bar is a false breakout of a different line; the direct Sep18 answer resolves this exact conflict.',
        'Repeated clear own-side holding and a clearly defended channel boundary provide positive quality evidence. Contact count, precision and spacing matter in context, with no new universal numeric rule here.',
        'Close near another independently established boundary can support a breakout explanation, as directly stated for Apr20. Proximity is a contextual premise and does not by itself assign exclusive movement ownership.',
        'A level may exist while remaining weak or unsuitable for the working set. Chopping/LP entry restrictions do not erase that existence.'
    ]
    checks=dict(
        current598_closed701=len(audit)==598 and len(bars)==701,
        four_direct_answers_bound=len(author)==4 and all(x['exact_reply'] for x in author.values()),
        source_Sep18_explicitly_accepts_underreach='усилил' in author['Sep18']['exact_reply'] and 'не добил' in author['Sep18']['exact_reply'],
        source_Dec1_one_strong_move_not_always_sufficient='одного сильного движения одним баром не всегда достаточно' in author['Dec1']['exact_reply'],
        source_Apr6_exists_weak_local='действительно уровень' in author['Apr6']['exact_reply'] and 'локальный' in author['Apr6']['exact_reply'],
        source_Apr20_names_upper_close_attribution='85 211' in author['Apr20']['exact_reply'] and 'закрытия' in author['Apr20']['exact_reply'],
        both_same_bar_recoveries_have_ordinary_own_confirmation=all(c['own_contact_confirms'] and c['foreign_piercing_status']=='breakout'
            and c['foreign_prebar_clear'] and c['foreign_open_and_close_held'] for c in comparisons),
        both_pass_existing_close_near_despite_opposite_author_outcome=all(c['other_within_existing_proximity'] for c in comparisons),
        accepted_control_even_closer_to_foreign_boundary=sep['close_to_other_ATR']<dec['close_to_other_ATR'],
        body_direction_alone_also_cannot_separate=all(c['body_opposes_ordinary_departure'] for c in comparisons),
        Sep18_own_PN_proof_known_before_contact=sep['own_PN_proof_known_index']==291<sep['global_index'],
        Dec1_own_mirror_only_is_not_absence_of_foundation=dec['own_mirror_known_index']==180<dec['global_index']
            and dec['original_foundation_valid_at_current_cutoff'] is False and dec['own_PN_proof_known_index'] is None
            and dec['own_held_basis_at_current_cutoff'] is None,
        current85211_hold_not_available_Dec1=hold['known_index']==421>dec['global_index'],
        existing_numeric_threshold_not_new_author_rule=proximity==.5,
        all_source_hashes_match=all(sha(ROOT/p)==h for p,h in HASHES.items()))
    result=dict(schema='same_bar_recovery_primary_scope_and_positive_control_v1',
        scope=dict(source_review_and_two_geometry_controls=True,active_baseline=BASE.relative_to(ROOT).as_posix(),
            preferences='v28',primary_passages=len(primary_contexts),no_selector_or_PN_replay=True,
            no_active_code_or_old_artifact_changes=True,no_new_labels=True,
            broad_repository_exhaustiveness_claimed=False,fresh_prefix_quality_agent_not_duplicated=True),
        direct_author_sources=author,primary_contexts=primary_contexts,
        confirmed_source_contracts=confirmed,
        geometry_negative_control=dict(existing_close_near_ATR=proximity,comparisons=comparisons,
            conclusion='Same-bar foreign LP recovery + proximity + clear prebar + body direction cannot separate Dec1 from author-accepted Sep18. These observations may coexist with valid ordinary confirmation of the own line.',
            exclusion_rule_authorized=False),
        structural_difference=dict(
            Sep18=dict(own_type='independently confirmed PN foundation',known_index=291,contact_index=331,
                evidence_type='saved causal own-PN proof, not final original_foundation_valid'),
            Dec1=dict(own_type='admissible ordinary mirror',known_index=180,contact_index=405,
                independent_stop_held_PN_or_inflection_not_established_by_saved_fields=True,
                not_a_proof_all_mirrors_are_weak=True),
            use='Suitable for a diagnostic two-certificate comparison. Strong own proof is a reason to refuse exclusive foreign attribution; absence of a saved proof is not an author-negative or permission to erase the contact.',
            saved_PN_certificate_scope='Existing causal retained-PN-subset proof; this review does not rerun the full historical graph or establish earliest full-engine working availability.',
            actual_historical_working_selection_or_earliest_discovery_established=False,
            PN_only_protection_rule_authorized=False,
            accepted_mirror_inflection_and_held_foundations_must_remain_possible=True),
        channel_and_hold_scope=dict(
            author_current_comparison='Author prefers85211 because it clearly bounds the Nov24-to-year-end channel and is confirmed by Nov24/Dec16/Dec17.',
            current_native_held_proof=hold,current_held_proof_known_after_close_ms=bars[hold['known_index']]['open_time_ms']+DAY,
            not_a_Dec1_prior_certificate=True,
            source_supports_current_cutoff_comparative_quality=True,
            source_does_not_authorize_backdating_or_widening_neighbor_distance=True,
            earlier_geometric_mirror_is_separate_from_completed_held_quality=True),
        possible_bounded_mechanism=dict(
            name='two independent foundation certificates plus typed recovery observation',
            outputs_only=['own ordinary contact and its actual known clock','foreign own-line LP/reclaim with clear prebar and actual known clock',
                'own precontact foundation certificate','foreign precontact foundation certificate',
                'current-cutoff holding/channel evidence separately timestamped','ambiguous/competing-quality/refusal status',
                'diagnostic same-bar versus later positive-path partition'],
            suggested_refusals=[
                'Foreign boundary quality is missing, unclocked, dependent on the disputed contact or completed later.',
                'The own line already has an independently qualified precontact foundation; exclusive movement ownership is not established.',
                'Both lines are independently qualified: preserve both role observations and return a conflict rather than silently selecting the nearer line.',
                'Neither line has sufficiently established causal quality: keep ownership unresolved rather than treating missing proof as zero strength.',
                'LP provenance or required separated prebar is absent; same-bar range overlap alone is insufficient.'
            ],
            conditional_experiment_only='A candidate attribution consumer may be examined only when a separately validated, earlier foreign quality certificate exists and the own line has merely admissible geometry with no independently established quality. This is an engineering scope proposal, not a source-derived universal veto.',
            mandatory_controls=['Accepted Sep18/117896 ordinary confirmation with foreignLP117374.5',
                'Apr20 close-near breakout kept distinct from Dec1 same-bar recovery',
                'Future Dec17 held proof cannot decide Dec1 ownership',
                'Known strong ordinary mirror/held/inflection controls cannot be excluded merely for lacking ownPN',
                'H/L reflection and old LP/LP2 roles preserved',
                'Empty/missing/ambiguous certificates produce no change'],
            strength_change_authorized=False,entry_authorized=False,manual_quote_or_date_detector_inputs=False),
        missing_for_score_consumer=[
            'A source-compatible operational comparison of the two independent boundary qualities; a native strong tag alone has not been shown sufficient.',
            'Fresh closed-prefix quality for the proposed foreign line, without borrowing future ordinary/held witnesses or current exclusions.',
            'A reason for exclusive movement attribution that survives the accepted Sep18 control; closeness to the foreign line has failed that test.',
            'A justified allocation of same-bar recovery versus subsequent expansion. D1 OHLC bounds movement but does not reveal intrabar order or causal order flow.',
            'A complete saved-profile native replay and combined author evaluation before any later promotion.'
        ],
        no_repeat_author_questions=True,no_new_numeric_rule=True,no_foreign_LP_blanket_mask=True,
        findings_do_not_assert_no_future_solution=True,checks=checks,all_checks_passed=all(checks.values()),
        source_hashes=HASHES,research_consumer_promotion_allowed=False,production_allowed=False)
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'review.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(all_checks_passed=result['all_checks_passed'],checks=len(checks),bindings=len(HASHES),
        failed=[k for k,v in checks.items() if not v],primary_passages=len(primary_contexts))))
    assert result['all_checks_passed']


if __name__=='__main__':main()
