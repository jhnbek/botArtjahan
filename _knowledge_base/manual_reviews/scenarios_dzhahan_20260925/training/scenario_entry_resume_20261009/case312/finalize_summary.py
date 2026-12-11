"""Summarize frozen case312 observations without new runtime calls."""
from datetime import datetime, timezone
import gzip
import hashlib
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent


def load(name):
    return json.loads((OUT / name).read_text(encoding="utf8"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def utc(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc).isoformat()


def save(name, value):
    with (OUT / name).open("x", encoding="utf8") as handle:
        json.dump(value, handle, ensure_ascii=False, indent=2, allow_nan=False)
        handle.write("\n")


def main():
    report, verification = load("report.json"), load("verification.json")
    assert report["all_checks_passed"] and verification["all_checks_passed"]
    for name, expected in verification["artifacts_sha256"].items():
        assert sha(OUT / name) == expected
    rows = [json.loads(line) for line in gzip.open(OUT / "quotes.jsonl.gz", "rt", encoding="utf8")]
    assert len(rows) == 1800
    first = report["first_chronological_signal"]
    emitted = [row for row in rows if row["consumed"]["execution_signal"]]
    assert len(emitted) == 1 and emitted[0] == first
    assert all(row["raw"]["action"] != "long" for row in rows)
    previous = next(row for row in rows if row["at_ms"] == first["at_ms"] - 60000)
    assert not previous["raw"]["execution_signal"]
    low = report["first_retrospective_M1_range_threshold"]
    summary = dict(
        schema="case312_frozen_result_summary_v1", all_checks_passed=True,
        scenario_id=312, symbol="TAOUSDT", category="linear",
        status="existing_one_H1_ATR_rule_reproduced_on_real_M1_open_quotes",
        window=report["window"], model_sha256=report["model_sha256"],
        first_observed_signal={
            "utc": first["utc"], "price": first["price"], "action": "short",
            "trigger": first["raw"]["condition"]["trigger"],
            "known_H1_ATR": first["ATR"], "level": report["level"],
            "one_H1_ATR_SHORT_threshold": first["SHORT_threshold"],
        },
        previous_observed_quote={"utc": previous["utc"], "price": previous["price"], "action": "wait"},
        first_retrospective_threshold_minute={
            "open_utc": utc(low["open_ms"]), "close_utc": utc(low["close_ms"]),
            "low": low["low"], "threshold": low["threshold"],
            "exact_tick_known": False, "used_as_live_price_input": False,
        },
        counts={**report["counts"], "M1_opens": len(rows), "emitted_signals": len(emitted),
                "opposite_LONG_signals": 0, "H1_aggregates_matching_saved_history": 30},
        all_review_inputs_absent=all(value is None for value in report["review_inputs"].values()),
        original30h_expiry_verified=report["original30h_expiry_verified"],
        full_future_OHLC_poison_and_prefix_equality=report["full_future_OHLC_poison_and_prefix_equality"],
        earlier_H1_01_00_WAIT_is_correct=True,
        old_H1_proxy_label_changed=False, runtime_changed=False, state_changed=False,
        execution_fills_or_profitability_established=False,
        review_scope="Previously reviewed test case; this is diagnostic replay, not a new blind quality score.",
        source_files={name: sha(OUT / name) for name in (
            "report.json", "verification.json", "source_review.json", "replay.py",
            "minute_history.json", "first_signal_full_output.json", "quotes.jsonl.gz")},
    )
    save("completion_summary.json", summary)
    text = """№312 проверен на текущей модели W и реальных минутных данных Bybit TAOUSDT linear за 4 марта 2025 00:00 — 5 марта 06:00 UTC. Правило входа сохранено: SHORT после прохождения одного часового ATR под уровнем.

Первый сигнал на наблюдаемых открытиях M1 — **4 марта 2025 в 01:11 UTC, цена 288,59**. Уровень 298,575701449; известный на тот момент H1 ATR 9,652; порог SHORT 288,923701449. В 01:00 цена 292,77 и в 01:10 цена 289,33 ещё выше порога, поэтому WAIT корректен.

Минутный бар **01:09–01:10** уже имеет минимум 288,67: исторические OHLC показывают, что порог был достигнут внутри этой минуты. Точный тик и исполнение сделки по этим данным неизвестны. Минимум завершившейся минуты не подставлялся вместо текущей котировки; время 01:11 относится именно к первому проверенному M1-open сигналу.

Проверены 1800 минутных открытий и 1804 вызова действующего public API. После consume_once остаётся один сигнал; 1483 повтора подавлены. Противоположных LONG нет. Все 30 агрегатов M1 совпадают с ранее сохранёнными H1. Проверки исходного срока 30 часов, закрытого префикса и подмены будущих OHLC прошли. Индивидуальных review-поправок №312 в текущих входах API нет.

Исходная подпись и сохранённое уточнение автора сверены с первичным контекстом базы и присланной формулой ATR. Источники и SHA — в [source_review.json](source_review.json). Старый индекс коррекций имеет устаревшую привязку SHA к runtime; использованы непосредственно сохранённый авторский текст и первичный материал, индекс не менялся. Исходная подпись D1 называет подход ПН-баром; по позднему общему правилу 1,8 ATR данный D1 имеет диапазон 1,4655 ATR и не классифицируется как ПН. Эта разница отражена отдельно и не исправлялась вручную ради результата.

Код торговли, модель, разметка, состояние и прежние отчёты не менялись. Это диагностика уже разбиравшегося тестового примера; подтверждение исполнения ордера, доходности или нового независимого качества не проводилось.

Итог: [completion_summary.json](completion_summary.json), полный результат: [report.json](report.json), проверки и привязки к коду: [verification.json](verification.json), воспроизводимый прогон: [replay.py](replay.py). Прогон использует сохранённый минутный кэш; выходные файлы защищены от перезаписи.
"""
    with (OUT / "README.md").open("x", encoding="utf8") as handle:
        handle.write(text)
    save("completion_manifest.json", {
        "schema": "case312_new_artifacts_sha256_v1",
        "files": {path.relative_to(OUT).as_posix(): sha(path)
                  for path in sorted(OUT.rglob("*")) if path.is_file()
                  and "__pycache__" not in path.parts},
    })
    print(json.dumps({name: sha(OUT / name) for name in (
        "completion_summary.json", "completion_manifest.json", "report.json", "verification.json")}, indent=2))


if __name__ == "__main__":
    main()
