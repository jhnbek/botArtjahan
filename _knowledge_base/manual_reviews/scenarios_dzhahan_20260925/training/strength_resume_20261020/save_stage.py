"""Publish the source-bound diagnosis without changing selection or author labels."""
from datetime import datetime, timezone
import json

from prepare_resume import OUT, T, ROOT, read, sha, write


def main():
    frozen = {
        "Apr6_diagnosis.json": "14bff138acb3250cb0427b0a10dac98cdc6ee9396df3049469209193c5b5bd10",
        "kb_review.json": "87f3f9527dbbdeccd7cfc9ea7346c41354ff66710ff10bd67c635f79783c8e93",
    }
    for name, expected in frozen.items():
        report = read(OUT / name)
        assert sha(OUT / name) == expected, name
        assert report["all_checks_passed"] and all(report["checks"].values())
        assert all(sha(ROOT / p) == h for p, h in report["source_hashes"].items())
    runtime = read(OUT / "runtime_before.json")
    assert len(runtime) == 191 and all(sha(ROOT / p) == h for p, h in runtime.items())
    context = read(OUT / "source_context.json")
    assert all(sha(ROOT / p) == h for p, h in context["source_hashes"].items())
    states = {name: read(T / name) for name in ["TRAINING_STATE.json", "NEXT_MODEL_TASKS.json"]}
    for path in [ROOT / "AGENTS.md", ROOT / "TRAINING_HANDOFF.md", *[T / n for n in states]]:
        assert sha(path) == sha(OUT / "source_checkpoint" / path.name), path
    for state in states.values():
        assert state["current_level_research_candidate"] == "author_90025_review_20261019/candidate"
        assert state["current_level_preference_source"] == "revoke_btc_spacing_20261020/source_preferences_v19.json"
        assert state["current_level_spacing_candidate"] is None
        assert state["current_level_spacing_policy"] is None
    assert not read(T / context["preferences"])["author_asset_spacing_rules"]

    next_action = (
        "Продолжить со strength_resume_20261020/README.md. Причина сохранения слабой линии "
        "83 774,3 от 6 апреля 2025 установлена: в опыте без чужого ЛП 1 декабря остаётся "
        "реакция от касания 20 апреля, а не защитное исключение. Балл 12,375485→6,421686; "
        "отбор ещё не исправлен. Самостоятельный запрет по знаку подхода трёх закрытий "
        "не применять: он затрагивает эпизоды принятых линий, а база не задаёт такого правила. "
        "Следующая проверка — независимое основание остановки, удержания или зеркала, "
        "известное к моменту конкретной реакции. Не использовать итоговую позднюю опору "
        "для защиты более ранней реакции и не считать спорную реакцию собственным "
        "независимым основанием. Не запрещать все поздние зеркальные подтверждения. "
        "После обоснованного изменения проверить все 598 опор и прежние авторские сравнения. "
        "Действующий кандидат author_90025_review_20261019/candidate и 25 рабочих линий прежние; "
        "предпочтения revoke_btc_spacing_20261020/source_preferences_v19.json. "
        "Порог BTC 3,5% отменён; 4% и пересчёты в ATR не являются новым правилом. "
        "Вопросы: рабочая сила 86 099 / 13 апреля и принадлежность прежнего ответа "
        "к 100 688 / 12 мая либо 104 203,9 / 15 мая. Новые метки без ответа не выводить. "
        "6 апреля, 5 апреля, 1 декабря и допустимость 15 мая повторно не спрашивать. "
        "Торговая модель не менялась; общая задача остаётся незавершённой."
    )
    marker = "Актуальное продолжение BTC, 20 октября 2026: strength_resume_20261020."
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
        id="BTC_remaining_Apr20_strength_diagnosis_20261020",
        updated_utc=datetime.now(timezone.utc).isoformat(),
        status="cause_verified_selection_correction_pending",
        report=OUT.name + "/README.md",
        diagnosis=OUT.name + "/Apr6_diagnosis.json",
        primary_source_review=OUT.name + "/kb_review.json",
        questions=OUT.name + "/questions.json",
        diagnostic_checks=16,
        primary_source_checks=10,
        candidate_changed=False,
        preferences_changed=False,
        selection_replayed=False,
        Apr6_negative_working_target_passed=False,
        model_retrained=False,
        production_promoted=False,
        overall_goal_complete=False,
    )
    for name, state in states.items():
        state.update(
            updated_utc=progress["updated_utc"],
            current_next_action=next_action,
            current_level_author_bar_review=OUT.name + "/README.md",
            current_level_author_bar_questions=OUT.name + "/questions.json",
            current_level_pending_author_question=OUT.name + "/questions.json",
            current_level_selection_hypothesis_status="Apr20_strength_cause_verified_general_correction_pending",
            latest_BTC_remaining_strength_progress=progress,
            previous_state_archive_before_strength_resume=OUT.name + "/source_checkpoint/" + name,
            current_standing_instructions_sha256=sha(ROOT / "AGENTS.md"),
            current_handoff_sha256=sha(ROOT / "TRAINING_HANDOFF.md"),
        )
        state["current_next_actions"] = [progress] + [
            x for x in state.get("current_next_actions", []) if x.get("id") != progress["id"]
        ]
        state["current_pending_author_level_review"].update(
            status="Apr13_quality_and_May12_reply_attribution_pending",
            questions=OUT.name + "/questions.json",
            independent_work_can_continue=True,
        )
        for task in state.get("tasks", []):
            if task.get("id") == "reanalyze_all_author_levels_ultra_with_primary_KB":
                task.update(current_next_action=next_action, latest_research_progress=progress)
        (T / name).write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    checks = dict(
        frozen_reports_unchanged=all(sha(OUT / p) == h for p, h in frozen.items()),
        source_bindings_unchanged=all(
            sha(ROOT / p) == h
            for name in frozen for p, h in read(OUT / name)["source_hashes"].items()
        ),
        runtime_191_unchanged=all(sha(ROOT / p) == h for p, h in runtime.items()),
        v19_unchanged=all(sha(ROOT / p) == h for p, h in context["source_hashes"].items()),
        no_spacing_policy=all(read(T / n)["current_level_spacing_policy"] is None for n in states),
        candidate_unchanged=all(
            read(T / n)["current_level_research_candidate"] == context["active_candidate"] for n in states
        ),
        questions_still_pending=len(read(OUT / "questions.json")["pending"]) == 2,
    )
    assert all(checks.values())
    write("verification.json", dict(all_checks_passed=True, checks=checks, report_hashes=frozen))
    paths = [p for p in OUT.rglob("*") if p.is_file() and "__pycache__" not in p.parts
             and p.name != "artifact_manifest.json"]
    paths += [ROOT / "AGENTS.md", ROOT / "TRAINING_HANDOFF.md", ROOT / ".gitignore", *[T / n for n in states]]
    write("artifact_manifest.json", {p.relative_to(ROOT).as_posix(): sha(p) for p in paths})
    print(json.dumps(dict(saved=True, checks=checks), ensure_ascii=False))


if __name__ == "__main__":
    main()
