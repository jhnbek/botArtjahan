"""Real archived OHLC bars (not candles); offline SVG and Qt-rendered PNG."""
from datetime import datetime,timezone
from html import escape
import json
from pathlib import Path

OUT=Path(__file__).resolve().parent
T=OUT.parent.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
MARKET=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'


def main():
    rows=json.loads(MARKET.read_text(encoding='utf8'))['bars']
    bars=[dict(b,date=datetime.fromtimestamp(b['open_time_ms']/1000,timezone.utc).strftime('%Y-%m-%d'),ordinal=i)for i,b in enumerate(rows)]
    W,H=2100,1550;parts=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
        '<rect width="100%" height="100%" fill="#f7f9fc"/>',
        '<style>text{font-family:Arial, sans-serif;fill:#182638} .title{font-size:29px;font-weight:bold}.sub{font-size:20px}.small{font-size:17px}.axis{font-size:16px}</style>',
        '<text x="65" y="47" class="title">BTCUSDT · Bybit · дневные OHLC-бары · 2025</text>',
        '<text x="65" y="82" class="sub">116 123 — Low 22 июля; 117 896,7 — подтверждённый автором уровень от 10 июля</text>',
        '<text x="65" y="112" class="small">Отметки поздних касаний показывают расчёт робота. Они не обозначают новое одобрение автора.</text>']
    panels=[('Обзор: июнь — ноябрь','2025-06-01','2025-11-15',145,360),
            ('Возникновение линий: июль — начало августа','2025-07-05','2025-08-06',560,340),
            ('Поздние касания 116 123: сентябрь — октябрь','2025-09-08','2025-11-06',955,450)]
    named={'2025-07-10':('H','10 июля · 117 896,7'),'2025-07-22':('L','22 июля · 116 123'),
        '2025-09-14':('H','14 сен · 116 117,8'),'2025-09-20':('H','20 сен · 116 093,6'),
        '2025-10-13':('H','13 окт · 115 950,6'),'2025-10-28':('H','28 окт · 116 060,5')}
    evidence=[]
    for number,(title,start,end,top,height)in enumerate(panels):
        source=[b for b in bars if start<=b['date']<=end]
        left,right=80,1905;ptop=top+60;bottom=top+height
        lo=min(b['low']for b in source);hi=max(b['high']for b in source);pad=(hi-lo)*.12
        lo-=pad;hi+=pad
        x=lambda i:left+(i+.5)*(right-left)/len(source)
        y=lambda p:bottom-(p-lo)/(hi-lo)*(bottom-ptop)
        parts.extend([f'<text x="{left}" y="{top+20}" class="sub">{escape(title)}</text>',f'<rect x="{left}" y="{ptop}" width="{right-left}" height="{bottom-ptop}" fill="white" stroke="#cbd3df"/>'])
        for tick in range(6):
            price=lo+(hi-lo)*tick/5;yy=y(price)
            parts.extend([f'<line x1="{left}" x2="{right}" y1="{yy:.2f}" y2="{yy:.2f}" stroke="#e6eaf0"/>',f'<text x="{right+12}" y="{yy+6:.2f}" class="axis">{price:,.0f}</text>'])
        for price,color,label in [(117896.7,'#6b3dbb','117 896,7'),(116123.,'#d66e0a','116 123')]:
            yy=y(price)
            parts.extend([f'<line x1="{left}" x2="{right}" y1="{yy:.2f}" y2="{yy:.2f}" stroke="{color}" stroke-width="1.7" stroke-dasharray="8 5"/>',f'<rect x="{left+8}" y="{yy-24:.2f}" width="112" height="23" fill="white" opacity=".92"/>',f'<text x="{left+13}" y="{yy-7:.2f}" class="small" style="fill:{color}">{label}</text>'])
        tickwidth=min(6,(right-left)/len(source)*.27)
        for i,b in enumerate(source):
            xx=x(i);color='#14798a'if b['close']>=b['open']else'#b55353'
            parts.append(f'<path d="M {xx:.2f} {y(b["high"]):.2f} V {y(b["low"]):.2f} M {xx-tickwidth:.2f} {y(b["open"]):.2f} H {xx:.2f} M {xx:.2f} {y(b["close"]):.2f} H {xx+tickwidth:.2f}" stroke="{color}" stroke-width="1.65" fill="none"/>')
            if i%max(1,len(source)//10)==0 or i==len(source)-1:
                parts.append(f'<text x="{xx:.2f}" y="{bottom+25}" class="axis" text-anchor="middle">{b["date"][8:10]}.{b["date"][5:7]}</text>')
            if b['date']in named and number>0:
                kind,label=named[b['date']];price=b['high'if kind=='H'else'low'];yy=y(price)
                slot=(0 if b['date']in('2025-07-10','2025-09-14','2025-10-13') else 1)
                labely=top+43+slot*24 if kind=='H'else bottom-8
                targetx=xx-50 if b['date']=='2025-09-20'else xx
                parts.extend([f'<circle cx="{xx:.2f}" cy="{yy:.2f}" r="4.5" fill="#173b67"/>',f'<line x1="{xx:.2f}" y1="{yy:.2f}" x2="{targetx:.2f}" y2="{labely+4}" stroke="#53677f" stroke-width="1"/>',f'<text x="{targetx:.2f}" y="{labely}" text-anchor="middle" class="small">{label}</text>'])
                evidence.append(dict(date=b['date'],ordinal=b['ordinal'],kind=kind,price=price,OHLC={k:b[k]for k in ('open','high','low','close')}))
    parts.extend(['<text x="80" y="1470" class="small">Условные обозначения: вертикаль = High–Low; короткая черта слева = Open; справа = Close.</text>',
        '<text x="80" y="1500" class="small">График содержит фактические архивные бары. Наличие линии или касания не означает готовность торгового входа.</text>','</svg>'])
    svg='\n'.join(parts);(OUT/'116123_comparison.svg').write_text(svg,encoding='utf8')
    (OUT/'chart_bar_identities.json').write_text(json.dumps(evidence,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    from PySide6.QtCore import QByteArray,Qt
    from PySide6.QtGui import QImage,QPainter,QFontDatabase
    from PySide6.QtWidgets import QApplication
    from PySide6.QtSvg import QSvgRenderer
    app=QApplication.instance()or QApplication([])
    assert QFontDatabase.addApplicationFont('C:/Windows/Fonts/arial.ttf') >= 0
    assert QFontDatabase.addApplicationFont('C:/Windows/Fonts/arialbd.ttf') >= 0
    renderer=QSvgRenderer(QByteArray(svg.encode('utf8')))
    image=QImage(W,H,QImage.Format.Format_ARGB32);image.fill(Qt.GlobalColor.white)
    painter=QPainter(image);renderer.render(painter);painter.end()
    assert image.save(str(OUT/'116123_comparison.png'))
    print(str(OUT/'116123_comparison.png'))


if __name__=='__main__':main()
