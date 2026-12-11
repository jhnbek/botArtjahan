"""Persist the clarified author roles and close the comparison question."""
from copy import deepcopy
from datetime import datetime, timezone
import json
from register_reply import OUT, T, ROOT, BASE, PARENT, read, write, sha, rel


def main():
    reports = {}
    for name in ["source_review.json","geometry_review.json"]:
        d = reports[name] = read(OUT/name)
        assert d["all_checks_passed"] and all(d["checks"].values()), name
        assert all(sha(ROOT/p) == h for p,h in d["source_hashes"].items()), name
    active,runtime = read(OUT/"active_inputs_before.json"),read(OUT/"runtime_before.json")
    assert len(runtime)==191 and all(sha(ROOT/p)==h for p,h in {**active,**runtime}.items())
    parent,prefs = read(PARENT),read(OUT/"source_preferences_v26.json")
    assert all(prefs[k]==v for k,v in parent.items() if k not in {"sources","parent_binding","version_note"})
    q = read(OUT/"questions.json")
    assert not q["pending"]
    assert q["resolved"][-1]["proposed_July7_stopped_pullback_hypothesis_confirmed"] is False
    states = {n:read(T/n) for n in ["TRAINING_STATE.json","NEXT_MODEL_TASKS.json"]}
    assert all(s["current_level_preference_source"]==PARENT.relative_to(T).as_posix() for s in states.values())
    for p in [ROOT/"AGENTS.md",ROOT/"TRAINING_HANDOFF.md",*[T/n for n in states]]:
        assert sha(p)==sha(OUT/"source_checkpoint"/p.name), p
    next_action = (
        "Продолжить с post_PN_continuation_20261020/README.md и source_preferences_v26.json. "
        "Автор не подтверждает самостоятельную остановку отката 7 июля 2025. Он видит "
        "накопление после ПН 2 июля, ЛП 4 июля с небольшим ростом и отсутствие ожидаемого "
        "падения. Прежнее подтверждение 107 432,6 сохраняется. Майский бар 7-го находится "
        "внутри роста 6 мая; автор осторожно отмечает отсутствие падения после хорошего "
        "роста, без прямой метки ПН для 6 мая. Численный ПН проверять отдельно по geometry_review. "
        "Отсутствие отката после ПН — предпосылка продолжения направления, не автоматическая "
        "сила ближайшего хвоста и не отдельное разрешение ТВХ. Накопление после ПН не "
        "смешивать с накоплением внутри ПН; не требовать буквального нулевого снижения "
        "каждого бара. Новый порог или длительность не заданы. Сравнительный вопрос "
        "May7/July7 отвечен; открытых вопросов этого этапа нет, не повторять. Узкий "
        "scenario_no_reaction_review с tie/close-near/H1 не переносить на эти случаи. "
        "Майское отсутствие close-near, отказ J237 и все рабочие решения v25 сохранены. "
        "Дальше разнести контекст продолжения, удержание и остановку при оценке силы; "
        "независимо остаётся декабрьский эпизод 83 774,3 по уже данным объяснениям. "
        "Активный contact_density_review_20261020/candidate и 25 линий прежние. "
        "100 688 локальный, 101 333 слабый; минимум BTC 3,5% отменён. Модель не менялась."
    )
    marker = "Уточнение BTC, 20 октября 2026: post_PN_continuation_20261020 (v26)."
    for name in ["AGENTS.md","TRAINING_HANDOFF.md"]:
        p=ROOT/name
        text=p.read_text(encoding="utf-8-sig")
        assert marker not in text
        if name=="AGENTS.md":
            title,body=text.split("\n",1)
            text=title+"\n\n"+marker+"\n"+next_action+"\n\n"+body.lstrip("\n")
        else:
            text=marker+"\n"+next_action+"\n\n"+text
        p.write_text(text,encoding="utf-8")
    progress=dict(
        id="BTC_post_PN_continuation_author_context_v26",
        updated_utc=datetime.now(timezone.utc).isoformat(),
        status="author_context_corrected_question_resolved",
        report=OUT.name+"/README.md", source_review=OUT.name+"/source_review.json",
        geometry_review=OUT.name+"/geometry_review.json",
        preferences=OUT.name+"/source_preferences_v26.json",questions=OUT.name+"/questions.json",
        pending_questions=0, active_candidate_changed=False, working_labels_changed=False,
        model_retrained=False, production_promoted=False, overall_goal_complete=False)
    for name,s in states.items():
        s.update(updated_utc=progress["updated_utc"],current_next_action=next_action,
            previous_level_preference_source=s["current_level_preference_source"],
            current_level_preference_source=progress["preferences"],
            current_level_author_bar_review=progress["report"],
            current_level_author_bar_questions=progress["questions"],
            current_level_pending_author_question=None,
            current_level_post_PN_context_review=progress["geometry_review"],
            current_level_selection_hypothesis_status="July_accumulation_after_PN_May_existing_rise_stop_hypothesis_rejected",
            latest_BTC_post_PN_continuation_progress=deepcopy(progress),
            current_standing_instructions_sha256=sha(ROOT/"AGENTS.md"),
            current_handoff_sha256=sha(ROOT/"TRAINING_HANDOFF.md"))
        s["current_pending_author_level_review"].update(
            status="all_current_questions_resolved",questions=progress["questions"],
            pending_ids=[],resolved_ids=[x["id"] for x in q["resolved"]])
        old=s.get("latest_BTC_directional_reaction_progress")
        if old:
            old.update(pending_questions=0,author_context_superseded_by=progress["report"])
        for item in s.get("current_next_actions",[]):
            if item.get("id")=="BTC_directional_reaction_resume_20261020":
                item.update(pending_questions=0,author_context_superseded_by=progress["report"])
        s["current_next_actions"]=[deepcopy(progress)]+s.get("current_next_actions",[])
        for task in s.get("tasks",[]):
            if task.get("id")=="reanalyze_all_author_levels_ultra_with_primary_KB":
                task.update(current_next_action=next_action,latest_report=progress["report"],
                            latest_research_progress=deepcopy(progress))
        (T/name).write_text(json.dumps(s,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    checks=dict(
        v25_fields_and_working_decisions_preserved=True,
        source_and_geometry_checks_pass=True,
        current_v26=all(read(T/n)["current_level_preference_source"]==progress["preferences"] for n in states),
        pending_question_closed=all(read(T/n)["current_level_pending_author_question"] is None for n in states),
        runtime_and_active_inputs_unchanged=all(sha(ROOT/p)==h for p,h in {**active,**runtime}.items()),
        current_candidate_unchanged=all(read(T/n)["current_level_research_candidate"]==BASE.name+"/candidate" for n in states))
    assert all(checks.values())
    write("verification.json",dict(all_checks_passed=True,checks=checks,
          report_check_counts={n:len(d["checks"]) for n,d in reports.items()},
          scope="Author context/data/checkpoint integrity, not a new automatic detector or profit evaluation."))
    paths=[p for p in OUT.rglob("*") if p.is_file() and "__pycache__" not in p.parts
           and p.name!="artifact_manifest.json"]
    paths += [ROOT/"AGENTS.md",ROOT/"TRAINING_HANDOFF.md",ROOT/".gitignore",*[T/n for n in states]]
    write("artifact_manifest.json",{rel(p):sha(p) for p in paths})
    print(dict(saved=True,checks=len(checks),pending_questions=0,preferences="v26"))


if __name__=="__main__":
    main()
