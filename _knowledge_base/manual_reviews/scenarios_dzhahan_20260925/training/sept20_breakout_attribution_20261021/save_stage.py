"""Save v28 attribution and diagnostic results; keep the deployed model intact."""
from copy import deepcopy
from datetime import datetime, timezone
from register_reply import ROOT, T, OUT, BASE, PARENT, PREFS, read, sha, rel, write


def main():
    reports = {}
    for name in ("registration.json", "source_scope/review.json", "geometry/review.json",
                 "chain_observer/ledger.json", "shadow/replay_report.json", "shadow/independent_review.json"):
        data = reports[name] = read(OUT / name)
        assert data["all_checks_passed"], name
        for path, digest in data.get("source_hashes", {}).items():
            assert sha(ROOT / path) == digest, (name, path)
    baseline = read(OUT / "baseline_author_evaluation.json")
    legacy = baseline["legacy_evaluation"]
    assert all(legacy["integrity"].values()) and not baseline["passes_all_author_constraints"]
    assert legacy["failed_unary_ids"] == ["A20261019_APR6_EXISTS_WEAK_LOCAL"]
    assert legacy["failed_scoped_selection_ids"] == ["A20261021_SEP20_80092_NOT_INDEPENDENT_81787_BREAKOUT"]
    assert baseline["selection_overrides_evaluation"]["passes"]
    trial = reports["shadow/replay_report.json"]
    assert trial["counts"]["raw"] == 598 and trial["counts"]["working"] == 22
    assert trial["selected_removed"] == [80092.3] and trial["selected_added"] == []
    assert trial["counts"]["changed_audit_rows"] == trial["counts"]["changed_scores"] == 1
    trial_evaluation = read(OUT / "shadow/author_evaluation.json")
    assert trial_evaluation["legacy_evaluation"]["failed_scoped_selection_ids"] == []
    assert trial_evaluation["legacy_evaluation"]["failed_unary_ids"] == ["A20261019_APR6_EXISTS_WEAK_LOCAL"]
    assert trial_evaluation["selection_overrides_evaluation"]["passes"]
    for path, digest in baseline["source_hashes"].items():
        assert sha(ROOT / path) == digest, path
    active, runtime = (read(OUT / name) for name in ("active_inputs_before.json", "runtime_before.json"))
    assert len(runtime) == 191 and all(sha(ROOT / p) == h for p, h in {**active, **runtime}.items())
    states = {n: read(T / n) for n in ("TRAINING_STATE.json", "NEXT_MODEL_TASKS.json")}
    for path in (ROOT / "AGENTS.md", ROOT / "TRAINING_HANDOFF.md", *(T / n for n in states)):
        assert sha(path) == sha(OUT / "source_checkpoint" / path.name), path
    questions = read(OUT / "questions.json")
    assert not questions["pending"]
    assert any(q["id"] == "BTC_80092_Sep20_2026_working_origin" for q in questions["resolved"])
    candidate = BASE.name + "/candidate"
    working = BASE.name + "/result/working_selection.json"
    assert all(s["current_level_research_candidate"] == candidate
               and s["current_level_preference_source"] == PARENT.relative_to(T).as_posix()
               for s in states.values())
    next_action = (
        "Продолжить с sept20_breakout_attribution_20261021/README.md и source_preferences_v28.json. "
        "Вопрос 80 092,3 закрыт: автор не признаёт минимум 20 сентября 2026 самостоятельной "
        "опорой/рабочим уровнем. Рост 21 сентября относится к пробою 81 787 после ПН 18-го, "
        "двух дней без ожидаемого отката, ЛП 19-го без хорошей реакции и ближнего ретеста через ЛП. "
        "Численные PN/ATR и separated-prebar LP проверены; основание 81 787 существовало до "
        "сентября. Не смешивать контекст ближнего ретеста с обычным касанием, не расширять допуск. "
        "Точное требование close>=PNclose и короткий порядок четырёх баров — ограниченная "
        "инженерная гипотеза, не универсальные новые пороги автора. Префиксные исключения "
        "проверять по времени знания источника; текущие tuples без часов нельзя переносить назад. "
        "Автоматический наблюдатель и shadow-пересчёт сохранены в этом этапе, но не активированы. "
        "На всех 598 опорах проверочный набор изменился с 23 до 22: удалена только 80 092,3, "
        "добавлений нет, изменена одна строка; по v28 в опыте остаётся только 83 774,3. "
        "Для подключения нужен перенос наблюдателя в "
        "общий пересчёт новых снимков с проверкой исторического PN-контекста, не ручной фильтр цены. "
        "Текущий кандидат weak_68839_continuation_20261020/candidate сохраняет 23 рабочие линии. "
        "По v28 его явные оставшиеся ошибки — 83 774,3 и 80 092,3; это новая разметка, "
        "не ухудшение прибыли. Не выдавать сохранение ответа или ограниченный shadow за исправление "
        "действующего отбора. Продолжить причинное разделение силы опоры и чужого пробойного движения "
        "с общей проверкой 598 опор. Использовать объединённый evaluate_working_targets.py из "
        "remaining_strength_review_20261020 с --preferences на v28: он также проверяет "
        "явные исключения 120 321/119 844,9. Не возвращать отвергнутые широкие маски чужих ЛП "
        "или штрафные эксперименты. Новых вопросов по этому объяснению нет; далее остаются "
        "83 774,3, роли 97 963,2, остальные уровни/монеты. Минимум BTC 3,5% отменён; 100 688 "
        "локальный. Модель и 191 файл рабочего кода не менялись, общий разбор не завершён."
    )
    marker = "Уточнение BTC, 21 октября 2026: sept20_breakout_attribution_20261021 (v28)."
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
        id="BTC_Sep20_origin_rejection_81787_breakout_v28",
        updated_utc=datetime.now(timezone.utc).isoformat(),
        status="author_answer_registered_causal_observer_and_shadow_only",
        report=OUT.name + "/README.md", preferences=OUT.name + "/source_preferences_v28.json",
        questions=OUT.name + "/questions.json", pending_questions=0,
        active_working_count=23, shadow_working_count=22, shadow_removed=[80092.3], shadow_added=[],
        shadow_remaining_working_failure=83774.3, active_research_candidate_changed=False,
        active_working_failures=[83774.3, 80092.3],
        observer=OUT.name + "/chain_observer/ledger.json",
        experiment=OUT.name + "/shadow/replay_report.json",
        production_promoted=False, model_retrained=False, profit_evaluated=False,
        overall_goal_complete=False)
    for name, state in states.items():
        state.update(
            updated_utc=progress["updated_utc"], current_next_action=next_action,
            previous_level_preference_source=state["current_level_preference_source"],
            current_level_preference_source=progress["preferences"],
            current_level_author_bar_review=progress["report"],
            current_level_author_bar_questions=progress["questions"],
            current_level_pending_author_question=None,
            current_level_author_evaluation=OUT.name + "/baseline_working_evaluation.json",
            current_level_combined_author_evaluation=OUT.name + "/baseline_author_evaluation.json",
            current_level_origin_diagnostics=progress["observer"],
            current_level_attribution_experiment=progress["experiment"],
            current_level_selection_hypothesis_status="v28_context_registered_chain_shadow_not_activated",
            latest_BTC_Sep20_attribution_progress=deepcopy(progress),
            current_standing_instructions_sha256=sha(ROOT / "AGENTS.md"),
            current_handoff_sha256=sha(ROOT / "TRAINING_HANDOFF.md"))
        pending = state["current_pending_author_level_review"]
        resolved = list(dict.fromkeys(pending.get("resolved_ids", []) + [q["id"] for q in questions["resolved"]]))
        pending.update(status="all_current_questions_resolved", questions=progress["questions"],
                       pending_ids=[], resolved_ids=resolved, independent_work_can_continue=True)
        state["current_next_actions"] = [deepcopy(progress)] + state.get("current_next_actions", [])
        for item in state["current_next_actions"]:
            if item.get("id") == "BTC_remaining_strength_counter_review_20261020":
                item.update(pending_questions=0, author_answer_source=progress["report"])
        if state.get("latest_BTC_remaining_strength_progress"):
            state["latest_BTC_remaining_strength_progress"].update(
                pending_questions=0, author_answer_source=progress["report"])
        for task in state.get("tasks", []):
            if task.get("id") == "reanalyze_all_author_levels_ultra_with_primary_KB":
                task.update(current_next_action=next_action, latest_report=progress["report"],
                            latest_research_progress=deepcopy(progress))
        write(T / name, state)
    checks = dict(
        reports_and_sources_verified=True,
        active_candidate_and_working_set_unchanged=all(
            read(T / n)["current_level_research_candidate"] == candidate
            and read(T / n)["current_level_working_selection"] == working for n in states),
        active31_and_runtime191_preserved=all(sha(ROOT / p) == h for p, h in {**active, **runtime}.items()),
        new_v28_source_and_evaluation_linked=all(
            read(T / n)["current_level_preference_source"] == progress["preferences"]
            and read(T / n)["current_level_pending_author_question"] is None for n in states),
        root_state_hashes_consistent=all(
            read(T / n)["current_handoff_sha256"] == sha(ROOT / "TRAINING_HANDOFF.md")
            and read(T / n)["current_standing_instructions_sha256"] == sha(ROOT / "AGENTS.md") for n in states),
        overall_goal_not_marked_complete=True)
    assert all(checks.values())
    write(OUT / "verification.json", dict(checks=checks, all_checks_passed=True,
        report_checks={name:len(d.get("checks", {})) for name,d in reports.items()},
        active_working_count=23, active_working_failures=[83774.3,80092.3], pending_questions=0,
        model_retrained=False, production_promoted=False))
    paths=[p for p in OUT.rglob("*") if p.is_file() and "__pycache__" not in p.parts
           and p.name != "artifact_manifest.json"]
    paths.extend([ROOT / "AGENTS.md", ROOT / "TRAINING_HANDOFF.md", ROOT / ".gitignore", *(T/n for n in states)])
    write(OUT / "artifact_manifest.json", {rel(p):sha(p) for p in paths})
    print(dict(saved=True, preferences="v28", active_working_count=23, pending_questions=0))


if __name__ == "__main__":
    main()
