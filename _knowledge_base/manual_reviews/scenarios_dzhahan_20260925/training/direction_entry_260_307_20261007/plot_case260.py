"""Real H1 OHLC chart for review, drawn from the diagnostic's pinned source data."""
import hashlib
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    stage = Path(__file__).resolve().parent
    source = stage / 'case260_diagnostic.json'
    data = json.loads(source.read_text(encoding='utf-8'))
    permission = data['permission_ms']
    hour = 3600000
    bars = [b for b in data['hourly_bars_in_first_30h'] if permission+5*hour <= b['open_time_ms'] < permission+15*hour]
    assert len(bars) == 10
    font_path = Path('C:/Windows/Fonts/arial.ttf')
    bold_path = Path('C:/Windows/Fonts/arialbd.ttf')
    fonts = {size: ImageFont.truetype(str(font_path), size) for size in (23,25,28,30)}
    title = ImageFont.truetype(str(bold_path),42)
    im = Image.new('RGB',(2100,1240),'white'); draw = ImageDraw.Draw(im)
    left,right,top,bottom = 165,2015,255,960
    x = lambda v: round(left+(v-4.5)/(14.55-4.5)*(right-left))
    y = lambda v: round(bottom-(v-12.77)/(13.29-12.77)*(bottom-top))
    level = data['case']['level']
    lower,upper = (data['long_zone_prices'][key] for key in ('lower','upper'))
    draw.text((left,49),'№260 · LINKUSDT · реальные часовые бары 05:00–15:00 UTC',font=title,fill='#25314d')
    draw.text((left,114),'20 апреля 2025. Штрих слева — открытие, справа — закрытие; вертикаль — минимум и максимум.',font=fonts[25],fill='#566477')
    draw.text((left,171),'Цена, USDT',font=fonts[25],fill='#566477')
    draw.rectangle((left,y(upper),right,y(lower)),fill='#e0f1eb')
    for value in (lower,upper): draw.line((left,y(value),right,y(value)),fill='#8bc0ae',width=2)
    for step in range(13):
        price = 12.80+step*.04
        draw.line((left,y(price),right,y(price)),fill='#e5e8ef',width=1)
        draw.text((left-110,y(price)),f'{price:.2f}'.replace('.',','),font=fonts[23],fill='#566477',anchor='lm')
    draw.line((left,y(level),right,y(level)),fill='#2165bf',width=3)
    draw.line((left,top,left,bottom,right,bottom),fill='#a4aebd',width=2)
    for bar in bars:
        hour_open = (bar['open_time_ms']-permission)/hour
        center=x(hour_open); color='#bd3e43' if bar['close']<bar['open'] else '#21745e'
        draw.line((center,y(bar['low']),center,y(bar['high'])),fill=color,width=5)
        draw.line((center-32,y(bar['open']),center,y(bar['open'])),fill=color,width=5)
        draw.line((center,y(bar['close']),center+32,y(bar['close'])),fill=color,width=5)
        draw.text((center,bottom+27),f'{int(hour_open):02}:00',anchor='mt',font=fonts[25],fill='#25314d')
    draw.text(((left+right)//2,bottom+78),'UTC · время начала каждого часового бара',anchor='mt',font=fonts[28],fill='#25314d')
    def annotation(hour_open,label,box_position):
        bar=next(b for b in bars if (b['open_time_ms']-permission)//hour==hour_open)
        endpoint=(x(hour_open)+32,y(bar['close'])); bx,by=box_position
        bounds=draw.multiline_textbbox((bx+17,by+13),label,font=fonts[23],spacing=7)
        width,height=bounds[2]-bounds[0]+34,bounds[3]-bounds[1]+32
        start=(bx+width//2,by+height if endpoint[1]>by else by)
        draw.line((start,endpoint),fill='#778395',width=2)
        draw.ellipse((endpoint[0]-6,endpoint[1]-6,endpoint[0]+6,endpoint[1]+6),fill='#25314d')
        draw.rounded_rectangle((bx,by,bx+width,by+height),radius=10,fill='white',outline='#d8deea',width=2)
        draw.multiline_text((bx+17,by+13),label,font=fonts[23],spacing=7,fill='#25314d')
    annotation(5,'Закрытие в 06:00\n13,043 · 0,3092% выше уровня\nВесь бар над уровнем',(190,245))
    annotation(7,'Закрытие в 08:00\n12,974 · 0,2214% ниже уровня\nВесь бар под уровнем',(660,800))
    annotation(13,'Закрытие в 14:00\n12,977 · 0,1984% ниже уровня\nВесь бар под уровнем',(1230,245))
    draw.text((right-5,y(upper)-13),'Зона LONG 0,2–0,3%: 13,0288–13,0418',anchor='rs',font=fonts[23],fill='#217c70')
    draw.text((right-5,y(level)+13),'Уровень 13,0028',anchor='rt',font=fonts[23],fill='#2165bf')
    draw.text((left,1117),'Бар 06:00–07:00: O 13,043 · H 13,070 · L 12,929 · C 12,976. Диапазон включает всю зону.',font=fonts[25],fill='#25314d')
    draw.text((left,1170),'Показана завершённая история. Точное время касаний внутри H1 и исполнение сделки не установлены.',font=fonts[23],fill='#566477')
    out=stage/'case260_h1_05_15_utc.png'; im.save(out)
    manifest=dict(schema='case260_real_OHLC_chart_v1',symbol='LINKUSDT',timeframe='H1',timezone='UTC',
        plotted_open_times_ms=[b['open_time_ms'] for b in bars],source_file=source.name,source_sha256=sha(source),
        script_file=Path(__file__).name,script_sha256=sha(Path(__file__)),font_file=str(font_path),font_sha256=sha(font_path),
        bold_font_file=str(bold_path),bold_font_sha256=sha(bold_path),image_file=out.name,image_sha256=sha(out),
        future_bars_used_to_infer_earlier_decision=False,entry_or_fill_inferred=False)
    (stage/'case260_chart_sources.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(manifest,ensure_ascii=False))


if __name__=='__main__':
    main()
