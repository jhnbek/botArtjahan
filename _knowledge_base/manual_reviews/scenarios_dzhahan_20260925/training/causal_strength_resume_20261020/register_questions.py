"""Preserve exact questions sent to the author about previously unreviewed contacts."""
from datetime import datetime, timezone
from prepare import T, OUT, read, write


def main():
    questions = read(T/"local_level_revision_20261020/questions.json")
    assert not questions["pending"]
    questions["pending"] = [
        dict(
            id="BTC_Apr20_late_reaction_at_83774",
            status="asked_awaiting_author_reply",
            instrument="BTCUSDT", interval="1d", dates_UTC=["2025-04-20", "2025-04-21", "2025-04-22"],
            price=83774.3,
            chart=OUT.name+"/charts/BTC_Apr20_late_reaction.png",
            scope="Attribution of a specific later contact/departure; the general Apr6 weak-working decision is already answered.",
            exact_question="BTC, 20 апреля 2025: минимум бара — 83\u202f882,7, он не дошёл до линии 83\u202f774,3 на $108,4 (0,129%). Затем 21–22 апреля цена выросла. Робот засчитывает это как сильную реакцию от линии. Вашу оценку уровня от 6 апреля как слабого я сохранил; нужно понять именно поздний бар 20 апреля. Почему этот отход не делает линию сильной: что вы видите в баре и его окружении? [График барами](C:/Projects/bot_treiding/botArtjahan/_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training/causal_strength_resume_20261020/charts/BTC_Apr20_late_reaction.png).",
            answer=None, no_new_label_inferred=True),
        dict(
            id="BTC_J237_May7_May8_late_reaction",
            status="asked_awaiting_author_reply",
            instrument="BTCUSDT", interval="1d", dates_UTC=["2025-05-03", "2025-05-07", "2025-05-08"],
            price=95700.1,
            chart=OUT.name+"/charts/BTC_May7_late_reaction.png",
            scope="Attribution of May7-May8 departure after May4-May6 crossings; original J237 rejection remains valid.",
            exact_question="BTC, линия 95\u202f700,1 от 3 мая 2025: вы ранее исключили её как слабую, внутри канала. После закрытий ниже линии 4–5 мая цена вернулась выше 6 мая; 7 мая минимум 95\u202f724,2 почти коснулся линии, а 8 мая произошёл сильный рост. Робот усиливает уровень именно этим поздним отходом. Почему касание 7 мая и рост 8 мая здесь недостаточны для выбора уровня? [График барами](C:/Projects/bot_treiding/botArtjahan/_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training/causal_strength_resume_20261020/charts/BTC_May7_late_reaction.png).",
            answer=None, no_new_label_inferred=True),
    ]
    questions.update(updated_utc=datetime.now(timezone.utc).isoformat(),
                     current_pending_count=2, new_questions_sent=2, new_questions_answered=0,
                     prior_question_answer_source="local_level_revision_20261020/questions.json",
                     independent_work_can_continue=True)
    write("questions.json", questions)
    print({"questions_pending": 2, "new_author_labels": 0})


if __name__ == "__main__":
    main()
