"""Reproduce the source-only execution-policy audit; never train a model."""
from __future__ import annotations

from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys


ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT))
from knowledge_bot.train_market_scenario_models import load_prepared_cases

C = ROOT / '_knowledge_base/manual_reviews/scenarios_dzhahan_20260925'
T = C / 'training'
OUT = Path(__file__).resolve().parent


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def write(name, value):
    (OUT / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def split_counts(records):
    counts = Counter(row['split'] for row in records)
    return {key: counts[key] for key in ('train', 'validation', 'test')}


def main():
    cases, _, provenance = load_prepared_cases(C)
    by_id = {case['scenario_id']: case for case in cases}
    old_path = T / 'entry_family_candidate/fitting_caption_labels.json'
    new_path = OUT / 'reviewed_caption_policy_labels.json'
    original = read(old_path)
    reviewed = read(new_path)
    old_ids = {row['scenario_id'] for row in original['records']}
    assert len(old_ids) == 18
    assert len(reviewed['records']) == 8
    assert not old_ids.intersection(row['scenario_id'] for row in reviewed['records'])

    for row in reviewed['records']:
        case = by_id[row['scenario_id']]
        assert case['split'] == row['split'] and case['split'] != 'test'
        expected = case['source_images_sha256'][row['source_image']]
        actual = sha(C / row['source_image'])
        assert actual == expected, row['scenario_id']
        row['source_image_sha256'] = actual
        row['original_prepared_entry_delay_hours'] = (
            case['decision_time_ms'] - case['signal_d1_open_time_ms'] - 86_400_000
        ) / 3_600_000
        row['original_prepared_anchor_within_latest_30h_window'] = (
            0 <= row['original_prepared_entry_delay_hours'] < 30
        )
        assert row['original_prepared_anchor_within_latest_30h_window']
        row['exact_execution_time_relabelled'] = False
    write(new_path.name, reviewed)

    policy_rows = []
    for source_name, rows in [
        ('entry_family_candidate/fitting_caption_labels.json', original['records']),
        ('policy_supervision_20261002/reviewed_caption_policy_labels.json', reviewed['records']),
    ]:
        for row in rows:
            case = by_id[row['scenario_id']]
            assert row['source_image_sha256'] == sha(C / row['source_image'])
            assert case['source_images_sha256'][row['source_image']] == row['source_image_sha256']
            families = [item['family'] for item in row['allowed_alternatives']]
            full = 'full_H1' in families
            policy_rows.append({
                'scenario_id': row['scenario_id'], 'split': case['split'],
                'source_transcription': source_name,
                'source_image': row['source_image'],
                'source_image_sha256': row['source_image_sha256'],
                'allowed_families': families,
                'full_H1_execution_policy_positive_permissions': ['at_confirmation'] if full else [],
                'full_H1_zone_policy_label': 'unknown',
                'mutually_exclusive_target': None,
                'latest_author_overlay_sources': (
                    ['author_entry_family_followup_20261001.json'] if row['scenario_id'] == 95 else
                    ['author_entry_family_followup_20261001.json', 'author_prior_atr_chop_20261001.json']
                    if row['scenario_id'] == 195 else
                    ['author_entry_family_followup_20261001.json'] if row['scenario_id'] == 145 else []
                ),
                'latest_author_overlay_note': (
                    '03:00 immediate full-H1 confirmation explicitly confirmed; old 04:00 preparation anchor superseded.'
                    if row['scenario_id'] == 95 else
                    'Prior-ATR unresolved chop requires a full H1; no later author instruction imposes the zone on this case.'
                    if row['scenario_id'] == 195 else
                    'Distant uninterrupted D1 approach forbids immediate D1; subsequent closed H1 false breakout confirms long.'
                    if row['scenario_id'] == 145 else None
                ),
            })
    assert len(policy_rows) == len({row['scenario_id'] for row in policy_rows}) == 26

    heldout = [
        {
            'scenario_id': 159, 'split': by_id[159]['split'],
            'sources': ['author_full_bar_confirmation_159_20260929.json', 'author_second_bar_entry_159_20260929.json'],
            'full_H1_execution_policy_positive_permissions': ['at_confirmation', 'after_full_H1_zone'],
            'semantics': 'Immediate confirmation permitted; optional deferred observed-zone entry, including inside the second candle.',
            'mutually_exclusive_target': None,
            'use': 'held-out author regression only; no fitting or automatic-selector threshold selection',
        },
        {
            'scenario_id': 283, 'split': by_id[283]['split'],
            'sources': ['author_confirmation_zone_283_20261002.json'],
            'full_H1_execution_policy_positive_permissions': ['after_full_H1_zone'],
            'explicit_wait_at_confirmation_outside_zone': True,
            'semantics': 'Latest author correction withdraws old immediate D1 entry; wait for full H1 then observed 0.2-0.3% zone.',
            'mutually_exclusive_target': None,
            'use': 'held-out author regression only; no fitting or automatic-selector threshold selection',
        },
    ]
    assert all(row['split'] == 'test' for row in heldout)
    write('partial_policy_index.json', {
        'schema': 'partial_positive_policy_source_index_v1',
        'semantics': 'Unknown and unmentioned are not negatives. OR permissions remain a set; no binary training target is emitted.',
        'fitting_source_records': policy_rows,
        'heldout_author_policy_records': heldout,
    })

    text_rows = [json.loads(line) for line in (C / 'visual_analysis/scenario_analysis.jsonl').read_text(encoding='utf-8').splitlines()]
    patterns = {
        'literal_0_2_or_0_3': r'(?<!\d)0[.,][23](?!\d)',
        'literal_0_5': r'(?<!\d)0[.,]5(?!\d)',
        'distance_or_proximity_wording': r'расстоян|близ|далек',
        'full_or_confirmation_wording': r'закреп|полностью',
    }
    searches = {}
    for name, pattern in patterns.items():
        hits = []
        for row in text_rows:
            if row['scenario_id'] not in by_id:
                continue
            text = ' '.join([row.get('hourly_entry', ''), *row.get('annotations', [])])
            if re.search(pattern, text, re.IGNORECASE):
                case = by_id[row['scenario_id']]
                hits.append({'scenario_id': row['scenario_id'], 'split': case['split'],
                             'screening_text': text})
        searches[name] = {'count': len(hits), 'split_counts': split_counts(hits), 'hits': hits}
    write('caption_search_inventory.json', {
        'schema': 'caption_summary_screening_inventory_v1',
        'scope': 'All 404 validated cases, of which 329 train/validation are fitting-eligible.',
        'text_fields_only': ['hourly_entry', 'annotations'],
        'source': 'visual_analysis/scenario_analysis.jsonl',
        'source_sha256': sha(C / 'visual_analysis/scenario_analysis.jsonl'),
        'patterns': patterns, 'searches': searches,
        'limits': [
            'Summary screening is not exhaustive image OCR and cannot prove every original caption lacks an untranscribed instruction.',
            'Only the eight newly viewed source images are newly transcribed in this audit; the other eighteen retain their earlier viewed-image provenance.',
            'No image filenames, hashes or numerical market fields are searched as caption text.',
            'A hit is a screening candidate, not a new policy label.',
        ],
    })

    required = [
        'entry_family_candidate/fitting_caption_labels.json',
        'author_entry_family_followup_20261001.json',
        'author_prior_atr_chop_20261001.json',
        'author_full_bar_confirmation_159_20260929.json',
        'author_second_bar_entry_159_20260929.json',
        'author_confirmation_zone_283_20261002.json',
        'author_daily_false_breakout_20260929.json',
        'author_setup_expiry_30h_20261002.json',
        'author_283_zone_20261002/policy_scope_audit.json',
        'market_v2/cases.jsonl',
        'policy_supervision_20261002/reviewed_caption_policy_labels.json',
        'policy_supervision_20261002/partial_policy_index.json',
        'policy_supervision_20261002/caption_search_inventory.json',
        'policy_supervision_20261002/audit_sources.py',
    ]
    full = [row for row in policy_rows if row['full_H1_execution_policy_positive_permissions']]
    fit_counts = split_counts(cases)
    full_counts = split_counts(full)
    family_counts = {}
    for family in sorted({family for row in policy_rows for family in row['allowed_families']}):
        members = [row for row in policy_rows if family in row['allowed_families']]
        family_counts[family] = {'count': len(members), 'split_counts': split_counts(members),
                                 'ids': [row['scenario_id'] for row in members]}
    audit = {
        'schema': 'execution_policy_supervision_feasibility_audit_v1',
        'created_date': '2026-10-02',
        'latest_expiry_hours': 30,
        'validated_case_count': len(cases), 'validated_split_counts': fit_counts,
        'fitting_eligible_case_count': fit_counts['train'] + fit_counts['validation'],
        'original_transcriptions': {'count': 18, 'split_counts': split_counts(original['records'])},
        'new_transcriptions': {'count': 8, 'split_counts': split_counts(reviewed['records']),
                               'ids': [row['scenario_id'] for row in reviewed['records']],
                               'all_original_anchors_within_30h': True},
        'combined_unique_fitting_transcriptions': {'count': 26, 'split_counts': split_counts(policy_rows)},
        'partial_family_positive_permissions': family_counts,
        'target_policy_positive_permissions': {
            'at_confirmation': {'fitting_count': len(full), 'fitting_split_counts': full_counts,
                                'fitting_ids': [row['scenario_id'] for row in full],
                                'heldout_test_ids': [159]},
            'after_full_H1_zone_0_2_to_0_3_percent': {
                'fitting_count': 0, 'fitting_split_counts': {'train': 0, 'validation': 0},
                'heldout_test_ids': [159, 283],
                '159_optional_not_exclusive': True,
                '283_latest_correction_requires_observed_zone_after_full_H1': True,
            },
            'no_target_policy_positive_permission_established_in_this_audit': {
                'train': fit_counts['train'] - full_counts['train'],
                'validation': fit_counts['validation'] - full_counts['validation'],
                'test': fit_counts['test'] - 2,
                'semantics': 'Unknown in this audit; not a negative class and not a claim that no source could ever establish a label.',
            },
        },
        'different_scope_proximity_evidence': [
            {'scenario_id': 92, 'split': 'train', 'caption_tolerance': '0.5%', 'scope': 'D1 permission and far initial distance; not a full-H1 0.2-0.3% label'},
            {'scenario_id': 376, 'split': 'validation', 'caption_tolerance': '<1%', 'scope': 'Rejected far LONG false-breakout alternative; marked SHORT uses 1 H1 ATR'},
            {'scenario_ids': [156, 171, 177, 292, 310], 'splits': {str(sid): by_id[sid]['split'] for sid in [156, 171, 177, 292, 310]},
             'scope': 'Author-taught D1 false-breakout routing and skips are a separate family; cannot be silently used as full-H1 continuation policy labels.'},
        ],
        'latest_author_and_expiry_reconciliation': {
            '95': 'Use exact 03:00 author confirmation, not original 04:00 training anchor.',
            '129': 'Original caption explicitly enters immediately after the chosen full-H1 close; no author instruction imposing mandatory zone found.',
            '195': 'Prior-ATR/chop clarification requires full H1 and blocks early ATR; no explicit subsequent zone requirement found.',
            '159': 'Optional zone after full confirmation; do not turn optional permission into a mutually exclusive target.',
            '283': 'Corrected to full H1 then observed 0.2-0.3% zone; old immediate-D1 label superseded for evaluation only.',
            'expiry': 'All eight new anchors precede 30h. Existing delayed positive entries 148/240/367 are outside latest lifetime and must be overlaid as WAIT; they are not added here.',
            'future_pending_author_answer_applied': False,
        },
        'classifier_feasibility': {
            'can_fit_and_validate_automatic_binary_policy_selector_now': False,
            'reason': 'Zero fitting or validation positives for after_full_H1_zone; existing labels are partial permissions, not exhaustive mutually exclusive targets. Test examples159/283 cannot supply missing fitting positives.',
            'responsible_next_step': 'Keep explicit policies and train-only models separate. Obtain a general observable author discriminator or independently source train/validation zone examples before fitting the policy selector.',
            'not_inferred': ['colour rule', 'scenario-ID routing', 'numeric distance threshold fitted to129/195/159/283', 'unmentioned policy as negative', 'profit outcome as policy feature'],
            'specific_unresolved_author_question': 'When a full H1 confirms farther than0.3%, is zone waiting universally required, or which observable condition permits immediate confirmation in129/195 while choosing zone in159/283?',
            'question_status': 'Parent is handling clarification; this audit does not assume any unanswered policy change.',
        },
        'verification': {
            'all_404_prepared_cases_validated': True,
            'all_26_image_hashes_match_prepared_sources': True,
            'all_8_new_original_images_viewed': True,
            'new_record_ids_disjoint_from_original18': True,
            'all_new_records_train_or_validation': True,
            'test_or_source_labels_mutated': False,
            'model_fit_or_runtime_mutation': False,
        },
        'provenance': provenance,
        'source_sha256': {name: sha(T / name) for name in required},
    }
    write('policy_supervision_audit.json', audit)
    print(json.dumps({
        'validated_cases': len(cases), 'original_records': 18, 'new_records': 8,
        'combined_unique_records': 26, 'full_H1_confirmation_permissions': full_counts,
        'fitting_exact_zone_permissions': 0, 'heldout_zone_permissions': [159, 283],
        'audit_sha256': sha(OUT / 'policy_supervision_audit.json'),
    }, indent=2))


if __name__ == '__main__':
    main()
