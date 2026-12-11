"""Join frozen labels and measurements; independently verify 13 chop prefixes."""
from __future__ import annotations

import csv
from hashlib import sha256
import json
from pathlib import Path
import sys

OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p / "knowledge_bot").is_dir())
T = OUT.parent
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True
from knowledge_bot.align_scenario_market import COLLECTION
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.scenario_reviewed_chop_atr import _first_observed_chop
from knowledge_bot.prepare_market_training import DAY, HOUR

SOURCES = {}


def source(path):
    path = Path(path).resolve()
    digest = sha256(path.read_bytes()).hexdigest()
    SOURCES[path.relative_to(ROOT).as_posix()] = digest
    return digest


def read(path):
    source(path)
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+"\n", encoding="utf-8")


def vote_name(prerequisite, direction):
    if prerequisite == "D1.compression":
        return "Поджатие снизу (D1)" if direction == "long" else "Поджатие сверху (D1)"
    if prerequisite == "D1.false_breakout":
        return "Ложный пробой вниз с возвратом над уровнем (D1)" if direction == "long" else "Ложный пробой вверх с возвратом под уровень (D1)"
    raise ValueError(f"Untranslated vote: {prerequisite}")


FAMILY_TEXT = {
    37: "Пробой в ЛОНГ; отдельно описан повторный вход через ЛП",
    38: "После закрепления полного H1 над уровнем",
    185: "После прохождения 1 ATR на H1",
    190: "Сразу после пробития уровня: дневка закрылась очень близко",
    201: "После прохождения 1 ATR на H1 вниз",
    202: "После полного H1 над уровнем ИЛИ прохождения 1 ATR",
    219: "После закрепления полного H1 под уровнем",
    239: "После прохождения 1 ATR на H1 вниз",
    307: "После прохождения 1 ATR на H1 в ЛОНГ",
    311: "После окончания распила; автор уточнил: полный шестой H1, вход с начала седьмого",
    329: "В ШОРТ после закрепления бара под уровнем",
    376: "В ШОРТ после прохождения 1 ATR; предыдущий ЛОНГ пропущен из-за расстояния",
    387: "После прохождения 1 ATR на H1",
}

LIMITS = {
    37: "Несколько эпизодов: пробой и повторный вход через ЛП; единая автоматическая метка не установлена.",
    38: "Подпись выбирает полный H1; непомянутый ATR-вариант неизвестен, а не запрещён.",
    185: "Семейство подтверждено автором. Ранний реальный M1-сигнал03:22 не заменять показанным H1-закрытием04:00.",
    190: "Исходная подпись требует пробой; текущая ветка full-H1 не является исходной формулировкой автора.",
    201: "Подпись1ATR подтверждает вариант входа, но не универсальный критерий отсутствия реакции.",
    202: "Сохранить ИЛИ: полный H1 и ATR являются разрешёнными альтернативами.",
    219: "Подпись выбирает полный H1; отсутствие ATR-подписи не является отрицательной меткой.",
    239: "Подпись1ATR; текущий публичный сигнал в этом снимке приходит из full-H1. Нельзя считать это первым входом дня.",
    307: "Автор отдельно выбрал D1ЛОНГ: H1ШОРТ запрещён. Реальный M1-сигнал06:01 не заменять H1-закрытием07:00.",
    311: "Прямой ответ автора про полный H1 сохраняет приоритет; наличие структурного ATR-совпадения не отменяет его.",
    329: "Описаны отсутствие сильного отката и накопление; нет прямой подписи отсутствия реакции на D1ЛП.",
    376: "В подписи небольшая реакция в ЛОНГ была; её пропустили из-за расстояния. Не подменять это буквальным отсутствием реакции.",
    387: "Подпись1ATR есть; описано отсутствие отката после ПН, но не явно отсутствие реакции на D1ЛП.",
}


