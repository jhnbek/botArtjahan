"""Read-only source audit of the frozen 89-mirror inventory; outputs here only."""
from __future__ import annotations

import csv
import hashlib
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[6]
T = ROOT / '_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training'
OUT = Path(__file__).resolve().parent
INV = T / 'author_71805_mirror_20261023/mirror_experiment/mirror_inventory.json'
PREF = T / 'author_mar2_noise_20261023/source_preferences_v32.json'
REG = T / 'author_correction_kb_alignment_20261007/levels/correction_registry.json'
JOURNAL = ROOT / '_knowledge_base/user_level_feedback.jsonl'
GROUP = T / 'author_71805_mirror_20261023/group_supervision.json'
REPLY = T / 'author_71805_mirror_20261023/author_reply.json'
catalog = {}
hash_checks = []


def rel(path):
    return Path(path).resolve().relative_to(ROOT).as_posix()


def bind(path):
    path = Path(path)
    raw = path.read_bytes()
    key = rel(path)
    catalog[key] = {'sha256': hashlib.sha256(raw).hexdigest(), 'bytes': len(raw)}
    return key


def read(path):
    bind(path)
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def source(path, pointer=None, line=None):
    result = {'path': bind(path)}
    if pointer is not None:
        result['json_pointer'] = pointer
    if line is not None:
        result['line'] = line
        raw_line = Path(path).read_text(encoding='utf-8-sig').splitlines()[line - 1]
        result['line_sha256_utf8_without_newline'] = hashlib.sha256(raw_line.encode()).hexdigest()
    return result


def primary_binding(item):
    path = ROOT / item['path'].replace('\\', '/')
    result = source(path, item.get('json_pointer'), item.get('line', item.get('line_start')))
    expected = item.get('sha256', item.get('file_sha256_at_capture'))
    if expected:
        hash_checks.append({'path': rel(path), 'expected': expected, 'actual': catalog[rel(path)]['sha256'], 'pass': expected == catalog[rel(path)]['sha256']})
    return result


def iso(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc).isoformat()


def compact(event):
    fields = ['recorded_at', 'action', 'price', 'symbol', 'interval', 'exchange', 'side', 'bsu', 'review_mode', 'label', 'note', 'human_explanation', 'reason_labels']
    return {k: event[k] for k in fields if k in event}


def registry_evidence(index, row):
    original = [primary_binding(x) for x in row.get('author_sources', [row['author_source']])]
    return {'id': row['id'], 'registry': source(REG, '/' + str(index)), 'target': row['target'], 'source_kind': row['source_kind'], 'saved_fields': row['author_text']['saved_fields'], 'verified_verbatim_chat': row['author_text'].get('verified_verbatim_chat', False), 'original_sources': original}


def author_sources(ids):
    found = []
    for key in ids:
        val = prefs['sources'].get(key)
        if not val:
            continue
        record = {'id': key, 'v32': source(PREF, '/sources/' + key)}
        if val.get('path'):
            record['primary'] = primary_binding(val)
        found.append(record)
    return found


inventory = read(INV)
prefs = read(PREF)
registry = read(REG)
bind(JOURNAL)
journal = [json.loads(line) for line in JOURNAL.read_text(encoding='utf-8-sig').splitlines() if line.strip()]
group = read(GROUP)
reply = read(REPLY)
report = read(T / 'author_71805_mirror_20261023/mirror_experiment/report.json')
pair_evaluation = read(T / 'author_71805_mirror_20261023/mirror_experiment/source_pair_evaluation.json')
inputs = read(T / 'author_71805_mirror_20261023/mirror_experiment/inputs.json')
bind(T / 'author_71805_mirror_20261023/mirror_experiment/independent_mirror_certificate.py')
snapshot = read(T / 'reaction_credit_scope_20261023/result/snapshot.json')
working = read(T / 'reaction_credit_scope_20261023/result/working_selection.json')
bind(Path(__file__))

