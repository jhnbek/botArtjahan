"""Verify source labels and actual rank, without claiming autonomous role learning."""
from copy import deepcopy
from datetime import datetime, timezone
from common import *


def evaluate(pair, quality, raw, snapshot):
    bars = read(MARKET)['bars']
    def matching_identity(rows, label):
        identity = label['observed_OHLC_identity']
        return [r for r in rows if r['price']==label['reference_price']
                and r['bsu_time'][:10]==identity['bar_open_UTC'][:10]
                and r.get('structure',{}).get('kind','H')=='H']
    first = matching_identity(snapshot['selection_audit'], pair['preferred'])
    second = matching_identity(snapshot['selection_audit'], pair['disfavored'])
    raw_first = matching_identity(raw, pair['preferred'])
    raw_second = matching_identity(raw, pair['disfavored'])
    if snapshot['as_of_ms'] < quality['market_comparison_known_after_ms']:
        return dict(status='not_applicable_before_last_named_confirmation', passes=None)
    if not all(len(x)==1 for x in (first,second,raw_first,raw_second)):
        return dict(status='missing_exact_identity', passes=False)
    first,second,raw_first,raw_second = [x[0] for x in (first,second,raw_first,raw_second)]
    checks = dict(
        both_good_levels_remain_in_raw=True,
        preferred_has_higher_native_working_score=first['strength_score']>second['strength_score'],
        preferred_selected_and_other_deprioritized=first['decision']=='kept' and second['decision']!='kept',
        preferred_round_factor_recognized=raw_first['structure']['round_price_context'] is True,
        raw_count_only_ordering_not_used_as_author_label=quality['quality_over_raw_count'] is True,
        no_new_native_event_roles_assigned=all(r['native_event_role_overridden'] is False for r in quality['contacts']),
        all_named_evidence_closed=all(r['observed_event_identity']['actual_close_time_ms']<=snapshot['as_of_ms']
                                     for r in quality['contacts']))
    return dict(status='evaluated', passes=all(checks.values()), checks=checks,
        preferred_score=first['strength_score'], other_score=second['strength_score'],
        comparison_margin=first['strength_score']-second['strength_score'],
        autonomous_named_reversal_detection_validated=False,
        autonomous_all_named_holding_detection_validated=False,
        improvement_in_model_accuracy_measured=False)


def main():
    prefs = read(OUT / 'source_preferences_v39.json')
    old = read(PREFS)
    source = read(OUT / 'author_instruction.json')
    raw = read(BASE / 'result/preselection.json')
    snapshot = read(BASE / 'result/snapshot.json')
    pair = prefs['preferences'][-1]
    quality = prefs['author_comparative_contact_quality_reviews'][-1]
    result = evaluate(pair,quality,raw,snapshot)
    checks = dict(active_rank_matches_author=result['passes'] is True,
        all_prior_preferences_preserved=prefs['preferences'][:-1]==old['preferences'],
        other_level_is_positive_existence_not_negative=pair['disfavored']['existence'] is True
            and pair['disfavored']['author_good_level'] is True,
        source_quality_roles_preserved=quality['preferred_price']==source['preferred_price']
            and quality['other_good_price']==source['other_good_level_price'],
        new_exact_pair_is_evaluated_by_existing_gate=next(r for r in read(OUT/'native_author_evaluation_v39.json')
            ['legacy_evaluation']['exact_pairs'] if r['id']==pair['id'])['passes'] is True,
        all_current_author_constraints_pass=read(OUT/'native_author_evaluation_v39.json')['passes_all_author_constraints'],
        rounding_is_only_positive_factor_no_new_scale=prefs['author_round_price_reviews'][-1]
            ['exact_round_scale_author_defined'] is False)
    bars = read(MARKET)['bars']
    for c in quality['contacts']:
        ident = c['observed_event_identity']
        b = bars[int(ident['json_pointer'].rsplit('/',1)[-1])]
        valid = (ident['source_sha256']==sha(MARKET) and ident['open_time_ms']==b['open_time_ms']
            and ident['actual_close_time_ms']==b['open_time_ms']+DAY
            and ident['observed_wick_price']==b[ident['wick']]
            and ident['OHLC']=={k:b[k] for k in ('open','high','low','close')})
        checks[f"bound_{c['level_price']}_{c['day']}"] = valid
    mutations = {}
    changed = deepcopy(snapshot)
    preferred = next(r for r in changed['selection_audit'] if r['price']==74900.)
    other = next(r for r in changed['selection_audit'] if r['price']==76053.9)
    preferred['strength_score'],other['strength_score'] = other['strength_score'],preferred['strength_score']
    mutations['inverted_score_rank_rejected'] = evaluate(pair,quality,raw,changed)['passes'] is False
    changed_raw = [r for r in raw if r['price']!=76053.9]
    mutations['removing_other_good_level_rejected'] = evaluate(pair,quality,changed_raw,snapshot)['passes'] is False
    changed_raw = deepcopy(raw)
    next(r for r in changed_raw if r['price']==74900.)['structure']['round_price_context'] = False
    mutations['lost_round_recognition_rejected'] = evaluate(pair,quality,changed_raw,snapshot)['passes'] is False
    early = deepcopy(snapshot)
    early['as_of_ms'] = int(datetime(2026,4,30,tzinfo=timezone.utc).timestamp()*1000)
    mutations['September_not_used_for_April_comparison'] = evaluate(pair,quality,raw,early)['passes'] is None
    altered = deepcopy(quality)
    altered['contacts'][0]['native_event_role_overridden'] = True
    mutations['author_contact_not_silent_role_rewrite'] = evaluate(pair,altered,raw,snapshot)['passes'] is False
    checks.update(mutations)
    bindings = {rel(p):sha(p) for p in [PREFS, MARKET, OUT/'author_instruction.json',
        OUT/'source_preferences_v39.json', OUT/'native_author_evaluation_v39.json',
        BASE/'result/preselection.json', BASE/'result/snapshot.json', Path(__file__)]}
    save(OUT / 'comparison_verification.json', dict(schema='author_comparative_quality_verification_v1',
        all_checks_passed=all(checks.values()), checks=checks, actual_comparison=result,
        negative_controls_in_memory_only=True, source_hashes=bindings,
        no_fitting=True, no_runtime_or_score_change=True, all385_semantically_checked=False,
        supervision_not_model_accuracy_improvement=True))
    print('Comparison verification:',all(checks.values()),'checks:',len(checks))
    assert all(checks.values()), [k for k,v in checks.items() if not v]


if __name__ == '__main__':
    main()
