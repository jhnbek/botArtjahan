"""Save the diagnosed replacement risk and one pending author-bar question."""
from datetime import datetime, timezone
import json
from prepare import OUT, T, ROOT, BASE, read, sha, rel, write


def main():
    frozen = {
        "100688_diagnosis.json": "f8cd3666ec7f940af01db6c69a9c9d00a8caf4b631d20ca2a3c8f85c2ad3ad03",
        "primary_review.json": "f356859f260bba8e779e4f85cfa2d4226e4c89f53b4ee78d10c8234da5fa9ab5",
    }
    reports = {}
    for name in [*frozen, "pair_observations.json", "neighborhood.json"]:
        if name in frozen:
            assert sha(OUT/name) == frozen[name], name
        report = reports[name] = read(OUT/name)
        if "all_checks_passed" in report:
            assert report["all_checks_passed"], name
        for path, h in report.get("source_hashes", {}).items():
            assert sha(ROOT/path) == h, (name,path)
    runtime = read(OUT/"runtime_before.json")
    assert len(runtime)==191 and all(sha(ROOT/p)==h for p,h in runtime.items())
    states = {n:read(T/n) for n in ["TRAINING_STATE.json","NEXT_MODEL_TASKS.json"]}
    for path in [ROOT/"AGENTS.md",ROOT/"TRAINING_HANDOFF.md",*[T/n for n in states]]:
        assert sha(path)==sha(OUT/"source_checkpoint"/path.name), path
    assert all(s["current_level_research_candidate"]=="contact_density_review_20261020/candidate" for s in states.values())
    assert all(s["current_level_preference_source"]=="contact_density_review_20261020/source_preferences_v21.json" for s in states.values())
    questions = read(OUT/"questions.json")
    assert len(questions["pending"])==1
    assert questions["pending"][0]["status"]=="asked_awaiting_author_reply"
    next_action = (
        "Продолжить с neighbor_context_resume_20261020/README.md. 100 688 остаётся вне обоих "
        "технических фильтров соседства (1,5% и один текущий D1 ATR), поэтому пока выбирается. "
        "Авторский отказ сохраняется в v21. Старый опыт снятия силы чужого ЛП понижает его "
        "балл, но выбирает 101 333 / минимум 15 мая 2025 и меняет другие уровни; этот опыт "
        "не включать как исправление авторского соседства. Нижняя опора 15 мая имеет "
        "удержание с минимумом 13 мая 101 380. Верхняя линия того же бара 104 203,9 уже "
        "разрешена. Точный старый отказ от нижней 101 333 не найден: J238 относится к "
        "103 042,2 / 16 мая, переносить его нельзя. В questions.json один открытый вопрос "
        "автору о самостоятельном значении нижней 101 333 и причине выбора/отказа; "
        "100 688 и верхнюю линию повторно не спрашивать. После ответа проверить общий "
        "механизм, исключающий подмену одной лишней линии другой, по базе и всем опорам. "
        "Действующий исследовательский candidate contact_density_review_20261020/candidate "
        "и v21 прежние; 25 рабочих линий. Порог 3,5% отменён, новые проценты/ATR-пороги не "
        "назначать. Наблюдения по диапазонам D1 не доказывают порядок касаний или результат "
        "сделки. В pair_observations.json уточнено: исходный файл содержит 702 строки, "
        "из них 701 закрытая на срезе; прежние рассмотренные авторские бары и отбор "
        "использовали корректные закрытые данные. Рабочий код/модель неизменны. "
        "Отдельно остаются 6 апреля, J237, ранние подтверждения 85 211 и роль 13 ноября "
        "для 97 963,2. Общая задача не завершена."
    )
    marker = "Актуальное продолжение BTC, 20 октября 2026: neighbor_context_resume_20261020."
    for name in ["AGENTS.md","TRAINING_HANDOFF.md"]:
        path=ROOT/name
        text=path.read_text(encoding="utf-8-sig")
        assert marker not in text
        if name=="AGENTS.md":
            title,body=text.split("\n",1)
            text=title+"\n\n"+marker+"\n"+next_action+"\n\n"+body.lstrip("\n")
        else:
            text=marker+"\n"+next_action+"\n\n"+text
        path.write_text(text,encoding="utf-8")
    progress=dict(
        id="BTC_100688_neighbor_reanchoring_diagnosis_20261020",
        updated_utc=datetime.now(timezone.utc).isoformat(),
        status="replacement_risk_verified_May15_lower_bar_question_pending",
        report=OUT.name+"/README.md", diagnosis=OUT.name+"/100688_diagnosis.json",
        primary_review=OUT.name+"/primary_review.json", observations=OUT.name+"/pair_observations.json",
        questions=OUT.name+"/questions.json", candidate_changed=False,
        preferences_changed=False, new_selection_replay=False, model_retrained=False,
        production_promoted=False, overall_goal_complete=False)
    for name,state in states.items():
        state.update(
            updated_utc=progress["updated_utc"],current_next_action=next_action,
            current_level_author_bar_review=OUT.name+"/README.md",
            current_level_author_bar_questions=OUT.name+"/questions.json",
            current_level_pending_author_question=OUT.name+"/questions.json",
            current_level_selection_hypothesis_status="100688_reanchor_risk_May15_lower_bar_pending",
            latest_BTC_neighbor_context_progress=progress,
            previous_state_archive_before_neighbor_context=OUT.name+"/source_checkpoint/"+name,
            current_standing_instructions_sha256=sha(ROOT/"AGENTS.md"),
            current_handoff_sha256=sha(ROOT/"TRAINING_HANDOFF.md"))
        state["current_next_actions"]=[progress]+[x for x in state.get("current_next_actions",[]) if x.get("id")!=progress["id"]]
        state["current_pending_author_level_review"].update(
            status="May15_lower_origin_reason_pending",
            questions=OUT.name+"/questions.json",
            pending_ids=[questions["pending"][0]["id"]], independent_work_can_continue=True)
        for task in state.get("tasks",[]):
            if task.get("id")=="reanalyze_all_author_levels_ultra_with_primary_KB":
                task.update(current_next_action=next_action,latest_research_progress=progress,
                            latest_report=OUT.name+"/README.md")
        (T/name).write_text(json.dumps(state,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    checks=dict(
        runtime_191_unchanged=all(sha(ROOT/p)==h for p,h in runtime.items()),
        frozen_reports_unchanged=all(sha(OUT/n)==h for n,h in frozen.items()),
        preferences_unchanged=all(read(T/n)["current_level_preference_source"]=="contact_density_review_20261020/source_preferences_v21.json" for n in states),
        candidate_unchanged=all(read(T/n)["current_level_research_candidate"]=="contact_density_review_20261020/candidate" for n in states),
        no_revoked_spacing_policy=all(read(T/n)["current_level_spacing_policy"] is None for n in states),
        one_question_pending=len(read(OUT/"questions.json")["pending"])==1)
    assert all(checks.values())
    write("verification.json",dict(all_checks_passed=True,checks=checks))
    paths=[p for p in OUT.rglob("*") if p.is_file() and "__pycache__" not in p.parts and p.name!="artifact_manifest.json"]
    paths += [ROOT/"AGENTS.md",ROOT/"TRAINING_HANDOFF.md",ROOT/".gitignore",*[T/n for n in states]]
    write("artifact_manifest.json",{rel(p):sha(p) for p in paths})
    print(dict(saved=True,checks=checks))


if __name__=="__main__":
    main()