certs = inventory['certificates']
offset = inventory['global_offset']
prices = {c['price'] for c in certs}
reg_by_price = {}
for n, r in enumerate(registry):
    price = r['target'].get('price')
    if isinstance(price, (int, float)):
        reg_by_price.setdefault(float(price), []).append((n, r))
journal_by_price = {}
for n, r in enumerate(journal, 1):
    if isinstance(r.get('price'), (int, float)):
        journal_by_price.setdefault(float(r['price']), []).append((n, r))

# Extract current unary labels only from active author sections, excluding superseded sections.
active_unary = {}
for key, values in prefs.items():
    if not key.startswith('author_') or not isinstance(values, list):
        continue
    for n, value in enumerate(values):
        if not isinstance(value, dict) or not isinstance(value.get('price'), (int, float)) or value.get('selection_label') != 0:
            continue
        active_unary.setdefault(value['id'], {'source': source(PREF, f'/{key}/{n}'), 'record': value, 'primary_sources': author_sources(value.get('author_source_ids', []))})

def preference_refs(price):
    found = []
    for n, pref in enumerate(prefs['preferences']):
        for side in ('preferred', 'disfavored'):
            value = pref.get(side, {})
            if value.get('reference_price') == price:
                found.append({'id': pref['id'], 'side': side, 'source': source(PREF, f'/preferences/{n}'), 'status': pref['status'], 'reference_price': price, 'exact_origin_learning_eligible': pref.get('exact_origin_learning_eligible'), 'strict_pairwise_training_eligible': pref.get('strict_pairwise_training_eligible'), 'pairwise_label': pref.get('pairwise_label'), 'relation_scope': pref.get('relation_scope'), 'interpretation': pref.get('interpretation'), 'constraints': pref.get('constraints'), 'observed_identity': value.get('observed_OHLC_identity'), 'primary_sources': author_sources(pref.get('author_source_ids', []))})
    return found


