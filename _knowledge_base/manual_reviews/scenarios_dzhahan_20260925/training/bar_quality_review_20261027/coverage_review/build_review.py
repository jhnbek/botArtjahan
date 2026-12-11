"""Bounded, read-only source inventory of the current research working set.

Writes only this new coverage_review directory. No detector/evaluator rerun.
"""
from pathlib import Path
import csv
import hashlib
import json
import re
import subprocess
import sys

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
T = OUT.parent.parent
ROOT = T.parents[3]


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def rel(path):
    return path.relative_to(ROOT).as_posix()


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(name, data):
    (OUT / name).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


SNAP = T / "foundation_quality_20261027/result/snapshot.json"
WORK = T / "foundation_quality_20261027/result/working_selection.json"
RAW = T / "foundation_quality_20261027/result/preselection.json"
EVAL = T / "foundation_quality_20261027/result/author_evaluation.json"
PREF = T / "author_62810_accumulation_20261026/source_preferences_v34.json"
REG = T / "author_correction_kb_alignment_20261007/levels/correction_registry.json"
JOURNAL = ROOT / "_knowledge_base/user_level_feedback.jsonl"
MARKET = T / "full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json"
snapshot, working, raw, preferences, registry = map(read, [SNAP, WORK, RAW, PREF, REG])
bars = read(MARKET)["bars"]
journal = [json.loads(line) for line in JOURNAL.read_text(encoding="utf-8-sig").splitlines() if line.strip()]
by_id = {r["id"]: r for r in registry}
kept = [row for row in snapshot["selection_audit"] if row["decision"] == "kept"]
bound = {p for p in [SNAP, WORK, RAW, EVAL, PREF, REG, JOURNAL, MARKET, Path(__file__).resolve()]}
source_records = {}
source_checks = []


def source(record_id):
    full_id = "LEVEL-" + record_id
    row = by_id[full_id]
    origin = row["author_source"]
    p = ROOT / origin["path"]
    bound.add(p)
    source_checks.append({"id": full_id, "primary_file_hash_matches_registry": sha(p) == origin["sha256"]})
    if full_id not in source_records:
        source_records[full_id] = {
            "registry_pointer": "/" + str(registry.index(row)),
            "target": row["target"],
            "author_source": origin,
            "saved_wording": row["author_text"]["saved_wording"],
            "wording_provenance": row["author_text"]["provenance_note"],
            "verified_verbatim_chat": row["author_text"]["verified_verbatim_chat"],
            "superseded_by": row["superseded_by"],
        }
    return full_id


direct_specs = {
    "one_ATR": ("author_one_ATR_spacing_20261026/author_confirmation.json", "verbatim"),
    "97963": ("author_97963_roles_20261015/author_instruction.json", "exact_user_answer"),
    "100688": ("local_level_revision_20261020/author_reply.json", "verbatim"),
    "104203": ("collateral_level_review_20261019/author_reply_104203.json", "answer"),
    "90025": ("author_90025_review_20261019/author_reply.json", "exact_user_answer"),
    "71805": ("author_71805_mirror_20261023/author_reply.json", "quote"),
    "group_foundations": ("mirror_native_integration_20261023/author_independent_foundations.json", "quote"),
    "historical_support": ("btc_historical_confirmations_20261013/author_instruction.json", "exact_text"),
    "117896_confirmation": ("foreign_contact_scope_20261014/author_instruction.json", "exact_user_answer"),
    "62810_accumulation": ("author_62810_accumulation_20261026/author_reply.json", None),
}
direct = {}
for label, (relative, key) in direct_specs.items():
    p = T / relative
    d = read(p)
    if key is None:
        key = next(k for k in ["verbatim", "exact_user_answer", "quote", "answer"] if k in d)
    bound.add(p)
    direct[label] = {"path": rel(p), "sha256": sha(p), "json_pointer": "/" + key, "exact_saved_quote": d[key]}

