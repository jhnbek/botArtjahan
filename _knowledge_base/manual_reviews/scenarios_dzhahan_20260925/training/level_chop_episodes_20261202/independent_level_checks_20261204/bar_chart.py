"""OHLC bars with a left opening tick, right closing tick, and labelled level lines."""
from functools import lru_cache
from math import ceil, floor, log10
from PIL import Image, ImageDraw, ImageFont

INK='#203342'
BLUE='#205eae'
VIOLET='#713b71'


@lru_cache(maxsize=16)
def font(size,bold=False):
    return ImageFont.truetype('C:/Windows/Fonts/arial'+('bd' if bold else '')+'.ttf',size)


def caption(draw,x,y,text,size=20,*,anchor='la',color=INK,bold=False):
    draw.text((x,y),text,font=font(size,bold),fill=color,anchor=anchor)


def display(value,decimals):
    return f'{value:,.{decimals}f}'.replace(',',' ').replace('.',',')


def panel(draw,rect,bars,*,levels=(),band=None,labels=(),markers=(),separator=None,decimals=0):
    left,top,right,bottom=rect
    values=[v for b in bars for v in (b['high'],b['low'])]+[v for v,_ in levels]+list(band or ())
    span=max(values)-min(values)
    rough=max(span/4,10**-decimals)
    unit=10**floor(log10(rough))
    step=next(i*unit for i in (1,2,2.5,5,10) if i*unit>=rough)
    lo=floor((min(values)-.035*span)/step)*step;hi=ceil((max(values)+.035*span)/step)*step
    dx=(right-left)/len(bars)
    xpos=lambda i:left+(i+.5)*dx
    ypos=lambda v:bottom-(v-lo)*(bottom-top)/(hi-lo)
    if band:
        draw.rectangle((left,ypos(max(band)),right,ypos(min(band))),fill='#dcebf6')
    for i in range(round((hi-lo)/step)+1):
        v=lo+i*step
        draw.line((left,ypos(v),right,ypos(v)),fill='#d8e2e6')
        caption(draw,left-9,ypos(v),display(v,decimals),15,anchor='rm')
    for price,color in levels:
        draw.line((left,ypos(price),right,ypos(price)),fill=color,width=2)
    if separator is not None:
        x=xpos(separator)
        for y in range(top,bottom,9):draw.line((x,y,x,min(y+4,bottom)),fill='#627381')
    tick=min(.31*dx,7)
    for i,b in enumerate(bars):
        x=xpos(i);color='#007461' if b['close']>=b['open'] else '#bc4344'
        draw.line((x,ypos(b['high']),x,ypos(b['low'])),fill=color,width=2)
        draw.line((x-tick,ypos(b['open']),x,ypos(b['open'])),fill=color,width=2)
        draw.line((x,ypos(b['close']),x+tick,ypos(b['close'])),fill=color,width=2)
    for i,label in labels:
        x=xpos(i);draw.line((x,bottom,x,bottom+4),fill=INK)
        caption(draw,x,bottom+8,label,15,anchor='ma')
    for index,value,color in markers:
        x,y=xpos(index),ypos(value)
        draw.ellipse((x-5,y-5,x+5,y+5),outline=color,fill='white',width=3)