rows = []
for n, cert in enumerate(certs):
    price = cert['price']
    endpoint = cert['technical_price_endpoint']
    formation = cert['formation_group']
    exact_registry = [registry_evidence(k, r) for k, r in reg_by_price.get(price, [])]
    exact_journal = []
    for line, event in journal_by_price.get(price, []):
        bsu = event.get('bsu') or {}
        bsu_date = bsu.get('time', '')[:10]
        match = bool(bsu_date) and bsu_date == endpoint['time'][:10]
        exact_journal.append({'source': source(JOURNAL, line=line), 'event': compact(event), 'recorded_binary_label': event.get('label'), 'date_identity': 'matches_endpoint_date' if match else 'missing_BSU_identity' if not bsu_date else 'different_endpoint_date', 'date_match_does_not_assign_unique_author_BSU_to_pair': True, 'reviewed_scope': event.get('review_mode', 'historical_display_scope_without_recorded_mode'), 'pair_known_before_author_annotation': iso(formation['known_at_ms']) < event.get('recorded_at', ''), 'new_pair_existence_label': None, 'new_pair_working_selection_label': None})
    negative = [x for x in exact_journal if x['event'].get('label') == 'human_rejected' or x['event'].get('action') == 'hide_robot_level']
    dated = [x for x in negative if x['date_identity'] == 'matches_endpoint_date']
    group_role = None
    if price == 71805.2:
        category = 'author_accepted_mirror_group_reference'
        group_role = 'technical_reference_and_Feb4_formation_member; default_Feb4_Feb6_pair_is_algorithmic_not_the_named_author_pair'
    elif price == 71762.8:
        category = 'author_group_member_not_separate_working_line'
        group_role = 'Mar10_formation_member_of_71805_group'
    elif price == 71788.0:
        category = 'author_group_member_not_separate_working_line'
        group_role = 'Mar23_reinforcement_of_71805_group_not_author_new_formation'
    elif dated and all(x['reviewed_scope'] == 'inflection' for x in dated):
        category = 'exact_reviewed_inflection_rejection_other_type_not_vetoed'
    elif dated:
        category = 'exact_reviewed_working_rejection'
    elif negative:
        category = 'exact_price_reviewed_rejection_missing_origin_identity'
    elif any(x['target'].get('action') == 'accept_inflection' for x in exact_registry):
        category = 'exact_reviewed_positive_inflection_and_boundary'
    else:
        category = 'unknown_author_label_for_this_candidate'

    contacts = []
    for c in formation['contacts']:
        refs = [registry_evidence(k, r) for k, r in reg_by_price.get(c['price'], [])]
        unary = [x for x in active_unary.values() if x['record']['price'] == c['price'] and x['record'].get('bsu_date') == c['time'][:10] and x['record'].get('wick') == c['kind']]
        contacts.append({'contact': c, 'global_index': c['index'] + offset, 'known_closed_at': iso(inputs['bars'][c['known_index']]['open_time'] + 86400000), 'exact_price_registry_context': refs, 'exact_v32_unary_negative_contact_labels': unary, 'v32_preferences_for_contact_price': preference_refs(c['price']), 'label_transfer_to_endpoint_or_pair_authorized': False})

    # This window is a lookup index for collateral review, never a model distance rule.
    nearby = []
    for other_price, entries in reg_by_price.items():
        fraction = abs(other_price - price) / price
        if 0 < fraction <= .0015:
            nearby.append({'reviewed_price': other_price, 'distance_percent': 100 * fraction, 'registry_ids': [r['id'] for _, r in entries], 'registry_pointers': ['/' + str(k) for k, _ in entries], 'decision_actions': sorted({r['target'].get('action', '') for _, r in entries}), 'classification': 'nearby_does_not_transfer', 'new_label': None})
    nearby.sort(key=lambda x: x['distance_percent'])
    exact_unary = [x for x in active_unary.values() if x['record']['price'] == price and x['record'].get('bsu_date') == endpoint['time'][:10] and x['record'].get('wick') == endpoint['kind']]
    row = {'inventory_position': n, 'price': price, 'inventory_source': source(INV, f'/certificates/{n}'), 'technical_endpoint': endpoint, 'technical_endpoint_global_index': endpoint['index'] + offset, 'formation_known_index_global': formation['known_index'] + offset, 'formation_known_at': iso(formation['known_at_ms']), 'formation_contacts': contacts, 'category': category, 'author_existence_for_exact_inventory_pair': None, 'algorithmic_existence_certificate': cert['existence_admission'], 'certificate_allows_strength_change': cert['strength_change_authorized'], 'certificate_allows_working_selection': cert['working_selection_authorized'], 'exact_registry_evidence': exact_registry, 'exact_journal_evidence': exact_journal, 'v32_endpoint_preferences': preference_refs(price), 'exact_current_v32_unary_negative_endpoint_labels': exact_unary, 'nearby_context': nearby, 'nearby_context_transfers_label': False, 'group_role': group_role, 'new_binary_labels_created': False, 'selection_authorized_by_this_audit': False}
    if group_role:
        row['group_supervision'] = source(GROUP)
        row['author_existence_scope'] = 'one named Feb4/Mar10 mirror group around71805; not three selected price endpoints'
    if price == 67300.1:
        row['special_scope'] = 'Mar22 low is a listed confirmation near preferred manual region67293 in P67293_67679. No exact wick BSU was author-assigned; do not snap manual67293 to67300.1 or infer a positive standalone certificate label.'
    if price == 74919.6:
        row['special_scope'] = 'case04 accepts reviewed robot74919.6/Sep15 with historicalMar16/Apr29 boundary context. The new certificate usesMar16/Sep15; preserve the original positive scope, without treating all89 or every algorithmic mirror pair as author accepted.'
    if price == 84288:
        row['special_scope'] = 'J232 explicitly calls bars mirror but rejects the reviewed working level for absent reaction/stop. Apr11/Apr19 certificate is knownApr20, before the rejection. The later Feb4/Mar10/Mar23 dates in anchor review are resolved to71805 by the new author reply, not an84288 endorsement. Preserve existence versus working-quality distinction.'
    rows.append(row)

