"""Bounded primary-source review of contact count/frequency, no algorithm edits."""
from datetime import date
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
def context(path,a,b,meaning,limit):
    p=ROOT/path;bind(p);lines=p.read_text(encoding='utf-8-sig').splitlines()
    return dict(path=path,sha256=sha(p),line_start=a,line_end=b,exact_context='\n'.join(lines[a-1:b]),supports=meaning,does_not_establish=limit)
def gaps(ds):return [(date.fromisoformat(b)-date.fromisoformat(a)).days for a,b in zip(ds,ds[1:])]

def main():
    lesson='knowledge/catalog/lectures/21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0001.md'
    mirror='knowledge/catalog/lectures/44e0b8805b580f9c7690c0397623355cddbcf4bab9a964e030f03bc4846592a8/source_unit-0003.md'
    foundations='knowledge/catalog/lectures/44e0b8805b580f9c7690c0397623355cddbcf4bab9a964e030f03bc4846592a8/source_unit-0002.md'
    contexts=[
        context(lesson,35,53,'Mirror precision and limit density are type-specific strengthening factors. For a limit, more same-price hits and fewer intervening bars mean greater strength.','No universal minimum count, maximum day gap, decay constant or ranking weight is supplied. Limit-density comparison is not a universal expiry rule for all foundations.'),
        context(lesson,55,95,'Historical occurrence strengthens a current level; the explicit example can have a PN foundation two years earlier. Later extra confirmation can strengthen PN or inflection.','Historical time separation alone does not invalidate a current independently established PN/inflection role.'),
        context(lesson,603,661,'A later real stop, precise hits and clearly held accumulation boundaries add strength. Many crossings or deep swings are not equivalent to clean repeated contacts.','Do not count arbitrary bars/crossings as clean confirmations or transfer chop from a different line. No new contact tolerance follows.'),
        context(lesson,669,701,'The lecturer permits a repeated LP-tail price and explicitly calls two contacts plus a strong downward departure a useful level.','Two contacts are not universally weak. The context supplies no universal maximum interval between them and does not make LP-tail drawing permission sufficient for working strength.'),
        context(mirror,35,99,'Two opposite-side contacts can form a strong mirror even when the earlier point was only a wick. Additional factors can change relative strength.','Do not reject every two-contact mirror, require an independent strong first endpoint for every mirror, or impose an arbitrary age limit.'),
        context(foundations,477,505,'A movement-stopping origin with a further same-price contact can be a strong limit; additional contacts strengthen it.','The illustrative minimum two contacts is not an instruction that any two price matches are automatically the best working level.'),
    ]
    previous=read(T/'strength_resume_20261020/kb_review.json')
    source_97963=read(T/'author_97963_roles_20261015/author_instruction.json')
    source_117896=read(T/'countertrend_origin_20261014/author_instruction.json')
    source_107432=read(T/'close_based_inflection_20261015/author_rule.json')
    source_two_weak=read(T/'author_reaction_priority_20261016/author_instruction.json')
    source_held=read(T/'confirmed_limit_strength_20261019/author_reply.json')
    current_path=HERE/'author_reply.json'
    current=read(current_path) if current_path.exists() else None
    pair_dates=['2025-04-13','2025-12-02']
    limit_dates=['2025-02-28','2025-03-08','2025-03-16','2025-04-18']
    checks={
        'primary_directly_names_more_hits_and_fewer_intervening_bars':'меньше баров между' in contexts[0]['exact_context'] and 'больше этих ударов' in contexts[0]['exact_context'],
        'primary_explicitly_preserves_old_PN_occurrence':'два года назад' in contexts[1]['exact_context'],
        'primary_distinguishes_clean_hits_from_chop':'распил' in contexts[2]['exact_context'],
        'primary_positive_two_contact_departure_counterexample':'Два касания в одну цену' in contexts[3]['exact_context'] and 'сильное падение вниз' in contexts[3]['exact_context'],
        'primary_two_opposite_contacts_can_form_mirror':'достаточно два касания' in contexts[4]['exact_context'],
        '97963_exact_author_accepts_historical_confirmation_and_inflection':'считаем как подтверждение' in source_97963['exact_user_answer'] and 'излома тренда' in source_97963['exact_user_answer'],
        '117896_exact_author_PN_not_immediate_reversal':source_117896['cases'][1]['PN'] is True and source_117896['cases'][1]['immediate_sustained_reversal'] is False,
        '107432_exact_author_confirmed_inflection':source_107432['case_resolution']['August29']['author_confirmed'] is True,
        'prior_primary_file_bindings_unchanged':all(bindings[p]==h for p,h in previous['source_hashes'].items() if p in bindings),
        'descriptive_date_arithmetic_only':gaps(pair_dates)==[233] and gaps(limit_dates)==[8,8,33],
        'current_direct_86099_working_negative_has_no_universal_ban':current is not None and current['resolved']['86099']['working_selection'] is False and current['resolved']['86099']['universal_two_contact_ban'] is False,
        'current100688_not_relabelled_and_spacing_stays_revoked':current is not None and current['neighbor_observation']['working_selection_decision'] is None and current['minimum_BTC_3_5_percent_still_revoked'] is True,
    }
    bind(Path(__file__))
    report=dict(schema='primary_contact_frequency_and_independent_foundation_review_v1',review_date='2026-10-20',all_checks_passed=all(checks.values()),checks=checks,
        conclusion='The latest specific preference for the more frequently confirmed85211 boundary is consistent with explicit primary teaching. Contact count and temporal clustering strengthen a limit; rarity alone does not invalidate every mirror, PN or inflection.',
        latest_reply_scope=dict(source_kind='direct author reply read from the root frozen verbatim record',source_path=current_path.relative_to(ROOT).as_posix(),verbatim_record=current,
            interpretation=['86099 is specifically unsuitable for working selection in this comparison, with only widely separated Apr13/Dec2 contacts. This is not a denial that its raw price/mirror exists.','85211 is the stronger manually described boundary, supported by the four named earlier dates. Do not assign a new BSU or replace the previously accepted Nov24/Dec16/Dec17 confirmations.','100688 proximity to97963 and104203 is a caveat; no explicit remove has been reported. Do not turn proximity into a new negative or a restored numerical spacing threshold.']),
        descriptive_author_named_date_groups=dict(rare_mirror=dict(dates=pair_dates,successive_calendar_day_gaps=gaps(pair_dates),span_days=233),
            limit_support=dict(dates=limit_dates,successive_calendar_day_gaps=gaps(limit_dates),span_days=49),
            scope='Date arithmetic on the author-named groups only. The root market audit verifies actual OHLC/price fit; this source review does not declare these the only contacts or establish a detector tolerance. Calendar differences are not counts of intervening bars; on a continuous D1 sequence the latter are one less.'),
        primary_contexts=contexts,
        known_exceptions_not_to_discard_by_interval=[dict(identity='97963.2 / Jan14 2026 H, Nov13 2025 historical confirmation',source='author_97963_roles_20261015/author_instruction.json',exact_answer=source_97963['exact_user_answer'],reason='Directly accepted historical mirror plus genuine own inflection; do not transfer the86099 rejection or a maximum age to this independent role.'),
            dict(identity='117896.7 / Jul10 2025 H',source='countertrend_origin_20261014/author_instruction.json',reason='Directly accepted own PN foundation despite initial upward attempt and subsequent chop, not an immediate sustained reversal. Density is not a prerequisite replacing the own PN proof.'),
            dict(identity='107432.6 / Aug29 2025 L',source='close_based_inflection_20261015/author_rule.json',reason='Directly accepted own inflection. A separate source rejects June16 two matching bars for lack of strong beginning, so density must be interpreted jointly with the foundation, not used as universal count cutoff.')],
        prior_specific_counterexample=dict(source='author_reaction_priority_20261016/author_instruction.json',quote=source_two_weak['quote'],scope='Another exact comparison of weak matching bars against a meaningful departure; not a blanket prohibition of all two-touch lines.'),
        previous_held_confirmation_preserved=dict(source='confirmed_limit_strength_20261019/author_reply.json',quote=source_held['exact_user_answer'],scope='The new Feb–Apr support adds historical context; it does not revoke Nov24/Dec16/Dec17 holding or silently reanchor the manual line.'),
        actionable_observation='Keep type-specific fields separate: number of independently valid same-line confirmations, their actual date gaps, price precision and held side, plus own PN/inflection/meaningful departure. Compare observed evidence without choosing a new max-days, min-count or decay formula in this review.',
        forbidden_inferences=['No universal rejection of two contacts.','No universal maximum historical gap or expiry.','No inferred obligation for every PN/inflection to have a recent dense limit group.','No price/date blacklist or automatic new label for100688.','No copying exact negative86099 to other mirrors or its foreign parents.','No restored3.5% or new4% rule.','No new BSU inferred from the four cited confirmation dates.'],
        source_hashes=bindings,algorithm_changed=False,numeric_threshold_added=False,runtime_changed=False,full_PN_or_discovery_run=False,selection_replayed=False,author_label_file_modified=False,production_promotion_allowed=False)
    (HERE/'primary_review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(dict(all_checks_passed=report['all_checks_passed'],checks=len(checks),source_hashes=len(bindings),current_reply_bound=current is not None,failed=[k for k,v in checks.items() if not v],sha256=sha(HERE/'primary_review.json'))))

if __name__=='__main__':main()
