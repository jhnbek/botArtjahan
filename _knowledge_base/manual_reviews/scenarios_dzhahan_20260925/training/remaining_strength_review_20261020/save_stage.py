"""Persist rejected diagnostics and the pending question, not a new candidate."""
from copy import deepcopy
from datetime import datetime, timezone
from prepare import OUT, ROOT, T, BASE, PREFS, read, sha, rel, write


def main():
    reports = {}
    for name in ("chop_scope/review.json", "chop_scope/canonical_review.json",
                 "neighbor_scope/review.json", "replay_summary.json",
                 "independent_review.json", "selection_overrides_review.json"):
        data = reports[name] = read(OUT / name)
        assert data["all_checks_passed"], name
        for path, digest in data.get("source_hashes", {}).items():
            assert sha(ROOT / path) == digest, (name, path)
    for mode in ("local_projection", "full_own_window"):
        trial = read(OUT / mode / "report.json")
        evaluation = read(OUT / mode / "author_evaluation.json")
        assert trial["all_checks_passed"]
        assert trial["selected_removed"] == [] and trial["selected_added"] == [120321.0]
        assert not evaluation["passes_all_author_constraints"] and all(evaluation["integrity"].values())
        assert trial["counts"]["working"] == 24
        for path, digest in trial["source_hashes"].items():
            assert sha(ROOT / path) == digest, (mode, path)
    for path, expected_override in (
        (OUT / "baseline_combined_evaluation.json", []),
        (OUT / "full_own_window/combined_evaluation.json", ["A20261015_REMOVE120321"])):
        combined = read(path)
        assert not combined["passes_all_author_constraints"]
        assert combined["selection_overrides_evaluation"]["failed_selection_override_ids"] == expected_override
        assert all(combined["selection_overrides_evaluation"]["integrity"].values())
        assert combined["legacy_evaluation"]["failed_unary_ids"] == ["A20261019_APR6_EXISTS_WEAK_LOCAL"]
        for source_path, digest in combined["source_hashes"].items():
            assert sha(ROOT / source_path) == digest, source_path
    active, runtime = (read(OUT / name) for name in (
        "active_inputs_before.json", "runtime_before.json"))
    assert len(runtime) == 191
    assert all(sha(ROOT / p) == h for p, h in {**active, **runtime}.items())
    states = {name: read(T / name) for name in ("TRAINING_STATE.json", "NEXT_MODEL_TASKS.json")}
    for path in (ROOT / "AGENTS.md", ROOT / "TRAINING_HANDOFF.md", *(T / n for n in states)):
        assert sha(path) == sha(OUT / "source_checkpoint" / path.name), path
    questions = read(OUT / "questions.json")
    assert len(questions["pending"]) == 1
    question = questions["pending"][0]
    assert question["author_label"] == "unknown"
    assert all(s["current_level_research_candidate"] == BASE.name + "/candidate"
               and s["current_level_preference_source"] == PREFS.relative_to(T).as_posix()
               for s in states.values())
    next_action = (
        "Продолжить с remaining_strength_review_20261020/README.md. Активный исследовательский "
        "кандидат weak_68839_continuation_20261020/candidate и предпочтения v27 сохранены: "
        "23 рабочие линии. Проверены 598 опор; два scoring-only варианта канонического "
        "счётчика распила отвергнуты: 83 774,3 остаётся, возвращается удалённый автором "
        "120 321. Не активировать их по техническим PASS. Канонический счётчик учитывает "
        "собственный ЛП2, причинные часы и прежнюю область ATR-знаменателя; полная история "
        "до локального окна остаётся диагностикой. Соседние общие бары не устанавливают "
        "универсальную границу расстояния и не позволяют переносить декабрьское удержание "
        "85 211,1 назад. В дальнейших проверках обязательно использовать дополнительный "
        "evaluate_working_targets.py этого этапа с selection_overrides: прежний оценщик пропускал явное "
        "исключение 120 321. Это контроль авторских решений, не запрет цены в алгоритме. "
        "Новый вопрос о рабочей силе 80 092,3 / минимуме 20 сентября 2026 отправлен, "
        "ответ пока не получен; unknown не считать negative. График и вопрос в questions.json. "
        "Причины отказа от 83 774,3, декабрьского хвоста, 68 839, а также поправки "
        "к 7 июля уже известны — не спрашивать повторно. Следующие независимые задачи: "
        "самостоятельная сила и восстановление удержания после распила, исторические "
        "контакты, роли 97 963,2, остальные уровни и монеты. Минимум BTC 3,5% отменён; "
        "100 688 остаётся локальным, 101 333 слабый. Модель и 191 файл рабочего кода "
        "не менялись, общий разбор не завершён."
    )
    marker = "Продолжение BTC, 20 октября 2026: remaining_strength_review_20261020."
    for name in ("AGENTS.md", "TRAINING_HANDOFF.md"):
        path = ROOT / name
        text = path.read_text(encoding="utf-8-sig")
        assert marker not in text
        if name == "AGENTS.md":
            title, body = text.split("\n", 1)
            text = title + "\n\n" + marker + "\n" + next_action + "\n\n" + body.lstrip("\n")
        else:
            text = marker + "\n" + next_action + "\n\n" + text
        path.write_text(text, encoding="utf-8")
    progress = dict(
        id="BTC_remaining_strength_counter_review_20261020",
        updated_utc=datetime.now(timezone.utc).isoformat(),
        status="diagnostic_variants_rejected_evaluation_gap_closed_author_question_pending",
        report=OUT.name + "/README.md",
        questions=OUT.name + "/questions.json", pending_questions=1,
        working_before=23, active_working_after=23, experimental_working=24,
        experimental_wrong_addition=120321.0, remaining_working_failure=83774.3,
        supplementary_selection_evaluation=OUT.name + "/selection_overrides_review.json",
        active_research_candidate_changed=False, production_promoted=False,
        model_retrained=False, profit_evaluated=False, overall_goal_complete=False)
    preserved = ("current_level_research_candidate", "current_level_preference_source",
                 "current_level_working_selection", "current_level_author_evaluation")
    expected = {n: {k: s[k] for k in preserved} for n, s in states.items()}
    for name, state in states.items():
        state.update(
            updated_utc=progress["updated_utc"], current_next_action=next_action,
            current_level_author_bar_review=progress["report"],
            current_level_author_bar_questions=progress["questions"],
            current_level_pending_author_question=deepcopy(question),
            current_level_origin_diagnostics=OUT.name + "/replay_summary.json",
            current_level_chop_strength_review=OUT.name + "/chop_scope/canonical_review.json",
            current_level_supplementary_selection_evaluation=progress["supplementary_selection_evaluation"],
            current_level_combined_author_evaluation=OUT.name + "/baseline_combined_evaluation.json",
            current_level_author_evaluator=OUT.name + "/evaluate_working_targets.py",
            current_level_selection_hypothesis_status="continuation_fix_active_canonical_penalty_trials_rejected",
            latest_BTC_remaining_strength_progress=deepcopy(progress),
            current_standing_instructions_sha256=sha(ROOT / "AGENTS.md"),
            current_handoff_sha256=sha(ROOT / "TRAINING_HANDOFF.md"))
        state["current_pending_author_level_review"].update(
            status="awaiting_author_response_independent_work_continues",
            questions=progress["questions"], pending_ids=[question["id"]],
            independent_work_can_continue=True)
        state["current_next_actions"] = [deepcopy(progress)] + state.get("current_next_actions", [])
        for task in state.get("tasks", []):
            if task.get("id") == "reanalyze_all_author_levels_ultra_with_primary_KB":
                task.update(current_next_action=next_action, latest_report=progress["report"],
                            latest_research_progress=deepcopy(progress))
        write(T / name, state)
    checks = dict(
        all_source_bound_reports_pass=True,
        diagnostic_variants_not_activated=all(
            all(read(T / n)[k] == value for k, value in row.items())
            for n, row in expected.items()),
        active31_and_runtime191_files_unchanged=all(
            sha(ROOT / p) == h for p, h in {**active, **runtime}.items()),
        unknown_question_saved_without_new_label=all(
            read(T / n)["current_level_pending_author_question"]["author_label"] == "unknown"
            for n in states),
        tasks_and_handoff_saved_consistently=all(
            read(T / n)["current_handoff_sha256"] == sha(ROOT / "TRAINING_HANDOFF.md")
            and read(T / n)["current_standing_instructions_sha256"] == sha(ROOT / "AGENTS.md")
            for n in states),
        not_marked_complete=not progress["overall_goal_complete"])
    assert all(checks.values())
    write(OUT / "verification.json", dict(
        checks=checks, all_checks_passed=True, active_working_count=23,
        rejected_trial_working_count=24, new_pending_questions=1,
        report_check_counts={name: len(d.get("checks", {})) for name, d in reports.items()},
        model_retrained=False, production_promoted=False))
    paths = [p for p in OUT.rglob("*") if p.is_file() and "__pycache__" not in p.parts
             and p.name != "artifact_manifest.json"]
    paths.extend([ROOT / "AGENTS.md", ROOT / "TRAINING_HANDOFF.md", ROOT / ".gitignore",
                  *(T / n for n in states)])
    write(OUT / "artifact_manifest.json", {rel(p): sha(p) for p in paths})
    print(dict(saved=True, active_working=23, trials_rejected=2,
               pending_question=question["id"], model_unchanged=True))


if __name__ == "__main__":
    main()
