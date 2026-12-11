"""Save provenance and the bounded score diagnosis without changing frozen inputs."""
import hashlib
import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[1]
T = OUT.parent
ROOT = T.parents[3]
PREVIOUS = T / 'PN_history_resume_20261016'


def binding(path):
    return {'path': str(path.relative_to(ROOT)).replace('\\', '/'),
            'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}


rows = json.loads((PREVIOUS / 'mirror_result/snapshot.json').read_text(encoding='utf-8'))['selection_audit']
pair = {str(r['price']): r for r in rows if r['price'] in (107432.6, 108955.5)}
lecture = ROOT / 'knowledge/catalog/lectures/21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0002.md'
feedback = ROOT / '_knowledge_base/user_level_feedback.jsonl'
old_record = json.loads(feedback.read_text(encoding='utf-8').splitlines()[49])
assert old_record['price'] == 108955.5
assert old_record['bsu']['time'].startswith('2025-06-16')
text = lecture.read_text(encoding='utf-8').splitlines()
tests = json.loads((OUT / 'score_analysis/test_result.json').read_text(encoding='utf-8'))
review = {
    'schema': 'own_origin_strength_ordering_review_v1',
    'author_instruction': binding(OUT / 'author_instruction.json'),
    'author_meaning': 'The June16 line has no strong start/reaction in its market role; coincident wicks do not outrank the strong movement from August29.',
    'old_rejection': {**binding(feedback), 'line': 50, 'record': old_record,
        'scope': 'Exact June16 source, inflection review. Not the separate September27/108988 rejection.'},
    'primary_KB': {**binding(lecture), 'line_start': 337, 'line_end': 405,
        'text': '\n'.join(text[336:405]),
        'relevant_meaning': 'Distinguish a level changing the balance after a strong movement/stop from a weak local turn inside a wider range.',
        'limits': 'No new numeric score, absolute inflection priority, or blanket prohibition of all local levels is inferred.'},
    'diagnosis': {
        'source_selector': binding(PREVIOUS / 'mirror_candidate/engine/level_selection.py'),
        'source_evidence': binding(PREVIOUS / 'mirror_candidate/engine/level_evidence_strength.py'),
        'problem': 'The selector computed origin_evidence before adding an independently validated own-current-leg inflection, but recomputed only type confluence afterward.',
        'consequence': 'Aug29 received the inflection classification bonus but its ordinary origin stayed original_foundation_valid=false and its actual body received no price-origin credit. Native confirmed inflections already receive that credit through the same function.',
        'June16': {'score': pair['108955.5']['strength_score'], 'confirmed_inflection': False,
            'own_local_reaction_ATR': 3.078782131193929,
            'own_local_reaction_quality': 2.842517624726908,
            'late_Sept27_reaction_quality': 3.8821267782063567,
            'own_three_bar_arrival_ATR': -0.18175491193318807,
            'limits': 'A large short-window local displacement is not proof of the broad strong-origin role. Do not ban negative three-bar arrival globally; Aug29 also has negative short-window arrival.'},
        'Aug29': {'score_before': pair['107432.6']['strength_score'],
            'validated_ordinary_reaction_ATR': 1.8329300514532092,
            'LP_positive_gain_excluded': 1417.199999999997,
            'confirmation_index_global': 324,
            'confirmation_bar_open_UTC': '2025-09-11T00:00:00+00:00',
            'known_at_UTC': '2025-09-12T00:00:00+00:00',
            'incoming_ATR': 4.426477541371164,
            'origin_body_ATR': 1.1559171186204973,
            'before_origin_foundation_valid': False,
            'fast_own_reactions': [],
            'limits': 'Do not fabricate a fast-reaction quality from the distinct ordinary-held-departure validation.'},
    },
    'implemented_scope': {
        'candidate_selector': binding(OUT / 'candidate/engine/level_selection.py'),
        'change': 'After a new own-current-leg classification that already passed ordinary admission, recompute origin_evidence for strength using the existing function.',
        'pre_role_evidence_preserved_as': 'origin_evidence_before_current_leg',
        'increment_reported_as': 'own_role_origin_strength_delta',
        'unchanged_admission': 'The evidence increment is subtracted with the existing classification/confluence increments when computing admission_scores. Channel eligibility still uses pre-feature strength.',
        'no_new_numeric_threshold_or_weight': True,
        'no_price_or_date_whitelist': True,
        'no_new_reaction_episodes': True,
        'no_new_foreign_origin_veto': True,
        'LP_body_credit_still_excluded': True,
        'no_earlier_than_validated_role_credit': True,
        'no_absolute_turn_first_ordering': True,
        'June16_geometry_and_score_unchanged': True,
        'general_suppression_of_all_June16_analogues_claimed': False,
    },
    'bounded_verification': tests,
    'limitations': [
        'The selector fixture contains three saved raw candidates and does not replace the full closed-history replay or protected-origin evaluation.',
        'Existing body/ATR scoring is a ranking heuristic. This consistency repair does not establish that every strong-movement comparison is solved.',
        'It selects Aug29 against this close June16 neighbour; it does not convert the authors comparative judgment into an unconditional price blacklist.',
        'The active model and production runtime are not changed by this subtask.'
    ],
    'files_changed_by_this_subtask': [
        'candidate/engine/level_selection.py',
        'score_analysis/test_own_origin_strength.py',
        'score_analysis/test_result.json',
        'score_analysis/write_review.py',
        'score_analysis/review.json'
    ]
}
(OUT / 'score_analysis/review.json').write_text(json.dumps(review, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(json.dumps({'review': 'score_analysis/review.json', 'tests_passed': tests['successful'],
    'pair': tests['observations']['real_comparison']}, ensure_ascii=False, indent=2))
