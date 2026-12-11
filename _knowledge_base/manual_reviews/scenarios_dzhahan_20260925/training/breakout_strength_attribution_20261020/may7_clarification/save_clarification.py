"""Record the author's scope correction; do not infer a new trading rule."""
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil

OUT = Path(__file__).resolve().parent
PREVIOUS = OUT.parent
T = PREVIOUS.parent
ROOT = next(p for p in OUT.parents if (p/"knowledge_bot").is_dir())


def read(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def rel(p):
    return p.relative_to(ROOT).as_posix()


def write(p, data):
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")


def main():
    source = OUT/"author_reply.json"
    answer = read(source)
    parent_path = PREVIOUS/"source_preferences_v24.json"
    parent = read(parent_path)
    active = read(PREVIOUS/"active_inputs_before.json")
    runtime = read(PREVIOUS/"runtime_before.json")
    assert all(sha(ROOT/p) == h for p, h in {**active, **runtime}.items())
    names = ["TRAINING_STATE.json", "NEXT_MODEL_TASKS.json"]
    states = {name: read(T/name) for name in names}
    expected = parent_path.relative_to(T).as_posix()
    assert all(s["current_level_preference_source"] == expected for s in states.values())
    archive = OUT/"source_checkpoint"
    archive.mkdir(exist_ok=True)
    for p in [ROOT/"AGENTS.md", ROOT/"TRAINING_HANDOFF.md", *[T/n for n in names]]:
        assert not (archive/p.name).exists(), "Checkpoint already saved; do not replay blindly."
        shutil.copyfile(p, archive/p.name)

    prefs = deepcopy(parent)
    source_id = "A20261020_MAY7_LONG_BREAKOUT_NOT_CLOSE_NEAR_LEVEL"
    prefs["sources"][source_id] = dict(
        path=rel(source), sha256=sha(source),
        source_type="direct_user_reply", verified_verbatim_chat=True)
    may = next(x for x in prefs["author_directional_reaction_attribution_reviews"]
               if x["contact_date_UTC"] == "2025-05-07")
    may["clarification_source_id"] = source_id
    may["author_assessment"].update(
        close_near_level_premise=False,
        breakout_direction="long",
        author_rejects_assistant_explanation_through_lows=True,
        alternate_upper_level_required_for_this_review=False,
        April_close_near_breakout_mechanism_must_not_be_assumed_here=True)
    prefs["parent_binding"] = dict(path=rel(parent_path), sha256=sha(parent_path))
    prefs["version_note"] = "v25: May7 long-breakout explanation corrected; no close-near premise or upper-price dependency."
    prefs["v25_extension"] = dict(
        author_source=rel(source), May7_close_near_level_premise=False,
        May7_breakout_direction="long", wrong_upper_boundary_question_closed=True,
        April20_annotation_unchanged=True, no_working_selection_or_numeric_rule_change=True)
    allowed_changes = {"sources", "parent_binding", "version_note", "author_directional_reaction_attribution_reviews"}
    assert all(prefs[k] == v for k, v in parent.items() if k not in allowed_changes)
    old_may = next(x for x in parent["author_directional_reaction_attribution_reviews"]
                   if x["contact_date_UTC"] == "2025-05-07")
    assert may["observation"] == old_may["observation"] and may["contact_kind"] == "L"
    assert prefs["author_directional_reaction_attribution_reviews"][0] == parent["author_directional_reaction_attribution_reviews"][0]
    write(OUT/"source_preferences_v25.json", prefs)

    questions = read(PREVIOUS/"questions.json")
    assert len(questions["pending"]) == 1
    question = questions["pending"].pop()
    assert question["id"] == "BTC_May7_breakout_upper_boundary_identity"
    question.update(
        status="closed_false_close_near_premise_corrected_by_author",
        answer=answer["verbatim"], answer_source=rel(source),
        answer_source_relative_to="repository_root",
        upper_price_supplied=False, further_upper_price_answer_required=False)
    questions["resolved"].append(question)
    now = datetime.now(timezone.utc).isoformat()
    questions.update(updated_utc=now, current_pending_count=0,
                     new_questions_sent=0, new_questions_answered=1)
    write(OUT/"questions.json", questions)
    next_action = (
        "Последнее уточнение: breakout_strength_attribution_20261020/may7_clarification/README.md "
        "и source_preferences_v25.json. 7 мая 2025 бар НЕ закрылся возле уровня. Автор исправляет "
        "объяснение через лои при пробитии в лонг. Апрельскую предпосылку близкого закрытия "
        "возле 85 211 сюда не переносить. Вопрос о другой верхней майской линии закрыт "
        "из-за неверной предпосылки; не ожидать цену и не повторять вопрос. "
        "Майский механизм оценивать отдельно; существующий эксперимент разделения движения "
        "при близком закрытии не считать доказанным исправлением этого случая. "
        "Исходный нижний контакт не переименовывать в верхний, настоящие отскоки Low→лонг "
        "не запрещать. Апрельская аннотация, отказ J237 и остальные авторские решения сохранены. "
        "Продолжить исправление принадлежности реакции и общего отбора с базой и закрытой "
        "историей; открытых вопросов этого этапа нет. Текущий кандидат и 25 рабочих линий "
        "прежние, ошибки выбора 83 774,3 / 95 700,1 ещё остаются. 100 688 локальный, "
        "101 333 слабый, минимум BTC 3,5% отменён. Модель не менялась."
    )
    marker = "Уточнение автора BTC, 20 октября 2026: May7 direction clarification (v25)."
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
        id="BTC_May7_direction_clarification_v25",
        updated_utc=now, status="author_scope_corrected_no_pending_question",
        report=(OUT/"README.md").relative_to(T).as_posix(),
        preferences=(OUT/"source_preferences_v25.json").relative_to(T).as_posix(),
        questions=(OUT/"questions.json").relative_to(T).as_posix(),
        candidate_changed=False, model_retrained=False, pending_questions=0,
        automatic_working_selection_repair_complete=False)
    for name, s in states.items():
        s.update(
            updated_utc=now, current_next_action=next_action,
            previous_level_preference_source=s["current_level_preference_source"],
            current_level_preference_source=progress["preferences"],
            current_level_author_bar_review=progress["report"],
            current_level_author_bar_questions=progress["questions"],
            current_level_pending_author_question=None,
            current_level_selection_hypothesis_status="April_and_May_attribution_separated_no_May_close_near_premise",
            latest_BTC_May7_clarification=deepcopy(progress),
            current_standing_instructions_sha256=sha(ROOT/"AGENTS.md"),
            current_handoff_sha256=sha(ROOT/"TRAINING_HANDOFF.md"))
        pending = s["current_pending_author_level_review"]
        pending.update(status="all_current_questions_resolved", questions=progress["questions"],
                       pending_ids=[], resolved_ids=[q["id"] for q in questions["resolved"]])
        old_progress = s.get("latest_BTC_breakout_attribution_progress")
        if old_progress:
            old_progress.update(current_pending_author_questions=0,
                                question_status_superseded_by=progress["report"],
                                May7_scope_superseded_by=progress["report"])
        for old in s.get("current_next_actions", []):
            if old.get("id") == "BTC_breakout_strength_attribution_20261020":
                old.update(current_pending_author_questions=0,
                           May7_scope_superseded_by=progress["report"])
        s["current_next_actions"] = [deepcopy(progress)]+s.get("current_next_actions", [])
        for task in s.get("tasks", []):
            if task.get("id") == "reanalyze_all_author_levels_ultra_with_primary_KB":
                task.update(current_next_action=next_action, latest_report=progress["report"],
                            latest_research_progress=deepcopy(progress))
        write(T/name, s)
    checks = dict(
        runtime_and_candidate_unchanged=all(sha(ROOT/p) == h for p, h in {**active, **runtime}.items()),
        no_pending_questions=not read(OUT/"questions.json")["pending"],
        no_May_close_near_premise=may["author_assessment"]["close_near_level_premise"] is False,
        May_long_direction=may["author_assessment"]["breakout_direction"] == "long",
        no_new_upper_price=may["author_assessment"]["alternate_upper_level_display_price"] is None,
        no_global_low_to_long_veto=may["author_assessment"]["blanket_low_to_long_veto"] is False,
        current_v25=all(read(T/n)["current_level_preference_source"] == progress["preferences"] for n in names),
        current_pending_pointer_cleared=all(read(T/n)["current_level_pending_author_question"] is None for n in names))
    assert all(checks.values())
    write(OUT/"verification.json", dict(all_checks_passed=True, checks=checks,
          source_bindings={rel(p):sha(p) for p in [
              source, parent_path, PREVIOUS/"source_review.json",
              PREVIOUS/"proposal/causal_breakout_observer.py"]},
          scope="Annotation and continuation consistency; no algorithm accuracy claim."))
    paths = [p for p in OUT.rglob("*") if p.is_file() and p.name != "artifact_manifest.json"]
    paths += [ROOT/"AGENTS.md", ROOT/"TRAINING_HANDOFF.md", *[T/n for n in names]]
    write(OUT/"artifact_manifest.json", {rel(p):sha(p) for p in paths})
    print(dict(saved=True, checks=len(checks), pending_questions=0,
               preferences="v25", runtime_and_candidate_unchanged=True))


if __name__ == "__main__":
    main()
