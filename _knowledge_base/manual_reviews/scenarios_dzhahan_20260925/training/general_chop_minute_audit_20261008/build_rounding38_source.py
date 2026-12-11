"""Record source-bound existing annotation, never infer a new rounding detector."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True
from knowledge_bot.align_scenario_market import COLLECTION
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.train_market_scenario_models import load_prepared_cases
from knowledge_bot.scenario_daily_prerequisite_ledger import build_daily_prerequisite_ledger, AUTHOR_DAILY_SCALE

sources = {}
def source(path, expected=None):
    path = Path(path)
    if not path.is_absolute():
        path = ROOT / path
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    assert expected is None or digest == expected
    rel = path.relative_to(ROOT).as_posix()
    sources[rel] = digest
    return {'path': rel, 'sha256': digest}

def excerpt(folder, part, first, last, meaning):
    path = ROOT / 'knowledge/catalog/lectures' / folder / f'transcript_segment-{part:04d}.md'
    result = source(path)
    result.update(source_kind='primary_lecture_transcript', lines=[first, last],
                  quote='\n'.join(path.read_text(encoding='utf8').splitlines()[first-1:last]),
                  limited_meaning=meaning)
    return result

case = next(c for c in load_prepared_cases(COLLECTION)[0] if c['scenario_id'] == 38)
daily = load_case_history(COLLECTION, case, 'daily')
known = case['signal_d1_open_time_ms'] + 86400000
closed = [b for b in daily if b['close_time_ms'] <= known]
ledger = build_daily_prerequisite_ledger(daily, case['level'], known, case['signal_d1_open_time_ms'],
    market_symbol=case['market_symbol'], market_category=case['market_category'], daily_scale_method=AUTHOR_DAILY_SCALE)
bar_keys = ('open_time_ms', 'close_time_ms', 'open', 'high', 'low', 'close')
binding_bars = [{k: b[k] for k in bar_keys} for b in closed[-20:]]
source(COLLECTION / case['source_daily_cache'], case['source_daily_cache_sha256'])
image = source(COLLECTION / 'images/1D_38.jpg', case['source_images_sha256']['images/1D_38.jpg'])
strict = T / 'direction_wick_body_20261002/author_instruction.json'
strict_obj = json.loads(strict.read_text(encoding='utf8'))
majority = T / 'author_prerequisite_majority_compression_20261002.json'
majority_obj = json.loads(majority.read_text(encoding='utf8'))
for file in [strict, majority, T/'automatic_reaction_context_20261008/boundary38_source_review.json',
             T/'author_correction_kb_alignment_20261007/context_index.json',
             ROOT/'knowledge_bot/scenario_close_at_extreme.py', ROOT/'knowledge_bot/scenario_daily_prerequisite_ledger.py',
             ROOT/'knowledge_bot/detector_prototype.py', Path(__file__)]:
    source(file)

result = dict(schema='author_original_D1_rounding_annotation_source_v1', scenario_id=38,
    created_at_utc=datetime.now(timezone.utc).isoformat(),
    authority='original_author_numbered_D1_image_caption_with_later_general_counting_rule',
    original_image={**image, 'viewed_directly_this_review': True,
       'quote': 'ситуация за пробой:\n1) закрытие на хаях\n2) поджатие снизу\n3) закругление',
       'full_D1_caption': '9 июля 2025 ETH\nситуация за пробой:\n1) закрытие на хаях\n2) поджатие снизу\n3) закругление\nна разворот (ложный пробой):\n1) подход к уровню пн баром\n2) ложный пробой\nитог: смотрим часовик и работаем по ситуации',
       'transcription_policy': 'Linebreaks/casing normalized; words read directly from the original image.'},
    corrected_prior_transcription=dict(path='automatic_reaction_context_20261008/boundary38_source_review.json',
       incorrect_D1_word='закрепление', correct_D1_word='закругление',
       applies_only_to_D1_caption=True, H1_full_bar_confirmation_word_is_correct=True,
       previous_report_immutable=True, error_is_assistant_transcription_not_author_correction=True),
    author_count_rule={'source': source(majority), 'quote': majority_obj['author_text_verbatim'],
        'scope': 'Count distinct directional prerequisites. Original case38 separately enumerates compression and rounding; this source does not duplicate several numerical compression pairs.'},
    primary_KB=[
       excerpt('677c1629eb4471f7434e314e0bbc8251e05bf7e59cb7841b951c2b24efa75666',1,525,605,
          'Rounding is a named breakout/continuation premise on D1/H1. Line527 says compression can occur inside it: overlap exists; the lecture does not prescribe merging every rounding with compression into one count.'),
       excerpt('94da7ab1979a1492ab180536a6fdd701be5e5f97672394cf7734cd79723b1dcd',5,305,391,
          'The scenario discussion explicitly considers both rounding and compression; long context may outweigh isolated reversal premises. No automatic curvature/window threshold follows.'),
       excerpt('992046b17f9eb30210b55678ec08da14f46bdc40fdc75f21378ea3a53909ca35',1,163,191,
          'Smooth parabolic turn is distinguished from several straight/flat segments; this is qualitative, not a specified quantitative detector.')],
    interpretation=dict(
       distinct_reviewed_prerequisite='D1.parabolic_rounding', direction='long',
       rounding_and_compression_separately_numbered_by_author=True,
       universal_add_two_votes_for_every_compression=False,
       authority_is_manual_annotation_not_blind_detection=True,
       no_later_author_revocation_found=True,
       no_new_chat_confirmation_claimed=True,
       original_caption_final_H1_watch_remains=True,
       adding_rounding_changes_partial_ledger_from_1_1_to_2_1=True,
       counts_still_not_complete_author_checklist=True),
    current_unmodified_ledger=dict(facts=ledger['facts'], complete_author_checklist=ledger['complete_author_checklist'],
       close_at_extreme=ledger['close_at_extreme'], near_level_close=ledger['near_level_close'],
       limitation='This is the frozen pre-integration registry. No rounding vote has been added by this script.'),
    strict_close_at_high=dict(source=source(strict), latest_author_quote=strict_obj['author_quote'],
       measured=ledger['close_at_extreme'],
       conclusion='Upper wick exceeds 10% of the real body, so the old close-at-high caption supplies no current close-at-extreme vote, independently of PN.'),
    PN_scope=dict(
       measured_body_ATR=ledger['close_at_extreme']['body_prior_ATR'],
       existing_numeric_body_ATR_threshold=ledger['close_at_extreme']['paranormal_minimum_body_ATR'],
       current_scale=ledger['daily_scale_method'], numeric_PN=ledger['close_at_extreme']['paranormal'],
       original_caption='подход к уровню пн баром',
       limitation='The current signal-bar body/ATR calculation does not establish every possible approach-PN anchor. No fresh author statement retracts this historical PN wording. The ledger has no general PN-approach vote detector; absence from its facts is not proof that the author premise is false.',
       not_a_second_user_confirmed_PN_removal=True),
    proposed_review_binding=dict(market_symbol=case['market_symbol'], market_category=case['market_category'],
       level=case['level'], signal_daily_bar=binding_bars[-1], known_at_ms=known,
       binding_daily_bars=binding_bars, binding_bar_count=20,
       binding_window_authority='engineering_identity_binding_only_not_an_author_required_20_bar_detection_window',
       entry_day_or_future_bars_included=False, numeric_detector_or_threshold_created=False,
       scenario_id_runtime_filter_allowed=False),
    runtime_changed=False, labels_changed=False, automatic_order_execution_allowed=False)
result['source_sha256'] = sources
out = OUT / 'author_rounding38_context.json'
with out.open('x', encoding='utf8') as stream:
    json.dump(result, stream, ensure_ascii=False, indent=2, allow_nan=False)
    stream.write('\n')
print(json.dumps({'path': out.relative_to(ROOT).as_posix(), 'sha256': hashlib.sha256(out.read_bytes()).hexdigest(),
    'body_ATR': ledger['close_at_extreme']['body_prior_ATR'], 'wick_body_fraction': ledger['close_at_extreme']['wick_body_fraction']}))