# These classifications use named author contacts and explicit supersession,
# never a nearest-price label transfer.
specs = {
    58042.6: ("covered_explicit_origin", ["S0002", "S0023", "J0101"], ["one_ATR"], "Автор указал 25 июня 2026 как излом; 30 июня подтверждает. 26 октября прямо оставил более сильный 58042 вместо 59081.", "Точный Low 25 июня; историческое keep 59081 отменено только для текущего рабочего выбора."),
    62216.4: ("covered_author_area_and_named_group", ["S0064", "J0127"], ["62810_accumulation"], "Авторская область около 62240; названы 18/19 июня, 14 июля, 1/3 августа и зеркало 2 июля. Текущий Low 18 июня входит в эту группу.", "62216.4 — машинная координата названного касания; не новая дословно одобренная автором котировка и не перенос ярлыка по близости."),
    74900.0: ("covered_explicit_origin_and_working_preference", ["S0004", "S0084", "J0213"], [], "16 марта — подтверждённые излом и граница; 29 апреля подтверждает. 74900 явно оставлен вместо 73768.", "Старая процентная формулировка расстояния не возрождается; текущий порог — 1 авторский D1 ATR."),
    81787.0: ("covered_explicit_origin", ["S0031"], [], "БСУ 5 мая; подтверждения 7/12 мая; 10–11 мая — ЛП2, не новая опора.", "Точные роли уже разобраны; вопрос о переносе на более высокий хвост закрыт."),
    97963.2: ("covered_direct_origin_and_roles", [], ["97963"], "High 14 января — зеркало и излом; Low 13 ноября автор прямо разрешил как историческое подтверждение.", "Разрешение небольшого прокола относится к этому контакту, не к общему новому порогу."),
    100688.0: ("covered_optional_local_working", [], ["100688"], "Low 12 мая автор оставил как локальный уровень для аккуратной торговли.", "Поздний прямой ответ отменяет прежнее исключение; это не требование считать линию главным сильным уровнем."),
    111968.0: ("covered_author_area_and_named_group", ["S0007", "S0037", "J0112"], [], "Область 111986/111968 принята как лимитная/зеркальная; 22 мая входит в явно названные подтверждения.", "Отказ от излома Low 2 августа 111950 не равен запрету группы; уникальный БСУ автором не назначался."),
    114710.0: ("reviewed_negative_inflection_current_group_scope_unresolved", ["J0046"], [], "J46 отвергает точный Low 25 июля в режиме inflection по причине канала/шума. Позднего точного override не найдено.", "Нынешняя limit/mirror-группа не имеет отдельной авторской working-оценки. Нельзя ни объявить её одобренной, ни расширить старый typed-отказ на любой вид основания без уточнения scope."),
    123742.2: ("covered_explicit_origin", ["S0009", "S0039", "S0097"], [], "High 13 августа явно принят как самостоятельный излом.", "ЛП следующего дня не переносит БСУ; подтверждение уже получено."),
    125849.7: ("covered_explicit_origin", ["S0040", "J0114"], [], "High 5 октября явно назван изломом.", "Ручная координата 125849.824... и фактический High 125849.7 связаны названной датой, а не только допуском цены."),
    94000.0: ("covered_explicit_origin_and_group", ["S0079"], [], "22 апреля — круглая цена и ПН; 24 апреля лимит, 1 мая зеркало с сильной реакцией, 4 мая подтверждение.", "Уже подробно отвеченный случай; не включать в новую очередь."),
    85211.1: ("covered_author_area_and_named_group", ["S0077"], [], "Названы нижние хвосты 24 ноября, 16/17 декабря; декабрьская пара — чёткий лимит.", "Технический Low 24 ноября — участник одобренной группы; не требовать единственного сильного БСУ."),
    104203.9: ("covered_optional_working", [], ["104203"], "High 15 мая допустимо оставить; автор предупредил о сложности торговли из-за соседнего уровня.", "Разрешён, но не обязателен; упоминание около 3% не является универсальным новым порогом."),
    90025.0: ("covered_direct_manual_group", ["S0078", "J0150"], ["90025"], "Автор повторно указал 90025, бары 27–29 ноября и 12 января; ранний разбор также содержит 30 ноября/11 января.", "Не путать старую удалённую ручную координату 90068 с отказом от этой исправленной линии."),
    67307.3: ("covered_author_area_and_named_group", ["S0027"], [], "Область L05 около 67293: автор назвал 7/16 февраля, 4/22/28 марта, 15 июня. Текущий Low 7 февраля входит в группу.", "Точные роли каждого касания и единственный БСУ не назначены. Соседние отклонённые маркеры не отменяют эту область."),
    65770.0: ("covered_author_area_and_named_group", ["S0065", "J0219"], ["62810_accumulation"], "14/22 июня явно названы подтверждениями с люфтом; 65770 — подтверждённая верхняя граница накопления.", "Отказ March3 marker или слабость 65666 не переносятся на High 14 июня / 65770."),
    63770.0: ("genuinely_unlabelled_working_group", [], [], "Текущий High 2 августа 2026 и исторический Low 23 февраля 63833 образуют машинную собственную зеркальную связь; отдельной авторской оценки не найдено.", "Не переносить отказы 63869.5/25 февраля или 64250; одобрение границ 62240/65770 не означает запрет каждой внутренней линии."),
    107432.6: ("covered_explicit_origin_later_supersession", ["S0095", "J0246"], ["historical_support"], "Автор прямо назначил 29 августа и затем пояснил исторические подтверждения 7 июля/20 мая.", "Позднее назначение отменяет старый отказ от этой опоры; старые отрицательные May27/107421.7 не расширять на всю область."),
    117896.7: ("covered_author_area_and_named_group", ["J0244"], ["historical_support", "117896_confirmation"], "Авторская линия связана с High 10 июля и 9 августа; 18 сентября прямо разрешён как усиливающее касание.", "10 июля — документированная фактическая привязка ручной линии, не новая уникальная авторская BSU-инструкция. Low 114710 у соседнего бара в контексте не одобрение 114710."),
    71805.2: ("covered_direct_group_without_unique_origin", ["J0212"], ["71805", "group_foundations"], "4 февраля и 10 марта вместе достаточны для зеркала; 23 марта усиливает, 25 марта успешный ЛП подтверждает работу уровня.", "Единственный сильный опорный бар не требуется; качественное авторское наблюдение ЛП не равно автоматическому PnL или численному бонусу."),
}

