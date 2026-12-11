"""Prepare source-bound neighborhood evidence and a real OHLC-bar question."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import sys

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = OUT.parents[4]
BASE = T / "contact_density_review_20261020"
RAW = T / "full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json"
DAY = 86400000


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rel(path):
    return path.relative_to(ROOT).as_posix()


def write(name, data):
    path = OUT / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main():
    for path in [ROOT / "AGENTS.md", ROOT / "TRAINING_HANDOFF.md", T / "TRAINING_STATE.json", T / "NEXT_MODEL_TASKS.json"]:
        dest = OUT / "source_checkpoint" / path.name
        dest.parent.mkdir(parents=True, exist_ok=True)
        if not dest.exists():
            shutil.copyfile(path, dest)
    runtime = read(BASE / "runtime_before.json")
    assert len(runtime) == 191 and all(sha(ROOT / p) == h for p, h in runtime.items())
    write("runtime_before.json", runtime)
    bars = read(RAW)["bars"]
    snapshot = read(BASE / "result/snapshot.json")
    prices = [97963.2, 100688.0, 101333.0, 104203.9]
    audit = {r["price"]: r for r in snapshot["selection_audit"]}
    source = {rel(p): sha(p) for p in [RAW, BASE / "source_preferences_v21.json",
                                     BASE / "result/snapshot.json", Path(__file__)]}
    selected = []
    for price in prices:
        row = audit[price]
        index = row["bsu_index"]
        bar = bars[index]
        assert bar["open_time"][:10] == row["bsu_time"][:10]
        selected.append(dict(
            price=price, origin_index=index, origin_date_UTC=bar["open_time"][:10],
            origin_OHLC={k: bar[k] for k in ["open", "high", "low", "close"]},
            decision=row["decision"], reasons=row["reasons"],
            strength_score=row["strength_score"], stronger_price=row.get("stronger_price"),
            raw_foundation_not_relabelled=True))
    write("neighborhood.json", dict(
        schema="reviewed_neighbor_context_and_reanchoring_v1",
        origins=selected, source_hashes=source,
        existing_minimum_percent=1.5,
        existing_current_author_ATR=audit[100688.0]["neighbor_ATR_postfilter"]["author_ATR"],
        removed_3_5_percent_not_reintroduced=True,
        warning="101333 is not selected in the active candidate. It appeared in a prior unpromoted LP-only experiment; this is a diagnostic replacement risk, not an accepted fix.",
    ))
    # Real OHLC bars, not generated or edited chart imagery.
    sys.path.insert(0, str(T / "unlabelled_origin_review_20261016"))
    import render_bars as plot
    from PIL import Image, ImageDraw
    plot.COLORS = ["#d17900", "#2375ac", "#888888", "#6656b2"]
    plot.bars = bars
    fig = Image.new("RGB", (2400, 1540), "white")
    draw = ImageDraw.Draw(fig)
    lines = [(101333.0, "Нижняя опора 15 мая — вопрос"),
             (104203.9, "Верхняя опора 15 мая — разрешена"),
             (100688.0, "12 мая — автор исключил"), (97963.2, "Авторский сосед")]
    panels = [
        plot.panel(draw, (25, 100, 2375, 755), "2025-05-06", "2025-06-26", lines,
                   [("2025-05-13", "L", "13 мая: L 101 380"),
                    ("2025-05-15", "L", "15 мая: L 101 333"),
                    ("2025-05-15", "H", "15 мая: H 104 203,9")],
                   "Исходные бары и движение в мае — июне 2025"),
        plot.panel(draw, (25, 780, 2375, 1435), "2025-11-01", "2026-01-24", lines,
                   [("2026-01-14", "H", "14 января: H 97 963,2")],
                   "Позднее движение и окружение январского уровня"),
    ]
    draw.text((35, 25), "BTC: нижняя и верхняя опоры бара 15 мая 2025", font=plot.font(32), fill="#172c44")
    draw.text((35, 1460), "Реальные D1-бары, UTC. Слева — открытие, справа — закрытие.", font=plot.font(22), fill="#526173")
    draw.text((35, 1495), "Линии для нынешнего сравнения. Их доступность в мае 2025 не утверждается.", font=plot.font(21), fill="#526173")
    chart = OUT / "charts/BTC_May15_low_and_high.png"
    chart.parent.mkdir(exist_ok=True)
    fig.save(chart)
    write("charts/BTC_May15_low_and_high.json", dict(
        raw_source=rel(RAW), raw_sha256=sha(RAW), chart_sha256=sha(chart),
        panels=panels, synthetic_data=False, retrospective_context_only=True,
        renderer_source=rel(Path(plot.__file__)), renderer_sha256=sha(Path(plot.__file__))))
    prior = read(BASE / "questions.json")
    question = dict(
        id="BTC_101333_May15_lower_origin_vs_104203_upper",
        status="prepared_pending_source_check_before_asking",
        symbol="BTCUSDT", interval="1d", price=101333.0,
        origin_date_UTC="2025-05-15", wick="L",
        chart=rel(chart), chart_sha256=sha(chart),
        question="BTC, 15 мая 2025: у одного бара максимум 104 203,9 и минимум 101 333. Верхнюю линию вы разрешили. Нижнюю робот может выбрать после исключения 100 688: её поддерживает близкий минимум 13 мая — 101 380. Нижнюю 101 333 тоже исключаем как лишнюю между соседями или у неё есть самостоятельное значение? Что в этих барах определяет ваш выбор?",
        answer=None, independent_work_can_continue=True,
        earlier_100688_exclusion_not_reasked=True)
    prior.update(updated_utc=datetime.now(timezone.utc).isoformat(), pending=[question],
                 current_pending_count=1, new_questions_sent=0, new_questions_answered=0)
    write("questions.json", prior)
    print(dict(saved=True, chart=rel(chart), question=question["id"]))


if __name__ == "__main__":
    main()
