# Remaining-entry audit, 29 September 2026

Read-only diagnosis of the saved `whole_approach_candidate`, original H1 images, prepared cases, source reviews, and checksum-validated market history. The handoff, roadmap and training state were read. No labels, models or runtime code were changed for this audit. All five cases below belong to the existing, already-observed test partition: they are explanations, not fitting examples or a fresh independent assessment.

## Findings

| Case | Entry window UTC | Predicted side | Baseline score | Candidate score | Candidate rule veto | Root cause |
| --- | --- | --- | ---: | ---: | --- | --- |
| 162 | 2026-02-26 00:00–01:00 | short | 0.426775 | -0.003921 | no | Learned-score regression; entry is already beyond the level when D1 closes. A selector requiring a new post-D1 crossing would miss it. |
| 307 | 2025-04-20 06:00–07:00 | long | -0.204796 | -0.128471 | chop | Missing distinct one-H1-ATR continuation trigger; the generic chop veto also blocks the setup. |
| 308 | 2025-04-11 15:00–16:00 | long | 0.162883 | -0.140190 | no | Learned-score regression on a repeat breakout followed by a false-breakout retest from above. The existing upward touch trigger is not this execution pattern. |
| 311 | 2025-03-29 06:00 | short | -0.041799 | 0.377543 | no | Restored: full closed H1 below the level ends the chop. Preserve this separate branch. |
| 312 | 2025-03-04 01:00–02:00 | short | -0.255257 | -0.250434 | no | Missing distinct one-H1-ATR continuation trigger. The break happened before D1 closed; post-D1 crossing memory alone is insufficient. |

The half-ATR rule does **not** suppress 162, 308 or 312. Reducing its threshold would not fix those misses. Likewise, moving the learned-score threshold because 162 is only slightly negative would fit an observed test example rather than repair a demonstrated code defect.

## 307: ATR continuation after repeated false break

Original H1 caption says there is no reaction to the false break, a nearby retest via a false break, then a long after one H1 ATR. The explicit author correction confirms one H1 ATR above the working level. At the 06:00 boundary all of the following are already closed and observable:

- Working level: 298.5215256361096.
- 03:00–04:00: O 295.61, H 299.39, L 293.88, C 299.03, closes above.
- 04:00–05:00: O 299.03, H 299.29, L 295.16, C 297.76, returns below.
- 05:00–06:00: O 297.76, H 304.37, L 295.17, C 303.38, closes above again.
- ATR fixed at 06:00: 5.796; next-hour trigger price: 304.31752563610956.

The last closed price 303.38 is still below that trigger. The 06:00–07:00 high 309.54 demonstrates retrospective range attainment only; it cannot be supplied to the prediction at 06:00. At 05:00 the ATR was 6.856 and its threshold was 305.3775256361096: the 05:00–06:00 high 304.37 did not meet that old threshold. Recomputing 06:00 ATR and applying it backward to the preceding high would create a false early event.

An ATR continuation branch can arm a chronological threshold after recognizing the closed break/retest sequence. At the observed threshold event it must not remain vetoed solely because an earlier candle touched the level. The rule source specifies this scenario's branch, but no source establishes that every second break universally selects ATR continuation. Runtime selection must be causal and independently justified or learned on fitting partitions.

## 312: continuation of an already completed break

Original H1 caption explicitly notes the approach was not uninterrupted: attempts to go long were absorbed. After D1 closed, price had not gone far below the level; entry is after one ATR below the level. Level: 298.57570144908453.

- 2025-03-03 22:00–23:00: O 294.06, H 301.27, L 294.02, C 300.48.
- 23:00–00:00: O 300.48, H 300.55, L 292.75, C 295.04; this break is closed exactly at D1 confirmation.
- 2025-03-04 00:00–01:00: O 295.04, H 298.84, L 292.03, C 292.77; a wick retests the level and the bar closes below.
- ATR fixed at 01:00: 9.652. Pending short threshold: 288.92370144908455.

The short direction is correct. The negative learned score misses conditional readiness; the breakout filter is not blocking. The 01:00–02:00 low 279.26 is a retrospective range hit, not a known 01:00 signal or an exact fill. Breakout memory for a continuation algorithm needs closed context ending at the D1 boundary as well as subsequent H1 bars. This does not authorize trading before the D1 boundary.

## 308: far-side retest after a second breakout

Original H1 caption explicitly chooses an entry via a false break after the second breakout: the first break often fails and returns under the level. The saved author entry remains 15:00–16:00. Level: 242.7012952726168; supplied-line pixel support: 242.5828190900509–242.819829318332.

