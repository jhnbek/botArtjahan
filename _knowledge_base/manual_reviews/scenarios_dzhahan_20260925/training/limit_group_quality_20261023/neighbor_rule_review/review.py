"""Bounded source/implementation inventory. No selector, model or state writes."""
from pathlib import Path
import hashlib
import json

ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'knowledge/catalog/lectures').is_dir())
T = '_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training/'
OUT = Path(__file__).resolve().parent
SOURCES = {
    'qualitative': T+'author_97963_roles_20261015/author_neighbor_reaffirmation.json',
    'introduction': T+'author_97963_roles_20261015/README.md',
    'saved_primary_contexts': T+'author_97963_roles_20261015/neighbor_analysis/primary_contexts.json',
    'percent_instruction': T+'btc_min_spacing_20261019/author_instruction.json',
    'revocation': T+'revoke_btc_spacing_20261020/revocation.json',
    'revocation_writer': T+'revoke_btc_spacing_20261020/apply_revocation.py',
    'preferences': T+'author_mar2_noise_20261023/source_preferences_v32.json',
    'current_filter': T+'foundation_roles_resume_20261023/candidate_clock/engine/neighbor_spacing.py',
    'current_selector': T+'foundation_roles_resume_20261023/candidate_clock/engine/level_selection.py',
    'original_filter': T+'author_97963_roles_20261015/candidate/engine/neighbor_spacing.py',
    'trade_room_primary': 'knowledge/catalog/lectures/012cef9f72cc8aa7b7279d8feafdee46645fda1f0b752fbde79a742651fc0920/source_unit-0001.md',
    'strength_primary': 'knowledge/catalog/lectures/0b41c9393e8bcccdc1a5964229472cab3c40de2c835ed8b41dda402de9d48f7b/source_unit-0001.md',
    'old_case': '_knowledge_base/manual_reviews/channel_review_20260922/review.json',
    'case_audit': T+'foundation_roles_resume_20261023/limit_source_review/59081.json',
}