primary_passages = []
passages = [
 ('knowledge/catalog/lectures/44e0b8805b580f9c7690c0397623355cddbcf4bab9a964e030f03bc4846592a8/source_unit-0003.md', 37, 58, 'opposite ordinary contacts suffice for mirror existence; small price difference allowed'),
 ('knowledge/catalog/lectures/44e0b8805b580f9c7690c0397623355cddbcf4bab9a964e030f03bc4846592a8/source_unit-0003.md', 67, 90, 'later contacts reinforce; earlier ordinary wick may later participate in a mirror'),
 ('knowledge/catalog/lectures/21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0002.md', 27, 65, 'false breakout validates an existing level'),
 ('knowledge/catalog/lectures/012cef9f72cc8aa7b7279d8feafdee46645fda1f0b752fbde79a742651fc0920/source_unit-0001.md', 565, 581, 'false breakout confirmation is not a new formative level'),
]
for path, start, end, role in passages:
    full = ROOT / path
    lines = full.read_text(encoding='utf-8-sig').splitlines()
    primary_passages.append({'source': source(full, line=start), 'line_end': end, 'quote': '\n'.join(lines[start - 1:end]), 'scope': role, 'does_not_supply_new_numeric_threshold_or_specific_price_label': True})

exact_negative_rows = [r for r in rows if r['exact_journal_evidence']]
identity_clocks_valid = True
for cert in certs:
    endpoint = cert['technical_price_endpoint']
    formation = cert['formation_group']
    for item in [endpoint, *formation['contacts']]:
        bar = inputs['bars'][item['index']]
        identity_clocks_valid &= bar['high' if item['kind'] == 'H' else 'low'] == item['price']
        identity_clocks_valid &= iso(bar['open_time'])[:10] == item['time'][:10]
    identity_clocks_valid &= inputs['bars'][formation['known_index']]['open_time'] + 86400000 == formation['known_at_ms']
    identity_clocks_valid &= all(c['known_index'] <= formation['known_index'] for c in formation['contacts'])
    identity_clocks_valid &= formation['known_at_ms'] <= inputs['as_of_ms']
checks = [
 {'name': 'inventory_is_89_distinct_certificates', 'pass': len(certs) == len(prices) == 89},
 {'name': 'all_89_have_one_collateral_row', 'pass': len(rows) == 89 and {r['price'] for r in rows} == prices},
 {'name': 'primary_registry_population385', 'pass': len(registry) == 385},
 {'name': 'primary_journal_population246', 'pass': len(journal) == 246},
 {'name': 'frozen_inventory_report_passes', 'pass': report['all_checks_passed'] is True},
 {'name': 'all89_real_endpoint_contact_OHLC_and_closed_formation_clocks_match', 'pass': bool(identity_clocks_valid)},
 {'name': 'all_certificates_explicitly_disallow_working_selection_and_strength', 'pass': all(c['existence_admission'] and c['strength_change_authorized'] is False and c['working_selection_authorized'] is False for c in certs)},
 {'name': '13_exact_journal_rejections_across11_prices', 'pass': len(exact_negative_rows) == 11 and sum(len(r['exact_journal_evidence']) for r in exact_negative_rows) == 13},
 {'name': '17_exact_registry_records_across12_prices', 'pass': sum(len(r['exact_registry_evidence']) for r in rows) == 17 and sum(bool(r['exact_registry_evidence']) for r in rows) == 12},
 {'name': 'missing_BSU_not_invented', 'pass': {r['price'] for r in rows if r['category'] == 'exact_price_reviewed_rejection_missing_origin_identity'} == {80607.9, 74221.4}},
 {'name': 'inflection_rejection_not_general_mirror_veto', 'pass': next(r for r in rows if r['price'] == 62972.3)['category'] == 'exact_reviewed_inflection_rejection_other_type_not_vetoed'},
 {'name': '84288_working_rejection_retained_without_existence_blacklist', 'pass': next(r for r in rows if r['price'] == 84288)['category'] == 'exact_reviewed_working_rejection'},
 {'name': 'no_exact_current_v32_unary_negative_endpoint_overlap', 'pass': not any(r['exact_current_v32_unary_negative_endpoint_labels'] for r in rows)},
 {'name': 'May3_negative_contact_preserved_without_label_transfer', 'pass': any(c['exact_v32_unary_negative_contact_labels'] for r in rows if r['price'] == 95564.8 for c in r['formation_contacts'])},
 {'name': 'single71805_author_group_not_three_selected_lines', 'pass': sum(r['group_role'] is not None for r in rows) == 3 and all(r['selection_authorized_by_this_audit'] is False for r in rows)},
 {'name': 'all_labels_remain_source_scoped_no_new_binary_labels', 'pass': all(r['new_binary_labels_created'] is False and r['nearby_context_transfers_label'] is False for r in rows)},
 {'name': 'all_original_source_hashes_match', 'pass': all(c['pass'] for c in hash_checks)},
 {'name': 'input_sources_unchanged_during_review', 'pass': all(hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == meta['sha256'] for path, meta in catalog.items())},
]

