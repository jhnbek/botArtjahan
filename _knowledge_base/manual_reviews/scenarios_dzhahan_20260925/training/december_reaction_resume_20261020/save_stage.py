"""Save verified research progress without promoting the rejected selector."""
from copy import deepcopy
from datetime import datetime, timezone
from prepare_stage import OUT, T, ROOT, read, sha, write


def main():
    report_paths = [
        "source_scope/review.json", "geometry/review.json",
        "historical_contacts/review.json", "boundary_scan/report.json",
        "replay/report.json", "replay/independent_review.json",
    ]
    reports = {}
    for name in report_paths:
        data = reports[name] = read(OUT / name)
        assert data["all_checks_passed"], name
        assert all(data["checks"].values()), name
        for path, digest in data.get("source_hashes", {}).items():
            assert sha(ROOT / path) == digest, (name, path)
    evaluation = read(OUT / "replay/author_evaluation.json")
    assert all(evaluation["integrity"].values())
    assert not evaluation["passes_all_author_constraints"]
    replay = reports["replay/report.json"]
    assert not replay["old10_pass"]
    assert not replay["decision"]["active_candidate_switch_allowed"]
    assert replay["counts"]["baseline_working"] == 25
    assert replay["counts"]["working"] == 21
    runtime = read(OUT / "runtime_before.json")
    active = read(OUT / "active_inputs_before.json")
    assert len(runtime) == 191
    assert all(sha(ROOT / p) == h for p, h in {**runtime, **active}.items())
    state_paths = [T / "TRAINING_STATE.json", T / "NEXT_MODEL_TASKS.json"]
    states = {p.name: read(p) for p in state_paths}
    for path in [ROOT / "AGENTS.md", ROOT / "TRAINING_HANDOFF.md", *state_paths]:
        assert sha(path) == sha(OUT / "source_checkpoint" / path.name), path
    questions = read(OUT / "questions.json")
    assert len(questions["pending"]) == 1
    q = questions["pending"][0]
    preferences = "post_PN_continuation_20261020/source_preferences_v26.json"
    candidate = "contact_density_review_20261020/candidate"
    assert all(s["current_level_preference_source"] == preferences for s in states.values())
    assert all(s["current_level_research_candidate"] == candidate for s in states.values())
    next_action = (
        "Продолжить с december_reaction_resume_20261020/README.md; предпочтения v26 и "
        "активный contact_density_review_20261020/candidate сохранены, 25 рабочих линий. "
        "Наблюдатель historical_contacts восстанавливает контакты всех598 цен по полной "
        "закрытой истории; для85211.1 распознаны Feb28/Mar8/Mar16/Apr18, первые3 до "
        "окна152. Это quote-conditioned геометрия, не раннее обнаружение ноябрьской "
        "опоры и не подключённая оценка силы. Общий shadow replay на121 датах359 "
        "эпизодов отклонён:25→21, убраны83774.3/95700.1, но потеряны принятые уровни "
        "и возвращены отвергнутые; только5/10 прежних сравнений. Не активировать "
        "его по техническим PASS. Сначала проверять самостоятельную рабочую значимость "
        "исторической границы, не любое найденное зеркало. Вопрос по68839/Low8Feb2026 "
        "с касаниями26Feb/20Aug отправлен, ответ ещё не получен; unknown≠negative. "
        "Не повторять вопросы Dec1/July7. ForeignLP не отменяет обычного подтверждения "
        "другой линии; Sep18/117896.7 сохраняется. Held85211 Nov24/Dec16/17 известен "
        "лишь послеDec17. PostPNcontinuationv26 сохраняется. 100688 локальный, "
        "101333 слабый; минимумBTC3.5% отменён. Модель не менялась, общий разбор не завершён."
    )
    marker = "Продолжение BTC, 20 октября 2026: december_reaction_resume_20261020."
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
        id="BTC_december_reaction_and_historical_contacts_20261020",
        updated_utc=datetime.now(timezone.utc).isoformat(),
        status="historical_contacts_verified_general_partition_rejected_author_question_pending",
        report=OUT.name + "/README.md",
        historical_contacts_review=OUT.name + "/historical_contacts/review.json",
        boundary_scan=OUT.name + "/boundary_scan/report.json",
        shadow_replay=OUT.name + "/replay/report.json",
        author_evaluation=OUT.name + "/replay/author_evaluation.json",
        questions=OUT.name + "/questions.json",
        active_candidate_changed=False, preferences_changed=False, active_working_count=25,
        rejected_trial_working_count=21, prior_pairs_passed_in_trial=5,
        model_retrained=False, production_promoted=False, profit_evaluated=False,
        pending_questions=1, overall_goal_complete=False)
    for name, state in states.items():
        state.update(
            updated_utc=progress["updated_utc"], current_next_action=next_action,
            current_level_author_bar_review=progress["report"],
            current_level_author_bar_questions=progress["questions"],
            current_level_pending_author_question=deepcopy(q),
            current_level_historical_contact_review=progress["historical_contacts_review"],
            current_level_selection_hypothesis_status="broad_prefix_boundary_partition_rejected_regression",
            latest_BTC_december_reaction_progress=deepcopy(progress),
            current_standing_instructions_sha256=sha(ROOT / "AGENTS.md"),
            current_handoff_sha256=sha(ROOT / "TRAINING_HANDOFF.md"))
        state["current_pending_author_level_review"].update(
            status="one_new_BTC_boundary_question_pending",
            questions=progress["questions"], pending_ids=[q["id"]])
        state["current_next_actions"] = [deepcopy(progress)] + state.get("current_next_actions", [])
        for task in state.get("tasks", []):
            if task.get("id") == "reanalyze_all_author_levels_ultra_with_primary_KB":
                task.update(current_next_action=next_action, latest_report=progress["report"],
                            latest_research_progress=deepcopy(progress))
        write(T / name, state)
    checks = dict(
        all_six_reports_pass_technical_checks=True,
        trial_fails_author_quality_and_is_rejected=not evaluation["passes_all_author_constraints"]
            and not replay["decision"]["active_candidate_switch_allowed"],
        active_candidate_and_preferences_preserved=all(
            read(T / n)["current_level_research_candidate"] == candidate
            and read(T / n)["current_level_preference_source"] == preferences for n in states),
        runtime191_and_active_inputs_unchanged=all(
            sha(ROOT / p) == h for p, h in {**runtime, **active}.items()),
        one_new_question_preserved=len(read(OUT / "questions.json")["pending"]) == 1,
        saved_handoff_and_standing_hashes_match=all(
            read(T / n)["current_standing_instructions_sha256"] == sha(ROOT / "AGENTS.md")
            and read(T / n)["current_handoff_sha256"] == sha(ROOT / "TRAINING_HANDOFF.md")
            for n in states))
    assert all(checks.values())
    write(OUT / "verification.json", dict(
        checks=checks, all_checks_passed=True,
        scope="Research/checkpoint integrity; failed shadow variant is not activated.",
        report_check_counts={n: len(d["checks"]) for n, d in reports.items()}))
    paths = [p for p in OUT.rglob("*") if p.is_file() and "__pycache__" not in p.parts
             and p.name != "artifact_manifest.json"]
    paths += [ROOT / "AGENTS.md", ROOT / "TRAINING_HANDOFF.md", ROOT / ".gitignore", *state_paths]
    write(OUT / "artifact_manifest.json",
          {p.relative_to(ROOT).as_posix(): sha(p) for p in paths})
    print(dict(saved=True, active=25, rejected_trial=21, pending_questions=1,
               preferences="v26", model_unchanged=True))


if __name__ == "__main__":
    main()