def main():
    scan = read(OUT / "scan_verification.json")
    assert scan["all_checks_passed"]
    checked = 0
    for mapping in (scan["source_sha256"], scan["code_sha256"]):
        for rel, expected in mapping.items():
            assert sha256((ROOT/rel).read_bytes()).hexdigest() == expected, rel
            checked += 1
    for name, expected in scan["outputs_sha256"].items():
        assert source(OUT/name) == expected, name
    assert source(OUT/"scan_lp_contexts.py") == scan["script_sha256"]
    inventory = read(OUT / "context_label_inventory.json")
    rows = read(OUT / "LP_context_measurements.json")
    match_file = read(OUT / "broad_geometry_matches.json")
    source(ROOT/"knowledge_bot/scenario_reviewed_chop_atr.py")
    source(ROOT/"knowledge_bot/scenario_breakout_state.py")
    source(ROOT/"knowledge_bot/prepare_market_training.py")
    case_path=T/"market_v2/cases.jsonl"
    source(case_path)
    cases={int(c["scenario_id"]):c for c in [json.loads(line) for line in case_path.read_text(encoding="utf-8").splitlines()]}
    captions={r["scenario_id"]:r for r in inventory["records"]}
    matched={r["scenario_id"] for r in match_file["matches"]}
    selected=[r for r in rows if r["scenario_id"] in matched and not r["excluded_action_supervision"]]
    assert len(selected)==13 and {r["scenario_id"] for r in selected}==set(FAMILY_TEXT)
    checks=[]; comparison=[]; flat=[]
    for row in selected:
        sid=row["scenario_id"];case=cases[sid];caption=captions[sid]
        first=row["first_broad_geometry_match"];at=first["cutoff_ms"]
        permission=case["signal_d1_open_time_ms"]+DAY
        hourly=load_case_history(COLLECTION,case,"hourly")
        history_path=COLLECTION/case["source_hourly_cache"]
        assert source(history_path)==case["source_hourly_cache_sha256"]
        source(COLLECTION/case["source_daily_cache"])
        observed=_first_observed_chop(hourly,row["level"],at,permission,row["opposite_breakout_direction"])
        assert observed is not None
        assert observed["known_at_ms"]==row["first_chop_known_at_ms"],sid
        assert observed["first_contact"]==row["first_contact"],sid
        preceding=_first_observed_chop(hourly,row["level"],observed["known_at_ms"]-HOUR,permission,row["opposite_breakout_direction"])
        assert preceding is None,sid
        quote_bar=next(b for b in hourly if b["close_time_ms"]==at)
        assert quote_bar["close"]==first["price"] and observed["known_at_ms"]<=at
        checks.append(dict(scenario_id=sid,independent_function="scenario_reviewed_chop_atr._first_observed_chop",
            cutoff_ms=at,scan_first_chop_ms=row["first_chop_known_at_ms"],
            independent_first_chop_ms=observed["known_at_ms"],first_contact_equal=True,
            preceding_H1_has_no_observed_chop=True,close_quote_matches_source=True,passed=True))
        votes={side:[{"id":p,"name_ru":vote_name(p,d)} for p,d in row["D1_vote_names"] if d==side]
               for side in ("long","short")}
        # This raw threshold timestamp may precede the broad context match.
        # Keep it separate from the observation satisfying all scan conditions.
        raw_threshold=next((p for p in row["observations"] if p["distance_H1_ATR"]>=1),None)
        original_family_evidence=caption["original_image_captions_viewed_now"] or ([caption["prior_viewed_caption_source"]] if caption["prior_viewed_caption_source"] else caption["raw_signature_quote"])
        current=first["current_public_decision"]
        mode="ЛОНГ" if row["opposite_breakout_direction"]=="long" else "ШОРТ"
        current_ru=("ЛОНГ" if current["action"]=="long" else "ШОРТ" if current["action"]=="short" else "ОЖИДАНИЕ")
        current_ru += "; сигнал="+("да" if current["execution_signal"] else "нет")+"; ветка="+str(current["selected_setup"])
        note=LIMITS[sid]+" Время1ATR — закрытие H1, не первая внутрибараовая ТВХ и не исполненный ордер."
        comparison.append(dict(scenario_id=sid,market_symbol=row["market_symbol"],split=row["split"],
            level=row["level"],source_caption_date=caption["image_date_label"],
            original_D1_close_utc=row["original_D1_close_utc"],D1_votes=votes,D1_counts=row["D1_counts"],
            D1_chosen_direction=row["D1_chosen_direction"],
            reviewed_D1_direction="long" if sid==307 else None,
            first_chop_utc=row["first_chop_utc"],first_chop_known_at_ms=row["first_chop_known_at_ms"],
            first_raw_H1_close_quote_at_least_one_ATR=raw_threshold,
            first_H1_close_quote_matching_all_broad_conditions={k:v for k,v in first.items() if k!="current_public_decision"},
            close_quote_semantics="First sampled H1 CLOSE satisfying broad scan conditions; not first intrabar crossing, emitted trade, or fill.",
            opposite_breakout_direction=row["opposite_breakout_direction"],
            original_caption_entry_type_ru=FAMILY_TEXT[sid],latest_source_interpretation=caption["latest_interpretation"],
            caption_evidence=original_family_evidence,latest_author_override=caption["latest_author_override"],
            historical_author_corrections=caption["historical_author_corrections"],
            current_public_decision_at_this_quote=current,
            current_decision_semantics="Independent public prediction at this one H1 close; no consume_once replay and no first-session signal assertion.",
            limitations_ru=note,automatic_family_permission=None,action_supervision_created=False))
        flat.append({"Номер":sid,"Монета":row["market_symbol"],"Дата закрытия исходной D1, UTC":row["original_D1_close_utc"],
            "Дата на исходной картинке":caption["image_date_label"],"Уровень":row["level"],
            "Предпосылки ЛОНГ по именам (D1)":" | ".join(v["name_ru"] for v in votes["long"]),
            "Предпосылки ШОРТ по именам (D1)":" | ".join(v["name_ru"] for v in votes["short"]),
            "Счёт D1 ЛОНГ:ШОРТ":f"{row['D1_counts']['long']}:{row['D1_counts']['short']}",
            "Отдельное авторское направление D1":"ЛОНГ, №307" if sid==307 else "не задано этим отчётом",
            "Распил впервые известен по закрытым H1, UTC":row["first_chop_utc"],
            "Первое закрытие H1 >=1 ATR при всех условиях сканирования, UTC (не первая ТВХ)":first["utc"],
            "Цена этого закрытия H1":first["price"],"Расстояние этой цены от уровня, H1 ATR":first["distance_H1_ATR"],
            "Направление структурного кандидата":mode,"Тип входа исходной подписи с поздним уточнением":FAMILY_TEXT[sid],
            "Текущий публичный ответ на этом закрытии H1":current_ru,"Ограничения":note})
    report=dict(schema="reaction_context_source_measurement_comparison_v1",records=comparison,
        case_count=13,excluded_scenario_ids=[260],baseline_ATR_caption_comparisons=[201,239,376],
        source_scope="Only 13 non-quarantined structural candidates from the frozen404-case scan, not all source-confirmed nearby retests.",
        unknown_is_not_negative=True,no_trade_or_fill_count_produced=True,
        source_sha256=SOURCES,reproduction_script_sha256=sha256(Path(__file__).read_bytes()).hexdigest())
    write(OUT/"context_comparison.json",report)
    with (OUT/"context_comparison.csv").open("w",encoding="utf-8-sig",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=list(flat[0]),delimiter=";")
        writer.writeheader();writer.writerows(flat)
    assert (OUT/"context_comparison.csv").read_bytes().startswith(b"\xef\xbb\xbf")
    with (OUT/"context_comparison.csv").open(encoding="utf-8-sig",newline="") as stream:
        restored=list(csv.DictReader(stream,delimiter=";"))
    assert len(restored)==13 and all(int(r["Номер"])!=260 for r in restored)
    verification=dict(schema="reaction_context_join_independent_verification_v1",all_checks_passed=True,
        source_registry_files_checked=checked,case_count=13,chop_prefix_parity_checks=checks,
        exact_H1_close_not_intrabar_entry=True,current_signal_is_unconsumed_snapshot=True,
        original_inventory_and_scan_unchanged=True,runtime_or_labels_modified=False,
        csv_encoding="UTF-8 with BOM",csv_delimiter=";",csv_rows=13,excluded_scenario_ids=[260],
        source_sha256=SOURCES,
        artifacts_sha256={name:sha256((OUT/name).read_bytes()).hexdigest() for name in ("context_comparison.json","context_comparison.csv")},
        script_sha256=sha256(Path(__file__).read_bytes()).hexdigest())
    for rel,digest in SOURCES.items():assert sha256((ROOT/rel).read_bytes()).hexdigest()==digest,rel
    write(OUT/"context_join_verification.json",verification)
    print(json.dumps({"checks":len(checks),"all_passed":True,"artifact_sha256":verification["artifacts_sha256"],
                      "verification_sha256":sha256((OUT/"context_join_verification.json").read_bytes()).hexdigest()}))


if __name__=="__main__":
    main()