rows = []
for audit in sorted(kept, key=lambda x: x["price"]):
    price = audit["price"]
    status, ids, directs, meaning, limit = specs[price]
    i = audit["bsu_index"]
    bar = bars[i]
    kind = "H" if bar["high"] == price else "L" if bar["low"] == price else None
    raw_matches = [r for r in raw if r["price"] == price and r["bsu_time"][:10] == audit["bsu_time"][:10]]
    assert len(raw_matches) == 1
    row = {
        "price": price, "current_working": True, "audit_decision": audit["decision"],
        "technical_price_endpoint": {"global_ordinal": i, "date_UTC": audit["bsu_time"][:10], "kind": kind,
                                     "OHLC": {k: bar[k] for k in ["open", "high", "low", "close"]}},
        "native_basis_tags": raw_matches[0]["basis_tags"], "native_strength_score": audit["strength_score"],
        "coverage_class": status, "source_ids": [source(x) for x in ids], "direct_source_ids": directs,
        "confirmed_scope": meaning, "scope_limits": limit,
        "unary_required_working_label_inferred": False,
    }
    if price in (63770.0, 114710.0):
        row["native_evidence_not_author_approval"] = {
            "original_foundation_valid": audit["origin_evidence"].get("original_foundation_valid"),
            "own_mirror_witness": audit["origin_evidence"].get("own_mirror_witness"),
            "dense_group": audit["origin_evidence"].get("dense_group"),
            "own_reactions": audit["origin_evidence"].get("own_reactions"),
            "reaction_episodes": audit["reaction_episodes"],
        }
    rows.append(row)

