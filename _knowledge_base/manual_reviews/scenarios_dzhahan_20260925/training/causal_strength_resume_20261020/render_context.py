"""Real D1 bars for questions about late reaction attribution."""
import importlib.util
from PIL import Image, ImageDraw
from prepare import OUT, T, ROOT, BASE, RAW, read, write, sha, rel


def main():
    # Reuse the established bar renderer; its module reads through this prepare.
    source = T/"unlabelled_origin_review_20261016/render_bars.py"
    spec = importlib.util.spec_from_file_location("_saved_bar_renderer", source)
    renderer = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(renderer)
    market = read(RAW)
    snapshot = read(BASE/"result/snapshot.json")
    closed = [b for b in market["bars"] if b["open_time_ms"]+86400000 <= snapshot["as_of_ms"]]
    assert len(closed) == 701
    renderer.bars = closed
    charts = [
        (
            "BTC_Apr20_late_reaction", "BTC: почему поздний отход не делает линию 83 774,3 сильной?",
            [
                ("2025-02-25", "2025-03-21",
                 [(83774.3, "Слабая линия робота"), (85211.1, "Авторская линия, справочно")],
                 [], "Ранний участок, который вы указали"),
                ("2025-04-01", "2025-04-12",
                 [(83774.3, "H 6 апреля / опора робота")],
                 [("2025-04-06", "H", "6 апреля: H 83 774,3")], "Исходный бар и продолжение движения"),
                ("2025-04-14", "2025-04-24",
                 [(83774.3, "Проверяемая слабая линия"), (85211.1, "Авторская линия, справочно")],
                 [("2025-04-20", "L", "20 апреля: L 83 882,7"),
                  ("2025-04-22", "H", "22 апреля: H 94 000")],
                 "Робот засчитывает отход 20–22 апреля"),
                ("2025-11-23", "2025-12-31",
                 [(83774.3, "Слабая линия робота"), (85211.1, "Авторская граница канала")],
                 [("2025-12-16", "L", "16 декабря"), ("2025-12-17", "L", "17 декабря")],
                 "Поздняя граница 85 211 — отдельное доказательство"),
            ],
        ),
        (
            "BTC_May7_late_reaction", "BTC: 95 700,1 — слабая опора 3 мая и поздний отход 7–8 мая",
            [
                ("2025-04-20", "2025-05-12",
                 [(95700.1, "L 3 мая / линия робота")],
                 [("2025-04-25", "H", "25 апреля: H 95 724,5"),
                  ("2025-05-03", "L", "3 мая: L 95 700,1")], "Исходная опора и прежнее касание"),
                ("2025-05-01", "2025-05-09",
                 [(95700.1, "Проверяемая слабая линия")],
                 [("2025-05-07", "L", "7 мая: L 95 724,2"),
                  ("2025-05-08", "H", "8 мая: H 104 253,8")], "7 мая и последующий уход крупнее"),
            ],
        ),
    ]
    for name, title, panels in charts:
        four = len(panels) == 4
        height = 1540 if four else 980
        image = Image.new("RGB", (2400, height), "white")
        draw = ImageDraw.Draw(image)
        boxes = ([(25,100,1188,755), (1212,100,2375,755),
                  (25,780,1188,1435), (1212,780,2375,1435)] if four else
                 [(25,100,1188,875), (1212,100,2375,875)])
        metadata = [renderer.panel(draw, box, *args) for box, args in zip(boxes, panels)]
        draw.text((35,25), title, font=renderer.font(31), fill="#172c44")
        draw.text((35,height-65),
                  "Реальные D1, UTC. Вертикаль — High–Low; слева — Open, справа — Close. "
                  "Авторский отказ от слабой линии сохраняется.",
                  font=renderer.font(22), fill="#526173")
        target = OUT/"charts"/(name+".png")
        target.parent.mkdir(exist_ok=True)
        image.save(target)
        write("charts/"+name+".json", dict(
            source=rel(RAW), source_sha256=sha(RAW), as_of_ms=snapshot["as_of_ms"],
            source_closed_rows=len(closed), source_unclosed_rows_excluded=1,
            renderer=rel(source), renderer_sha256=sha(source),
            chart_sha256=sha(target), panels=metadata, synthetic_data=False,
            automatic_candidate_availability_at_chart_dates_claimed=False))
    print({"real_bar_charts_created": len(charts), "closed_rows": len(closed)})


if __name__ == "__main__":
    main()
