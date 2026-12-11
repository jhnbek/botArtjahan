"""Save current author supervision without changing the automatic selector."""
from copy import deepcopy
from datetime import datetime, timezone
import json
from apply_revision import OUT, T, ROOT, BASE, read, sha, rel, write


def main():
    frozen = {
        "source_review.json": "dc8c657191f24a23840eb186122ba3dd36d95484a22638a62b7172fa4adf0aee",
        "contact_audit.json": "a32d6e5b935690e73fa2fb6f20bd8b48e3042f3c644af4a6e20fca4335a9965b",
    }
    for name, h in frozen.items():
        assert sha(OUT/name) == h, name
        data = read(OUT/name)
        assert data["all_checks_passed"] and all(data["checks"].values())
        assert all(sha(ROOT/p) == v for p, v in data["source_hashes"].items())
    evaluation = read(OUT/"author_evaluation.json")
    assert all(sha(ROOT/p) == v for p, v in evaluation["source_bindings"].items())
    runtime = read(OUT/"runtime_before.json")
    assert len(runtime) == 191 and all(sha(ROOT/p) == h for p, h in runtime.items())
    states = {n: read(T/n) for n in ["TRAINING_STATE.json", "NEXT_MODEL_TASKS.json"]}
    for p in [ROOT/"AGENTS.md", ROOT/"TRAINING_HANDOFF.md", *[T/n for n in states]]:
        assert sha(p) == sha(OUT/"source_checkpoint"/p.name), p
    assert all(s["current_level_research_candidate"] == BASE.name+"/candidate" for s in states.values())
    assert all(s["current_level_preference_source"] == BASE.name+"/source_preferences_v21.json"
               for s in states.values())
    questions = read(OUT/"questions.json")
    assert not questions["pending"] and questions["current_pending_count"] == 0
    prefs = read(OUT/"source_preferences_v22.json")
    assert not prefs["author_asset_spacing_rules"]
    assert not any(r.get("price") == 100688.0 and r.get("working_selection") is False
                   for r in prefs["author_scoped_origin_selection_reviews"])

    next_action = (
        "Продолжить с local_level_revision_20261020/README.md и source_preferences_v22.json. "
        "Последний ответ автора отменяет прежнее исключение 100 688: оставляем как локальный "
        "уровень для более аккуратной торговли. Не пытаться снова удалить его из-за прежнего "
        "отказа; не считать обязательным сильным основным уровнем. Автор считает 101 333 / "
        "минимум 15 мая 2025 слабым: метка только рабочего выбора. У него одно точное касание "
        "15 мая и два обычных близких контакта 13 мая / 8 ноября; ноябрьский не добавляет "
        "рабочей реакции. Поле exact_touch_count не равно числу буквальных совпадений цены. "
        "Текущий contact_density_review_20261020/candidate уже оставляет 100 688 и отклоняет "
        "101 333, 25 рабочих линий прежние. Роль local сохранена авторской аннотацией, "
        "автоматически ещё не выучена; нового правила риска/стопа нет. Все вопросы этапа "
        "отвечены. Дальше исправлять оставшийся выбор 83 774,3 / 6 апреля и 95 700,1/J237 "
        "по независимому основанию на закрытом префиксе, проверяя всю выборку и базу. "
        "Не возвращать широкий фильтр чужого распила/ЛП или запрет по знаку трёх закрытий. "
        "Также остаются историческая плотность ранних подтверждений 85 211, роль 13 ноября "
        "для 97 963,2 и обобщение различия локальных/основных уровней. "
        "Порог BTC 3,5% отменён, нового процента/ATR-порога не назначать. "
        "Код отбора и торговая модель не менялись; обновление разметки не является "
        "измеренным ростом качества. Общая задача не завершена."
    )
    marker = "Актуальное продолжение BTC, 20 октября 2026: local_level_revision_20261020."
    for name in ["AGENTS.md", "TRAINING_HANDOFF.md"]:
        p = ROOT/name
        text = p.read_text(encoding="utf-8-sig")
        assert marker not in text
        if name == "AGENTS.md":
            title, body = text.split("\n", 1)
            text = title+"\n\n"+marker+"\n"+next_action+"\n\n"+body.lstrip("\n")
        else:
            text = marker+"\n"+next_action+"\n\n"+text
        p.write_text(text, encoding="utf-8")

    progress = dict(
        id="BTC_local100688_weak101333_author_revision_20261020",
        updated_utc=datetime.now(timezone.utc).isoformat(),
        status="author_revision_saved_current_membership_already_matches",
        report=OUT.name+"/README.md",
        preferences=OUT.name+"/source_preferences_v22.json",
        source_review=OUT.name+"/source_review.json",
        contact_audit=OUT.name+"/contact_audit.json",
        author_evaluation=OUT.name+"/author_evaluation.json",
        usage_roles=OUT.name+"/author_level_usage_roles.json",
        questions=OUT.name+"/questions.json",
        candidate_changed=False, preferences_changed=True,
        current_pending_author_questions=0, selected_before=25, selected_after=25,
        automatic_local_role_learned=False, measured_algorithm_quality_gain=False,
        full_selection_rerun=False, model_retrained=False, production_promoted=False,
        overall_goal_complete=False,
    )
    for name, state in states.items():
        state.update(
            updated_utc=progress["updated_utc"], current_next_action=next_action,
            previous_level_preference_source=state["current_level_preference_source"],
            current_level_preference_source=progress["preferences"],
            current_level_author_evaluation=progress["author_evaluation"],
            current_author_level_usage_roles=progress["usage_roles"],
            current_level_author_bar_review=progress["report"],
            current_level_author_bar_questions=progress["questions"],
            current_level_pending_author_question=None,
            current_level_selection_hypothesis_status="latest_local100688_weak101333_labels_saved_remaining_strength_failures",
            latest_BTC_local_level_revision_progress=deepcopy(progress),
            previous_state_archive_before_local_level_revision=OUT.name+"/source_checkpoint/"+name,
            current_standing_instructions_sha256=sha(ROOT/"AGENTS.md"),
            current_handoff_sha256=sha(ROOT/"TRAINING_HANDOFF.md"),
        )
        pending = state["current_pending_author_level_review"]
        pending.update(status="all_current_level_questions_answered", pending_ids=[],
                       questions=progress["questions"])
        answered = "BTC_101333_May15_lower_origin_vs_104203_upper"
        if answered not in pending["resolved_ids"]:
            pending["resolved_ids"].append(answered)
        for row in state.get("current_next_actions", []):
            if row.get("id") == "BTC_100688_neighbor_reanchoring_diagnosis_20261020":
                row.update(status="historical_diagnosis_author_question_answered",
                           latest_author_resolution=progress["report"], pending=False)
            if row.get("id") == "BTC_contact_density_author_decisions_20261020":
                row["historical_unresolved_selected_author_rejections"] = deepcopy(
                    row["unresolved_selected_author_rejections"])
                row["unresolved_selected_author_rejections"] = [83774.3, 95700.1]
                row["latest_author_override"] = progress["report"]
        old_progress = state.get("latest_BTC_neighbor_context_progress")
        if old_progress:
            old_progress.update(status="historical_diagnosis_author_question_answered",
                                latest_author_resolution=progress["report"])
        state["current_next_actions"] = [deepcopy(progress)] + [
            x for x in state.get("current_next_actions", []) if x.get("id") != progress["id"]]
        for task in state.get("tasks", []):
            if task.get("id") == "reanalyze_all_author_levels_ultra_with_primary_KB":
                task.update(current_next_action=next_action, latest_research_progress=deepcopy(progress),
                            latest_report=progress["report"])
        (T/name).write_text(json.dumps(state, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")

    checks = dict(
        runtime_191_unchanged=all(sha(ROOT/p) == h for p, h in runtime.items()),
        frozen_reports_unchanged=all(sha(OUT/n) == h for n, h in frozen.items()),
        latest_v22_active=all(read(T/n)["current_level_preference_source"] == progress["preferences"] for n in states),
        candidate_unchanged=all(read(T/n)["current_level_research_candidate"] == BASE.name+"/candidate" for n in states),
        working_selection_unchanged=all(read(T/n)["current_level_working_selection"] == BASE.name+"/result/working_selection.json" for n in states),
        no_revoked_spacing_policy=all(read(T/n)["current_level_spacing_policy"] is None for n in states),
        no_pending_author_question=all(read(T/n)["current_level_pending_author_question"] is None for n in states),
        all_old_ten_exact_pairs_pass=evaluation["exact_pairs_pass"] and len(evaluation["exact_pairs"]) == 10,
        new_weak101333_label_passes=not evaluation["failed_scoped_selection_ids"],
        remaining_Apr6_failure_visible=evaluation["failed_unary_ids"] == ["A20261019_APR6_EXISTS_WEAK_LOCAL"],
        local_usage_annotation_present=read(OUT/"author_level_usage_roles.json")["roles"][0]["usage_role"] == "local",
        old_exclusion_archived=bool(prefs["superseded_author_scoped_origin_selection_reviews"]),
    )
    assert all(checks.values())
    write("verification.json", dict(all_checks_passed=True, checks=checks,
                                   source_review_checks=8, contact_audit_checks=15))
    paths = [p for p in OUT.rglob("*") if p.is_file() and "__pycache__" not in p.parts
             and p.name != "artifact_manifest.json"]
    paths += [ROOT/"AGENTS.md", ROOT/"TRAINING_HANDOFF.md", ROOT/".gitignore", *[T/n for n in states]]
    write("artifact_manifest.json", {rel(p): sha(p) for p in paths})
    print(dict(saved=True, checks_passed=len(checks), current_pending=0,
               local100688_retained=True, weak101333_rejected=True, code_changed=False))


if __name__ == "__main__":
    main()
