"""Save bounded discovery/replay evidence and the outstanding author comparison."""
from copy import deepcopy
from datetime import datetime, timezone
import json
from prepare import OUT, T, ROOT, BASE, PREFS, read, write, sha, rel


def main():
    fixed_reports = {
        "source_scope/comparison.json": "92449811713e5af1b6233f0f8c9fda3011429a4745e8b2696d909b26841e2d47",
        "causal_boundary/result.json": "3291057d08269522463be7f98a2da0d43a63e5c753cc8503297119f0bda8eb70",
    }
    reports = {}
    for name, expected in fixed_reports.items():
        assert sha(OUT/name) == expected, name
        data = reports[name] = read(OUT/name)
        assert data["all_checks_passed"] and all(data["checks"].values())
        assert all(sha(ROOT/p) == h for p,h in data["source_hashes"].items())
    assert sha(OUT/"causal_replay/report.json") == "f90523e4d1ba98cdbf109e5e1c78bbaf3fa8fd0dcdda47f76d60bc4fbc88ed40"
    replay = read(OUT/"causal_replay/report.json")
    assert replay["all_checks_passed"] and all(replay["checks"].values())
    assert all(sha(ROOT/p) == h for p,h in replay["source_hashes"].items())
    active, runtime = read(OUT/"active_inputs_before.json"), read(OUT/"runtime_before.json")
    assert len(runtime) == 191 and all(sha(ROOT/p) == h for p,h in {**active,**runtime}.items())
    evaluation = read(OUT/"baseline_author_evaluation.json")
    assert all(evaluation["integrity"].values())
    assert evaluation["failed_unary_ids"] == ["A20261019_APR6_EXISTS_WEAK_LOCAL"]
    assert evaluation["failed_scoped_selection_ids"] == ["J237_20260925_MAY3_WORKING_REJECTION"]
    assert evaluation["exact_pairs_pass"] and len(evaluation["exact_pairs"]) == 10
    assert all(sha(ROOT/p) == h for p,h in evaluation["source_bindings"].items())
    treatment_evaluation = read(OUT/"causal_replay/author_evaluation.json")
    assert all(treatment_evaluation["integrity"].values())
    assert treatment_evaluation["failed_unary_ids"] == evaluation["failed_unary_ids"]
    assert treatment_evaluation["failed_scoped_selection_ids"] == evaluation["failed_scoped_selection_ids"]
    assert treatment_evaluation["exact_pairs_pass"] and treatment_evaluation["manual_working_targets_pass"]
    assert all(sha(ROOT/p) == h for p,h in treatment_evaluation["source_bindings"].items())
    questions = read(OUT/"questions.json")
    assert [q["id"] for q in questions["pending"]] == ["BTC_May7_vs_July7_independent_pullback_role"]
    chart = read(OUT/"charts/BTC_May7_vs_July7_OHLC.json")
    assert sha(ROOT/chart["source"]) == chart["source_sha256"]
    assert sha(ROOT/chart["chart"]) == chart["chart_sha256"]
    names = ["TRAINING_STATE.json", "NEXT_MODEL_TASKS.json"]
    states = {n:read(T/n) for n in names}
    assert all(s["current_level_preference_source"] == PREFS.relative_to(T).as_posix() for s in states.values())
    for p in [ROOT/"AGENTS.md", ROOT/"TRAINING_HANDOFF.md", *[T/n for n in names]]:
        assert sha(p) == sha(OUT/"source_checkpoint"/p.name), p

    next_action = (
        "Продолжить с directional_reaction_resume_20261020/README.md. Предпочтения v25 "
        "не изменены. На 181 закрытом баре до 20 апреля 2025 структурный поиск без текущих "
        "и авторских цен нашёл 218 кандидатов; верхнее зеркало 85 150 от 12 ноября 2024 известно "
        "после 28 февраля 2025. Это причинная соседняя цена, не точная 85 211 и не доказанный "
        "рабочий выбор полного движка. Дополнительная проверка закрытой части журнала сохраняет "
        "зеркало, но не является полным историческим PN-графом. Диагностический replay "
        "causal_replay/report.json ограничен одним апрельским срезом: 3 изменённых балла, "
        "ни одного изменения рабочего выбора. Апрельский эпизод 83 774,3 больше не даёт "
        "сильной реакции, но декабрьский эпизод 1 декабря сохраняет выбор. Следующее — "
        "проверить это усиление по уже данному ответу автора и базе, не повторяя вопрос "
        "и не возвращая широкий запрет чужого ЛП/распила. Активный contact_density_review_20261020/candidate "
        "и 25 рабочих линий прежние; baseline v25 показывает ошибки 83 774,3 и 95 700,1. "
        "Вопрос May7_vs_July7: отличает ли остановка отдельного июльского отката этот бар "
        "от майского продолжения уже начавшегося роста. График и точный вопрос в questions.json; "
        "ответ пока не получен. Не повторять вопрос о close-near/другой верхней майской линии: "
        "7 мая близкого закрытия нет. Не вводить запрет всех зелёных баров, arrival<0 или Low→лонг. "
        "Июльское подтверждение не защищать будущим изломом 29 августа. Апрельскую работу "
        "продолжать независимо от вопроса: проверить общее обнаружение и принадлежность "
        "движения, а не ручное удаление цен. 100 688 локальный, 101 333 слабый, минимум 3,5% отменён. "
        "Модель/runtime не менялись; улучшение всей стратегии не доказано."
    )
    marker = "Продолжение BTC, 20 октября 2026: directional_reaction_resume_20261020."
    for name in ["AGENTS.md","TRAINING_HANDOFF.md"]:
        p = ROOT/name
        text = p.read_text(encoding="utf-8-sig")
        assert marker not in text
        if name == "AGENTS.md":
            title, body = text.split("\n",1)
            text = title+"\n\n"+marker+"\n"+next_action+"\n\n"+body.lstrip("\n")
        else:
            text = marker+"\n"+next_action+"\n\n"+text
        p.write_text(text,encoding="utf-8")
    progress = dict(
        id="BTC_directional_reaction_resume_20261020", updated_utc=datetime.now(timezone.utc).isoformat(),
        status="bounded_causal_discovery_replay_and_author_comparison",
        report=OUT.name+"/README.md", causal_discovery=OUT.name+"/causal_boundary/result.json",
        causal_replay=OUT.name+"/causal_replay/report.json", source_review=OUT.name+"/source_scope/comparison.json",
        author_evaluation=OUT.name+"/baseline_author_evaluation.json", questions=OUT.name+"/questions.json",
        raw_candidates=598, active_working_levels=25, displayed_levels=4,
        preferences_changed=False, model_retrained=False, production_promoted=False,
        active_candidate_changed=False, pending_questions=1, overall_goal_complete=False)
    for name,s in states.items():
        s.update(
            updated_utc=progress["updated_utc"], current_next_action=next_action,
            current_level_author_evaluation=progress["author_evaluation"],
            current_level_causal_boundary_discovery=progress["causal_discovery"],
            current_level_causal_attribution_experiment=progress["causal_replay"],
            current_level_author_bar_review=progress["report"],
            current_level_author_bar_questions=progress["questions"],
            current_level_pending_author_question=progress["questions"],
            current_level_selection_hypothesis_status="April_causal_boundary_found_bounded_experiment_not_promoted_May_comparison_pending",
            latest_BTC_directional_reaction_progress=deepcopy(progress),
            previous_state_archive_before_directional_reaction=OUT.name+"/source_checkpoint/"+name,
            current_standing_instructions_sha256=sha(ROOT/"AGENTS.md"),
            current_handoff_sha256=sha(ROOT/"TRAINING_HANDOFF.md"))
        s["current_pending_author_level_review"].update(
            status="specific_May_vs_July_contact_role_comparison_pending",
            questions=progress["questions"], pending_ids=[q["id"] for q in questions["pending"]],
            independent_work_can_continue=True)
        s["current_next_actions"] = [deepcopy(progress)]+s.get("current_next_actions",[])
        for task in s.get("tasks",[]):
            if task.get("id") == "reanalyze_all_author_levels_ultra_with_primary_KB":
                task.update(current_next_action=next_action,latest_report=progress["report"],
                            latest_research_progress=deepcopy(progress))
        (T/name).write_text(json.dumps(s,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    checks = dict(
        all_source_and_replay_checks_pass=True,
        active_inputs_and_runtime_unchanged=all(sha(ROOT/p) == h for p,h in {**active,**runtime}.items()),
        v25_preserved=all(read(T/n)["current_level_preference_source"] == PREFS.relative_to(T).as_posix() for n in names),
        candidate_pointer_preserved=all(read(T/n)["current_level_research_candidate"] == BASE.name+"/candidate" for n in names),
        no_spacing_rule_added=all(read(T/n)["current_level_spacing_policy"] is None for n in names),
        pending_specific_question=all(read(T/n)["current_pending_author_level_review"]["pending_ids"] ==
            ["BTC_May7_vs_July7_independent_pullback_role"] for n in names))
    assert all(checks.values())
    write("verification.json",dict(all_checks_passed=True,checks=checks,
          scope="Provenance/checkpoint checks, not full author-quality success."))
    paths = [p for p in OUT.rglob("*") if p.is_file() and "__pycache__" not in p.parts
             and p.name != "artifact_manifest.json"]
    paths += [ROOT/"AGENTS.md",ROOT/"TRAINING_HANDOFF.md",ROOT/".gitignore",*[T/n for n in names]]
    write("artifact_manifest.json",{rel(p):sha(p) for p in paths})
    print(dict(saved=True,checks=len(checks),pending_questions=1,active_candidate_unchanged=True))


if __name__ == "__main__":
    main()
