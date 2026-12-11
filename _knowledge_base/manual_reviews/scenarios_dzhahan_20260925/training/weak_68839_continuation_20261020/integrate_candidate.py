"""Build an isolated research candidate and verify its native selection."""
from copy import deepcopy
import inspect
import shutil
from pathlib import Path
from register_reply import OUT, T, ROOT, BASE, read, sha, rel, write
from replay import module


def main():
    trial = read(OUT / "replay_report.json")
    evaluation = read(OUT / "candidate_author_evaluation.json")
    assert trial["all_checks_passed"] and trial["old10_pass"]
    assert trial["selected_removed"] == [68839.0, 95700.1] and not trial["selected_added"]
    assert all(evaluation["integrity"].values())
    assert evaluation["exact_pairs_pass"] and evaluation["manual_working_targets_pass"]
    assert evaluation["scoped_selection_pass"]
    assert evaluation["failed_unary_ids"] == ["A20261019_APR6_EXISTS_WEAK_LOCAL"]
    candidate = OUT / "candidate"
    assert not candidate.exists(), "Do not overwrite an existing candidate"
    shutil.copytree(BASE / "candidate", candidate, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    shutil.copyfile(OUT / "geometry/proposal.py", candidate / "engine/continuation_context.py")
    selection_path = candidate / "engine/level_selection.py"
    source = selection_path.read_text(encoding="utf-8")
    needle = "    return contexts\n"
    assert source.count(needle) == 1
    source = source.replace(needle, (
        "    # Separate an ordinary breakout's continuation from an independent\n"
        "    # rejection. Own LP/LP2 returns and clean holding remain intact.\n"
        "    from .continuation_context import separate_continuation_tail_contexts\n"
        "    contexts, _ = separate_continuation_tail_contexts(bars, price, events, contexts)\n"
        "    return contexts\n"))
    selection_path.write_text(source, encoding="utf-8")
    changed_code = []
    for path in candidate.rglob("*"):
        if path.is_file() and "__pycache__" not in path.parts:
            previous = BASE / "candidate" / path.relative_to(candidate)
            if not previous.exists() or sha(path) != sha(previous):
                changed_code.append(path.relative_to(candidate).as_posix())
    assert sorted(changed_code) == ["engine/continuation_context.py", "engine/level_selection.py"]
    fixture = module(T / "confirmed_limit_strength_20261019/mechanism_experiment.py",
                     "_integrated_continuation_fixture")
    fixture_source = inspect.getsource(fixture.fixture)
    needle = "T/'author_reaction_priority_20261016/source_preferences_v13.json'"
    assert fixture_source.count(needle) == 1
    namespace = dict(fixture.__dict__, BASE=BASE, PREFS_PATH=OUT / "source_preferences_v27.json")
    exec(compile(fixture_source.replace(needle, "PREFS_PATH"), "<integrated_fixture>", "exec"), namespace)
    c = namespace["fixture"](candidate)
    levels, selected, audit = fixture.replay(c, c["selection"].select_working_levels)
    actual = c["h"].rebase_bar_indices(audit, c["offset"])
    expected = read(OUT / "result/snapshot.json")["selection_audit"]
    original_profiles = {r["price"]: r.get("structure") for r in c["rows"]}
    for name in ("preselection.json", "historical_PN_context.json"):
        shutil.copyfile(BASE / "result" / name, OUT / "result" / name)
    checks = dict(
        native_candidate_exactly_matches_all598_shadow_audits=actual == expected and len(actual) == 598,
        native_working23_matches_shadow={x.price for x in selected}
            == {a["price"] for a in expected if a["decision"] == "kept"} and len(selected) == 23,
        native_geometric_profiles_unchanged=all(x.structure == original_profiles[x.price] for x in levels),
        only_two_research_code_files_changed=len(changed_code) == 2,
        preselection_byte_identical=sha(OUT / "result/preselection.json")
            == sha(BASE / "result/preselection.json"),
        PN_context_byte_identical=sha(OUT / "result/historical_PN_context.json")
            == sha(BASE / "result/historical_PN_context.json"),
        original_active_inputs_unchanged=all(
            sha(ROOT / p) == h for p, h in read(OUT / "active_inputs_before.json").items()),
        production_runtime191_unchanged=all(
            sha(ROOT / p) == h for p, h in read(OUT / "runtime_before.json").items()))
    paths = [Path(__file__), OUT / "geometry/proposal.py", OUT / "replay_report.json",
             OUT / "candidate_author_evaluation.json", OUT / "result/snapshot.json",
             OUT / "result/preselection.json", OUT / "result/historical_PN_context.json",
             OUT / "result/working_selection.json"]
    paths.extend(p for p in candidate.rglob("*") if p.is_file() and "__pycache__" not in p.parts)
    write("integration_review.json", dict(
        checks=checks, all_checks_passed=all(checks.values()), changed_code=changed_code,
        research_candidate_ready=all(checks.values()), working_count=23,
        production_promoted=False, model_retrained=False,
        source_hashes={rel(p): sha(p) for p in paths}))
    print(dict(checks=len(checks), passed=all(checks.values()), native_working=23,
               changed_code=changed_code, production_promoted=False))
    assert all(checks.values())


if __name__ == "__main__":
    main()
