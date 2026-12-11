"""Add the already recorded J237 rejection to exact working-selection checks."""
from copy import deepcopy
import hashlib
import importlib.util
from pathlib import Path
import sys
from prepare import OUT, T, ROOT, BASE, RAW, read, sha, rel, write


def main():
    source_path = ROOT/"_knowledge_base/user_level_feedback.jsonl"
    text = source_path.read_text(encoding="utf-8-sig").splitlines()[236]
    import json
    record = json.loads(text)
    review_path = OUT/"j237_review.json"
    review = read(review_path)
    assert review["all_checks_passed"]
    author = review["author_fact"]
    assert hashlib.sha256(text.encode("utf-8")).hexdigest() == author["record_line_sha256"]
    assert record["action"] == "hide_robot_level" and record["price"] == 95700.1
    assert record["bsu"]["time"][:10] == "2025-05-03"
    assert record["note"] == author["note"] == "нету сильной реакции от уровня"
    write("historical_J237_source.json", dict(
        source=rel(source_path), source_sha256=sha(source_path), physical_line=237,
        original_record_line_sha256=author["record_line_sha256"],
        original_record=record, source_review=rel(review_path), source_review_sha256=sha(review_path),
        scope="Historical author decision restored to explicit evaluation, not a new author answer.",
        current_late_reaction_question_answered=False))
    frozen_source = OUT/"historical_J237_source.json"
    parent_path = T/"local_level_revision_20261020/source_preferences_v22.json"
    parent = read(parent_path)
    prefs = deepcopy(parent)
    source_id = "J237_20260925_MAY3_WORKING_REJECTION"
    assert source_id not in prefs["sources"]
    prefs["sources"][source_id] = dict(path=rel(frozen_source), sha256=sha(frozen_source),
                                     source_type="historical_author_journal_record",
                                     original_recorded_at=record["recorded_at"])
    bars = read(RAW)["bars"]
    i, b = next((i, b) for i, b in enumerate(bars) if b["open_time"][:10] == "2025-05-03")
    assert b["low"] == record["price"]
    label = dict(
        id=source_id, type="author_scoped_exact_origin_working_selection_only",
        status="existing_author_journal_rejection_explicitly_evaluated",
        symbol=record["symbol"], exchange=record["exchange"], market="linear",
        interval=record["interval"], price=record["price"], bsu_date="2025-05-03", wick="L",
        author_source_ids=[source_id],
        observed_origin_identity=dict(
            source_path=rel(RAW), source_sha256=sha(RAW), json_pointer=f"/bars/{i}",
            open_time_ms=b["open_time_ms"], bar_open_UTC=b["open_time"],
            actual_close_time_ms=b["open_time_ms"]+86400000,
            OHLC={k:b[k] for k in ["open","high","low","close"]},
            wick="low", observed_wick_price=b["low"], price_identity_exact=True),
        existence=None, existence_supervised=False, working_selection=False, selection_label=0,
        exact_working_selection_evaluation_eligible=True,
        exact_source_paragraph=record["note"], original_reason_labels=record["reason_labels"],
        label_basis="Explicit hide_robot_level at the exact price and BSU in historical J237.",
        available_to_training_after_author_reply_only=True,
        author_reply_available_at=record["recorded_at"],
        runtime_price_blacklist_authorized=False, universal_all_context_price_rejection=False,
        raw_candidate_deletion_authorized=False, no_new_numeric_threshold=True,
        exact_pairwise_training_eligible=False, pairwise_label=None,
        late_reaction_attribution_still_awaiting_author=True)
    prefs["author_scoped_origin_selection_reviews"].append(label)
    prefs["parent_binding"] = dict(path=rel(parent_path), sha256=sha(parent_path))
    prefs["version_note"] = "v23 exposes the previously known J237 selection failure as an explicit exact-origin check; v22 author decisions remain unchanged."
    prefs["v23_extension"] = dict(
        legacy_label_registered=source_id, new_author_answer=False,
        reason="The earlier result listed J237 only under known_extra_failures_not_hidden.",
        model_or_selector_changed=False, author_current_decisions_preserved=True,
        existence_negative_inferred=False, full_corpus_label_coverage_claimed=False)
    changed = {"sources", "author_scoped_origin_selection_reviews", "parent_binding", "version_note"}
    assert all(prefs[k] == v for k, v in parent.items() if k not in changed)
    assert prefs["author_scoped_origin_selection_reviews"][:-1] == parent["author_scoped_origin_selection_reviews"]
    assert all(prefs["sources"][k] == v for k, v in parent["sources"].items())
    write("source_preferences_v23.json", prefs)

    # Reuse the exact-date/price/wick evaluator, not a price-only blacklist.
    path = T/"confirmed_limit_strength_20261019/evaluate_working_targets.py"
    old_prepare = sys.modules.pop("prepare")
    sys.path.insert(0, str(path.parent))
    try:
        spec = importlib.util.spec_from_file_location("_legacy_exact_evaluator", path)
        evaluator = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(evaluator)
    finally:
        sys.path.pop(0)
        sys.modules["prepare"] = old_prepare
    sources = evaluator.Sources(ROOT)
    inputs = [OUT/"source_preferences_v23.json"]+[BASE/"result"/n for n in
              ["preselection.json", "snapshot.json", "working_selection.json"]]
    pref, raw, snapshot, working = [sources.read(p) for p in inputs]
    result = evaluator.evaluate(pref, raw, snapshot, working, sources)
    assert result["failed_unary_ids"] == ["A20261019_APR6_EXISTS_WEAK_LOCAL"]
    assert result["failed_scoped_selection_ids"] == [source_id]
    assert result["exact_pairs_pass"] and len(result["exact_pairs"]) == 10
    assert not result["passes_all_author_constraints"]
    for p in [path, evaluator.PARENT_PATH, evaluator.parent.LEGACY_PATH, Path(__file__)]:
        sources.read(p, parse=False)
    result.update(
        source_bindings=sources.bindings,
        expected_remaining_failures=dict(working_selection=[83774.3, 95700.1],
                                        role_recognition=["97963.2 ordinary Nov13 confirmation"]),
        new_regression=False,
        interpretation="Known failure is now automatically checked; neither selection output nor trading performance changed.",
        active_algorithm_changed=False, full_selection_rerun=False, model_retrained=False)
    write("author_evaluation.json", result)
    write("evaluation_registration_checks.json", dict(
        all_checks_passed=True,
        checks=dict(
            source_line_exact=True, source_BSU_and_OHLC_exact=True,
            previous_v22_labels_preserved=True, latest_local100688_decision_preserved=True,
            old_exclusion100688_not_reactivated=True,
            existing_J237_failure_exposed=True, Apr6_failure_still_visible=True,
            old10_pairs_pass=True, raw_existence_not_supervised=True),
        known_algorithm_failures_resolved=False,
        source_hashes={rel(p):sha(p) for p in
                       [source_path, frozen_source, review_path, parent_path, RAW, Path(__file__)]}))
    print(dict(preferences="v23", existing_J237_failure_explicit=True,
               failed_working_prices=[83774.3, 95700.1], previous_pairs_pass=10,
               no_algorithm_change=True))


if __name__ == "__main__":
    main()