# Search is bounded and reproducible, not a claim to have read every past chat.
files = subprocess.check_output(["rg", "--files", "--no-ignore", str(T)], cwd=ROOT, text=True, encoding="utf-8").splitlines()
excluded = {"source_checkpoint", "candidate", "candidate_own", "autonomous_candidate", "candidate_clock", "candidate_priority", "engine", ".git", "__pycache__", "coverage_review"}
search_files = []
matches = []
for name in files:
    p = Path(name)
    if not p.is_absolute():
        p = ROOT / p
    if p.suffix.lower() not in {".json", ".jsonl", ".md"}:
        continue
    if any(part in excluded or part.startswith("candidate_") for part in p.parts):
        continue
    if not any(k in p.name.lower() for k in ["author_reply", "author_instruction", "author_confirmation", "supervision", "author_review", "questions", "source_107432"]):
        continue
    text = p.read_text(encoding="utf-8-sig")
    found = list(re.finditer(r"114\s*710(?:\.0)?|63\s*770(?:\.0)?|J0046|\bJ46\b", text, re.I))
    search_files.append({"path": rel(p), "sha256": sha(p), "match_count": len(found)})
    for m in found[:4]:
        matches.append({"path": rel(p), "snippet": re.sub(r"\s+", " ", text[max(0, m.start()-100):m.end()+200])})
    if found:
        bound.add(p)
save("bounded_search.json", {"scope": "Training direct-answer/supervision/question-like filenames; candidate/source-checkpoint/generated engine trees excluded. Full current registry and journal separately inspected.", "files": search_files, "matches": matches,
                             "interpretation": "Matches in author_reviewed_selection.json are generated native selection audits, not author replies. Absence is bounded to saved sources searched, not proof about an unavailable chat."})
bound.add(OUT / "bounded_search.json")

collateral_path = T / "reaction_credit_scope_20261023/collateral_review.json"
collateral = read(collateral_path)
bound.add(collateral_path)
mode_path = ROOT / "knowledge_bot/chart_level_modes.py"
old_readme = ROOT / "_knowledge_base/manual_reviews/inflection_20260921T105717032508Z/README.md"
mode_lines = mode_path.read_text(encoding="utf-8-sig").splitlines()
bound.update([mode_path, old_readme])
for x in ["J0156", "J0219"]:
    source(x)


def bar_fact(i):
    b = bars[i]
    return {"global_ordinal": i, "date_UTC": b["open_time"][:10], "OHLC": {k: b[k] for k in ["open", "high", "low", "close"]}, "source_pointer": "/bars/" + str(i)}


scope_114710 = {
    "exact_saved_negative": journal[45],
    "registry_id": "LEVEL-J0046", "superseded_by": by_id["LEVEL-J0046"]["superseded_by"],
    "late_exact_author_override_found": False,
    "current_v34_occurrence": "Only incidental /preferences/4/disfavored/observed_OHLC_identity/OHLC/low=114710 for September17 HIGH117239.5. It does not evaluate the July25 LOW114710 line.",
    "old_review_scope_evidence": {"path": rel(old_readme), "title": old_readme.read_text(encoding="utf-8-sig").splitlines()[0], "J46_is_listed_as_rejected_inflection": True},
    "implementation_scope_evidence_not_author_quote": {
        "path": rel(mode_path),
        "mode_routing_lines_158_170": mode_lines[157:170],
        "whole_candidate_scope_lines_208_223": mode_lines[207:223],
        "history": {"mode_routing_commit": "90273e98cd02be476239d7b41f810892c1447a8e", "whole_candidate_scope_commit": "b73b40d7840e30b32ee3482e929972d8a2471832"},
        "meaning": "Existing implementation routes old inflection feedback to the same mode; it deliberately excludes it from unconditional whole-candidate removals. Code history proves implementation scope, not an additional verbatim author instruction.",
    },
    "current_group_bars": [bar_fact(i) for i in [276, 329, 330]],
    "group_is_new_market_information_after_J46": False,
    "conclusion": "Preserve the exact negative inflection/origin review. Its channel/noise reason deserves quality attention, but saved scope does not prove an unconditional all-types working ban. Current limit/mirror working quality also lacks affirmative author coverage. Do not manufacture either label.",
    "evaluation_recommendation": "Add a typed negative-origin/inflection coverage record if that is the evaluator's explicit target; do not silently convert it to working_selection=0. Current group working selection requires a scope-resolving source or targeted clarification.",
}
save("J46_scope.json", scope_114710)
bound.add(OUT / "J46_scope.json")

