"""Preserve the latest global PN rule override without changing calculations."""
import hashlib
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
PATH = 'knowledge/catalog/lectures/1627fea7259a92d6d338819aa97614453c9225eaab35c1762e19db2d34472b69/transcript_segment-0001.md'
lines = (ROOT / PATH).read_text(encoding='utf-8').splitlines()
source = dict(path=PATH, sha256=hashlib.sha256((ROOT / PATH).read_bytes()).hexdigest(),
              source_kind='primary_lecture_transcript', context_read_lines=[31, 191],
              excerpts=[dict(lines=[a, b], quote='\n'.join(lines[a-1:b]))
                        for a, b in [(71, 85), (125, 143)]])
instruction = dict(
    schema='author_global_PN_high_low_1_8_ATR_instruction_v1',
    recorded_date='2026-10-08', authority='latest_direct_author_chat_instruction',
    author_quote_exact='в будущем для определения пн бара используй информацию из базы и это правило применяться должно ко всем вычислениям, которые есть в проекте',
    primary_KB=source,
    interpretation_separate_from_quote=dict(
        applies_to='All current project calculations that classify a paranormal bar, including level, direction, entry, feature and research calculations.',
        size_measure='high_minus_low', minimum_ATR_multiple=1.8,
        threshold_operator='greater_than_or_equal',
        threshold_boundary_source='Primary line127 says1.8 ATR and larger; line135 colloquially says larger than1.8. Inclusive implementation follows the explicit definition at127.',
        ATR_method='existing_author_supplied_Pine_formula',
        ATR_freeze_convention='Preserve the established causal prior-closed ATR convention at each call; the latest message changes the PN measurement/threshold, not the ATR script or movement origin.',
        supersedes='Earlier current project PN real-body >=1.6 prior ATR criterion, and any other incompatible PN-classification proxy in current calculations.',
        excludes='Unrelated numerical constants1.6/1.8/2.5 for risk, targets, filters or distances are not PN thresholds merely because the number matches.',
        source_ATR_filter_not_PN_threshold='The lecture0.5–1.5 band and Pine50–150% range filter remain ATR computation rules, distinct from the PN1.8 definition.',
        original_PN_class_38='Full range206.53 / prior authorATR99.994 =2.065423925435527; classify PN under the newly authorized definition.',
        accumulation_exception_preserved='PN classification does not restore a pullback/reversal premise where author-confirmed intraday accumulation makes that premise inapplicable.',
        close_at_extreme_wick_body_rule_preserved='The independent directional wick<=10% real-body condition remains; PN classification itself does not waive the wick condition.',
        explicit_manual_context_preserved='Do not silently reverse prior explicit author annotations or use the numeric detector to replace a reviewed context. Surface any concrete conflict.',
        training='Version affected feature semantics, rebuild features and refit a separate model; never relabel historical targets from predictions or reinterpret the old model weights under new features.',
        historical_artifacts='Frozen prior models, reports and archived code remain identifiable historical versions, not current calculation defaults.'),
    implementation_status='Source instruction saved; runtime edits and refit not started by this source task.',
    runtime_changed=False, automatic_order_execution_allowed=False)
target = OUT / 'author_instruction.json'
with target.open('x', encoding='utf-8', newline='\n') as f:
    json.dump(instruction, f, ensure_ascii=False, indent=2)
    f.write('\n')
print(hashlib.sha256(target.read_bytes()).hexdigest())
