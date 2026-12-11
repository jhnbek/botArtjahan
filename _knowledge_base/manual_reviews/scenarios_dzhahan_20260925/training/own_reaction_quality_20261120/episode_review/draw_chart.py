"""Actual archived OHLC bars, two comparison windows; no candles or model labels."""
from pathlib import Path
from html import escape
import json
OUT=Path(__file__).resolve().parent;T=OUT.parents[1]
def main():
 assert not (OUT/'report.json').exists(),'Frozen chart exists'
 rows=json.loads((T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json').read_text(encoding='utf-8'))['bars'];W,H=1740,1050
 parts=['<svg xmlns="http://www.w3.org/2000/svg" width="1740" height="1050" viewBox="0 0 1740 1050">', '<style>text{font-family:Arial,sans-serif;fill:#203047}.title{font-size:28px;font-weight:bold}.sub{font-size:23px;font-weight:bold}.text{font-size:20px}.axis{font-size:17px}.small{font-size:18px}</style>', '<rect width="100%" height="100%" fill="#f8fafc"/>', '<text x="55" y="48" class="title">116 123 и 114 710: исходные отскоки и поздние движения</text>', '<text x="55" y="82" class="text">BTCUSDT · дневные OHLC-бары · даты UTC · фактическая история 2025 года</text>']
 allrows=[]
 panels=[(60,790,'2025-07-20','2025-07-31','Июль: первые касания',113300,121600),(930,1660,'2025-10-10','2025-11-05','Октябрь–ноябрь: учтённые движения',98000,123900)]
 for number,(left,right,start,end,title,lo,hi) in enumerate(panels):
  source=[dict(index=i,**b) for i,b in enumerate(rows) if start<=b['open_time'][:10]<=end];top,bottom=205,680;x=lambda i:left+(i+.5)*(right-left)/len(source);y=lambda price:bottom-(price-lo)/(hi-lo)*(bottom-top);positions={b['open_time'][:10]:i for i,b in enumerate(source)}
  parts.extend([f'<text x="{left}" y="130" class="sub">{title}</text>',f'<text x="{left}" y="164" class="small">{start[8:10]}.{start[5:7]}–{end[8:10]}.{end[5:7]}.2025</text>',f'<rect x="{left}" y="{top}" width="{right-left}" height="{bottom-top}" fill="white" stroke="#bfc9d7"/>'])
  shades=[('2025-07-25','2025-07-27','#e1f1ec')] if number==0 else [('2025-10-13','2025-10-17','#e9e6f7'),('2025-10-28','2025-11-04','#e9e6f7'),('2025-10-31','2025-11-02','#fff0d6')]
  for a,b,color in shades:
   width=(right-left)/len(source);xx=x(positions[a])-width/2;parts.append(f'<rect x="{xx}" y="{top}" width="{(positions[b]-positions[a]+1)*width}" height="{bottom-top}" fill="{color}"/>')
  for tick in range(6):
   price=lo+(hi-lo)*tick/5;yy=y(price);parts.extend([f'<line x1="{left}" x2="{right}" y1="{yy}" y2="{yy}" stroke="#dce3eb"/>',f'<text x="{right+8}" y="{yy+6}" class="axis">{price:,.0f}</text>'])
  for price,color,label in [(116123.,'#7541ae','116 123'),(114710.,'#007d73','114 710')]:
   yy=y(price);parts.extend([f'<line x1="{left}" x2="{right}" y1="{yy}" y2="{yy}" stroke="{color}" stroke-width="2" stroke-dasharray="8 5"/>',f'<rect x="{left+8}" y="{yy-25}" width="105" height="24" fill="white" opacity=".9"/>',f'<text x="{left+13}" y="{yy-7}" class="small" style="fill:{color};font-weight:bold">{label}</text>'])
  for i,b in enumerate(source):
   xx=x(i);color='#197c72' if b['close']>=b['open'] else '#ba4a50';w=min(8,(right-left)/len(source)*.28)
   parts.append(f'<path d="M {xx} {y(b["high"])} V {y(b["low"])} M {xx-w} {y(b["open"])} H {xx} M {xx} {y(b["close"])} H {xx+w}" fill="none" stroke="{color}" stroke-width="2.2"/>')
   if number==0 or i%3==0 or i==len(source)-1:parts.append(f'<text x="{xx}" y="{bottom+28}" text-anchor="middle" class="axis">{b["open_time"][8:10]}.{b["open_time"][5:7]}</text>')
  marked=[('2025-07-22','low','22 июля',116123.,'#7541ae'),('2025-07-25','low','25 июля',114710.,'#007d73')] if number==0 else [('2025-10-13','high','13 окт',115950.6,'#7541ae'),('2025-10-28','high','28 окт',116060.5,'#7541ae')]
  for date,kind,label,price,color in marked:
   xx=x(positions[date]);yy=y(price);labely=top-13
   parts.extend([f'<circle cx="{xx}" cy="{yy}" r="5.5" fill="{color}" stroke="white"/>',f'<line x1="{xx}" x2="{xx}" y1="{yy-7}" y2="{labely+4}" stroke="{color}" stroke-width="1"/>',f'<text x="{xx}" y="{labely}" text-anchor="middle" class="small" style="fill:{color}">{label}</text>'])
  allrows.extend([{k:b[k] for k in ('index','open_time','open_time_ms','open','high','low','close')} for b in source])
 def label(x,y,text,color='#203047'):parts.append(f'<text x="{x}" y="{y}" class="text" style="fill:{color}">{escape(text)}</text>')
 label(60,757,'116 123: Low 22 июля; Close этого бара = 120 043,6.','#7541ae')
 label(60,790,'Ход до этого Close: 1,248 ATR; принятого эпизода нет.')
 label(60,832,'114 710: Low 25 июля → Close 27 июля = 119 429,9.','#007d73')
 label(60,865,'Ход и оценка эпизода: 1,548 ATR / 1,548.')
 label(60,902,'В расчёте эпизод добавляется после удержания 16–17.09.')
 label(930,757,'13–17 октября: 115 950,6 High → 106 364,6 Close.')
 label(930,790,'От линии 116 123: ход 2,496 ATR; оценка 2,496.')
 label(930,832,'28 октября–4 ноября: ход 4,112 ATR; оценка 3,067.')
 label(930,865,'До 30 октября: 2,202 ATR; 31 окт–2 ноя — откат вверх.')
 label(930,902,'27 октября — собственный LP; 28 октября — новое near-touch.')
 label(55,963,'Вертикаль = High–Low; черта слева = Open, справа = Close. Оценка бота — не авторский вердикт.')
 label(55,1001,'Реакции показаны для уточнения их роли. Локальная линия 114 710 не означает разрешение входа.')
 parts.append('</svg>');svg='\n'.join(parts);(OUT/'episode_comparison.svg').write_text(svg,encoding='utf-8');(OUT/'chart_bars.json').write_text(json.dumps(allrows,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 from PySide6.QtCore import QByteArray,Qt
 from PySide6.QtGui import QImage,QPainter,QFontDatabase
 from PySide6.QtWidgets import QApplication
 from PySide6.QtSvg import QSvgRenderer
 app=QApplication.instance() or QApplication([])
 assert QFontDatabase.addApplicationFont('C:/Windows/Fonts/arial.ttf')>=0
 assert QFontDatabase.addApplicationFont('C:/Windows/Fonts/arialbd.ttf')>=0
 renderer=QSvgRenderer(QByteArray(svg.encode('utf-8')));image=QImage(W,H,QImage.Format.Format_ARGB32);image.fill(Qt.GlobalColor.white);painter=QPainter(image);renderer.render(painter);painter.end();assert image.save(str(OUT/'episode_comparison.png'));print(OUT/'episode_comparison.png')
if __name__=='__main__':main()
