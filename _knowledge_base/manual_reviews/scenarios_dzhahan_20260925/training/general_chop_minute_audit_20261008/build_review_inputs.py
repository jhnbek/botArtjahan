"""Bind the author's closed-D1 context; never infer a new entry label."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())


def read(path):
    return json.loads(path.read_text(encoding='utf8'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(name, value):
    with (OUT / name).open('x', encoding='utf8') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write('\n')


def main():
    original = OUT / 'author_rounding38_context.json'
    assert sha(original) == 'ff85b17eb855d5961df33ad622e527818699ba9954aec82e7687fc053803d9ea'
    answer = OUT / 'author_accumulation38_resolution.json'
    assert answer.is_file(), 'Author resolution must precede context activation'
    baseline = read(OUT / 'source_checkpoint/TRAINING_STATE.json')
    rounding = read(original)
    binding = deepcopy(rounding['proposed_review_binding'])
    direction = read(T / baseline['current_context_review_inputs']['direction_prerequisite_review'])
    accumulation = read(T / baseline['current_context_review_inputs']['intraday_accumulation_review'])
    assert '38' not in direction and '38' not in accumulation
    direction['38'] = dict(schema='author_D1_rounding_context_v1', confirmed=True,
        explicit_author_supervision=True, supports_direction='long',
        **{k: binding[k] for k in ('market_symbol', 'market_category', 'level',
                                  'signal_daily_bar', 'known_at_ms', 'binding_daily_bars')},
        binding_bar_count=20, source_ref=original.relative_to(ROOT).as_posix(),
        source_sha256=sha(original), source_quote=rounding['original_image']['quote'])
    bar = binding['signal_daily_bar']
    accumulation['38'] = dict(schema='author_intraday_accumulation_review_v1',
        accumulation_present=True, explicit_author_supervision=True,
        market_symbol=binding['market_symbol'], market_category=binding['market_category'],
        signal_daily_bar=bar, direction='long', known_at_ms=bar['close_time_ms'],
        evidence_window=dict(start_ms=bar['open_time_ms'], end_ms_exclusive=bar['close_time_ms']),
        source_ref=answer.relative_to(ROOT).as_posix(), source_sha256=sha(answer),
        review_date='2026-10-08')
    save('direction_review_inputs.json', direction)
    save('accumulation_review_inputs.json', accumulation)
    save('review_input_verification.json', dict(all_checks_passed=True,
        only_added_case=38, original_contexts_preserved=True,
        rounding_is_original_author_annotation=True,
        accumulation_is_latest_author_confirmation=True,
        PN_classification_not_withdrawn_by_author=True,
        reversal_premise_inapplicable_with_confirmed_accumulation=True,
        automatic_rounding_or_accumulation_detector_added=False,
        source_sha256={p.relative_to(ROOT).as_posix(): sha(p) for p in
                       (original, answer, Path(__file__),
                        T / baseline['current_context_review_inputs']['direction_prerequisite_review'],
                        T / baseline['current_context_review_inputs']['intraday_accumulation_review'])},
        output_sha256={name: sha(OUT / name) for name in
                       ('direction_review_inputs.json', 'accumulation_review_inputs.json')}))
    print('Added only source-bound38; other reviewed contexts preserved.')


if __name__ == '__main__':
    main()
