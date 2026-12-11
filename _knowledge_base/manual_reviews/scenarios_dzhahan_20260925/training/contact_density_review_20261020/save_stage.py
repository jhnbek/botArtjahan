"""Activate the bounded research improvement and persist remaining failures."""
from datetime import datetime, timezone
import json

from prepare_review import OUT, T, ROOT, read, sha, rel, write


def main():
    reports = {n: read(OUT / n) for n in [
        "primary_review.json", "mechanism_review.json", "independent_review.json",
        "baseline_evaluation.json", "candidate_evaluation.json"]}
    for name in ["primary_review.json", "mechanism_review.json", "independent_review.json"]:
        report = reports[name]
        assert report["all_checks_passed"], name
    for name, report in reports.items():
        for p, h in report.get("source_hashes", report.get("source_bindings", {})).items():
            assert sha(ROOT / p) == h, (name, p)
    mechanism = reports["mechanism_review.json"]
    assert mechanism["native_integration"]["all_checks_passed"]
    assert mechanism["selected_added"] == [85211.1] and mechanism["selected_removed"] == [86099.0]
    baseline = reports["baseline_evaluation.json"]
    candidate = reports["candidate_evaluation.json"]
    assert candidate["exact_pairs"]["passes_author_selection_constraints"]
    assert len(candidate["working_targets"]["exact_pairs"]) == 10
    assert candidate["working_targets"]["failed_scoped_selection_ids"] == ["A20261020_100688_CONTEXTUAL_EXCLUSION"]
    assert candidate["working_targets"]["failed_unary_ids"] == ["A20261019_APR6_EXISTS_WEAK_LOCAL"]
    assert {k: v for k, v in candidate["existing_roles"].items() if k != "input_bindings"} == {
        k: v for k, v in baseline["existing_roles"].items() if k != "input_bindings"}
    runtime = read(OUT / "runtime_before.json")
    assert len(runtime) == 191 and all(sha(ROOT / p) == h for p, h in runtime.items())
    pref = read(OUT / "source_preferences_v21.json")
    assert not pref["author_asset_spacing_rules"]
    assert not read(OUT / "questions.json")["pending"]
    states = {name: read(T / name) for name in ["TRAINING_STATE.json", "NEXT_MODEL_TASKS.json"]}
    for path in [ROOT / "AGENTS.md", ROOT / "TRAINING_HANDOFF.md", *[T / n for n in states]]:
        assert sha(path) == sha(OUT / "source_checkpoint" / path.name), path
    prior_candidate = "author_90025_review_20261019/candidate"
    assert all(s["current_level_research_candidate"] == prior_candidate for s in states.values())
    next_action = (
        "Продолжить с contact_density_review_20261020/README.md. Автор отверг рабочий уровень "
        "86 099 от 13 апреля 2025: два редких касания с промежутком 233 дня. Для сравнения "
        "подтвердил 85 211 барами 28 февраля, 8 марта, 16 марта, 18 апреля 2025 "
        "(четыре названных подтверждения за 49 дней). Это сравнение силы, не общий запрет "
        "двух касаний и не максимальный возраст подтверждения. Также автор прямо ответил "
        "«Исключаем 100 688» из-за соседей 97 963,2 и 104 203,9. Обе метки selection-only "
        "в source_preferences_v21.json; существование оснований не отрицать. "
        "Новый действующий исследовательский кандидат contact_density_review_20261020/candidate "
        "меняет ровно 86 099 на 85 211,1: 25 рабочих линий, прежние 24 сохранены, "
        "598 оценок и роли контактов неизменны, десять прежних авторских сравнений выполнены. "
        "Подключено только сравнение собственной удержанной лимитной границы с зеркалом "
        "без независимого основания при существующем конфликте соседства; широкий фильтр "
        "чужого ЛП/распила не включён. Нынешний результат использует прежнее доказательство "
        "ноябрьско-декабрьского удержания, не новый автоматический подсчёт четырёх ранних баров. "
        "Следующее: исправить выбор 100 688 при указанных соседях; затем слабую 83 774,3 "
        "от 6 апреля и 95 700,1/J237, перенос исторических подтверждений до локального окна. "
        "По 6 апреля продолжить сохранённый разбор реакции 20 апреля, не возвращать "
        "запрет по знаку трёх закрытий. Прежний пробел роли подтверждения 13 ноября для "
        "97 963,2 также остаётся. Все вопросы текущего этапа отвечены. "
        "Минимум BTC 3,5% и его пересчёты в ATR отменены; нового численного порога нет. "
        "Торговая модель и рабочий код не менялись, общей завершённости/доходности не заявлять."
    )
    marker = "Актуальное продолжение BTC, 20 октября 2026: contact_density_review_20261020."
    for name in ["AGENTS.md", "TRAINING_HANDOFF.md"]:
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
        id="BTC_contact_density_author_decisions_20261020",
        updated_utc=datetime.now(timezone.utc).isoformat(),
        status="bounded_research_comparison_verified_remaining_strength_failures",
        report=OUT.name + "/README.md", candidate=OUT.name + "/candidate",
        preferences=OUT.name + "/source_preferences_v21.json",
        mechanism_review=OUT.name + "/mechanism_review.json",
        independent_review=OUT.name + "/independent_review.json",
        author_evaluation=OUT.name + "/candidate_evaluation.json",
        questions=OUT.name + "/questions.json",
        raw_candidates=598, selected_before=25, selected_after=25,
        selected_added=[85211.1], selected_removed=[86099.0],
        research_candidate_changed=True, model_retrained=False,
        production_promoted=False, overall_goal_complete=False,
        full_discovery_rerun=False, current_pending_author_questions=0,
        unresolved_selected_author_rejections=[83774.3, 95700.1, 100688.0],
        new_historical_contact_density_feature_implemented=False,
    )
    for name, state in states.items():
        state.update(
            updated_utc=progress["updated_utc"], current_next_action=next_action,
            previous_level_research_candidate=state["current_level_research_candidate"],
            previous_level_preference_source=state["current_level_preference_source"],
            current_level_research_candidate=OUT.name + "/candidate",
            current_level_experimental_candidate=OUT.name + "/candidate",
            current_level_preference_source=OUT.name + "/source_preferences_v21.json",
            current_level_working_selection=OUT.name + "/result/working_selection.json",
            current_level_origin_diagnostics=OUT.name + "/mechanism_review.json",
            current_level_author_evaluation=OUT.name + "/candidate_evaluation.json",
            current_level_author_bar_review=OUT.name + "/README.md",
            current_level_author_bar_questions=OUT.name + "/questions.json",
            current_level_pending_author_question=OUT.name + "/questions.json",
            current_level_selection_hypothesis_status="held_boundary_comparison_verified_100688_Apr6_J237_pending",
            latest_BTC_contact_density_progress=progress,
            previous_state_archive_before_contact_density=OUT.name + "/source_checkpoint/" + name,
            current_standing_instructions_sha256=sha(ROOT / "AGENTS.md"),
            current_handoff_sha256=sha(ROOT / "TRAINING_HANDOFF.md"),
        )
        state["current_next_actions"] = [progress] + [
            x for x in state.get("current_next_actions", []) if x.get("id") != progress["id"]]
        pending = state["current_pending_author_level_review"]
        pending.update(status="all_current_stage_questions_answered",
                       questions=OUT.name + "/questions.json", pending_ids=[],
                       independent_work_can_continue=True)
        pending["resolved_ids"] = list(dict.fromkeys(
            pending.get("resolved_ids", []) + ["BTC_86099_April13_origin_quality",
                                              "BTC_100688_May12_long_LP_tail_working_quality",
                                              "BTC_100688_neighbor_working_decision"]))
        for task in state.get("tasks", []):
            if task.get("id") == "reanalyze_all_author_levels_ultra_with_primary_KB":
                task.update(current_next_action=next_action, latest_research_progress=progress,
                            latest_report=OUT.name + "/README.md")
        (T / name).write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    checks = dict(
        bounded_research_only=True,
        model_unchanged=all(read(T / n)["current_model"] == "LP_runtime_guard_20261014/model.json" for n in states),
        runtime_191_unchanged=all(sha(ROOT / p) == h for p, h in runtime.items()),
        no_pending_author_questions=not read(OUT / "questions.json")["pending"],
        no_revoked_spacing_policy=all(read(T / n)["current_level_spacing_policy"] is None for n in states),
        unresolved_failures_preserved=not candidate["all_author_targets_solved"],
        frozen_reports_unchanged=all(read(OUT / n) == report for n, report in reports.items()),
    )
    assert all(checks.values())
    write("verification.json", dict(all_checks_passed=True, checks=checks,
                                    research_candidate_activated=True, production_promoted=False))
    paths = [p for p in OUT.rglob("*") if p.is_file() and "__pycache__" not in p.parts
             and p.name != "artifact_manifest.json"]
    paths += [ROOT / "AGENTS.md", ROOT / "TRAINING_HANDOFF.md", ROOT / ".gitignore", *[T / n for n in states]]
    write("artifact_manifest.json", {rel(p): sha(p) for p in paths})
    print(json.dumps(dict(saved=True, selected_swap=[86099.0, 85211.1], checks=checks), ensure_ascii=False))


if __name__ == "__main__":
    main()