queue = [
    {"priority": 1, "price": 63770.0, "status": "genuinely_unlabelled_current_working_group", "after_question": "J53/88560.1 already sent by root",
     "bars": [bar_fact(i) for i in [489, 491, 624, 627, 634, 649]],
     "proposed_question": "По линии 63 770 бот использует High 2 августа 2026 и историческое касание Low 23 февраля 63 833. Какую роль имеет эта группа: самостоятельный рабочий уровень, допустимый локальный уровень или лишь внутренняя линия накопления 62 240–65 770? Какие из этих касаний и реакций для вас решающие?",
     "why_not_answered": "No exact saved author verdict found; prior collateral review explicitly calls it an unlabelled individual working candidate. A nearby February25/63869.5 negative does not transfer.",
     "native_caveat": "Current counted reaction is February23–25, not August17–21. August2 origin own_reactions=[]; ask about the group, not a mandatory strong single bar.",
     "label_change_before_answer": None},
    {"priority": 2, "price": 114710.0, "status": "conditional_scope_clarification_not_a_new_review_of_rejected_inflection",
     "bars": [bar_fact(i) for i in [276, 329, 330]],
     "proposed_question": "Low 25 июля 2025 на 114 710 вы уже отклонили в разборе изломов как движение внутри канала. Сейчас бот оставляет эту же линию как лимитную/зеркальную, в том числе по Low 16 сентября 114 688 и Low 17 сентября 114 710. Эти касания дают самостоятельную рабочую линию или прежнее замечание о слабости внутри канала относится и к такой группе?",
     "condition": "Only if source-scope audit cannot settle current group quality. Preserve the existing negative inflection judgment; do not ask it again as if unknown.",
     "label_change_before_answer": None},
]