summary = {
 'inventory_count': len(rows), 'categories': dict(Counter(r['category'] for r in rows)),
 'exact_negative_journal_events': 13, 'exact_negative_journal_prices': 11,
 'negative_reviewed_endpoint_date_matched_prices': sum(any(e['date_identity'] == 'matches_endpoint_date' for e in r['exact_journal_evidence']) for r in rows),
 'exact_registry_records': 17, 'exact_registry_prices': 12,
 'current_v32_unique_active_unary_negative_labels': len(active_unary),
 'current_v32_unary_negative_endpoint_overlap': sum(bool(r['exact_current_v32_unary_negative_endpoint_labels']) for r in rows),
 'current_v32_unary_negative_contact_overlap_prices': [r['price'] for r in rows if any(c['exact_v32_unary_negative_contact_labels'] for c in r['formation_contacts'])],
 'candidates_with_nearby_registry_context_no_transfer': sum(bool(r['nearby_context']) for r in rows),
 'new_author_binary_labels': 0,
}
result = {
 'schema': 'independent_all89_mirror_collateral_source_review_v1',
 'scope': 'Frozen pure mirror inventory versus current v32, complete primary correction_registry385 and journal246, affected original reviews, primary mirror teachings and new71805 group. No native implementation, score, state or label edits.',
 'source_populations': {'registry': source(REG), 'journal': source(JOURNAL), 'preferences': source(PREF), 'inventory': source(INV)},
 'summary': summary,
 'recommendation': 'Do not blindly select the89 mirror certificates. They establish algorithmic existence only. Retain separate working-quality evaluation and exact historical reviewed-scope regressions, while allowing a genuinely independent later pair to be evaluated after its own closed formation clock. Do not use source labels or this table as a hardcoded runtime price blacklist.',
 'material_findings': [
  '84288: explicit working rejection despite recognized mirror bars; new71805 clarification does not reverse it.',
  'Eight endpoint prices have date-matched working-quality refusals;62972.3 is specifically an inflection-reviewed rejection, not a universal other-type ban. Two additional price-only refusals lackBSU identity.',
  'All13 matching journal events are preserved as recorded human_rejected/hidden reviewed outputs. None becomes an existence=false label for the new pair.',
  'P940_APR27 remains a strict comparison favoring94000 over93538.4. P817_80607 is inferred and missingnegativeBSU; P67293_67679 is not a strict exact-origin pair. Do not upgrade either to a binary exact pair.',
  'No89 endpoint equals an active unary selection_label0v32 endpoint. The95564.8 pair includes exactnegative95700.1/May3 as a contact;117117 includes disfavored116998/Aug23. Contactrole is not a new workingapproval or automatic negative label on the different endpoint.',
  '74919.6/Sep15 has a preserved positive inflection/boundary review withMar16/Apr29history; do not ignore it or expand its positive scope to allmirrors.',
  '71805.2,71762.8,71788 correspond to one accepted authorgroup with distinct formation/confirmationroles. The default71805 certificate Feb4/Feb6 remains algorithmic; the explicitly named authorpair Feb4/Mar10 is separately preserved.',
  'Oldowner-bar weakness does not prove an independent later group nonexistent. Endpointtime, closedpairtime and retrospective annotationtime are explicitly separated for all89.',
 ],
 'interpretation_limits': [
  'human_rejected is the original binary label of the reviewed displayed object; review_mode and missingBSU constrain transfer. No invented standalone binary label for the89 newcertificateobjects.',
  'The0.15percent nearby lookup window is only a reporting index, inherited from the certificate maximumcontactdistance for concise source lookup; it is not an author selectionrule, label-transfer tolerance or new detectorparameter.',
  'Registry author_text is saved source wording; journal record fields are not universally verified verbatim chat. Original labels and sourcekind remain visible.',
  'Older registry interpretation/principles that globally forbid LP confirmation or require strongreaction for everyexistence must be read with the new authorgroup and primary mirror sources. LP does not form a new BSU merely by its tail, but can validate an already existinglevel.',
  'No tradingresult, execution, TP/SL or PnL inferred; successfulMar25 is author qualitative observation.',
  'This is a sourcecollateral audit, not a rerun of the native pipeline or a proof of earliest whole-engine availability. Freeze binds existing inventory/report and baseline; nextcandidate results require separate comparison.',
 ],
 'new_author_group': {'source': source(REPLY), 'quote': reply['quote'], 'supervision': source(GROUP), 'one_group': True, 'single_author_BSU_required': False},
 'primary_passages': primary_passages,
 'active_v32_unary_negative_labels': list(active_unary.values()),
 'all89': rows,
 'source_hashes': catalog,
 'embedded_primary_hash_checks': hash_checks,
 'checks': checks,
 'all_checks_passed': all(c['pass'] for c in checks),
 'activation_advice': {'blind_working_selection_of89_allowed': False, 'native_research_activation_assessed_here': False, 'source_audit_complete': True},
}
OUT.mkdir(parents=True, exist_ok=True)
(OUT / 'review.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
with (OUT / 'all89.csv').open('w', encoding='utf-8-sig', newline='') as f:
    writer = csv.DictWriter(f, fieldnames=['price', 'endpoint_date', 'endpoint_kind', 'formation_closed_at', 'contacts', 'category', 'registry_ids', 'journal_lines', 'v32_preferences', 'nearby_prices_no_transfer', 'author_group_role', 'working_selection_authorized'])
    writer.writeheader()
    for r in rows:
        writer.writerow({'price': r['price'], 'endpoint_date': r['technical_endpoint']['time'][:10], 'endpoint_kind': r['technical_endpoint']['kind'], 'formation_closed_at': r['formation_known_at'], 'contacts': ' | '.join(f"{c['contact']['time'][:10]} {c['contact']['kind']} {c['contact']['price']}" for c in r['formation_contacts']), 'category': r['category'], 'registry_ids': '|'.join(x['id'] for x in r['exact_registry_evidence']), 'journal_lines': '|'.join(str(x['source']['line']) for x in r['exact_journal_evidence']), 'v32_preferences': '|'.join(x['id'] for x in r['v32_endpoint_preferences']), 'nearby_prices_no_transfer': '|'.join(str(x['reviewed_price']) for x in r['nearby_context']), 'author_group_role': r['group_role'], 'working_selection_authorized': False})
print(json.dumps({'summary': summary, 'all_checks_passed': result['all_checks_passed'], 'failed_checks': [c for c in checks if not c['pass']], 'source_files': len(catalog), 'source_hash_comparisons': len(hash_checks)}, ensure_ascii=True, indent=2))
if not result['all_checks_passed']:
    raise SystemExit(1)
