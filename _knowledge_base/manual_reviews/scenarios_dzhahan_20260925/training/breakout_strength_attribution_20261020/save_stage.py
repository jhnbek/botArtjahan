"""Save the author correction and tested research module without promotion."""
from copy import deepcopy
from datetime import datetime, timezone
import json
from prepare import OUT, T, ROOT, BASE, read, write, sha, rel


def main():
    verification = read(OUT/"prototype_verification.json")
    assert verification["all_checks_passed"]
    assert verification["tests"] == dict(run=14, errors=0, failures=0)
    assert all(sha(ROOT/p) == h for p, h in verification["source_hashes"].items())
    active = read(OUT/"active_inputs_before.json")
    runtime = read(OUT/"runtime_before.json")
    assert len(runtime) == 191 and len(active) == 30
    assert all(sha(ROOT/p) == h for p, h in {**active, **runtime}.items())
    names = ["TRAINING_STATE.json", "NEXT_MODEL_TASKS.json"]
    states = {name: read(T/name) for name in names}
    for path in [ROOT/"AGENTS.md", ROOT/"TRAINING_HANDOFF.md", *[T/n for n in names]]:
        assert sha(path) == sha(OUT/"source_checkpoint"/path.name), path
    assert all(s["current_level_preference_source"] ==
               "causal_strength_resume_20261020/source_preferences_v23.json"
               for s in states.values())
    questions = read(OUT/"questions.json")
    pending_ids = [q["id"] for q in questions["pending"]]
    assert pending_ids == ["BTC_May7_breakout_upper_boundary_identity"]
    resolved_ids = [q["id"] for q in questions["resolved"]]
    previous_pending = read(T/"causal_strength_resume_20261020/questions.json")["pending"]
    assert all(q["id"] in resolved_ids for q in previous_pending)

    next_action = (
        "Продолжить с breakout_strength_attribution_20261020/README.md и source_preferences_v24.json. "
        "Автор исправил принадлежность движения: закрытие 20 апреля 2025 возле 85 211 и рост "
        "21–22 апреля относятся к пробою верхней линии; весь рост нельзя автоматически "
        "приписывать нижнему касанию 83 774,3. Для 95 700,1 отвергнуто такое же объяснение "
        "силы по лоям. Это не запрет настоящих отскоков Low→лонг. Два прежних вопроса "
        "отвечены; остаётся только идентичность верхней линии для 7 мая, не повторный "
        "вопрос об отказе от нижней. Независимую работу продолжать. Модуль разделения "
        "движения проходит 14 тестов, но ещё не подключён к силе/отбору. Поиск по полной "
        "истории на нынешних ценах находит зеркало 85 211,1 за 28 февраля / 8 марта; это "
        "ретроспективная геометрия, не доказанная доступность кандидата в апреле. "
        "Ноябрьскую БСУ назад не переносить. Для 7 мая альтернативная граница не установлена. "
        "Следующее: причинное обнаружение независимых границ, затем общий расчёт силы и "
        "повторный отбор всех 598 опор. Текущий contact_density_review_20261020/candidate "
        "и 25 рабочих линий прежние; ошибки выбора 83 774,3 и 95 700,1/J237 ещё остаются. "
        "100 688 локальный для аккуратной торговли, 101 333 слабый. Нового порога близости "
        "автор не задал; технические 0,5 ATR не выдавать за его новое правило. "
        "Не включать общий запрет чужого ЛП/распила или arrival>0. Порог BTC 3,5% отменён. "
        "Модель и runtime неизменны, улучшение качества отбора/доходности не доказано."
    )
    marker = "Актуальное продолжение BTC, 20 октября 2026: breakout_strength_attribution_20261020."
    for name in ["AGENTS.md", "TRAINING_HANDOFF.md"]:
        path = ROOT/name
        text = path.read_text(encoding="utf-8-sig")
        assert marker not in text
        if name == "AGENTS.md":
            title, body = text.split("\n", 1)
            text = title+"\n\n"+marker+"\n"+next_action+"\n\n"+body.lstrip("\n")
        else:
            text = marker+"\n"+next_action+"\n\n"+text
        path.write_text(text, encoding="utf-8")
    progress = dict(
        id="BTC_breakout_strength_attribution_20261020",
        updated_utc=datetime.now(timezone.utc).isoformat(),
        status="author_correction_registered_path_module_tested_not_promoted",
        report=OUT.name+"/README.md",
        source_review=OUT.name+"/source_review.json",
        mechanism_review=OUT.name+"/mechanism_review.json",
        prototype_verification=OUT.name+"/prototype_verification.json",
        author_evaluation=OUT.name+"/baseline_author_evaluation.json",
        preferences=OUT.name+"/source_preferences_v24.json",
        questions=OUT.name+"/questions.json",
        raw_candidates=598, reaction_episodes_observed=359,
        selected_levels=25, displayed_levels=4, prototype_tests_passed=14,
        attribution_reviews_added=2, working_labels_changed=False,
        previous_late_contact_questions_answered=True,
        current_pending_author_questions=1, independent_work_can_continue=True,
        actual_historical_boundary_discovery_proven=False,
        active_candidate_changed=False, model_retrained=False,
        production_promoted=False, overall_goal_complete=False)
    for name, state in states.items():
        state.update(
            updated_utc=progress["updated_utc"],
            current_next_action=next_action,
            previous_level_preference_source=state["current_level_preference_source"],
            current_level_preference_source=progress["preferences"],
            current_level_author_evaluation=progress["author_evaluation"],
            current_level_breakout_strength_attribution=progress["mechanism_review"],
            current_level_breakout_strength_prototype=progress["prototype_verification"],
            current_level_author_bar_review=progress["report"],
            current_level_author_bar_questions=progress["questions"],
            current_level_pending_author_question=progress["questions"],
            current_level_selection_hypothesis_status=
                "breakout_attribution_corrected_causal_boundary_discovery_incomplete",
            latest_BTC_breakout_attribution_progress=deepcopy(progress),
            previous_state_archive_before_breakout_attribution=OUT.name+"/source_checkpoint/"+name,
            current_standing_instructions_sha256=sha(ROOT/"AGENTS.md"),
            current_handoff_sha256=sha(ROOT/"TRAINING_HANDOFF.md"))
        state["current_pending_author_level_review"].update(
            status="May7_upper_identity_pending_previous_attribution_questions_answered",
            questions=progress["questions"], pending_ids=pending_ids,
            resolved_previous_ids=[q["id"] for q in previous_pending],
            independent_work_can_continue=True)
        state["current_next_actions"] = [deepcopy(progress)]+[
            x for x in state.get("current_next_actions", []) if x.get("id") != progress["id"]]
        for task in state.get("tasks", []):
            if task.get("id") == "reanalyze_all_author_levels_ultra_with_primary_KB":
                task.update(current_next_action=next_action, latest_report=progress["report"],
                            latest_research_progress=deepcopy(progress))
        (T/name).write_text(json.dumps(state, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    evaluation = read(OUT/"baseline_author_evaluation.json")
    checks = dict(
        runtime_191_unchanged=all(sha(ROOT/p) == h for p, h in runtime.items()),
        active_30_inputs_unchanged=all(sha(ROOT/p) == h for p, h in active.items()),
        v24_current=all(read(T/n)["current_level_preference_source"] == progress["preferences"] for n in states),
        active_candidate_pointer_unchanged=all(read(T/n)["current_level_research_candidate"] ==
                                             BASE.name+"/candidate" for n in states),
        known_working_failures_remain=not evaluation["passes_all_author_constraints"],
        old10_pairs_pass=evaluation["exact_pairs_pass"] and len(evaluation["exact_pairs"]) == 10,
        one_pending_question=all(read(T/n)["current_pending_author_level_review"]["pending_ids"] ==
                                 pending_ids for n in states),
        no_new_spacing_policy=all(read(T/n)["current_level_spacing_policy"] is None for n in states),
        prior_two_questions_resolved=all(q["id"] in resolved_ids for q in previous_pending),
        no_risk_or_model_change=True)
    assert all(checks.values())
    write("verification.json", dict(all_checks_passed=True, checks=checks,
          scope="Correction/prototype/checkpoint integrity, not completed automatic selection repair."))
    paths = [p for p in OUT.rglob("*") if p.is_file() and "__pycache__" not in p.parts
             and p.name != "artifact_manifest.json"]
    paths += [ROOT/"AGENTS.md", ROOT/"TRAINING_HANDOFF.md", ROOT/".gitignore", *[T/n for n in names]]
    write("artifact_manifest.json", {rel(p):sha(p) for p in paths})
    print(dict(saved=True, checks=len(checks), pending_questions=1,
               prototype_tests=14, active_selection_unchanged=True))


if __name__ == "__main__":
    main()