- First break 05:00–06:00 closes at 243.44 above the level.
- 07:00–08:00 closes at 240.99 below. At 09:00 the preceding H1 is wholly below; chop has ended on the approach side.
- Second break 12:00–13:00: O 240.17, H 247.30, L 240.17, C 246.01.
- 13:00–14:00: O 246.01, H 253.56, L 244.28, C 250.14; wholly above, a valid closed confirmation at 14:00.
- 14:00–15:00: O 250.14, H 250.14, L 242.47, C 243.27; closed retest pierces the full pixel-support band and returns above. Red body 6.87 / ATR-at-open 5.342 = 1.286 ATR.

At 15:00 the old state machine permits readiness through that body pullback, but its `trigger_armed` is false because the last close is above the level. It observes only a touch **from the approach side**, whereas this author's LP is a return/rejection **from the breakout side**. A closed-wick penetration and reclaim after a repeated break is a causal feature. A fresh intrabar dip-and-reclaim requires ordered observations; a completed future H1 range does not provide that ordering at its open.

The 15:00–16:00 bar later has L 239.47 and C 244.06, consistent with the marked LP, but its final values must remain excluded at 15:00. The already observed confirmation at 14:00 is not a proved invalid entry: this scenario has no verified earlier waiting labels. Do not call the 14:00 signal premature solely because the author preferred the later LP.

## 162: pre-D1 false break and near-zero learned score

The original image marks an intrabar short in the first hour after D1. Level: 0.41944502113594734; supplied pixel support: 0.4193399605658986–0.41955010802765497.

- 21:00–22:00: O 0.4206, H 0.4260, L 0.4186, C 0.4235.
- 22:00–23:00: O 0.4235, H 0.4252, L 0.4167, C 0.4194; close is within the line's pixel support.
- 23:00–00:00: O 0.4194, H 0.4212, L 0.4079, C 0.4130; a completed downward rejection before/at D1 close.

At 00:00, direction is short with long probability 0.00872. No half-ATR/chop veto is active. The candidate's score just below zero causes the regression. New full-bar confirmation is absent, since the last closed bar still straddled the level. A continuation/rejection feature using closed pre-D1 context is warranted. The supplied arrow alone does not define an exact generic intrabar entry threshold, so a ready state cannot be described as a proved fill. The next-hour high 0.415 is future at the decision boundary.

## 311: preserve completed full-bar confirmation

Level: 242.7397332305631; pixel-support lower edge: 242.6740396449388. After repeated level-straddling bars, 05:00–06:00 is O 240.46, H 241.26, L 238.80, C 239.52. Its high is decisively below both the point level and the pixel-support lower edge. At 06:00 the candle is complete. Both the candidate's existing post-chop logic and the explicit confirmation branch recognize it, consistent with the author's correction selecting the sixth bar and entry at opening of the seventh. Do not require a half-ATR opposite candle or a further level touch here.

## Implementation implications and limits

1. Keep setup readiness, armed price conditions, observed trigger events and fills as different outputs. A one-ATR threshold not yet reached is an armed condition, not an executed entry.
2. Preserve pre-D1 closed geometry for choosing continuation branches, while enforcing the D1 trade-permission boundary.
3. Represent approach-side retouch, breakout-side false-break retest, full-bar confirmation and ATR continuation separately. A global chop veto should not overwrite a distinct confirmed exit condition.
4. Use whole-path memory and causal crossing/reclaim features; never pass scenario IDs, author directions, correction metadata or final execution-bar OHLC to runtime selection.
5. Freeze ATR within each H1 and do not replay a newly lower threshold against earlier highs/lows. Need a current/chronological observation after recalculation.
6. A universal priority among ATR continuation, full-bar confirmation and LP retest is not specified in the saved author rules. Derive and evaluate an operational selector on fitting data, document conventions, and report regressions. Do not claim the issue solved merely by enabling every branch on an observed test case.
7. These cases have no verified negative wait states. Earlier unmarked hours cannot be used as false-positive labels. Exact minute and fill remain unverified.

## Sources read

- `TRAINING_HANDOFF.md`, `training/NEXT_MODEL_TASKS.json`, `training/TRAINING_STATE.json`.
- `training/market_v2/cases.jsonl`, `training/whole_approach_candidate/predictions.jsonl`.
- `training/anchor_reviews_market_154_409.jsonl`, `training/market_direction_pending_reviews.jsonl`.
- `training/author_h1_atr_corrections_20260928.json`, `training/user_scope.json` and the final-entry correction described in the handoff.
- Original images `images/1H_162.jpg`, `1H_307.jpg`, `1H_308.jpg`, `1H_311.jpg`, `1H_312.jpg`.
- Each case's `source_hourly_cache`, loaded through `load_case_history` so the prepared source checksum is enforced; ATR recomputed through `closed_hourly_atr`.

The existing saved predictions and their numeric scores above are the pre-unified-selector baseline. Subsequent implementation may produce different predictions; this audit does not overwrite those artifacts.
