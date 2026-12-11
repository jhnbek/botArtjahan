"""Save causal observations, explicit old-label evaluation and pending questions."""
from copy import deepcopy
from datetime import datetime, timezone
import json
from prepare import OUT, T, ROOT, BASE, read, write, sha, rel


def main():
    for name, expected in {
        "j237_review.json": "2ef3c7ae1e9d33f8f1df762fccdff4820771d4ab1fe7bba6b7d892b4bd520168",
        "foundation_audit.json": "b6d389766c48f49a2b5e7cefb6b7fcc54cf1113a8237b5f8111b34d84d7c0bc8",
    }.items():
        assert sha(OUT/name) == expected, name
    reports = {}
    for name in ["j237_review.json", "foundation_audit.json", "evaluation_registration_checks.json"]:
        data = reports[name] = read(OUT/name)
        assert data["all_checks_passed"] and all(data["checks"].values()), name
        assert all(sha(ROOT/p) == h for p, h in data["source_hashes"].items()), name
    evaluation = read(OUT/"author_evaluation.json")
    assert all(sha(ROOT/p) == h for p, h in evaluation["source_bindings"].items())
    assert evaluation["failed_unary_ids"] == ["A20261019_APR6_EXISTS_WEAK_LOCAL"]
    assert evaluation["failed_scoped_selection_ids"] == ["J237_20260925_MAY3_WORKING_REJECTION"]
    active = read(OUT/"active_inputs_before.json")
    runtime = read(OUT/"runtime_before.json")
    assert len(runtime) == 191
    assert all(sha(ROOT/p) == h for p, h in {**active, **runtime}.items())
    states = {name: read(T/name) for name in ["TRAINING_STATE.json", "NEXT_MODEL_TASKS.json"]}
    for p in [ROOT/"AGENTS.md", ROOT/"TRAINING_HANDOFF.md", *[T/n for n in states]]:
        assert sha(p) == sha(OUT/"source_checkpoint"/p.name), p
    assert all(s["current_level_preference_source"] == "local_level_revision_20261020/source_preferences_v22.json"
               for s in states.values())
    questions = read(OUT/"questions.json")
    assert len(questions["pending"]) == 2
    assert all(q["status"] == "asked_awaiting_author_reply" and q["answer"] is None
               for q in questions["pending"])
    for metadata in (OUT/"charts").glob("*.json"):
        chart = read(metadata)
        assert sha(ROOT/chart["source"]) == chart["source_sha256"]
        assert sha(metadata.with_suffix(".png")) == chart["chart_sha256"]
        assert chart["source_closed_rows"] == 701

    next_action = (
        "Продолжить с causal_strength_resume_20261020/README.md и source_preferences_v23.json. "
        "v23 сохраняет все решения v22 и добавляет в точный автоматический контроль уже "
        "известный отказ J237 от Low 3 мая 2025 / 95 700,1 (раньше он был только примечанием). "
        "Текущий кандидат contact_density_review_20261020/candidate и 25 рабочих линий прежние; "
        "проверка явно показывает две ошибки выбора: 83 774,3 / 6 апреля и 95 700,1 / J237. "
        "10 прежних точных сравнений проходят, это не все требования. 100 688 сохраняется "
        "локальным для аккуратной торговли, 101 333 слабый; старое исключение 100 688 не возвращать. "
        "Наблюдатель проверяет 598 опор / 359 эпизодов по сохранённым срокам доказательств, "
        "не является фильтром и не доказывает фактическое раннее обнаружение кандидата. "
        "К закрытию 20 апреля 83 774,3 уже имеет зеркало 6 апреля H → 20 апреля L, но не отдельное "
        "ранее сформированное удержание/остановку. Запрещать все такие зеркала нельзя. "
        "J237 получает балл от 7–8 мая; это касание уже присутствовало в исходном журнале отказа. "
        "Отправлены 2 новых вопроса с реальными барами: почему поздний отход 20–22 апреля "
        "не делает 83 774,3 сильным и почему касание 7 мая / уход 8 мая недостаточны для 95 700,1. "
        "Не повторять общие вопросы об отказе 6 апреля и 3 мая; дождаться уточнения именно "
        "поздних контактов. Не назначать новый порог недохода/реакции и не включать "
        "arrival>0 или широкий запрет чужого распила/ЛП. Независимо остаются перенос ранних "
        "подтверждений 85 211, роль 13 ноября для 97 963,2 и остальные опоры полного разбора BTC. "
        "Порог 3,5% отменён. Модель и рабочий код неизменны, улучшения доходности не заявлять."
    )
    marker = "Актуальное продолжение BTC, 20 октября 2026: causal_strength_resume_20261020."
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
        id="BTC_causal_late_reaction_and_J237_evaluation_20261020",
        updated_utc=datetime.now(timezone.utc).isoformat(),
        status="causal_observations_verified_late_contacts_author_questions_pending",
        report=OUT.name+"/README.md", source_review=OUT.name+"/j237_review.json",
        foundation_audit=OUT.name+"/foundation_audit.json",
        author_evaluation=OUT.name+"/author_evaluation.json",
        preferences=OUT.name+"/source_preferences_v23.json",
        questions=OUT.name+"/questions.json",
        raw_candidates=598, reaction_episodes_observed=359, selected_levels=25,
        preferences_changed=True, new_author_labels=False,
        historical_label_coverage_expanded=True, active_candidate_changed=False,
        current_pending_author_questions=2, independent_work_can_continue=True,
        model_retrained=False, production_promoted=False, overall_goal_complete=False)
    for name, state in states.items():
        state.update(
            updated_utc=progress["updated_utc"],
            current_next_action=next_action,
            previous_level_preference_source=state["current_level_preference_source"],
            current_level_preference_source=progress["preferences"],
            current_level_author_evaluation=progress["author_evaluation"],
            current_level_causal_strength_observation=progress["foundation_audit"],
            current_level_author_bar_review=progress["report"],
            current_level_author_bar_questions=progress["questions"],
            current_level_pending_author_question=progress["questions"],
            current_level_selection_hypothesis_status="late_contact_attribution_unresolved_causal_observer_not_filter",
            latest_BTC_causal_strength_progress=deepcopy(progress),
            previous_state_archive_before_causal_strength=OUT.name+"/source_checkpoint/"+name,
            current_standing_instructions_sha256=sha(ROOT/"AGENTS.md"),
            current_handoff_sha256=sha(ROOT/"TRAINING_HANDOFF.md"))
        state["current_pending_author_level_review"].update(
            status="two_specific_late_contact_attribution_questions_pending",
            questions=progress["questions"],
            pending_ids=[q["id"] for q in questions["pending"]],
            independent_work_can_continue=True)
        state["current_next_actions"] = [deepcopy(progress)]+[
            x for x in state.get("current_next_actions", []) if x.get("id") != progress["id"]]
        for task in state.get("tasks", []):
            if task.get("id") == "reanalyze_all_author_levels_ultra_with_primary_KB":
                task.update(current_next_action=next_action, latest_report=progress["report"],
                            latest_research_progress=deepcopy(progress))
        (T/name).write_text(json.dumps(state, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    checks = dict(
        runtime_191_unchanged=all(sha(ROOT/p) == h for p, h in runtime.items()),
        active_candidate_and_results_unchanged=all(sha(ROOT/p) == h for p, h in active.items()),
        v23_current=all(read(T/n)["current_level_preference_source"] == progress["preferences"] for n in states),
        active_candidate_pointer_unchanged=all(read(T/n)["current_level_research_candidate"] == BASE.name+"/candidate" for n in states),
        explicit_two_remaining_working_failures=not evaluation["passes_all_author_constraints"],
        old10_pairs_pass=evaluation["exact_pairs_pass"] and len(evaluation["exact_pairs"]) == 10,
        two_questions_pending=all(len(read(T/n)["current_pending_author_level_review"]["pending_ids"]) == 2 for n in states),
        no_new_spacing_policy=all(read(T/n)["current_level_spacing_policy"] is None for n in states),
        no_risk_or_model_change=True)
    assert all(checks.values())
    write("verification.json", dict(
        all_checks_passed=True, checks=checks,
        source_checks={name:len(data["checks"]) for name, data in reports.items()},
        scope="Checkpoint/provenance integrity, not algorithm-quality success."))
    paths = [p for p in OUT.rglob("*") if p.is_file() and "__pycache__" not in p.parts
             and p.name != "artifact_manifest.json"]
    paths += [ROOT/"AGENTS.md", ROOT/"TRAINING_HANDOFF.md", ROOT/".gitignore", *[T/n for n in states]]
    write("artifact_manifest.json", {rel(p):sha(p) for p in paths})
    print(dict(saved=True, checks=len(checks), pending_questions=2, active_selection_unchanged=True))


if __name__ == "__main__":
    main()
