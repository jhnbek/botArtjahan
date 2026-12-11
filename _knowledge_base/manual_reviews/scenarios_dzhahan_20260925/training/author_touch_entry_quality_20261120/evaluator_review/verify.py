"""Bounded tests of the source-pointer adapter; never run a market selector."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import subprocess
import sys

sys.dont_write_bytecode = True
import evaluate_working_targets as adapter

HERE, OUT, ROOT, T = adapter.HERE, adapter.OUT, adapter.ROOT, adapter.T


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def rejects(call, message=None):
    try:
        call()
    except (ValueError, KeyError, IndexError, TypeError) as error:
        return message is None or str(error).startswith(message)
    return False


def main():
    checks = {}
    fixture = {"answers": [{"verbatim": "first"}, {"verbatim": "second"}],
               "nested": [["value"]], "a/b": {"~key": "escaped"},
               "a": {"": "trailing empty token"}, "": "empty key",
               "0": "dictionary zero", "question": "question", "answer": "answer"}
    fixture_path = HERE / "pointer_fixture.json"
    fixture_path.write_text(json.dumps(fixture, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    pointer = adapter.resolve_json_pointer
    checks["dictionary_pointer"] = pointer(fixture, "/question") == "question"
    checks["list_pointer_used_by_v41"] = pointer(fixture, "/answers/1/verbatim") == "second"
    checks["nested_lists"] = pointer(fixture, "/nested/0/0") == "value"
    checks["numeric_dictionary_key_not_array"] = pointer(fixture, "/0") == "dictionary zero"
    checks["escaped_reference_tokens"] = pointer(fixture, "/a~1b/~0key") == "escaped"
    checks["root_and_empty_key_are_distinct"] = pointer(fixture, "") == fixture and pointer(fixture, "/") == "empty key"
    checks["trailing_empty_key_is_not_stripped"] = pointer(fixture, "/a/") == "trailing empty token"
    for name, invalid in {
        "negative_index": "/answers/-1", "non_integer_index": "/answers/1.0",
        "noncanonical_leading_zero_index": "/answers/01", "append_token": "/answers/-",
        "out_of_range_index": "/answers/2", "huge_index": "/answers/" + "9" * 5000,
        "missing_key": "/answers/1/missing", "scalar_traversal": "/question/0",
        "missing_leading_slash": "answers/1", "invalid_escape": "/a~2b",
        "dangling_escape": "/a~", "non_string_pointer": None,
    }.items():
        checks[name + "_refused"] = rejects(lambda invalid=invalid: pointer(fixture, invalid))
    checks["empty_array_index_refused"] = rejects(lambda: pointer([], "/0"))

    module = adapter.patched_supplemental()
    preferences = {"sources": {"test": dict(path=adapter.rel(fixture_path),
        sha256=adapter.sha(fixture_path), json_pointer="/answers/1/verbatim", quote="second",
        question="question", answer="answer")}}
    label = {"source_id": "test"}
    checks["source_hash_quote_and_question_answer_validated"] = module.verify_override_source(preferences, label) == preferences["sources"]["test"]
    for field, value, message in (
        ("sha256", "0" * 64, "source_hash_mismatch"),
        ("quote", "forged", "source_quote_mismatch"),
        ("question", "forged", "source_question_mismatch"),
        ("answer", "forged", "source_answer_mismatch"),
        ("json_pointer", "/answers/3/verbatim", "source_pointer_array_index_out_of_bounds"),
    ):
        poisoned = deepcopy(preferences)
        poisoned["sources"]["test"][field] = value
        checks["source_" + field + "_tamper_refused"] = rejects(
            lambda poisoned=poisoned: module.verify_override_source(poisoned, label), message)
    poisoned = deepcopy(preferences)
    poisoned["sources"]["test"].update(sha256="0" * 64, json_pointer="invalid")
    checks["hash_validation_precedes_pointer_traversal"] = rejects(
        lambda: module.verify_override_source(poisoned, label), "source_hash_mismatch")

    baseline = OUT / "native_author_evaluation_v41.json"
    result = read(baseline)
    bound_before = {path: adapter.sha(ROOT / path) for path in result["source_hashes"]}
    prefs41 = read(OUT / "source_preferences_v41.json")
    prefs40_path = T / "author_116123_rejection_20261120/source_preferences_v40.json"
    prefs40 = read(prefs40_path)
    raw_path = adapter.PREV / "preselection.json"
    snapshot_path = adapter.PREV / "snapshot.json"
    working_path = adapter.PREV / "working_selection.json"
    raw, snapshot, working = [read(path) for path in (raw_path, snapshot_path, working_path)]
    frozen = adapter.load_module("_v41_unpatched_selection_overrides", adapter.FROZEN / "evaluate_selection_overrides.py")
    original40 = frozen.evaluate(prefs40, snapshot, working, symbol="BTCUSDT", interval="1d")
    patched40 = adapter.patched_supplemental().evaluate(prefs40, snapshot, working, symbol="BTCUSDT", interval="1d")
    checks["all_v40_supplemental_results_exactly_unchanged"] = original40 == patched40
    checks["supplemental_evaluate_is_frozen_function"] = (
        Path(module.evaluate.__code__.co_filename).resolve() == Path(frozen.__file__).resolve()
        and module.evaluate.__code__.co_code == frozen.evaluate.__code__.co_code)
    checks["source_read_hash_function_is_frozen"] = module.read.__code__.co_code == frozen.read.__code__.co_code
    checks["unpatched_v41_failure_reproduced"] = rejects(
        lambda: frozen.evaluate(prefs41, snapshot, working, symbol="BTCUSDT", interval="1d"))
    # Independent direct invocation of the unchanged legacy evaluator, including
    # all earlier unary, pair, manual, scoped-origin and input-integrity checks.
    sources = adapter.legacy.Sources(ROOT)
    p, r, s, w = [sources.read(path) for path in (
        OUT / "source_preferences_v41.json", raw_path, snapshot_path, working_path)]
    direct_legacy = adapter.legacy.evaluate(p, r, s, w, sources, offset=152)
    checks["complete_legacy_result_matches_direct_frozen_evaluator"] = direct_legacy == result["legacy_evaluation"]
    checks["all_legacy_constraints_pass"] = direct_legacy["passes_all_author_constraints"] is True
    extra = result["selection_overrides_evaluation"]
    expected = {"A20261120_REMOVE116123_WEAKER_THAN114710",
                "A20261120_REMOVE114061_NEIGHBOR114710_ENTRY_QUALITY"}
    checks["exactly_two_expected_override_failures"] = set(extra["failed_selection_override_ids"]) == expected and len(extra["failed_selection_override_ids"]) == 2
    checks["baseline_21_and_working_file_integrity_pass"] = extra["working_count"] == 21 and all(extra["integrity"].values())
    checks["combined_quality_is_false_not_a_runtime_error"] = result["passes_all_author_constraints"] is False
    checks["no_existence_or_origin_labels_added"] = extra["foundation_existence_rejected"] is False and extra["new_BSU_labels_created"] is False and extra["runtime_blacklist_created"] is False
    bad_working = deepcopy(working)
    bad_working["as_of_ms"] -= 1
    bad_integrity = adapter.patched_supplemental().evaluate(prefs41, snapshot, bad_working, symbol="BTCUSDT", interval="1d")
    checks["working_asof_integrity_guard_preserved"] = bad_integrity["integrity"]["working_asof_matches"] is False and bad_integrity["passes"] is False
    bad_working = deepcopy(working)
    bad_working["selection"] = bad_working["selection"][1:]
    bad_integrity = adapter.patched_supplemental().evaluate(prefs41, snapshot, bad_working, symbol="BTCUSDT", interval="1d")
    checks["working_kept_audit_identity_guard_preserved"] = bad_integrity["integrity"]["working_identities_match_kept_audit"] is False and bad_integrity["passes"] is False

    cli_output = HERE / "cli_evaluation.json"
    completed = subprocess.run([sys.executable, "-X", "utf8", "-B", str(HERE / "evaluate_working_targets.py"),
        "--symbol", "BTCUSDT", "--interval", "1d", "--output", str(cli_output)],
        capture_output=True, text=True, encoding="utf-8", cwd=ROOT)
    checks["cli_returns_one_for_failed_constraints"] = completed.returncode == 1
    checks["cli_repeat_is_exact"] = cli_output.exists() and read(cli_output) == result
    checks["all_recorded_source_hashes_current"] = bound_before == result["source_hashes"]
    checks["all_recorded_inputs_and_frozen_scripts_unchanged"] = all(adapter.sha(ROOT / path) == digest for path, digest in bound_before.items())

    bindings = dict(result["source_hashes"])
    for path in (HERE / "verify.py", fixture_path, baseline, cli_output, prefs40_path,
                 OUT / "author_answers.json", OUT / "lp_entry_confirmation.json"):
        bindings[adapter.rel(path)] = adapter.sha(path)
    report = dict(
        schema="stage_local_json_pointer_evaluator_review_v1",
        checks=checks, all_checks_passed=all(checks.values()), source_hashes=bindings,
        implementation_scope="Only source JSON Pointer traversal supports arrays; frozen scoring, selectors, labels and legacy constraint functions are unchanged.",
        source_pointer_contract="RFC 6901 string pointers; root, escaped and empty keys; canonical nonnegative in-range array indices; invalid references fail closed.",
        original_failure="The frozen source verifier indexed lists with string tokens at /answers/1/verbatim.",
        baseline=dict(working_count=extra["working_count"], legacy_constraints_pass=True,
            failed_selection_override_ids=extra["failed_selection_override_ids"],
            passes_all_author_constraints=False),
        algorithm_candidate_promoted=False, runtime_or_preferences_changed=False,
        selector_or_PN_recomputed=False,
        limitations=["Evaluation-only adapter; passing its tests does not repair the two baseline working-selection failures.",
                     "The unchanged combined evaluator does not claim to evaluate every role annotation, entry rule, historical catalog area or trading outcome."],
        repeat_cli=".venv/Scripts/python.exe -X utf8 -B " + adapter.rel(HERE / "evaluate_working_targets.py") + " --symbol BTCUSDT --interval 1d --output " + adapter.rel(baseline),
        candidate_cli="Use the same CLI with explicit --preselection, --snapshot, --working-selection and --output paths; --preselection-offset defaults to 152.",
    )
    (HERE / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(dict(checks=len(checks), all_checks_passed=report["all_checks_passed"],
        failed_checks=[key for key, value in checks.items() if not value],
        report_sha256=adapter.sha(HERE / "report.json"))))
    return 0 if report["all_checks_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
