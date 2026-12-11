"""Activate only the verified research version; keep production/model unchanged."""
from copy import deepcopy
from datetime import datetime, timezone
import json
from register_reply import OUT, T, ROOT, BASE, PARENT, read, sha, rel, write


def main():
    reports = {}
    for name in ("registration.json", "source_scope/review.json", "geometry/review.json",
                 "replay_report.json", "integration_review.json", "independent_review.json"):
        data = reports[name] = read(OUT / name)
        assert data["all_checks_passed"] and all(data["checks"].values()), name
        for path, digest in data.get("source_hashes", {}).items():
            assert sha(ROOT / path) == digest, (name, path)
    evaluation = read(OUT / "candidate_author_evaluation.json")
    assert all(evaluation["integrity"].values())
    assert evaluation["exact_pairs_pass"] and evaluation["manual_working_targets_pass"]
    assert evaluation["scoped_selection_pass"]
    assert evaluation["failed_unary_ids"] == ["A20261019_APR6_EXISTS_WEAK_LOCAL"]
    trial = reports["replay_report.json"]
    assert trial["selected_removed"] == [68839.0, 95700.1] and trial["selected_added"] == []
    assert trial["old10_pass"] and trial["counts"]["working"] == 23
    runtime, active = read(OUT / "runtime_before.json"), read(OUT / "active_inputs_before.json")
    assert len(runtime) == 191
    assert all(sha(ROOT / p) == h for p, h in {**runtime, **active}.items())
    names = ("TRAINING_STATE.json", "NEXT_MODEL_TASKS.json")
    states = {n: read(T / n) for n in names}
    for path in (ROOT / "AGENTS.md", ROOT / "TRAINING_HANDOFF.md", *(T / n for n in names)):
        assert sha(path) == sha(OUT / "source_checkpoint" / path.name), path
    questions = read(OUT / "questions.json")
    assert not questions["pending"]
    assert all(s["current_level_research_candidate"] == BASE.name + "/candidate" for s in states.values())
    assert all(s["current_level_preference_source"] == PARENT.relative_to(T).as_posix()
               for s in states.values())
    next_action = (
        "Продолжить с weak_68839_continuation_20261020/README.md и source_preferences_v27.json. "
        "Автор отверг рабочую линию 68 839 / минимум 8 февраля 2026: слабая, часто "
        "пилится; рост 20 августа — продолжение движения, не самостоятельная реакция. "
        "Зеркальная геометрия сохранена, ручного запрета цены нет. Новый текущий "
        "исследовательский кандидат: weak_68839_continuation_20261020/candidate. "
        "Он отделяет rejection_tail после обычного пробоя телом и продолжения, "
        "сохраняет возврат после собственного ЛП/ЛП2, clean_hold и incoming_stop "
        "с соблюдением времени подтверждения; стороны H/L симметричны. "
        "На 598 опорах рабочий набор 25→23: убраны только 68 839 и 95 700,1, "
        "замен нет, прежние десять сравнений проходят. Нативное подключение точно "
        "воспроизводит все 598 строк эксперимента; изменены 36 баллов, роли и опоры "
        "сохранены. Это ограниченное исследовательское улучшение, не универсальный "
        "авторский запрет ретестов. По явным требованиям рабочего выбора v27 остаётся "
        "ошибка 83 774,3 / 6 апреля. Роли 97 963,2 / 13 ноября и общий разбор ещё "
        "не завершены. Вопрос 68 839 закрыт, новых нет. Дальше проверить декабрьскую "
        "силу 83 774,3, исторические контакты, обычные ретесты и другие монеты. "
        "Широкий эксперимент декабрьского этапа отклонён, не возвращать. "
        "Минимум BTC 3,5% отменён; 100 688 локальный, 101 333 слабый. "
        "Уточнения v26 и июльские/сентябрьские подтверждения сохранены. "
        "Модель и 191 файл рабочего кода торговли не менялись."
    )
    marker = "Исправление BTC, 20 октября 2026: weak_68839_continuation_20261020 (v27)."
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
        id="BTC_68839_uninterrupted_continuation_v27",
        updated_utc=datetime.now(timezone.utc).isoformat(),
        status="bounded_research_candidate_improved_author_question_resolved",
        report=OUT.name + "/README.md", preferences=OUT.name + "/source_preferences_v27.json",
        candidate=OUT.name + "/candidate", working_selection=OUT.name + "/result/working_selection.json",
        evaluation=OUT.name + "/candidate_author_evaluation.json",
        questions=OUT.name + "/questions.json", pending_questions=0,
        working_before=25, working_after=23, removed=[68839.0, 95700.1], added=[],
        all_previous10_pairs_preserved=True, remaining_exact_working_failure="Apr6_83774.3",
        active_research_candidate_changed=True, production_promoted=False,
        model_retrained=False, profit_evaluated=False, overall_goal_complete=False)
    for name, state in states.items():
        state.update(
            updated_utc=progress["updated_utc"], current_next_action=next_action,
            previous_level_preference_source=state["current_level_preference_source"],
            current_level_preference_source=progress["preferences"],
            previous_level_research_candidate=state["current_level_research_candidate"],
            current_level_research_candidate=progress["candidate"],
            current_level_experimental_candidate=progress["candidate"],
            current_level_working_selection=progress["working_selection"],
            current_level_author_evaluation=progress["evaluation"],
            current_level_origin_diagnostics=OUT.name + "/replay_report.json",
            current_level_author_bar_review=progress["report"],
            current_level_author_bar_questions=progress["questions"],
            current_level_pending_author_question=None,
            current_level_continuation_context_review=OUT.name + "/geometry/review.json",
            current_level_selection_hypothesis_status="bounded_continuation_context_fix_research_active",
            latest_BTC_weak68839_progress=deepcopy(progress),
            current_standing_instructions_sha256=sha(ROOT / "AGENTS.md"),
            current_handoff_sha256=sha(ROOT / "TRAINING_HANDOFF.md"))
        state["current_pending_author_level_review"].update(
            status="all_current_questions_resolved", questions=progress["questions"],
            pending_ids=[], resolved_ids=[q["id"] for q in questions["resolved"]])
        previous = state.get("latest_BTC_december_reaction_progress")
        if previous:
            previous.update(pending_questions=0, author_answer_source=progress["report"])
        for item in state.get("current_next_actions", []):
            if item.get("id") == "BTC_december_reaction_and_historical_contacts_20261020":
                item.update(pending_questions=0, author_answer_source=progress["report"])
        state["current_next_actions"] = [deepcopy(progress)] + state.get("current_next_actions", [])
        for task in state.get("tasks", []):
            if task.get("id") == "reanalyze_all_author_levels_ultra_with_primary_KB":
                task.update(current_next_action=next_action, latest_report=progress["report"],
                            latest_research_progress=deepcopy(progress))
        (T / name).write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    checks = dict(
        all_six_reports_technical_checks_pass=True,
        previous_labels_and_scoped_v27_evaluation_verified=True,
        candidate_and_result_pointers_consistent=all(
            read(T / n)["current_level_research_candidate"] == progress["candidate"]
            and read(T / n)["current_level_working_selection"] == progress["working_selection"]
            and read(T / n)["current_level_preference_source"] == progress["preferences"] for n in names),
        old_active_files_and_runtime191_preserved=all(
            sha(ROOT / p) == h for p, h in {**runtime, **active}.items()),
        no_pending_question=all(read(T / n)["current_level_pending_author_question"] is None for n in names),
        partial_not_complete=not evaluation["passes_all_author_constraints"],
        saved_root_hashes_match=all(
            read(T / n)["current_standing_instructions_sha256"] == sha(ROOT / "AGENTS.md")
            and read(T / n)["current_handoff_sha256"] == sha(ROOT / "TRAINING_HANDOFF.md") for n in names))
    assert all(checks.values())
    write("verification.json", dict(
        checks=checks, all_checks_passed=True, active_research_working_count=23,
        remaining_failure=evaluation["failed_unary_ids"],
        report_check_counts={n: len(d["checks"]) for n, d in reports.items()},
        model_retrained=False, production_promoted=False))
    paths = [p for p in OUT.rglob("*") if p.is_file() and "__pycache__" not in p.parts
             and p.name != "artifact_manifest.json"]
    paths.extend([ROOT / "AGENTS.md", ROOT / "TRAINING_HANDOFF.md", ROOT / ".gitignore", *(T / n for n in names)])
    write("artifact_manifest.json", {rel(p): sha(p) for p in paths})
    print(dict(saved=True, preferences="v27", research_working_count=23,
               pending_questions=0, remaining_working_error=83774.3, model_unchanged=True))


if __name__ == "__main__":
    main()
