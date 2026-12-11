"""Read-only extraction of primary KB excerpts; writes only knowledge_evidence.json."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / "knowledge/catalog/lectures").is_dir())
TRAINING = "_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def lecture(digest: str, segment: int) -> str:
    return f"knowledge/catalog/lectures/{digest}/transcript_segment-{segment:04d}.md"


SPECS = [
    {
        "id": "direction_from_combined_premises",
        "path": lecture("20dee445cff73c0b6e9820009610618d3d45d6cab70e1e16a40916275c37d52c", 3),
        "lines": [263, 489],
        "interpretation": "Несколько наблюдаемых предпосылок формируют ожидаемое направление; предпосылки объясняют, почему ожидают следующий LONG.",
        "limits": "Исторический пример считает near-close отдельно. Последняя авторская поправка262 запрещает отдельный голос near-close на самом D1 ЛП; старый подсчёт не восстанавливает отменённый голос.",
    },
    {
        "id": "compression_can_fail",
        "path": lecture("f84e580cd4fe67790f0f4e1ae0228d9a2629a5aeb7d10f475d8b03736384aadf", 2),
        "lines": [165, 179, 187, 193, 199, 275],
        "interpretation": "Поджатие снизу даёт ожидание пробоя, но может сломаться: лои сравнялись/перебиты и закрытие ниже удерживавшего бара. Это не гарантия LONG и не основание считать каждую пару отдельным голосом.",
        "limits": "Применение поджатия в роботе уточнено пользователем: неблагоприятный хвост допускается при более высоком закрытии; для SHORT зеркально. Историческая лекция не меняет это уточнение.",
    },
    {
        "id": "no_false_breakout_reaction_is_breakout_premise",
        "path": lecture("86d7d1424431851a9554d4ab731f287d9e708c3a8149943e8312192f55cbb1b8", 1),
        "lines": [55, 71, 203, 213],
        "interpretation": "Отсутствие реакции на ЛП рассматривается отдельно от ЛП и является предпосылкой к продолжению/пробою; нормальная реакция на ЛП — движение в обратную сторону.",
        "limits": "Эти абзацы не дают численного порога отсутствия реакции или готового автоматического условия1 H1 ATR.",
    },
    {
        "id": "no_reaction_visible_on_H1_can_override_yesterday_false_breakout",
        "path": lecture("74100fbf616867553e112942c2a95cb0db033b9a5595952dbdaf90dbab4cbb2f", 2),
        "lines": [211, 217, 225, 233, 239, 247, 253],
        "interpretation": "На следующий день после D1 ЛП допускается пробой в противоположную сторону, если на H1 сохранилось накопление и нет ожидаемой реакции. Если такой H1 структуры нет, повторный пробой может стать новым ЛП/распилом.",
        "limits": "Нельзя автоматически объявить любое повторное касание отсутствием реакции. Цитата не является новой разметкой прилипания, численного порога не задаёт.",
    },
    {
        "id": "no_reaction_return_without_new_lows",
        "path": lecture("20dee445cff73c0b6e9820009610618d3d45d6cab70e1e16a40916275c37d52c", 3),
        "lines": [667, 673, 681, 701],
        "interpretation": "В конкретном примере отсутствие реакции видно по тому, что после ЛП не обновили лои и вернулись на ближний ретест; затем закрытие за уровнем усиливает продолжение.",
        "limits": "Это причинный пример в контексте накопления/ретеста; не универсальное достаточное условие входа после любого одного бара.",
    },
    {
        "id": "whole_bar_revalidates_chopped_level",
        "path": lecture("44e0b8805b580f9c7690c0397623355cddbcf4bab9a964e030f03bc4846592a8", 2),
        "lines": [9, 15, 21],
        "interpretation": "После распила бар целиком с хвостами на одной стороне подтверждает уровень, который снова разрешено рассматривать для торговли при возврате.",
        "limits": "Это не безусловное правило: первый полный H1 автоматически выбирает направление независимо от D1. Историческое разрешение уровня проторговки не восстанавливает отменённый пользователем отдельный тип уровня.",
    },
    {
        "id": "chop_departure_return_traded_in_daily_direction",
        "path": lecture("416601167d01acf7eab435182d5ef50240c180511d18f14a9b683d7bac1a7fd3", 3),
        "lines": [279, 287, 293, 301, 307, 315, 321, 327, 335],
        "interpretation": "При распиле можно ждать лимит либо отлипание и возврат. Направление выбирается по D1. Для LONG сценария отлипание вниз привлекает шортистов, а возврат к уровню позволяет рассматривать LONG и ожидаемый импульс от их стопов.",
        "limits": "Для260 это основание не считать отлипание/полный SHORT H1 само по себе окончательным выбором SHORT. Источник предполагает, что D1 направление уже установлено: ничью1:1 сам не разрешает. Упомянутые30% ATR не следует автоматически подменять1 H1 ATR или процентом цены.",
    },
    {
        "id": "H1_confirmation_requires_context_and_small_volatility",
        "path": lecture("416601167d01acf7eab435182d5ef50240c180511d18f14a9b683d7bac1a7fd3", 2),
        "lines": [83, 97, 103, 111, 117, 125, 131, 137, 145],
        "interpretation": "После распила важны уменьшение волатильности относительно прошлых баров и прекращение пересечений. Закрытие H1 выше уровня помогает, но после PN H1 рекомендуют посмотреть следующий час и не пустят ли цену обратно.",
        "limits": "Относительная величина баров здесь дана качественно; новую модель прилипания или численный порог этот аудит не создаёт.",
    },
    {
        "id": "whole_bar_failed_return_whole_bar_entry_sequence",
        "path": lecture("9377d3ab8d3e5f2af6180dedba667dfacc6f6d7cc8077915c95c579c69ebe277", 1),
        "lines": [281, 289, 295, 303, 309, 317],
        "interpretation": "Один описанный вариант ТВХ: пробой, целый бар за уровнем, попытка вернуться, её неудача и повторный целый бар; вход после закрытия подтверждения со стопом за попыткой возврата.",
        "limits": "Автор говорит про один вариант, в этом месте про M5. Не объявлять его единственным входом либо автоматическим H1 направлением. Исторические30% ATR не отменяют текущую зону цены0.2–0.3%.",
    },
    {
        "id": "limit_candle_price_tolerance_in_original_lecture",
        "path": lecture("86d7d1424431851a9554d4ab731f287d9e708c3a8149943e8312192f55cbb1b8", 3),
        "lines": [105, 111, 119, 125, 133, 139],
        "interpretation": "Визуальный лимит не требует копейка-в-копейку всех касаний; показаны небольшие различия цен и недобои. Чем точнее удары, тем сильнее лимит.",
        "limits": "Это пример BTC около40551 с разницей50–100$, а не фиксированный допустимый процент для любого инструмента. Источник специально говорит, что бары не перебивают друг друга; разрешение небольшого прокола уточнено позже пользователем отдельно.",
    },
    {
        "id": "entry_luft_is_twenty_percent_of_stop",
        "path": lecture("91023573885f6470247ccfa8d501a1e1064dccc1178729010ac395b5d2e2108b", 2),
        "lines": [383, 397, 479, 485, 493],
        "interpretation": "Вход от лимита может выставляться с зазором: в лекции люфт20% размера стопа, пример входа10.02 при уровне10.",
        "limits": "Это зазор заявки от уровня. Не подменять им допустимый прокол лимитной свечи, порог ЛП или текущую зону ТВХ0.2–0.3%.",
    },
    {
        "id": "saved_author_limit_penetration_correction",
        "kind": "saved_project_methodology_summary_not_original_lecture",
        "path": "_knowledge_base/manual_reviews/strong_levels_algorithm_20260923/README.md",
        "lines": [73, 74, 78, 80, 81, 82, 83, 84],
        "interpretation": "Сохранена прежняя пользовательская правка: небольшой прокол может быть люфтом лимитного касания; пример24июня Low59065.8 при БСУ59081.4.",
        "limits": "Документ явно отличает подтверждённый пользователем принцип от0.01ATR — параметра реализации, который пользователь численно не подтверждал. Это сохранённое описание разбора, не первичная лекция и не дословная запись всей переписки.",
    },
    {
        "id": "saved_limit_tolerance_parameter_not_author_constant",
        "kind": "saved_project_methodology_summary_not_original_lecture",
        "path": "_knowledge_base/manual_reviews/bsu_distance_20260924/README.md",
        "lines": [23, 24, 26, 27, 28, 29],
        "interpretation": "Методика сохраняет0.01ATR для малого прокола и отделяет ЛП как контекст входа.",
        "limits": "Числа названы проверяемыми параметрами реализации по ручному разбору, не дословными правилами базы. Непросмотренные бары не одобрены автоматически.",
    },
    {
        "id": "latest_author262_near_close_exclusion",
        "kind": "saved_direct_author_quote_with_generated_interpretation",
        "path": f"{TRAINING}/direction_false_breakout_262_20261005/author_instruction.json",
        "lines": [4],
        "interpretation": "Последнее явное авторское указание262: near-close на ЛП не является независимой предпосылкой. Для262 LONG=ЛП+безоткатный подход, SHORT=поджатие.",
        "limits": "Процитировано только полеauthor_text. Остальные поля JSON — сохранённая интерпретация кода/агента. Это указание имеет приоритет над историческим примером с отдельным near-close голосом.",
    },
    {
        "id": "latest_author323_specific_small_penetration_entry",
        "kind": "saved_direct_author_quote_with_generated_interpretation",
        "path": f"{TRAINING}/author_entry_acceptance_323_20261001.json",
        "lines": [4],
        "interpretation": "Автор принял свечу323 с проколом0.1045% как ТВХ.",
        "limits": "Индивидуальное подтверждение свечи323 не задаёт универсальный минимальный процент пробоя и не меняет общий допуск лимитных свечей.",
    },
]


def extract(spec: dict) -> dict:
    path = ROOT / spec["path"]
    rows = path.read_text(encoding="utf-8").splitlines()
    excerpts = []
    for number in spec["lines"]:
        raw = rows[number - 1]
        assert raw.strip() and not raw.startswith(("##", "[", "<")), (spec["id"], number, raw)
        preceding = rows[:number]
        timestamps = [r.removeprefix("## ") for r in preceding if re.match(r"## \d{2}:\d{2}:\d{2}", r)]
        excerpts.append({
            "line": number,
            "timestamp": timestamps[-1] if timestamps else None,
            "quote_exact_file_text": raw,
        })
    return {
        "id": spec["id"],
        "source_kind": spec.get("kind", "primary_imported_lecture_transcript"),
        "path": spec["path"],
        "sha256": sha(path),
        "title": rows[0].removeprefix("# "),
        "excerpts": excerpts,
        "interpretation_not_a_source_quote": spec["interpretation"],
        "limits_and_author_precedence": spec["limits"],
    }


def main() -> None:
    entries = [extract(spec) for spec in SPECS]
    sources = {entry["path"]: entry["sha256"] for entry in entries}
    assert all(sha(ROOT / path) == digest for path, digest in sources.items())
    report = {
        "schema": "direction_entry_260_307_primary_knowledge_evidence_v1",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "scope": "Read-only evidence retrieval for direction, failed LP, chop, reverse breakout and tolerance; no algorithm/model/label change.",
        "primary_source_note": "Primary here means imported original lecture transcript paragraphs, not generated catalog formulation, recent training report or independent verification of original audio. Catalog imported_unverified status is not upgraded.",
        "latest_author_instructions_override_historical_lectures": True,
        "entries": entries,
        "synthesis": {
            "260": "KB supports retaining D1 context through chop and evaluating return after opposite departure. It does not resolve the current distinct-vote1:1 tie by itself, nor authorize a new near-close vote on the D1 LP. A causal H1 decision must use only evidence already available at that moment.",
            "307": "KB explicitly supports reversal of yesterday's LP expectation when expected reaction fails and lower-timeframe structure supports the reverse breakout. Exact1 H1 ATR entry needs the already author-approved scenario185/other explicit instruction; no universal numerical1 H1 ATR rule was established by the excerpts here.",
            "no_new_universal_threshold": "0.01ATR is a saved implementation tolerance;20%stop is an entry-order gap;323's0.1045% is case approval. These are distinct and none is promoted into a universal breakout threshold.",
        },
        "search_limitations": [
            "Bounded search of local catalog transcripts and saved methodology; not an exhaustive rereading of every lecture or verification against videos.",
            "No new adhesion labels, training, portfolio run, or automatic rule promotion performed.",
            "Original scenario185/307 image-caption evidence is being independently audited by the sibling scenario agent and is not duplicated here.",
        ],
        "source_hashes": sources,
        "script_sha256": sha(Path(__file__)),
        "checks": {
            "every_excerpt_has_exact_line_and_source_sha": True,
            "source_hashes_stable_after_read": True,
            "primary_and_generated_sources_separated": True,
            "no_core_model_labels_or_state_mutation": True,
        },
    }
    target = HERE / "knowledge_evidence.json"
    target.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"path": target.relative_to(ROOT).as_posix(), "entries": len(entries), "excerpts": sum(len(x["excerpts"]) for x in entries), "sha256": sha(target)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
