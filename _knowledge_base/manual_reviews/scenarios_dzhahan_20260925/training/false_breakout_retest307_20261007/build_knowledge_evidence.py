"""Extract primary local lecture evidence for the reviewed rejection of SHORT 307.

No model, label, runtime or continuation file is changed. Source paragraphs
are copied exactly, retaining transcript spelling and Markdown escapes.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re


HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / "knowledge/catalog/lectures").is_dir())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def lecture(key, segment):
    return f"knowledge/catalog/lectures/{key}/transcript_segment-{segment:04d}.md"


SPECS = [
    dict(id="near_retest_definition_and_pullback", path=lecture("68b149bb85ef14d2adb891a9a12f82cce9f08c543d98c6abc5d2586d8beec3f4", 1),
         lines=[99, 153, 163, 221, 275, 357, 369],
         interpretation="Ближний ретест — возврат к недавней цене/уровню. В лекции: до10 баров, откат не глубже30% первоначального движения; быстрый возврат через2–3 бара сильнее. H1 помогает уточнять момент ожидаемого дневного пробоя.",
         limits="30% здесь от первоначального движения, не ATR и не процент цены уровня. Это описание структуры, не числовая мера длины хвоста. Начало импульса и его границы автоматически в этой проверке не размечаются."),
    dict(id="false_breakout_yesterday_can_be_near_retest_today", path=lecture("20dee445cff73c0b6e9820009610618d3d45d6cab70e1e16a40916275c37d52c", 3),
         lines=[539, 549, 701],
         interpretation="Вчерашний ЛП и сегодняшний возврат к той же цене могут составлять ближний ретест. Отсутствие реакции на ЛП и возврат без обновления лоев рассматриваются как предпосылки пробоя.",
         limits="Не каждый возврат после любого ЛП автоматически подтверждает LONG. Требуются доступные на момент решения структура и направление; последующее движение нельзя использовать задним числом."),
    dict(id="near_retest_and_no_LP_reaction_combination", path=lecture("86d7d1424431851a9554d4ab731f287d9e708c3a8149943e8312192f55cbb1b8", 1),
         lines=[401, 575, 585, 617],
         interpretation="Комбинация ЛП, неглубокого отката и ближнего ретеста рассматривается как сильная предпосылка к пробою. В одном варианте отсутствие реакции измеряется неглубоким откатом относительно первоначального движения.",
         limits="Точные локальные опорные бары и границы движения в307 должны быть размечены отдельно; эти абзацы не задают готовый универсальный детектор отсутствия реакции или вход на1ATR."),
    dict(id="local_LP_can_support_main_level_breakout", path=lecture("86d7d1424431851a9554d4ab731f287d9e708c3a8149943e8312192f55cbb1b8", 2),
         lines=[641, 663, 711],
         interpretation="Ложный пробой локального уровня с возвратом на ближний ретест основного уровня может усиливать вероятность пробоя основного уровня. Роль ЛП зависит от того, какой именно уровень и сценарий рассматриваются.",
         limits="Нельзя автоматически считать любой часовой ЛП основного уровня локальным усиливающим ЛП противоположного направления. Конкретные уровни из307 этой цитатой не устанавливаются."),
    dict(id="daily_context_takes_priority_over_opposite_H1", path=lecture("86d7d1424431851a9554d4ab731f287d9e708c3a8149943e8312192f55cbb1b8", 3),
         lines=[421, 429, 443, 457, 463, 469, 497, 517],
         interpretation="Лонговая дневная ситуация не становится шортовой только потому, что для LONG ещё нет точки входа. Локальный H1/M5 ЛП или лимит могут противоречить дневному плану; тогда автор ожидает согласованное подтверждение и не шортит такой ЛП.",
         limits="Источник не создаёт нового числового дневного голоса. В текущем частичном реестре307 ничья1:1; авторское подтверждение контекста должно храниться явно, а не выдаваться за автоматическое большинство."),
    dict(id="short_LP_tail_and_reversal_energy", path=lecture("86d7d1424431851a9554d4ab731f287d9e708c3a8149943e8312192f55cbb1b8", 1),
         lines=[289, 295],
         interpretation="В лекции короткий хвост ЛП связывается с более сильным обратным импульсом.",
         limits="Это качественное описание хвоста ложного пробоя за уровнем. Не найден здесь универсальный порог отношения хвоста к телу или диапазону, запрещающий SHORT307."),
    dict(id="deep_LP_first_return_short_prohibited", path=lecture("7f01fdb30f26421a5bbc94e39e6bdad4012561eae97db8d2fba921af24bbd4b8", 1),
         lines=[235, 243, 259, 273, 307, 777, 813],
         interpretation="После глубокого ухода за уровень нельзя шортить первый возврат; предлагается дождаться повторной попытки и закрепления под уровнем. В обсуждении неглубокого ЛП упомянуто меньше30%ATR, причём30% уже названо большим расстоянием.",
         limits="Это глубина ложного пробоя ЗА уровнем. Для307 High−level≈0.178474, а большой нижний хвост3.49 находится на другой стороне. Нельзя переносить30%ATR на нижний хвост, сравнивать его с телом или заменять этим индивидуальное авторское отклонение SHORT307. В источнике обсуждаются D1 и M5; автоматическая переносимость порога на H1 не доказана."),
    dict(id="two_large_tails_are_uncertainty_not_clean_buyback", path=lecture("20dee445cff73c0b6e9820009610618d3d45d6cab70e1e16a40916275c37d52c", 3),
         lines=[197, 205, 213],
         interpretation="Выкуп падения и закрытие после него отличают выкупной бар. Бар с большими хвостами и сверху, и снизу назван неопределённым; предлагается подождать.",
         limits="Числового критерия ‘большой’ или универсального отношения хвоста к телу здесь нет. Нельзя автоматически объявить307 выкупным либо неопределённым только по одному отношению3.49/1.91."),
    dict(id="lower_wick_buyback_is_contextual_evidence", path=lecture("447cf6363ddcb5e6642240e3c2ff9f204df51021764b617b2ed9b1698d8f6ed9", 2),
         lines=[25, 31, 37],
         interpretation="В разобранном примере отсутствие ожидаемой реакции вниз, ЛП снизу и выкуп с нижним хвостом больше верхнего поддерживают ожидание движения к верхней границе, даже когда выкупной бар не идеален.",
         limits="Это пример с собственным локальным уровнем; отношение нижнего хвоста к верхнему не объявляется универсальным классификатором и само по себе не создаёт LONG-голос для307."),
    dict(id="long_tail_level_exception_not_entry_filter", path=lecture("70ed711006c5d8f5a994be9450227b5e47ba37417760d0a24e7be5c841b35777", 1),
         lines=[597, 603, 611],
         interpretation="Другая лекция даёт исключение для проведения уровня по длинному хвосту ЛП: расстояние от исходного уровня больше50%ATR.",
         limits="Это правило построения нового уровня, не фильтр опасного входа и не критерий нижнего хвоста307. Нельзя смешивать его с30%ATR из обсуждения глубины ЛП или30% движения для ретеста."),
]


def extract(spec):
    path = ROOT/spec["path"]
    lines = path.read_text(encoding="utf8").splitlines()
    excerpts = []
    for number in spec["lines"]:
        quote = lines[number-1]
        assert quote.strip() and not quote.startswith(("#", "[", "<")), (spec["id"], number)
        times = [s[3:] for s in lines[:number] if re.match(r"## \d{2}:\d{2}:\d{2}", s)]
        excerpts.append(dict(line=number, timestamp=times[-1] if times else None,
                             quote_exact_file_text=quote))
    return dict(id=spec["id"], source_kind="primary_imported_lecture_transcript",
        path=spec["path"], sha256=digest(path), title=lines[0].removeprefix("# "),
        excerpts=excerpts, interpretation_not_source_quote=spec["interpretation"],
        limits=spec["limits"])


def main():
    entries = [extract(s) for s in SPECS]
    sources = {x["path"]: x["sha256"] for x in entries}
    # Metrics are descriptive reconstruction, kept separate from primary text.
    source_path = HERE.parent/"direction_entry_260_307_20261007/case307_early_short.json"
    source = json.loads(source_path.read_text(encoding="utf8"))
    evidence = source["decision"]["daily_tie_H1_confirmation"]
    bar = evidence["bar"]
    level = float.fromhex(source["decision"]["setup_cycle"].split(":")[1])
    body = abs(bar["close"]-bar["open"])
    upper = bar["high"]-max(bar["open"],bar["close"])
    lower = min(bar["open"],bar["close"])-bar["low"]
    case_geometry = dict(source_kind="saved_generated_runtime_diagnostic_not_lecture",
        path=source_path.relative_to(ROOT).as_posix(), sha256=digest(source_path),
        bar=bar, level=level, body=body, upper_body_wick=upper, lower_body_wick=lower,
        bar_range=bar["high"]-bar["low"], high_penetration_beyond_level=bar["high"]-level,
        lower_wick_to_body=lower/body, upper_wick_to_body=upper/body,
        entry_time_ms=source["decision"]["observed_at_ms"],
        current_H1_ATR=source["decision"]["daily_false_breakout"]["current_h1_atr"],
        descriptive_only_not_author_threshold=True,
        which_wick_author_meant_not_inferred_from_word_big=True)
    sources[case_geometry["path"]] = case_geometry["sha256"]
    report = dict(schema="reviewed_307_near_retest_LP_primary_KB_evidence_v1",
        scope="Read-only primary evidence for near retest, context of LP, and tail risk; no universal new trading threshold.",
        source_status="Imported transcripts remain imported_unverified; original audio/images not newly verified by this retrieval.",
        primary_and_generated_sources_separated=True,
        latest_author_instructions_override_historical_lectures=True,
        entries=entries, generated_case_geometry=case_geometry,
        conclusions=dict(
            directly_supported="Waiting for a LONG setup does not authorize a local contrary SHORT; evaluate LP in the complete near-retest context. Deep beyond-level LP requires more confirmation on its first return.",
            numeric_rules_must_stay_separate=["30% initial impulse: near-retest pullback", "less than30%ATR: shallow LP discussion", "over50%ATR: level-placement exception"],
            not_established="A universal H1 upper/lower-wick-to-body/range threshold that rejects SHORT307. Exact ‘near retest through LP’ detector and relevant wick were not inferred from this one case.",
            implementation_implication="Use explicit source-bound author supervision for307 pending a separately validated contextual detector; do not forge D1 votes or fit a universal tail ratio to this test case."),
        limitations=["Bounded search of local original transcript exports and catalog navigation, not exhaustive video review.",
            "No new ratio inferred from307, no runtime/model/labels/state mutation.",
            "Descriptive OHLC geometry comes from an already saved runtime diagnostic, not from a lecture."],
        source_sha256=sources, script_sha256=digest(Path(__file__)),
        checks=dict(every_quote_exact_line_and_source_SHA=True,
                    source_hashes_stable_after_read=all(digest(ROOT/p)==s for p,s in sources.items())))
    assert report["checks"]["source_hashes_stable_after_read"]
    out=HERE/"knowledge_evidence.json"
    out.write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf8")
    print(json.dumps(dict(output=out.name,entries=len(entries),quotes=sum(len(x["excerpts"]) for x in entries),sha256=digest(out))))


if __name__=="__main__":
    main()
