# Withdrawn260 direction-lock experiment; retained audit evidence

The experimental daily LONG260 binding in `reviewed_daily_direction_inputs.json`
is withdrawn and was never connected to the published runtime inputs. Do not reuse
`evaluate_direction_resume.py` outputs as current rule verification or as improved
model quality. Exact reason and hashes: `withdrawn_experiment_status.json`.

The latest author clarification requires H1 direction selection when D1 votes tie.
It does not make an early approved LONG a whole-day LONG restriction. The author
then identified no reaction in the first three H1 and ambiguous subsequent chop,
allowing exclusion of260 if its processing is too complex.

Read-only source audits remain valid within their stated scope:
`author_D1_tie_clarification.json`, `author260_no_reaction_context.json`,
`entry_target_semantics_audit.json`, `scenario260_exclusion_scope_audit.json`.
The full case and all predictions remain stored for diagnostic review.
Current continuation: `../d1_tie260_quarantine_20261008/README.md`.