def main():
    texts = {k:(ROOT/v).read_text(encoding='utf-8') for k,v in SOURCES.items()}
    data = {k:json.loads(v) for k,v in texts.items() if SOURCES[k].endswith('.json')}
    rev = data['revocation']
    refs = []
    for key, first, last in [('trade_room_primary',377,469), ('strength_primary',473,503)]:
        refs.append(dict(path=SOURCES[key], first_line=first, last_line=last,
                         text='\n'.join(texts[key].splitlines()[first-1:last])))
    checks = {
        'exact_revocation_quote_preserved': rev['verbatim']=='убери правило с минимальным атр где было движение 3.5% и т.д.',
        'v32_preserves_same_revocation_object': rev in data['preferences']['revoked_author_rules'],
        'qualitative_instruction_has_no_numeric_cutoff': data['qualitative']['new_global_numeric_distance'] is None,
        'qualitative_instruction_predates_revocation': data['qualitative']['recorded_utc'].startswith('2026-10-15'),
        'original_one_ATR_filter_preexists_3_5_stage': 'proximity_ATR=1.0' in texts['original_filter'],
        'current_filter_bytes_equal_original_one_ATR_filter': texts['current_filter']==texts['original_filter'],
        'current_filter_explicit_engineering_not_universal_author_rule': 'universal_author_numeric_rule=False' in texts['current_filter'] and 'engineering_hypothesis' in texts['current_filter'],
        'current_filter_is_strictly_weaker_only': "records[old.price]['strength_score'] > score" in texts['current_filter'],
        'current_filter_uses_absolute_one_current_ATR': 'abs(old.price-lv.price) < current_atr' in texts['current_filter'],
        'current_selector_calls_filter': 'selected=prune_nearby_selected_levels(bars,selected,records,atrs[-1] if atrs else None)' in texts['current_selector'],
        'narrow_revocation_scope_written_by_assistant_script': rev['scope'] in texts['revocation_writer'],
        'revocation_preserves_qualitative_not_numeric_instruction': rev['earlier_qualitative_stronger_neighbor_rule_preserved'] is True and rev['fixed_ATR_multiple'] is None,
        'primary_context_hashes_still_match': all(hashlib.sha256((ROOT/s['path']).read_bytes()).hexdigest()==s['sha256'] for s in data['saved_primary_contexts']['primary_sources'] if s['path'] in [SOURCES['trade_room_primary'],SOURCES['strength_primary']]),
        '59081_saved_case_explicitly_keeps_visible_weaker_limit': data['case_audit']['exact_author_sources']['channel_case']['keep_visible'] is True and data['case_audit']['exact_author_sources']['channel_case']['decision']=='keep_as_weaker_confirmed_level' and 'keep_as_weaker_confirmed_level' in texts['old_case'],
    }
    report = {
        'schema':'bounded_neighbor_one_ATR_revocation_source_audit_v1',
        'scope':'Read-only source and code inspection; no selector/discovery replay, no candidate/state/label changes. Partial historical coverage limited to the listed sources.',
        'conclusion':{
            'one_ATR_introduced_after_revocation':False,
            'one_ATR_origin':'October15 engineering transfer of direction-dependent trade room into monotone final working selection; predates October19 3.5% rule and October20 revocation.',
            'universal_one_ATR_author_requirement_established':False,
            'explicit_post_revocation_author_reapproval_of_one_ATR_found':False,
            'exact_revocation_unambiguously_names_legacy_one_ATR_filter':False,
            'scope_uncertainty':'Exact author wording mentions a minimum ATR and 3.5%, etc. The saved restriction to the 3.5% experiment/its ATR conversions is assistant-authored interpretation, not a later author approval of the older one-ATR filter.',
            'qualitative_stronger_neighbor_instruction':'Explicitly supported; no universal numerical separation follows from that instruction alone.',
            'decision_pending_author_clarification':True,
            'filter_changed':False,
        },
        'exact_author_sources':{
            'qualitative':{'path':SOURCES['qualitative'],'json_pointer':'/exact_user_text','quote':data['qualitative']['exact_user_text']},
            'revocation':{'path':SOURCES['revocation'],'json_pointer':'/verbatim','quote':rev['verbatim']},
            'assistant_narrowing':{'path':SOURCES['revocation_writer'],'first_line':43,'last_line':53,'interpretation':rev['scope'],'is_author_quote':False},
        },
        'primary_contexts':refs,
        'primary_scope':'012cef lines377–469 treats both nearby levels as existing and chooses the directionally outer level for trading room: upper for long, lower for short. 0b41 lines473–503 compares stronger confirmed PN versus local level but also says the local level exists and can be traded. Neither passage dictates automatic removal of the lower-scored member of every pair under one current ATR.',
        'current_code':{'filter':{'path':SOURCES['current_filter'],'lines':[3,15,42,43,54,55,61,63,70]},'call':{'path':SOURCES['current_selector'],'line':597},'semantics':'Final monotone subset; only strictly lower score can lose under one prior closed D1 ATR. Equality/ties retained; does not remove raw existence. It is a selection policy, not just a trade-room annotation.'},
        '59081_context':{
            'source':SOURCES['old_case'],'source_case':'case_03',
            'saved_case':data['case_audit']['exact_author_sources']['channel_case'],
            'gap_to_58042_price':round(59081.4-58042.6,10),
            'implication':'Keeping a useful weaker visible line versus removing it under a numerical neighbor filter is a policy-scope conflict. Relative58042>59081 ranking does not itself assert deletion. Do not ask again whether59081 exists/is useful.',
            'current_baseline_vs_new_quality_trial':'Baseline channel refusal and possible subsequent neighbor refusal are separate. This audit does not rerun either selector or claim the filter already is the baseline rejection reason.',
        },
        'clarification':{'status':'sent_by_parent_this_turn_pending','scope':'Does the author cancellation also cover the older automatic one-ATR selection filter, or should that older filter remain?','repeat_bar_acceptance_question':False,'no_answer_in_this_report':True},
        'limitations':['No exhaustive later-conversation search; current v32 plus explicitly listed exact instructions inspected.','No runtime/selection result changed; no claim that removing the filter is already authorized by an unambiguous legacy-filter-specific answer.','All checks below validate provenance and inspected implementation, not full author alignment.'],
        'checks':checks,'all_checks_passed':all(checks.values()),
        'source_hashes':{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in SOURCES.values()},
    }
    report['source_hashes'][str(Path(__file__).resolve().relative_to(ROOT)).replace('\\','/')]=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    (OUT/'review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'checks':len(checks),'all_checks_passed':report['all_checks_passed'],'failed':[k for k,v in checks.items() if not v],'report_sha256':hashlib.sha256((OUT/'review.json').read_bytes()).hexdigest()},ensure_ascii=False))

if __name__=='__main__':
    main()
