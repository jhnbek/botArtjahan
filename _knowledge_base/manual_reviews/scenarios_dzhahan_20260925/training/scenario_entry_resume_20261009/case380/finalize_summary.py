"""Summarize case380's frozen public replay and the missing captioned path."""
from collections import Counter
from datetime import datetime, timezone
import gzip
import hashlib
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(name):
    return json.loads((OUT / name).read_text(encoding="utf8"))


def utc(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc).isoformat()


def save(name, data):
    with (OUT / name).open("x", encoding="utf8") as handle:
        json.dump(data, handle, ensure_ascii=False, indent=2, allow_nan=False)
        handle.write("\n")


def main():
    report, verify = load("report.json"), load("verification.json")
    assert report["all_checks_passed"] and verify["all_checks_passed"]
    for name, expected in verify["artifacts_sha256"].items():
        assert sha(OUT / name) == expected
    rows = [json.loads(line) for line in gzip.open(OUT / "quotes.jsonl.gz", "rt", encoding="utf8")]
    assert len(rows) == 1800
    threshold = report["first_observed_SHORT_threshold_quote"]
    assert threshold and threshold["raw"]["action"] == "wait"
    assert not report["signals"] and not report["raw_signals"]
    low = report["first_retrospective_M1_range_threshold"]
    previous = next(row for row in rows if row["at_ms"] == threshold["at_ms"]-60000)
    cause = load("first_threshold_full_output.json")
    summary = dict(
        schema="case380_frozen_caption_route_gap_v1", all_checks_passed=True,
        scenario_id=380, symbol="XLMUSDT", category="linear", window=report["window"],
        model_sha256=report["model_sha256"],
        status="captioned_observed_one_H1_ATR_entry_not_emitted_by_current_public_route",
        first_observed_threshold_quote={
            "utc": threshold["utc"], "price": threshold["price"],
            "H1_ATR": threshold["ATR"], "level": report["level"],
            "SHORT_threshold": threshold["SHORT_threshold"],
            "public_action": threshold["raw"]["action"], "execution_signal": False,
            "learned_readiness": threshold["raw"]["model_readiness"],
        },
        previous_observed_quote={"utc": previous["utc"], "price": previous["price"], "action": previous["raw"]["action"]},
        retrospective_first_threshold_minute={
            "open_utc": utc(low["open_ms"]), "close_utc": utc(low["close_ms"]),
            "low": low["low"], "threshold": low["threshold"],
            "used_as_live_quote": False, "exact_tick_or_fill_established": False,
        },
        counts={**report["counts"], "M1_opens": 1800,
                "raw_action_counts": dict(Counter(row["raw"]["action"] for row in rows)),
                "raw_reason_counts": dict(Counter(row["raw"]["reason"] for row in rows)),
                "emitted_signals": 0, "H1_aggregation_matches": 30},
        runtime_explanation={
            "D1_counts": cause["prerequisite_majority"]["counts"],
            "learned_action": cause["model_readiness"]["learned_action"],
            "daily_continuation_status": cause["daily_breakout_continuation"]["status"],
            "automatic_chop_status": cause["automatic_chop_atr"]["status"],
            "interpretation": "The observed quote meets the explicit caption's1H1ATR distance. At the closed00:00 snapshot, learned WAIT has priority; the separate rule continuation requires a D1body crossing that has not happened. The general positive-D1-tie supplement correctly does not apply to0:3. Later fullH1 confirmation waits for proximity. This is not a wrong-direction trade or an incorrect00:00 proxy WAIT.",
        },
        original30h_expiry_verified=report["original30h_expiry_verified"],
        full_future_OHLC_poison_and_prefix_equality=report["full_future_OHLC_poison_and_prefix_equality"],
        all_review_inputs_absent=all(value is None for value in report["review_inputs"].values()),
        next_bounded_step="Implement and separately evaluate a source-bound explicit observed1H1ATR-after-breakout family for the captioned context, or first establish a general selector from author evidence. Preserve approach/zone/retouch/expiry/daily-direction guards; do not remove the separate tie requirement or force model probabilities.",
        no_new_author_rule_inferred=True, runtime_state_labels_model_changed=False,
        false_positive_quality_or_profitability_established=False,
        scope="Previously inspected validation case; source-bound diagnostic, not a fresh blind result.",
        artifacts_sha256={name:sha(OUT / name) for name in (
            "source_review.json", "report.json", "verification.json", "replay.py",
            "minute_history.json", "first_threshold_full_output.json", "quotes.jsonl.gz")},
    )
    save("completion_summary.json", summary)
    text = """№380: на текущей модели W подтверждён пропуск прямо подписанного входа после одного H1 ATR. За исходные30ч public API не выдал ни одного сигнала.

Исходная подпись H1: «ТВХ: ПОСЛЕ ТОГО КАК БУДЕТ ПРОЙДЕН 1 АТР НА ЧАСОВИКЕ ПОСЛЕ ПРОБИТИЯ УРОВНЯ». Стрелка указывает закрытие дневки, а сохранённая00:00 метка — приближённый часовой ориентир. В00:00 цена ещё выше уровня: WAIT в этот момент корректен.

Первое наблюдаемое открытие M1 за порогом — **1 декабря2025,00:19 UTC, цена0,24118**. Уровень0,242991209677; известный закрытый H1 ATR0,001602; SHORT-порог0,241389209677. API сохраняет WAIT. Исторический минимум0,24135 показывает первое пересечение внутри **00:17–00:18**; этот минимум не использовался как текущая котировка. Точный тик и исполнение неизвестны.

Причина видна в маршруте: до следующего закрытого H1 модель выбирает WAIT. Самостоятельная ветка продолжения требует уже состоявшегося пересечения уровня телом D1, которого в этом примере ещё нет. Отдельное общее правило распила при равенстве дневных предпосылок правильно не применяется к0LONG:3SHORT. В01:00 срабатывает ожидание после протяжённого первого пробоя, позднее полное закрепление H1 требует возвращения к уровню. Имеющиеся маршруты не реализуют указанный в исходнике вход во время первого часа.

Проверено1800 фактических M1-open котировок за1декабря00:00—2декабря06:00UTC и1804 вызова текущего public API. Все30 агрегатов M1 совпали с сохранёнными H1; закрытый префикс, подмена будущих OHLC и исходный срок30ч прошли. Индивидуальных review-поправок №380 в API нет.

Исходные картинки, реестр авторских корректировок, первичная лекция и полный Pine ATR прочитаны; [source_review.json](source_review.json) хранит пути, строки, SHA и границы вывода. Первичная лекция подтверждает каузальный расчёт ATR, но сама по себе не определяет универсальный выбор всех семейств входа. Следующий ограниченный шаг — подключить явно подписанную семью с привязкой к источнику либо сначала обосновать общий selector. Снимать ограничение отдельного tie-правила или подгонять вероятности модели ради этого случая нельзя.

Торговый код, модель, состояние, разметка и старые отчёты не менялись. [completion_summary.json](completion_summary.json) — краткий машинный итог; [report.json](report.json) и [verification.json](verification.json) — полный результат и проверки; [replay.py](replay.py) — воспроизведение. Это диагностика уже просмотренного validation-примера, не результат нового слепого теста и не расчёт прибыли.
"""
    with (OUT / "README.md").open("x", encoding="utf8") as handle:
        handle.write(text)
    save("completion_manifest.json", dict(schema="case380_new_artifacts_sha256_v1",
        files={path.relative_to(OUT).as_posix():sha(path) for path in sorted(OUT.rglob("*"))
               if path.is_file() and "__pycache__" not in path.parts}))
    print(json.dumps({name:sha(OUT / name) for name in (
        "completion_summary.json", "completion_manifest.json", "report.json", "verification.json")}, indent=2))


if __name__ == "__main__":
    main()
