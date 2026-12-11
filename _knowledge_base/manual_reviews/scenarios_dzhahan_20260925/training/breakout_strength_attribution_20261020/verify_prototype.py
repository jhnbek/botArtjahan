"""Run independent arithmetic tests and verify the bounded research scope."""
import importlib.util
import io
from pathlib import Path
import unittest
from prepare import OUT, T, ROOT, read, write, sha, rel


def main():
    helper = OUT/"proposal/causal_breakout_observer.py"
    assert sha(helper) == "abd5d5c3185f324152f47664a4d77b9251bc891d19261112b6ee8a73643c9a5d"
    test_path = OUT/"test_breakout_path.py"
    spec = importlib.util.spec_from_file_location("_path_tests", test_path)
    tests = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tests)
    log = io.StringIO()
    result = unittest.TextTestRunner(stream=log, verbosity=2).run(
        unittest.defaultTestLoader.loadTestsFromModule(tests))
    (OUT/"tests.log").write_text(log.getvalue(), encoding="utf-8")
    assert result.wasSuccessful() and result.testsRun == 14, log.getvalue()
    sources = {}
    for name, expected in [
        ("source_review.json", "bc05e49d11973add5073cc0db664f001b339e2475633b9f3c47598bc810f5bd5"),
        ("mechanism_review.json", "cf98291b8669bb0626172f99b1194516a1c0e05657449fffb756227ac0f4922a"),
    ]:
        path = OUT/name
        assert sha(path) == expected, name
        data = read(path)
        assert data["all_checks_passed"] and all(data["checks"].values())
        assert all(sha(ROOT/p) == h for p,h in data["source_hashes"].items())
        sources.update(data["source_hashes"])
        sources[rel(path)] = sha(path)
    mechanism = read(OUT/"mechanism_review.json")
    assert mechanism["decision"]["ready_strength_consumer"] is False
    assert all(v is False for v in mechanism["decision"]["target_case_causal_native_boundary_found"].values())
    evaluation = read(OUT/"baseline_author_evaluation.json")
    assert evaluation["failed_unary_ids"] == ["A20261019_APR6_EXISTS_WEAK_LOCAL"]
    assert evaluation["failed_scoped_selection_ids"] == ["J237_20260925_MAY3_WORKING_REJECTION"]
    assert evaluation["exact_pairs_pass"] and len(evaluation["exact_pairs"]) == 10
    for path,h in evaluation["source_bindings"].items():
        assert sha(ROOT/path) == h
    before = read(OUT/"active_inputs_before.json")
    runtime = read(OUT/"runtime_before.json")
    assert all(sha(ROOT/p) == h for p,h in {**before, **runtime}.items())
    for p in [test_path, helper, OUT/"tests.log", OUT/"baseline_author_evaluation.json",
              OUT/"register_reply.py", OUT/"source_preferences_v24.json", Path(__file__)]:
        sources[rel(p)] = sha(p)
    write("prototype_verification.json", dict(
        all_checks_passed=True,
        tests=dict(run=result.testsRun, errors=len(result.errors), failures=len(result.failures)),
        source_review_checks=12, mechanism_checks=19,
        expected_baseline_working_failures=[83774.3,95700.1],
        old10_exact_pairs_pass=True,
        historical_upper_geometry_april_is_retrospective=True,
        actual_candidate_availability_in_april_not_claimed=True,
        May_upper_boundary_not_invented=True,
        raw_candidate_and_active_selector_changed=False,
        technical_tests_are_not_algorithm_accuracy_or_profit=True,
        automatic_target_repair_complete=False,
        source_hashes=sources))
    print(dict(tests_passed=result.testsRun, source_checks=12, mechanism_checks=19,
               active_selector_unchanged=True, automatic_target_repair_complete=False))


if __name__ == "__main__":
    main()
