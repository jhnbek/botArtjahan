"""Source-bound interpretation of the frozen, nonmutating reaction proposal."""
import hashlib
import json
from pathlib import Path
from analyze import T,ROOT,OUT,BASE
HASHES={}
def bind(p):HASHES[p.relative_to(ROOT).as_posix()]=hashlib.sha256(p.read_bytes()).hexdigest();return p
def read(p):return json.loads(bind(p).read_text(encoding='utf-8-sig'))
def passage(rel,line):
    p=ROOT/rel;lines=bind(p).read_text(encoding='utf-8-sig').splitlines()
    return dict(path=rel,line=line,quote=lines[line-1],source_kind='primary_lecture_transcript')
def main():
    diag=read(OUT/'diagnostic.json');guards=read(OUT/'guard_report.json')
    reply=read(T/'author_62810_accumulation_20261026/author_reply.json')
    holding=read(T/'separated_holding_rule_20261022/author_reply.json')
    local=read(T/'local_level_revision_20261020/author_reply.json')
    v34=read(T/'author_62810_accumulation_20261026/source_preferences_v34.json')
    journal_path=ROOT/'_knowledge_base/user_level_feedback.jsonl'
    journal=[json.loads(x) for x in bind(journal_path).read_text(encoding='utf-8-sig').splitlines() if x.strip()]
    labels=[]
    for line in [128,157,161,219,221,226]:
        r=journal[line-1]
        labels.append(dict(source=journal_path.relative_to(ROOT).as_posix(),line=line,
            **{k:r.get(k) for k in ['recorded_at','price','action','label','scope','note','comment','reason_labels']}))
    accepted94000=v34['sources']['user_corrections_20260924_levels_11']
    actual94000=read(ROOT/accepted94000['path'])['levels'][11]
    units=[
        passage('knowledge/catalog/lectures/70ed711006c5d8f5a994be9450227b5e47ba37417760d0a24e7be5c841b35777/source_unit-0001.md',33),
        passage('knowledge/catalog/lectures/70ed711006c5d8f5a994be9450227b5e47ba37417760d0a24e7be5c841b35777/source_unit-0001.md',137),
        passage('knowledge/catalog/lectures/91023573885f6470247ccfa8d501a1e1064dccc1178729010ac395b5d2e2108b/source_unit-0002.md',649),
        passage('knowledge/catalog/lectures/91023573885f6470247ccfa8d501a1e1064dccc1178729010ac395b5d2e2108b/source_unit-0002.md',677),
        passage('knowledge/catalog/lectures/91023573885f6470247ccfa8d501a1e1064dccc1178729010ac395b5d2e2108b/source_unit-0002.md',697)]
    old=read(T/'reaction_phase_reset_20261026/independent_review/review.json')
    source_ok=all((ROOT/p).exists() and hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h for r in [diag,guards] for p,h in r['source_hashes'].items())
    rows={x['price']:x for x in diag['examples'] if x['fixture']=='active_native_profile'}
    checks=dict(diagnostic6_checks_pass=diag['all_checks_passed'],all32_guards_pass=guards['all_checks_passed'] and len(guards['checks'])==32,
        all_bound_diagnostic_sources_current=source_ok,all31_active_fixtures_exact=sum(x['fixture']=='active_native_profile' for x in diag['examples'])==31 and all(x['before']==x['after'] for x in rows.values()),
        three_weak_and_three_accepted_controls_unchanged=all(rows[p]['before']==rows[p]['after'] for p in [64250,65666,67679,65770,94000,100688]),
        author_answer62810_already_resolved=reply['interpretation']['working_strong_set_selection_label']==0 and reply['interpretation']['specific_episode_reset_implementation_author_confirmed'] is False,
        continuous_holding_requirement_remains_revoked=holding['interpretation']['continuous_holding_requirement_revoked'] is True,
        accepted94000_primary_summary_exact=actual94000==accepted94000['record'],
        rejected_general_chop_cap_not_reintroduced=old['all_checks_passed'] is False)
    for p in [OUT/'termination_proposal.py',OUT/'analyze.py',OUT/'verify_proposal.py',Path(__file__),
              BASE/'candidate/engine/level_selection.py',BASE/'candidate/engine/level_evidence_strength.py',
              BASE/'candidate/engine/fresh_retest_context.py',BASE/'candidate/engine/reaction_credit_context.py',
              BASE/'candidate/engine/independent_limit_clock.py',BASE/'candidate/engine/level_structure.py',
              BASE/'result/snapshot.json',BASE/'result/preselection.json',
              T/'level_chop_context_20261014/chop_context.py']:
        bind(p)
    result=dict(schema='independent_closed_reaction_termination_source_review_v1',all_checks_passed=all(checks.values()),checks=checks,source_hashes=HASHES,
        conclusion='A narrow temporal consumer bug is reproducible in the scoped recovered 62810 fixture: a previously closed repeated-entry termination disappears when the second own single-LP becomes chop. It is distinct from general accumulation quality and does not justify a cutoff at every chop.',
        exact_causal_trace=[
            'Aug13 Low62810.5 is an ordinary contact only in the already reviewed scoped restoration fixture; active BASE keeps the foreign LP63232.7 mask and has no credited Aug13 episode.',
            'By Aug14 close, the old Aug13 scan encounters its first own single-LP. By Aug16 close, its second own single-LP is closed. Existing seen_patterns>1 stops this non-clean-hold scan.',
            'At Aug17 close, Aug16 and Aug17 become own chop events with entry_context_only=false. The old consumer rebuilds forbidden/patterns from the current role list, forgets Aug16 as a prior terminal witness, and can later credit Aug19–21 to Aug13.',
            'The proposal proves the previous Aug16 single-LP from the native proper-side open/close, author piercing, and separated-prebar conditions. These are checked against actual native closed-prefix classification, not inferred from later growth.',
            'A prior current entry pattern must already have been known and encountered by that historical LP close. Two erased historical roles alone, a future LP2 return, or a later current LP cannot manufacture a historical termination.'
        ],
        one_proposed_change=dict(module='termination_proposal.py',scope='Preserve the existing repeated-entry termination for this same old contact.',
            native_event_role_change=False,ordinary_contact_mask_change=False,positive_displacement_or_path_change=False,
            new_threshold=False,permanent_post_chop_ban=False,universal_continuous_holding_requirement=False,
            ordinary_departures_seam='Build separate witnesses from role_events (default events); supply known clocks parallel to existing patterns. At top of physical scan, break only when prior_entry_termination_at returns a closed simultaneous witness.',
            origin_evidence_seam='Pass role_events=profile[events] into own_reactions while retaining own+entry_only as the ordinary event input.',
            fresh_retest_seam='Pass full role_events in fresh_retest_context.prior_original_foundations as well, or its own-origin recovery path can bypass the guard.',
            completed_reaction_rule='Preserve best already found before the termination. reaction_end_index stays physical; delayed availability known_index remains separate. 59081 actual591→601 with available610 is unchanged.',
            known_clock_rule='Historical LP close and current LP→chop reclassification close are separate fields. A later audit cannot be backdated to the historical physical endpoint.'),
        roles_of_existing_consumers=dict(
            stopping_contexts='Classifies the stop at the contact and its independent clean-hold proof; it should not be cleared globally to control later reaction credit.',
            reaction_credit_context='Excludes a contact already belonging to an earlier body-cross continuation chain. It cannot partition the new Aug19 boundary breakout six days after the Aug13 contact.',
            ordinary_departures='Has a repeated-entry termination rule whose current pattern inventory loses the former own LP after role reclassification. The proposal preserves only a previously provable terminal decision.',
            origin_evidence='Recomputes origin reaction from a narrowed event list; separate full role context is necessary to prevent a bypass without adding ordinary contacts.'),
        validation=dict(active_native_fixtures=31,scoped_restoration_fixtures=1,closed_62810_prefixes=9,native_closed_prefix_proof_matches=41,guard_checks=32,
            active_native_reactions_changed=0,scoped62810_before_ATR=13.92057703363033,scoped62810_after=[],
            full687_selector_or_PN_rerun_performed_by_this_review=False,full_selection_promotion_proven=False,
            broad_mask_variant_rejected='Including historical LPs in positive displacement/path masking changed94000/93985.8/94070.7 and115583/115749. The final proposal does not do this.'),
        per_case_scope=[dict(price=p,decision=rows[p]['current_decision'],reasons=rows[p].get('reasons'),episodes_unchanged=rows[p]['before']==rows[p]['after'],
            interpretation=('Current weak quality is not equivalent to zero every historical reaction; this proposal does not solve general channel-local foundation quality.' if p in [64250,65666,67679] else
                            'Accepted/current retained control is preserved;100688 is permitted local retention, not a mandatory major-level label.')) for p in [64250,65666,67679,65770,94000,100688]],
        author_sources=dict(answer62810=reply,revoked_holding_rule=holding,local100688=local,exact_journal_records=labels,
            source94000=dict(path=accepted94000['path'],json_pointer='/levels/11',record=actual94000,not_original_verbatim_chat=True)),
        primary_passages=units,
        interpretation_limits=[
            'The author supplied qualitative accumulation/strength guidance, not this exact repeated-pattern or historical-state algorithm. Existing native working reaction thresholds and clean-hold exceptions remain engineering assumptions.',
            'KB explicitly distinguishes repeated sweeps/chop from a two-bar false breakout. Historical LP evidence is retained solely as evidence that this old scan already stopped; it does not relabel current chop as LP or an ordinary confirmation.',
            'KB permits later reconsideration/strength after chop. Fresh ordinary contacts remain independent, and a historical level may persist or become stronger later.',
            'This diagnostic does not allocate the whole Aug17–21 growth to62240 or65770, claim a trade outcome, infer a new author label, or impose a numerical accumulation penalty.',
            'No new author question is required for62810. Its weakness and accumulation interval are explicitly answered. General quality remains a separate research task.',
            'A complete current replay and all v34 constraints are required before research activation; episode-only agreement is not a claim about working selection.'
        ],candidate_or_runtime_modified_by_this_reviewer=False,activation_recommendation='Proceed only to isolated full validation of the final narrow proposal; no promotion from this diagnostic alone.')
    (OUT/'review.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(all_checks_passed=result['all_checks_passed'],checks=len(checks),bindings=len(HASHES),sha256=hashlib.sha256((OUT/'review.json').read_bytes()).hexdigest()),ensure_ascii=False))
if __name__=='__main__':main()
