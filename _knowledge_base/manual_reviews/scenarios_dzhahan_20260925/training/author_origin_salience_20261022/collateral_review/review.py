"""Read saved OHLC, native records and author sources; never import/run the engine."""
import hashlib
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge/catalog/lectures').is_dir())
T = ROOT / '_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training'
NEW = OUT.parent
BASE = T / 'native_breakout_attribution_20261021'
DAY = 86400000
bindings = {}


def bind(path):
    path = Path(path)
    bindings[path.relative_to(ROOT).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return path


def read(path):
    return json.loads(bind(path).read_text(encoding='utf-8-sig'))


def brief_event(e, offset):
    out = {k: e.get(k) for k in ('kind', 'role', 'price', 'atr', 'confirms_level',
                                'entry_context_only', 'context_source', 'origin_price')}
    out['index'] = e['index'] + offset
    out['known_index'] = e.get('known_index', e['index']) + offset
    out['known_after_close_of_bar_date_UTC'] = bars[out['known_index']]['open_time'][:10]
    out['known_at_ms'] = bars[out['known_index']]['open_time_ms'] + DAY
    return out


def bar(i):
    return {'index': i, 'date': bars[i]['open_time'][:10],
            **{k: bars[i][k] for k in ('open', 'high', 'low', 'close')},
            'actual_close_ms': bars[i]['open_time_ms'] + DAY}


def excerpt(path, start, end):
    lines = bind(path).read_text(encoding='utf-8').splitlines()
    return {'path': path.relative_to(ROOT).as_posix(), 'lines': [start, end],
            'text': '\n'.join(lines[start-1:end])}


market = read(T / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')
snapshot = read(BASE / 'result/snapshot.json')
bars = [b for b in market['bars'] if b['open_time_ms'] + DAY <= snapshot['as_of_ms']]
profiles = read(BASE / 'result/preselection.json')
working = read(BASE / 'result/working_selection.json')
trial = read(NEW / 'result_monotonic/working_selection.json')
trial_snapshot = read(NEW / 'result_monotonic/snapshot.json')
prefs = read(NEW / 'source_preferences_v29.json')
reply = read(NEW / 'author_reply.json')
manual = read(ROOT / '_knowledge_base/manual_reviews/strong_levels_review_20260923/review.json')
comparison = read(ROOT / '_knowledge_base/manual_reviews/anchor_size_review_20260925/review.json')
journal_path = bind(ROOT / '_knowledge_base/user_level_feedback.jsonl')
journal = [json.loads(line) for line in journal_path.read_text(encoding='utf-8-sig').splitlines() if line.strip()]
j104 = journal[103]
l05 = next(x for x in manual['levels'] if x['id'] == 'L05')
preference = next(x for x in prefs['preferences'] if x['id'] == 'P67293_67679')
for rel in ['engine/level_selection.py', 'engine/level_structure.py', 'engine/level_discovery.py']:
    bind(BASE / 'candidate' / rel)
bind(NEW / 'candidate_monotonic/engine/origin_salience.py')
bind(Path(__file__))

cases = []
for price in (67307.3, 64137.1):
    raw = next(x for x in profiles if x['price'] == price)
    audit = next(x for x in snapshot['selection_audit'] if x['price'] == price)
    offset = audit['bsu_index'] - raw['bsu_index']
    structure = raw['structure']
    origin = audit['bsu_index']
    ordinary = [brief_event(e, offset) for e in structure['events'] if e.get('confirms_level')]
    near_pairs = [[a['index'], b['index'], a['kind']] for n,a in enumerate(ordinary)
                  for b in ordinary[n+1:] if a['kind'] == b['kind'] and 0 < abs(a['index']-b['index']) <= 3]
    cases.append({'price': price, 'origin': bar(origin), 'kind': structure['kind'],
                  'local_to_global_offset': offset, 'prior_author_ATR': structure['atr_at_bsu'],
                  'origin_range_ATR': (bars[origin]['high']-bars[origin]['low'])/structure['atr_at_bsu'],
                  'current_score': audit['strength_score'], 'ordinary_contacts': ordinary,
                  'reaction_episodes': audit['reaction_episodes'],
                  'reaction_bars': [bar(e['best']['index']) for e in audit['reaction_episodes']],
                  'own_mirror_witness': audit['origin_evidence']['own_mirror_witness'],
                  'original_foundation_valid': audit['origin_evidence']['original_foundation_valid'],
                  'confirmed_PN_research_route': audit['origin_evidence']['confirmed_PN_research_route'],
                  'confirmed_inflection': audit['confirmed_inflection'],
                  'clean_limit_group': structure['clean_limit_group'],
                  'independent_held_limit_basis': audit.get('independent_held_limit_basis'),
                  'stopping_contacts': audit['stopping_contacts'],
                  'same_kind_ordinary_pairs_within_existing_hold_gap_3': near_pairs})

raw67 = next(x for x in profiles if x['price'] == 67307.3)
dates = sorted(set(x['date'] for x in l05['touches']) | {'2026-03-23', '2026-02-19'})
date_rows = []
for date in dates:
    i = next(i for i,b in enumerate(bars) if b['open_time'].startswith(date))
    events = [brief_event(e, 152) for e in raw67['structure']['events'] if e['index'] + 152 == i]
    date_rows.append({'OHLC': bar(i), 'native_events': events,
                     'signed_L_distance_from_67307_3': bars[i]['low'] - 67307.3,
                     'signed_H_distance_from_67307_3': bars[i]['high'] - 67307.3})
parents = []
for e in raw67['automatic_origin_exclusions']:
    if e['index'] + 152 in (516, 517):
        parents.append({'event_index': e['index']+152, 'role': e['role'],
                        'event_known_index': e['known_index']+152, 'kind': e['kind'],
                        'parent_price': e['origin_price'], 'parent_origin_index': e['origin_index']+152,
                        'parent_known_index': e['origin_known_index']+152,
                        'parent_known_at_ms': e['origin_known_at_ms'],
                        'scope': e['origin_status'],
                        'scope_complete_for_all_foundation_types': e['scope_complete_for_all_foundation_types']})

primary = [excerpt(ROOT/'knowledge/catalog/lectures'/lecture/unit, a,b)
           for lecture,unit,a,b in [
    ('44e0b8805b580f9c7690c0397623355cddbcf4bab9a964e030f03bc4846592a8','source_unit-0003.md',77,91),
    ('21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290','source_unit-0001.md',225,239)]]
base_prices = {x['price'] for x in working['selection']}
trial_prices = {x['price'] for x in trial['selection']}
region = [p for p in sorted(trial_prices) if 67000 <= p <= 68000]
checks = {
    'raw_count_598': len(profiles) == 598,
    'closed_bars_701': len(bars) == 701,
    'base22_trial18': len(base_prices) == 22 and len(trial_prices) == 18,
    'both_collateral_origins_were_selected_and_are_removed': {67307.3,64137.1} <= base_prices and not {67307.3,64137.1} & trial_prices,
    'trial_empty_67000_68000_region': not region,
    'working_file_matches_kept_audit': trial_prices == {x['price'] for x in trial_snapshot['selection_audit'] if x['decision']=='kept'},
    'both_exact_low_origins_and_offset152': all(c['kind']=='L' and c['origin']['low']==c['price'] and c['local_to_global_offset']==152 for c in cases),
    'origins_not_PN_by_saved_author_ATR': all(c['origin_range_ATR']<1.8 and not c['confirmed_PN_research_route'] for c in cases),
    'no_saved_native_independent_hold_or_inflection': all(c['clean_limit_group'] is None and c['independent_held_limit_basis'] is None and not c['confirmed_inflection'] for c in cases),
    'no_same_kind_ordinary_pair_within_existing_hold_gap': all(not c['same_kind_ordinary_pairs_within_existing_hold_gap_3'] for c in cases),
    'J104_explicit_accepted_manual_L05': j104['label']=='human_accepted' and j104['review_case_id']=='L05' and j104['human_price_approx']==67293,
    'manual_review_matches_direct_journal_dates': l05['touches']==j104['human_confirmation_bars'],
    'P67293_no_exact_BSU_not_silently_promoted': preference['preferred']['author_explicitly_assigned_this_BSU'] is False and preference['exact_origin_learning_eligible'] is False,
    'four_foreign_roles_causal_before_event': len(parents)==4 and all(p['parent_known_index']<p['event_index']<=p['event_known_index'] for p in parents),
    'all_bound_sources_unchanged_at_end': all(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h for p,h in bindings.items()),
}
report = {
    'schema': 'bounded_collateral_origin_salience_source_audit_v1',
    'scope': {'read_only': True, 'engine_imported_or_executed': False, 'selector_replay': False,
              'author_labels_changed': False, 'code_changed': False,
              'all_repository_author_sources_exhausted': False,
              'charts': 'omitted_after_parent_requested_compact_source_audit'},
    'conclusion': 'Do not promote the monotonic result: a previously accepted manual region has no working representative, while current exact-origin-only checks do not test this coverage. This is not an exact positive label for 67307.3.',
    'promotion_allowed': False,
    'counts': {'raw': len(profiles), 'baseline_working': len(base_prices), 'trial_working': len(trial_prices)},
    'removed': sorted(base_prices-trial_prices), 'added': sorted(trial_prices-base_prices),
    'working_region_diagnostic': {'range': [67000,68000], 'range_is_reporting_only_not_detector_or_tolerance': True,
                                  'baseline_prices': sorted(p for p in base_prices if 67000<=p<=68000), 'trial_prices': region},
    'manual_source': {'journal_record_one_based':104, 'direct_manual_price':j104['price'],
                      'approximate_reference':j104['human_price_approx'], 'label':j104['label'],
                      'note':j104['note'], 'manual_review_L05':l05, 'preference':preference,
                      'comparison_case':comparison['examples'][3],
                      'exact_origin_assignment_authorized':False},
    'cases':cases, 'author_dates_native_projection':date_rows, 'foreign_role_provenance':parents,
    'native_hold_scope': {
        'current_paths': ['level_selection.stopping_contexts: ordinary same-kind contacts within existing gap3, held-side bodies, no entry context; validated held_contact_support can bypass proximity',
                          'level_structure.clean_limit_group: at least3 confirming same-kind contacts, exact earliest price, adjacent pair, separate confirmed reaction',
                          'level_selection.independent_held_limit_basis: validated support or clean group plus ordinary departure'],
        'finding':'No existing native held certificate was ignored by the postfilter. Its absence is not proof against the author-defined distributed limit/mirror group.',
        'specific_losses':'Feb16 is native own chop; Mar22 own near-exact low is projected to foreign LP1; Mar23 is foreign chop and its Low is 105.4 above67307.3 (0.156595% > existing0.15% close-wick cap). Mar28 ordinary contact remains but its stopping basis was removed as continuation. Jun15 remains the scored ordinary reaction.',
        'causal_limit':'The foreign parents are retained structural PN subset objects, not author working-level choices. They were known before March22; no future-role error was found. Do not erase these roles or treat all listed manual dates as exact automatic contacts.',
        'next_step':'Preserve the accepted manual-region coverage separately from exact-origin targets; trace the distributed same-line group and own/foreign role scopes using existing geometry before making a general salience postfilter mandatory. Do not select67307.3 by manual price and do not loosen contact tolerances.'},
    'case64137_scope': {'correct_identity':'Low6Aug2026, not High; High64980.0',
        'finding':'No missing native PN/inflection/held certificate found. Its score is principally Aug19 same-bar bullish movement, not the Aug6 body. Primary mirror examples prevent declaring this line weak solely because its origin was ordinary.',
        'prior_rejection_not_transferred':'The author rejection of68839/Aug20 continuation does not supply an exact label for64137.1/Aug19.',
        'label':'unknown', 'question_sent':False,
        'optional_single_question':'Вы бы оставили рабочую линию64137,1 от минимума6августа2026, которую19августа повторил минимум64136? Большой рост19августа здесь подтверждает опору или относится к уже начавшемуся движению?',
        'question_deferred':'No new question is needed to resolve the already accepted67276/67293 region; the64137 question would require its own OHLC chart before sending.'},
    'primary_contexts':primary,
    'source_rule_boundary':'A salient foundation can be PN or a distributed limit group, but the primary lecture also explicitly allows a former ordinary wick to become a strong mirror. Neither all ordinary bars nor all mirrors are author negatives.',
    'checks':checks, 'all_checks_passed':all(checks.values()), 'source_hashes':bindings,
}
(OUT/'review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'checks':len(checks),'all_checks_passed':report['all_checks_passed'],
                  'source_hashes':len(bindings),'report_sha256':hashlib.sha256((OUT/'review.json').read_bytes()).hexdigest()},ensure_ascii=False))
