"""Render real OHLC bars for one precise author comparison."""
from PIL import Image, ImageDraw, ImageFont
from prepare import OUT, RAW, BASE, read, write, sha, rel


def main():
    market = read(RAW)
    snapshot = read(BASE/"result/snapshot.json")
    closed = [b for b in market["bars"] if b["open_time_ms"]+86400000 <= snapshot["as_of_ms"]]
    panels = [
        dict(start="2025-05-01", end="2025-05-10", price=95700.1,
             title="BTC · 1–10 мая 2025 · линия робота 95 700,1",
             target="2025-05-07", previous="2025-05-06",
             note="6 мая: закрытие выросло до 96 799\n7 мая: закрытие ещё выше — 96 988,1"),
        dict(start="2025-07-01", end="2025-07-10", price=107432.6,
             title="BTC · 1–10 июля 2025 · ваша линия 107 432,6",
             target="2025-07-07", previous="2025-07-06",
             note="6 июля: закрытие 109 160,5\n7 июля: закрытие снизилось до 108 200"),
    ]
    fig = Image.new("RGB", (2000, 1250), "white")
    draw = ImageDraw.Draw(fig)
    font = lambda size: ImageFont.truetype("C:/Windows/Fonts/arial.ttf", size)
    draw.text((35, 15), "BTC: сравнение роли баров 7 мая и 7 июля 2025", font=font(31), fill="#172c44")
    source_rows = []
    for k, panel in enumerate(panels):
        bars = [b for b in closed if panel["start"] <= b["open_time"][:10] <= panel["end"]]
        left, right = 140, 1940
        top, bottom = 150+k*540, 500+k*540
        lower = min(b["low"] for b in bars)
        upper = max(b["high"] for b in bars)
        pad = (upper-lower)*.10
        lower, upper = min(lower, panel["price"])-pad, max(upper, panel["price"])+pad
        sy = lambda p: bottom-(p-lower)/(upper-lower)*(bottom-top)
        sx = lambda i: left+(i+.5)*(right-left)/len(bars)
        draw.text((35,top-80),panel["title"],font=font(26),fill="#24364b")
        for n in range(6):
            value = lower+(upper-lower)*n/5
            y = sy(value)
            draw.line((left,y,right,y), fill="#e5eaf0")
            draw.text((20,y-10),f"{value:,.0f}".replace(","," "),font=font(19),fill="#526173")
        for i,b in enumerate(bars):
            x = sx(i)
            if b["open_time"][:10] == panel["target"]:
                draw.rectangle((x-30,top,x+30,bottom),fill="#fff1c8")
            color = "#19885a" if b["close"] >= b["open"] else "#c64443"
            draw.line((x,sy(b["low"]),x,sy(b["high"])),fill=color,width=4)
            draw.line((x-15,sy(b["open"]),x,sy(b["open"])),fill=color,width=4)
            draw.line((x,sy(b["close"]),x+15,sy(b["close"])),fill=color,width=4)
            draw.text((x-25,bottom+12),b["open_time"][8:10],font=font(21),fill="#526173")
            if b["open_time"][:10] == panel["target"]:
                y = sy(b["close"])
                draw.ellipse((x+10,y-5,x+20,y+5),fill="#111111")
                draw.text((x+24,y-32),"Закрытие 7-го",font=font(21),fill="#111111")
        draw.line((left,sy(panel["price"]),right,sy(panel["price"])),fill="#2764c7",width=2)
        draw.text((left,bottom+47),panel["note"].replace("\n","; "),font=font(22),fill="#24364b")
        source_rows.append(dict(**panel, bars=bars))
    draw.text((35,1185),"Реальные D1, UTC. Вертикаль — High–Low; слева — Open, справа — Close.",font=font(23),fill="#526173")
    draw.text((35,1220),"Цены линий — ориентиры разбора; их историческая доступность роботу здесь не утверждается.",font=font(21),fill="#526173")
    path = OUT/"charts/BTC_May7_vs_July7_OHLC.png"
    path.parent.mkdir(parents=True,exist_ok=True)
    fig.save(path)
    write("charts/BTC_May7_vs_July7_OHLC.json", dict(
        source=rel(RAW),source_sha256=sha(RAW), source_closed_rows=len(closed),
        chart=rel(path),chart_sha256=sha(path), panels=source_rows,
        line_prices_are_review_references_not_detector_inputs=True,
        future_origin_availability_not_claimed=True,
        time_convention="fixed UTC D1 opening plus 86400000ms; source close field ignored"))
    print({"chart":rel(path),"closed_rows":len(closed),"chart_sha256":sha(path)})


if __name__ == "__main__":
    main()
