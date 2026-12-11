"""Bounded reader regression against saved certificates; no pipeline rerun."""
from copy import deepcopy
import json
from pathlib import Path

import verify_full as review


def main():
    proposal_path = review.OUT / "origin_review/proposal_checks.json"
    market_path = review.T / "full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json"
    old_path = review.TRIAL / "snapshot.json"
    proposal = review.read(proposal_path)
    bars = review.read(market_path)["bars"]
    boundary = proposal["accepted_real_contract"]["boundary"]
    contact = boundary["comparison_known_index"]
    record = {"route": "origin_touch_separate_formation_and_priority_clocks",
              "subject_origin_index": contact, "contact_index": contact,
              "boundary": deepcopy(boundary)}
    old_paths = review.read(old_path)["breakout_attribution"]["late_ordinary_contacts"]["applied_paths"]
    checks = {
        "real_origin_certificate_has_no_formation_known_index": "formation_known_index" not in boundary,
        "real_origin_certificate_accepted_with_separate_clocks": review.path_clock_checks(record, bars) == (True, True),
        "all_saved_parent_late_paths_keep_prior_contract": bool(old_paths) and all(
            review.path_clock_checks(row, bars) == (True, True) for row in old_paths),
    }
    def refusal(name, change):
        altered = deepcopy(record)
        change(altered["boundary"])
        checks[name] = not all(review.path_clock_checks(altered, bars))
    refusal("origin_same_day_formation_refused", lambda b: b.update(known_index=contact))
    refusal("origin_wrong_source_prefix_refused", lambda b: b.update(source_closed_count=contact + 1))
    refusal("origin_wrong_verification_index_refused", lambda b: b.update(verification_known_index=contact))
    refusal("origin_future_proof_refused", lambda b: b["proof_indices"].append(contact))
    refusal("origin_missing_proof_refused", lambda b: b.pop("proof_indices"))
    refusal("origin_wrong_boundary_wick_refused", lambda b: b.update(price=b["price"] + 1))
    refusal("origin_changed_original_clock_refused", lambda b: b.update(known_at_ms=b["known_at_ms"] + review.DAY))
    refusal("origin_changed_comparison_clock_refused", lambda b: b.update(comparison_known_at_ms=b["comparison_known_at_ms"] + review.DAY))
    refusal("origin_changed_comparison_certificate_refused", lambda b: b["origin_closed_priority"]["proof_clock"].update(known_index=contact))
    refusal("origin_changed_comparison_cutoff_refused", lambda b: b["origin_closed_priority"].update(cutoff=contact))
    refusal("origin_unseparated_clocks_refused", lambda b: b.update(comparison_proof_clock_separate_from_boundary_clock=False))
    malformed_old = deepcopy(old_paths[0])
    malformed_old["boundary"].pop("formation_known_index")
    checks["old_late_missing_formation_proof_refused"] = not all(review.path_clock_checks(malformed_old, bars))
    sources = [Path(__file__), Path(review.__file__), proposal_path, market_path, old_path]
    result = {"schema": "full_review_clock_reader_regression_v1", "all_checks_passed": all(checks.values()),
              "checks": checks, "old_late_path_count": len(old_paths),
              "no_running_pipeline_outputs_read": True, "engine_runs": 0, "PN_runs": 0,
              "source_hashes": {path.relative_to(review.ROOT).as_posix(): review.sha(path) for path in sources}}
    (review.HERE / "clock_reader_checks.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result["checks"], ensure_ascii=False))
    return 0 if result["all_checks_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
