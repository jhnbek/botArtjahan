"""Read frozen OHLC and feedback; render an actual OHLC-bar comparison only.

No detector, selection, preference, or runtime mutations. All output is adjacent.
Run with the repository's Python interpreter; Pillow is the only dependency.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


OUT = Path(__file__).resolve().parent
NEW = OUT.parent
TRAINING = NEW.parent
ROOT = TRAINING.parents[3]
RAW = TRAINING / "full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json"
SNAPSHOT = NEW / "mirror_result/snapshot.json"
PRESELECTION = NEW / "mirror_result/preselection.json"
PREFS = TRAINING / "author_97963_roles_20261015/source_preferences_v12.json"
FEEDBACK = ROOT / "_knowledge_base/user_level_feedback.jsonl"
KB = ROOT / "knowledge/catalog/lectures/21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0002.md"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def binding(path):
    return {"path": str(path.relative_to(ROOT)).replace("\\", "/"), "sha256": sha(path)}


def fmt(value):
    return f"{value:,.1f}".replace(",", " ").replace(".", ",")


def main():
    bars = read(RAW)["bars"]
    snapshot = read(SNAPSHOT)
    preselection = read(PRESELECTION)
    prefs = read(PREFS)
    feedback = [
        {"line": n, "record": json.loads(line)}
        for n, line in enumerate(FEEDBACK.read_text(encoding="utf-8").splitlines(), 1)
        if line.strip()
    ]
    identities = [(237, "2025-06-16", "high", 108955.5),
                  (311, "2025-08-29", "low", 107432.6),
                  (340, "2025-09-27", "low", 108988.0)]
    targets = []
    for index, date, wick, price in identities:
        bar = bars[index]
        assert bar["open_time"][:10] == date and bar[wick] == price
        audit = [a for a in snapshot["selection_audit"]
                 if a["price"] == price and a["bsu_time"][:10] == date]
        pre = [a for a in preselection if a["price"] == price and a["bsu_time"][:10] == date]
        assert len(audit) == len(pre) == 1
        direct = [x for x in feedback if x["record"].get("price") == price
                  and x["record"].get("bsu", {}).get("time", "")[:10] == date]
        targets.append({
            "raw_global_index": index, "date_UTC": date, "wick": wick,
            "price": price, "raw_bar": bar,
            "actual_close_time_ms": bar["open_time_ms"] + 86_400_000,
            "range_high_low": round(bar["high"] - bar["low"], 8),
            "body_abs_close_open": round(abs(bar["close"] - bar["open"]), 8),
            "upper_tail": round(bar["high"] - max(bar["open"], bar["close"]), 8),
            "lower_tail": round(min(bar["open"], bar["close"]) - bar["low"], 8),
            "current_selection": audit[0],
            "current_preselection_basis": pre[0]["basis_tags"],
            "prior_author_feedback_exact_identity": direct,
        })
    assert targets[0]["prior_author_feedback_exact_identity"][0]["line"] == 50
    assert targets[2]["prior_author_feedback_exact_identity"][0]["line"] == 200
    assert targets[0]["current_selection"]["decision"] == "kept"
    assert targets[1]["current_selection"]["stronger_price"] == 108955.5

    width, height = 2100, 1700
    im = Image.new("RGB", (width, height), "#ffffff")
    draw = ImageDraw.Draw(im)
    fonts = {}

    def font(size, bold=False):
        key = size, bold
        if key not in fonts:
            fonts[key] = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf", size)
        return fonts[key]

    def text(x, y, value, size=25, color="#263445", bold=False):
        draw.text((x, y), value, font=font(size, bold), fill=color)

    orange = "#b85b00"
    blue = "#1559b8"
    text(65, 30, "BTCUSDT · дневные OHLC-бары · Bybit · UTC", 38, bold=True)
    text(65, 82, "Сравнение опор 16 июня и 29 августа 2025 года", 30)
    draw.line((65, 143, 125, 143), fill=orange, width=4)
    text(140, 126, "108 955,5 — максимум 16 июня", 26, orange, True)
    draw.line((770, 143, 830, 143), fill=blue, width=4)
    text(845, 126, "107 432,6 — минимум 29 августа", 26, blue, True)
    text(65, 172, "Одинаковый масштаб цены: 20 000 USD по высоте каждого графика. Жёлтая полоса выделяет сравниваемый бар.", 24)

    panels = [
        {"start": "2025-05-25", "end": "2025-07-05", "target": targets[0],
         "top": 335, "bottom": 835, "minimum": 96000.0, "maximum": 116000.0,
         "title": "16 июня 2025 · кандидат робота · максимум 108 955,5", "color": orange},
        {"start": "2025-08-01", "end": "2025-09-20", "target": targets[1],
         "top": 1085, "bottom": 1585, "minimum": 106000.0, "maximum": 126000.0,
         "title": "29 августа 2025 · авторская опора · минимум 107 432,6", "color": blue},
    ]
    panel_facts = []
    for panel in panels:
        t = panel["target"]
        b = t["raw_bar"]
        title_y = panel["top"] - 115
        text(65, title_y, panel["title"], 30, panel["color"], True)
        text(65, title_y + 43,
             f"Открытие {fmt(b['open'])}    Максимум {fmt(b['high'])}    Минимум {fmt(b['low'])}    Закрытие {fmt(b['close'])}", 25)
        text(65, title_y + 78,
             f"Размер с хвостами {fmt(t['range_high_low'])} USD     Тело {fmt(t['body_abs_close_open'])} USD", 24)
        subset = [x for x in bars if panel["start"] <= x["open_time"][:10] <= panel["end"]]
        assert all(panel["minimum"] <= x["low"] <= x["high"] <= panel["maximum"] for x in subset)
        assert len(subset) == (datetime.fromisoformat(panel["end"]) - datetime.fromisoformat(panel["start"])).days + 1
        left, right = 155, 1825
        step = (right - left) / len(subset)
        top, bottom = panel["top"], panel["bottom"]

        def yy(price):
            return bottom - (price - panel["minimum"]) / (panel["maximum"] - panel["minimum"]) * (bottom - top)

        target_i = next(i for i, x in enumerate(subset) if x["open_time"][:10] == t["date_UTC"])
        target_x = left + (target_i + .5) * step
        draw.rectangle((target_x - step * .46, top, target_x + step * .46, bottom), fill="#fff0aa")
        for p in range(int(panel["minimum"]), int(panel["maximum"]) + 1, 2000):
            y = yy(p)
            draw.line((left, y, right, y), fill="#e0e5eb", width=1)
            label = f"{p:,}".replace(",", " ")
            draw.text((left - 20, y), label, font=font(22), fill="#596575", anchor="rm")
        for p, col in [(108955.5, orange), (107432.6, blue)]:
            y = yy(p)
            draw.line((left, y, right, y), fill=col, width=3)
            text(right + 15, y - 17, fmt(p), 24, col, True)
        for i, bar in enumerate(subset):
            x = left + (i + .5) * step
            chosen = i == target_i
            col = "#131c29" if chosen else ("#0c7b60" if bar["close"] >= bar["open"] else "#ba4651")
            line_width = 5 if chosen else 3
            tick = min(step * .30, 11)
            draw.line((x, yy(bar["high"]), x, yy(bar["low"])), fill=col, width=line_width)
            draw.line((x - tick, yy(bar["open"]), x, yy(bar["open"])), fill=col, width=line_width)
            draw.line((x, yy(bar["close"]), x + tick, yy(bar["close"])), fill=col, width=line_width)
            date = bar["open_time"][:10]
            weekly_tick = i % 7 == 0 and len(subset) - 1 - i >= 3
            target_label_near_axis = t["wick"] == "low" and abs(i - target_i) < 2
            if (weekly_tick or i == len(subset) - 1) and not target_label_near_axis:
                draw.line((x, bottom, x, bottom + 6), fill="#718096", width=1)
                label = datetime.fromisoformat(date).strftime("%d.%m")
                draw.text((x, bottom + 15), label, font=font(22), fill="#596575", anchor="mt")
        point_y = yy(t["price"])
        draw.ellipse((target_x-8, point_y-8, target_x+8, point_y+8), outline=panel["color"], width=4)
        annotation = "16 июня" if t["date_UTC"] == "2025-06-16" else "29 августа"
        anchor_y = point_y - 50 if t["wick"] == "high" else point_y + 47
        draw.line((target_x, point_y - 10 if t["wick"] == "high" else point_y + 10,
                   target_x, anchor_y + 25 if t["wick"] == "high" else anchor_y - 8), fill=panel["color"], width=2)
        draw.text((target_x, anchor_y), annotation, font=font(23, True), fill=panel["color"], anchor="mt")
        panel_facts.append({k:v for k,v in panel.items() if k != "target"} | {
            "bars": len(subset), "target_index_in_panel": target_i,
            "price_USD_per_pixel": (panel["maximum"] - panel["minimum"]) / (bottom - top),
            "raw_indices": [bars.index(x) for x in subset],
        })
    text(65, 1650, "У каждого бара: линия — High–Low, засечка слева — Open, справа — Close. Историческое сравнение, не сигнал входа.", 23)
    output = OUT / "BTC_108955_June16_vs_107432_Aug29_OHLC.png"
    im.save(output)

    facts = {
        "schema": "exact_author_origin_comparison_v1", "research_only": True,
        "algorithm_changed": False, "runtime_changed": False,
        "sources": {"raw_bars": binding(RAW), "current_snapshot": binding(SNAPSHOT),
                    "current_preselection": binding(PRESELECTION), "feedback": binding(FEEDBACK),
                    "source_preferences_v12": binding(PREFS), "primary_KB": binding(KB)},
        "current_as_of_ms": snapshot["as_of_ms"], "targets": targets,
        "feedback_scope": {
            "June16": "Exact original was rejected in inflection review; saved reasons are chopped and inside channel/noise. Current candidate is limit+mirror and not confirmed inflection. Record is not a universal price blacklist.",
            "September27": "Different price, date and Low origin. Its longer free-text rationale must not be transferred to June16.",
            "current_strict_pair": "No explicit June16 versus Aug29 pair found in preferences_v12 or scoped primary correction files. Do not fabricate pairwise label.",
            "missing_feedback_coverage": "The exact June16 feedback exists in journal, but has no exact June16 preference entry in v12.",
        },
        "existing_author_preference_context": [p for p in prefs["preferences"] if p["id"] == "P107_MAY19"],
        "primary_KB_context": {
            "lines": [337, 405],
            "meaning": "A local wave can lie between a strong movement and its stop; a strong level changes the balance of forces. Local levels are not universally invalid (399–405). No numeric weight or unconditional ranking supplied.",
        },
        "candidate_question_if_scope_clarification_is_needed": "Раньше вы отклонили максимум 16 июня 2025 — 108 955,5 как запиленный уровень внутри канала. Какой участок или границы канала вы здесь учитываете при сравнении с опорой 29 августа — 107 432,6?",
        "generic_why_question_needed": False,
        "chart": {"path": output.name, "sha256": sha(output), "format": "actual_OHLC_bars_not_candlesticks",
                  "panels": panel_facts, "same_price_scale": True,
                  "line_anchors_at_all_times_are_retrospective_comparison_only": True,
                  "visual_inspection": "pending"},
        "code": binding(Path(__file__)),
        "checks": {
            "all_three_exact_date_and_wick_bindings": True,
            "one_snapshot_and_preselection_identity_each": True,
            "distinct_June16_and_September27_feedback": True,
            "actual_OHLC_only_no_synthetic_bars": True,
            "complete_D1_panels_and_no_vertical_clipping": True,
            "prior_raw_close_time_field_not_used": True,
        },
    }
    (OUT / "chart_facts.json").write_text(json.dumps(facts, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"chart": str(output), "facts": str(OUT / "chart_facts.json"), "checks": facts["checks"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
