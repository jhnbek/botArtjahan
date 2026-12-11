"""Keep the one new comparison separate from previously resolved questions."""
from datetime import datetime, timezone
from prepare import OUT, T, read, write, sha, rel


def main():
    previous = T/"breakout_strength_attribution_20261020/may7_clarification/questions.json"
    questions = read(previous)
    assert questions["pending"] == []
    question = (
        "Сравнил BTC 7 мая и 7 июля 2025. Июльский бар вы ранее назвали подтверждением уровня "
        "107\u202f432,6: он закрылся ниже предыдущего дня, затем цена выросла. В мае рост начался "
        "уже 6-го, а 7-е закрылось ещё выше. Правильно ли, что отличие — июльский бар остановил "
        "отдельный откат, а майский лишь находился внутри уже начавшегося роста? Или решающий "
        "признак другой? [Сравнение реальными барами]"
        "(C:/Projects/bot_treiding/botArtjahan/_knowledge_base/manual_reviews/"
        "scenarios_dzhahan_20260925/training/directional_reaction_resume_20261020/"
        "charts/BTC_May7_vs_July7_OHLC.png)."
    )
    chart = OUT/"charts/BTC_May7_vs_July7_OHLC.png"
    questions["pending"] = [dict(
        id="BTC_May7_vs_July7_independent_pullback_role",
        status="asked_awaiting_author_reply",
        question=question, answer=None, chart=rel(chart), chart_sha256=sha(chart),
        prior_J237_rejection_and_July7_confirmation_preserved=True,
        not_a_request_for_May_close_near_or_other_upper_price=True,
        proposed_role_difference_is_hypothesis_not_author_rule=True,
        independent_April_work_can_continue=True)]
    questions.update(updated_utc=datetime.now(timezone.utc).isoformat(),
                     current_pending_count=1, new_questions_sent=1, new_questions_answered=0,
                     previous_register=dict(path=rel(previous), sha256=sha(previous)))
    write("questions.json", questions)
    print({"new_comparison_question":1,"previous_answers_preserved":True})


if __name__ == "__main__":
    main()
