"""Primary-source interpretation audit. Does not import or run any engine code."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
STAGE = OUT.parent
T = STAGE.parent
ROOT = next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
HASHES = {}


def bind(path):
    path = Path(path).resolve()
    HASHES[path.relative_to(ROOT).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return path


def read(path):
    return json.loads(bind(path).read_text('utf-8-sig'))


def main():
    bind(__file__)
    reply = read(STAGE/'author_reply.json')
    prefs = read(STAGE/'source_preferences_v29.json')
    oldprefs = read(T/'sept20_breakout_attribution_20261021/source_preferences_v28.json')
    new_id = 'A20261022_DEC20_88539_ORDINARY_NOT_SALIENT_ORIGIN'
    label = next(r for r in prefs['author_scoped_origin_selection_reviews'] if r['id']==new_id)
    source = prefs['sources'][new_id]
    market = read(ROOT/label['observed_origin_identity']['source_path'])
    bar = market['bars'][424]
    segment_specs = [
        ('historical_event_then_confirmation', '06ca3887841f9e2265955874739ec0eb31b333e5984d93298a019b65f5fba6ce/source_unit-0001.md',
         455,511,[457,465,471,479],
         'The origin is a historical event or meaningful stop, with later confirmation; PN is explained by the event, not its tag alone.',
         'Does not supply a numeric bar-size cutoff or require every later mirror endpoint to be a standalone PN.'),
        ('significant_trace_not_round_number', '21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0001.md',
         215,239,[233],
         'A significant movement/trace, stopping a decline, inflection or another level type is the basis; roundness strengthens a preexisting basis.',
         'The listed types are examples, not an exhaustive PN/limit whitelist.'),
        ('mirror_can_form_from_plain_historical_wick', '44e0b8805b580f9c7690c0397623355cddbcf4bab9a964e030f03bc4846592a8/source_unit-0003.md',
         23,105,[41,57,65,77,85,91],
         'Opposite-side confirmation can turn a formerly ordinary bar/wick into a strong mirror. Inflection is also a named strong type.',
         'This older generic example does not overrule the new exact Dec20 rejection. It prevents inferring that all mirrors without independent own-PN/held tags are author-invalid.'),
        ('type_specific_confirmation_and_history', '21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0001.md',
         35,95,[39,53,59,79,87],
         'Mirror precision, repeated precise limit contacts and historical recurrence are different supporting factors.',
         'No fixed minimum body, mandatory consecutive days, universal maximum gap or score coefficient follows. Later author LP rules retain priority over old LP-strength wording.'),
        ('channel_boundaries_and_turn', '06ca3887841f9e2265955874739ec0eb31b333e5984d93298a019b65f5fba6ce/source_unit-0001.md',
         349,389,[357,363,369,387],
         'A repeated clear upper boundary and a lower inflection are meaningful formations; counting touches alone does not explain quality.',
         'Being inside a channel does not by itself authorize deleting every independently meaningful local level.'),
        ('ordinary_bar_weak_local_not_nonexistent', '325c122a375e2d6e0ea48136d260d27ecad919260aa0343ae033b04d0f7f7b1a/source_unit-0002.md',
         67,131,[73,101,109],
         'Ordinary wick lines can be weak local levels; internal contexts can require further confirmation before tradeability.',
         'Weakness is not a universal denial of geometric existence or a blanket prohibition of local trading.')]
    passages = []
    for identifier,name,start,end,selected,support,limit in segment_specs:
        p = bind(ROOT/'knowledge/catalog/lectures'/name)
        lines = p.read_text('utf-8-sig').splitlines()
        context = '\n'.join(lines[start-1:end])
        passages.append(dict(id=identifier,path=p.relative_to(ROOT).as_posix(),
            start_line=start,end_line=end,context_sha256=hashlib.sha256(context.encode('utf-8')).hexdigest(),
            exact_excerpts=[dict(line=i,text=lines[i-1]) for i in selected],supports=support,scope_limit=limit))
    previous = {}
    source_specs = [
        ('Apr6_exists_but_weak','author_local_strength_20261019/author_reply.json','exact_user_answer'),
        ('Dec1_vs_repeated_limit','confirmed_limit_strength_20261019/author_reply.json','exact_user_answer'),
        ('90025_group','author_90025_review_20261019/author_reply.json','exact_user_answer'),
        ('Aug29_and_large_ordinary_July10','btc_historical_confirmations_20261013/author_instruction.json','exact_text'),
        ('Aug13_inflection','inflection_context_resume_20261015/author_Aug13_confirmation.json','quote'),
        ('Jan14_mirror_and_inflection','author_97963_roles_20261015/author_instruction.json','exact_user_answer'),
        ('Sep18_ordinary_confirmation','foreign_contact_scope_20261014/author_instruction.json','exact_user_answer'),
        ('104203_optional_working','collateral_level_review_20261019/author_reply_104203.json','answer'),
        ('100688_local_retained','local_level_revision_20261020/author_reply.json','verbatim')]
    for key,name,field in source_specs:
        p=T/name;data=read(p)
        previous[key]=dict(path=p.relative_to(ROOT).as_posix(),exact_user_answer=data[field])
    optional = read(T/'collateral_level_review_20261019/author_reply_104203.json')['interpretation']
    local = read(T/'local_level_revision_20261020/author_reply.json')['local_level']
    diagnosis = read(T/'general_recovery_20261022/next_bar_review/review.json')
    field = reply['interpretation']
    old_label_keys = [k for k in oldprefs if k.startswith('author_') or k in ('preferences','selection_overrides')]
    preserved = {}
    for k in old_label_keys:
        before,after=oldprefs[k],prefs[k]
        if k=='author_scoped_origin_selection_reviews':after=[r for r in after if r.get('id')!=new_id]
        preserved[k]=before==after
    by_id={p['id']:p for p in passages}
    def excerpt(identifier,line):
        return next(x['text'] for x in by_id[identifier]['exact_excerpts'] if x['line']==line)
    checks=dict(
        direct_reply_SHA_and_quote_match_v29=source['quote']==reply['verbatim'] and source['sha256']==HASHES[source['path']],
        exact_Dec20_identity_and_OHLC=label['price']==88539.9 and label['bsu_date']=='2025-12-20' and label['wick']=='H'
            and bar['high']==label['price'] and datetime.fromtimestamp(bar['open_time_ms']/1000,timezone.utc).date().isoformat()==label['bsu_date'],
        working_origin_rejection_not_geometric_existence=label['working_selection'] is False and label['independent_author_level_origin'] is False
            and label['existence'] is None and label['existence_supervised'] is False and label['raw_candidate_deletion_authorized'] is False,
        primary_six_expanded_contexts_read=len(passages)==6 and all(p['path'].startswith('knowledge/catalog/lectures/') for p in passages),
        primary_significant_event_explicit='историческое событие' in excerpt('historical_event_then_confirmation',465)
            and 'значимое движение' in excerpt('significant_trace_not_round_number',233),
        primary_plain_wick_mirror_counterexample_retained='просто бар' in excerpt('mirror_can_form_from_plain_historical_wick',77)
            and 'просто хвост' in excerpt('mirror_can_form_from_plain_historical_wick',85)
            and 'сильный уровень' in excerpt('mirror_can_form_from_plain_historical_wick',85),
        PN_and_limit_examples_not_exclusive='например' in reply['verbatim'] and field['PN_and_limit_are_exclusive_allowed_types'] is False
            and field['all_mirrors_rejected'] is False and field['all_small_bars_rejected'] is False,
        limit_days_not_forced_adjacent_no_new_threshold='на разных днях' in reply['verbatim'] and field['limit_group_requires_consecutive_days'] is False
            and field['new_minimum_bar_count'] is None and field['new_numeric_salience_threshold'] is None,
        prior_large_ordinary_bar_not_PN_only='возможно и не является пн' in previous['Aug29_and_large_ordinary_July10']['exact_user_answer'],
        prior_turn_and_mirror_confirmations_preserved='излома тренда' in previous['Aug13_inflection']['exact_user_answer']
            and 'не только зеркальным' in previous['Jan14_mirror_and_inflection']['exact_user_answer']
            and 'повторно подтвердил' in previous['Sep18_ordinary_confirmation']['exact_user_answer'],
        prior_limit_group_and_local_permissions_preserved='27-28-29 ноября' in previous['90025_group']['exact_user_answer']
            and optional['working_selection_permitted'] is True and optional['working_selection_required'] is False
            and local['author_requested_local_retention'] is True,
        Apr6_existence_and_weakness_both_preserved='действительно уровень' in previous['Apr6_exists_but_weak']['exact_user_answer']
            and 'является слабым' in previous['Apr6_exists_but_weak']['exact_user_answer'],
        all_previous_v28_selection_categories_preserved=all(preserved.values()),
        saved_Dec20_diagnosis_separates_old_reaction_from_own_origin=diagnosis['all_checks_passed']
            and diagnosis['robot_arguments']['own_reactions']==[]
            and diagnosis['robot_arguments']['reaction_episodes'][0]['index']==162
            and diagnosis['robot_arguments']['own_mirror']['origin_index']==424,
        all_bound_source_files_unchanged=all(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==s for p,s in HASHES.items()))
    report=dict(schema='author_origin_salience_primary_interpretation_v1',
        direct_reply=dict(path=source['path'],verbatim=reply['verbatim']),
        exact_reviewed_conclusion=dict(price=88539.9,origin_date_UTC='2025-12-20',wick='H',
            working_selection=False,independent_author_origin=False,raw_geometric_existence_label=None,
            negative_label_derived_from_this_reply_not_April2=True),
        general_supported_meaning=[
            'The chosen origin or a formation across bars must meaningfully distinguish a working level; price alignment alone does not settle its quality.',
            'PN and limit groups are non-exhaustive examples. Meaningful inflection, independently demonstrated stopping/holding, and qualified mirror formation remain possible.',
            'Own anchor evidence, later confirmation, historical quote-conditioned reaction, and current comparative working selection are separate claims.',
            'A group may span different days; no new body-size, ATR, count, adjacency or age threshold is supplied.'],
        primary_contexts=passages,prior_author_controls=previous,
        tension_and_precedence=dict(
            older_primary='44e0 unit3:77–91 explicitly allows a strong mirror to emerge from a previously ordinary bar or wick.',
            latest_reply='The exact Dec20 ordinary bar is rejected as a meaningful author anchor and as a working line.',
            resolution='Respect the exact latest decision without declaring every ordinary mirror endpoint invalid. The source corpus does not establish that every mirror needs an independently qualifying own-PN/held/stop tag.',
            scope_limit='If a proposed Boolean gate requires independent own evidence beyond a mirror witness, identify it as a bounded engineering test, not a literal universal author rule.'),
        implementation_review_boundaries=dict(
            appropriate_experiment='Condition working admission on evidence that the chosen formation distinguishes the line; preserve raw contacts and source roles. Evaluate independent own turn and held-group paths before borrowing an unrelated older reaction.',
            required_controls=['107432.6 confirmed Aug29 turn and historical support','97963.2 Jan14 mirror plus turn',
                '117896.7 July10 / accepted Sep18 confirmation','90025 confirmed limit group',
                '104203.9 optional working line with own holding evidence','100688 explicitly retained local role'],
            forbidden_inferences=['Only PN or limit levels are allowed','Every small bar or mirror is weak',
                'A borrowed historical reaction proves the selected later bar is an anchor',
                'Every local line is forbidden','A full future proof is known at origin open',
                'An accepted optional level is mandatory under every neighbor context'],
            no_new_numeric_gate_authorized=True,all598_evaluation_still_required=True,
            code_or_gate_correctness_proved_by_this_review=False),
        scope=dict(primary_direct_files_read=True,generated_cards_not_primary_evidence=True,
            engine_imported_or_executed=False,selector_or_PN_run=False,new_labels_written=False,
            active_or_old_artifacts_modified=False,only_source_review_outputs=True),
        preserved_v28_categories=preserved,checks=checks,all_checks_passed=all(checks.values()),
        source_hashes=HASHES,algorithm_promotion_allowed=False)
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(all_checks_passed=report['all_checks_passed'],checks=len(checks),bindings=len(HASHES),
        report_sha256=hashlib.sha256((OUT/'review.json').read_bytes()).hexdigest()),ensure_ascii=False))
    assert report['all_checks_passed'],[k for k,v in checks.items() if not v]


if __name__=='__main__':
    main()
