# Execution-policy supervision audit — 2026-10-02

The available fitting supervision does **not** support training and validating an automatic choice between entry at full-H1 confirmation and waiting for the 0.2–0.3% zone. There are no confirmed fitting or validation positives for the latter policy. The two explicit examples, 159 and 283, remain in the test split. Neither was used to fit a model.

This audit adds eight original-image transcriptions to the previous eighteen. The 26 unique fitting cases comprise 20 train and six validation cases. Five of the new cases explicitly permit full-H1 confirmation: 32, 38, 219, 357 and 368. Across all 26 transcriptions, that gives eight train and three validation positive permissions for entry at confirmation. These are partial permissions; an unmentioned alternative is unknown, not a negative target.

| New case | Split | Source instruction preserved |
| --- | --- | --- |
| 32 | train | Entry at a complete H1 below the level after a two-bar false breakout |
| 38 | train | Entry as soon as H1 confirms above the level after trading around it |
| 45 | train | Close of the selected near-level bar **or** false breakout |
| 92 | train | Wait nearer the level after a distant D1 close; caption names **0.5%** |
| 219 | validation | H1 confirms below after sticking to the level without LP reaction |
| 357 | validation | Full-H1 confirmation after a PN approach; initial breakout deferred |
| 368 | validation | One H1 ATR **or** a full H1 below the level |
| 376 | validation | Short after one H1 ATR; a separate long LP rejected for distance >1% |

All eight original images were visually inspected and their SHA-256 values matched the validated preparation sources. All eight prepared entry anchors are earlier than the latest 30-hour expiry. No entry times were relabelled by this transcription. The existing 95 correction to 03:00, the 195 prior-ATR/chop clarification, the optional 159 policy, and the corrected 283 zone entry take precedence over older labels.

159 permits immediate confirmation and optional later entry in the zone. It is not an exclusive zone class. 283 now requires the full H1 followed by an observed price in the zone; its old immediate-D1 label is withdrawn for evaluation. The author has not yet supplied a general rule changing 129 or 195 to mandatory zone waiting. That unresolved question is handled separately by the parent task; no pending answer was assumed here.

The 92 instruction cannot supply the missing target-class example: it names 0.5%, concerns D1 permission, and retrospectively selects a closest bar. Likewise the <1% statement in 376 concerns a different long false-breakout alternative. Author instructions for 156/171/177/292/310 concern D1 false-breakout routing and are kept separate.

Screening the `hourly_entry` and `annotations` text fields of all 404 validated cases finds no literal 0.2 or 0.3 and only one literal 0.5 (92). This is a search of saved descriptions, not exhaustive OCR of all original images. It identifies missing established supervision; it does not prove that no untranscribed original instruction could exist.

Files:

- `reviewed_caption_policy_labels.json`: eight new original captions, positive alternatives, image hashes, and limits.
- `partial_policy_index.json`: the previous 18 plus the new eight, with held-out author examples separately recorded.
- `caption_search_inventory.json`: reproducible text-only search and candidate inventory; search matches are not labels.
- `policy_supervision_audit.json`: split counts, latest-author/30-hour reconciliation, feasibility conclusion and source hashes.
- `audit_sources.py`: validates the 404 prepared cases, checks all 26 caption-image hashes, and regenerates the audit files without fitting any model.

Run from the repository root:

```powershell
.\.venv\Scripts\python.exe _knowledge_base\manual_reviews\scenarios_dzhahan_20260925\training\policy_supervision_20261002\audit_sources.py
```

No runtime, frozen baseline, source labels, model weights, or root checkpoint files were changed. Do not build a binary selector by treating all unmentioned policies as negatives, fitting the held-out examples, or choosing a distance/colour threshold to separate these scenario IDs.
