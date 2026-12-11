"""Append an explicit comparison without denying the other level's existence."""
from collections import Counter
from copy import deepcopy
from datetime import datetime, timezone
from common import *


def main():
    target = OUT / 'source_preferences_v39.json'
    assert not target.exists(), 'Preferences already saved'
    instruction = read(OUT / 'author_instruction.json')
    bars = read(MARKET)['bars']
    dates = {datetime.fromtimestamp(b['open_time_ms']/1000, timezone.utc).date().isoformat():i
             for i,b in enumerate(bars)}
    def identity(day, kind):
        index = dates[day]
        b = bars[index]
        field = 'high' if kind == 'H' else 'low'
        return dict(source_path=rel(MARKET), source_sha256=sha(MARKET), json_pointer=f'/bars/{index}',
            open_time_ms=b['open_time_ms'], bar_open_UTC=day+'T00:00:00Z',
            actual_close_time_ms=b['open_time_ms']+DAY,
            OHLC={k:b[k] for k in ('open','high','low','close')},
            wick=field, observed_wick_price=b[field], price_identity_exact=True)
    def candidate(day, price):
        return dict(reference_price=price, manual_line_price=None,
            author_explicitly_assigned_this_BSU=True, role='candidate_origin',
            symbol='BTCUSDT', exchange='bybit', market='linear', interval='1d',
            observed_OHLC_identity=identity(day, 'H'), other_author_observed_bars=[],
            existence=True, author_good_level=True)
    old = read(PREFS)
    prefs = deepcopy(old)
    main_id = instruction['id']
    round_id = 'A20261120_74900_ROUND_STRENGTHENING'
    source_path = OUT / 'author_instruction.json'
    for source_id, field in [(main_id, 'verbatim'), (round_id, 'round_followup_verbatim')]:
        prefs['sources'][source_id] = dict(path=rel(source_path), sha256=sha(source_path),
            json_pointer='/'+field, quote=instruction[field], source_kind='direct_user_reply',
            verified_verbatim_chat=True)
    preferred = candidate('2026-03-16', 74900.)
    other = candidate('2026-03-17', 76053.9)
    last_evidence = identity('2026-09-16', 'L')['actual_close_time_ms']
    pair = dict(id='P74900_MAR17_76053_CONTACT_QUALITY', status='explicit',
        preferred=preferred, disfavored=other,
        relation_scope='better_reversal_and_later_holding_quality_between_two_existing_good_levels',
        author_source_ids=[main_id, round_id], primary_context_ids=['origin_quality','history'],
        interpretation='Both are good existing levels. The author prefers 74900 because of named reversal '
            'roles, renewed September support holding, and round price; raw touch count alone is insufficient.',
        strict_pairwise_training_eligible=True, exact_origin_learning_eligible=True, pairwise_label=1,
        comparison_market_evidence_available_after_ms=last_evidence,
        author_supervision_received_utc=datetime.now(timezone.utc).isoformat(),
        both_foundations_exist=True, other_is_universally_bad=False,
        supersession=['The pending comparison of High17March with High16March is resolved.'],
        constraints=['Do not convert the lower comparative rank into a nonexistent level or raw-price veto.',
            'Do not use September confirmations to decide an April historical comparison.',
            'Do not count all price alignments as independent reversals or relabel every named bar as ordinary.',
            'Do not double the already existing round-number contribution.',
            'No new number of contacts, reaction threshold, round-price scale or fitting weight is supplied.'])
    prefs['preferences'].append(pair)
    contact_labels = []
    for price, days in [(74900., instruction['named_preferred_dates']),
                        (76053.9, instruction['named_other_dates'])]:
        for day in days:
            index = dates[day]
            bar = bars[index]
            side = min(('H','L'), key=lambda k:abs(bar['high' if k=='H' else 'low']-price))
            role = 'author_named_contact'
            if price == 74900. and day in instruction['reversal_roles']:
                role = 'author_reversal_role'
            elif price == 74900. and day in instruction['later_holding_dates']:
                role = 'author_later_support_holding'
            elif price == 76053.9 and day == '2026-09-02':
                role = 'author_late_near_touch'
            contact_labels.append(dict(level_price=price, day=day, wick=side,
                observed_event_identity=identity(day,side), author_context_role=role,
                native_event_role_overridden=False, author_source_id=main_id,
                full_response_known_at_event_close_not_inferred=True))
    quality = dict(id='Q74900_MAR17_76053_CONTACT_QUALITY',
        type='dated_author_comparative_contact_quality', symbol='BTCUSDT', interval='1d',
        preferred_price=74900., other_good_price=76053.9,
        source_ids=[main_id,round_id], contacts=contact_labels,
        quality_over_raw_count=True, named_first_period_counts={'74900':4, '76053.9':6},
        later_counts={'74900':2, '76053.9':1},
        counts_are_named_subset_not_full_detector_inventory=True,
        numerical_reversal_definition_provided=False,
        market_comparison_known_after_ms=last_evidence,
        source_scope='Retrospective comparison on the reviewed history; no April use of September bars.')
    prefs.setdefault('author_comparative_contact_quality_reviews', []).append(quality)
    prefs.setdefault('author_round_price_reviews', []).append(dict(
        id='ROUND74900_AUTHOR_CONFIRMED', type='explicit_round_price_strengthening',
        symbol='BTCUSDT', interval='1d', price=74900., round=True,
        strengthening_factor=True, source_id=round_id,
        exact_round_scale_author_defined=False, new_score_weight_author_defined=False))
    prefs['parent_binding'] = dict(path=rel(PREFS), sha256=sha(PREFS))
    prefs['version_note'] = 'v39: 74900 preferred to another good existing level76053.9; dated quality and roundness, no new threshold.'
    pairs = prefs['preferences']
    prefs['summary'] = dict(total_pairs=len(pairs), status_counts=dict(Counter(x['status'] for x in pairs)),
        strict_pairwise_eligible=sum(bool(x.get('strict_pairwise_training_eligible')) for x in pairs),
        exact_origin_learning_eligible=sum(bool(x.get('exact_origin_learning_eligible')) for x in pairs))
    prefs['verification'] = dict(exact_origin_learning_pairs=prefs['summary']['exact_origin_learning_eligible'],
        existing_labels_changed=False, new_pairs=1, pairwise_fit_performed=False, production_promoted=False)
    prefs['v39_extension'] = dict(source_ids=[main_id,round_id], pair_id=pair['id'], quality_id=quality['id'],
        prior_24_preferences_unchanged=True, both_levels_exist=True,
        no_new_numeric_threshold=True, no_runtime_change=True, model_retrained=False,
        claimed_round_factor_already_present_in_active_algorithm=True)
    assert prefs['preferences'][:-1] == old['preferences']
    save(target, prefs)
    save(OUT / 'questions.json', dict(pending=[], resolved=[dict(
        id=instruction['question_id'], answer_source=rel(source_path), sha256=sha(source_path),
        decision='Prefer74900;76053.9 also a good existing level; round74900 strengthens.')],
        no_clarification_needed_for_confirmed_scope=True))
    print('v39 saved:25 comparisons,11 exact; two existing good levels; dated quality and roundness.')


if __name__ == '__main__':
    main()