checks = {
    "exactly_current_20_working_rows": len(kept) == len(rows) == working["selection_count"] == 20,
    "working_file_exactly_kept_audit": working["selection"] == kept,
    "raw_population_687_not_called_working": len(raw) == 687,
    "displayed_subset_not_called_working": len(snapshot["levels"]) == 2,
    "all_20_have_exact_market_endpoint_identity": all(r["technical_price_endpoint"]["kind"] in ("H", "L") for r in rows),
    "all_registry_primary_hashes_match": all(r["primary_file_hash_matches_registry"] for r in source_checks),
    "registry_and_journal_expected_populations": len(registry) == 385 and len(journal) == 246,
    "J46_exact_price_date_and_scope_preserved": journal[45]["price"] == 114710 and journal[45]["bsu"]["time"][:10] == "2025-07-25" and journal[45]["review_mode"] == "inflection",
    "no_J46_later_journal_restore": not any(r.get("price") == 114710 and r.get("action") in ("restore_robot_level", "add_manual_level", "update_manual_level") for r in journal[46:]),
    "J46_registry_has_no_supersession": not by_id["LEVEL-J0046"]["superseded_by"],
    "63770_prior_report_explicitly_unlabelled": "unlabelled" in collateral["author_status"],
    "one_genuinely_unlabelled_plus_one_scope_question": len(queue) == 2 and sum(q["status"].startswith("genuinely_") for q in queue) == 1,
    "answered_levels_not_reasked": all(q["price"] not in [62810, 59081.4, 83755.3, 94000, 97963.2, 71805.2, 100688, 104203.9, 90025] for q in queue),
}
report = {
    "schema": "source_bound_current_working_coverage_review_v1",
    "date": "2026-10-27", "scope": "Independent read-only inventory; no detector, selection, labels, runtime, or historical report mutation.",
    "baseline": {"snapshot": rel(SNAP), "working_selection": rel(WORK), "preferences": rel(PREF), "as_of_ms": working["as_of_ms"], "raw": len(raw), "working": len(kept), "displayed": len(snapshot["levels"]), "source_clock_scope": "Current saved closed-history research selection, not historical availability of all later evidence at the endpoint date."},
    "summary": {"source_covered_existing_roles_groups_or_permission": 18, "genuinely_unlabelled_current_working_group": 1, "prior_typed_negative_with_unresolved_current_group_working_scope": 1, "all20_author_unary_working_approved": False, "v34_pass_is_not_complete_author_coverage": True},
    "working_rows": rows,
    "question_queue": queue,
    "evaluation_coverage": {
        "existing_result_evaluation_unchanged": True,
        "63770": "After an author answer, add a source-bound group/working review with concrete dates; do not derive labels from accepted channel borders or rejected nearby63869.5.",
        "114710": "Exact J46 is absent as its own active v34 review. Record typed negative scope; current non-inflection working status is unresolved, not automatically a v34 failure. See J46_scope.json.",
        "already_covered_groups": "Do not turn named participants in accepted L03/L05/L10/L15 groups into new unanswered unique-BSU questions. Group existence, optional working permission, required selection and numerical strength are separate.",
    },
    "source_records": source_records, "direct_sources": direct,
    "63770_prior_research_status": {"path": rel(collateral_path), "author_status": collateral["author_status"], "explanation": collateral["explanation"]},
    "source_checks": source_checks,
    "limitations": ["Bounded saved-source search is not access to every historical conversation.", "18 covered means existing author role/group/permission evidence, not 18 mandatory exact-coordinate working labels.", "The implementation history of typed feedback is not itself new author testimony.", "No numerical score, origin reassignment, price blacklist, or automatic propagation from nearby lines is proposed.", "Old keep59081 is superseded for current working selection; historical existence remains. Old100688 negative is superseded by local retention. Old107432 negative does not override the later explicit Aug29 assignment.", "The author's single-strong-bar and continuous-holding requirements are not reinstated; no revived 3.5-percent spacing rule."],
    "checks": checks, "all_checks_passed": all(checks.values()),
    "all_checks_passed_meaning": "Integrity and source-scope checks passed, not every working line author-approved.",
    "source_hashes": {rel(p): sha(p) for p in sorted(bound)},
    "research_or_runtime_changes_authorized_by_this_review": False,
}
save("review.json", report)
with (OUT / "working_coverage.csv").open("w", encoding="utf-8-sig", newline="") as fh:
    writer = csv.writer(fh)
    writer.writerow(["price", "technical_date_UTC", "wick", "global_ordinal", "coverage_class", "source_ids", "confirmed_scope", "scope_limits"])
    for row in rows:
        e = row["technical_price_endpoint"]
        writer.writerow([row["price"], e["date_UTC"], e["kind"], e["global_ordinal"], row["coverage_class"], ";".join(row["source_ids"] + row["direct_source_ids"]), row["confirmed_scope"], row["scope_limits"]])
print(json.dumps({"all_checks_passed": report["all_checks_passed"], "checks": len(checks), "source_bindings": len(bound), "summary": report["summary"], "review_sha256": sha(OUT / "review.json")}, ensure_ascii=False))
