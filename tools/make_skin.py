"""Composite live controls and screen print on the orthographic Cycles plate."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageFilter
import sys,math,json
import gc_mark
from layout import knobs,feet
here=Path(__file__).resolve().parent
root=here.parent
sys.path.insert(0,str(root.parents[1]/'tools'))
from gen_ui import (Obj,obj,entry,component_definition,action,button_data,knob_filmstrip_data,
                    label_data,overlay_component,knob_overlay_data,dump_json)
out=root/'skins'
out.mkdir(exist_ok=True)
art=here/'chassis'
desk=Image.open(art/'desk.png').convert('RGBA')
plate=Image.open(art/'plate.png').convert('RGBA')
shadow=Image.new('RGBA',desk.size,(18,5,10,0))
shadow.putalpha(plate.getchannel('A').filter(ImageFilter.GaussianBlur(9)).point(lambda a:a*.83))
desk.alpha_composite(shadow,(5,10))
desk.alpha_composite(plate)
ink='#281923'
def canvas(w,h):return Image.new('RGBA',(w*3,h*3))
def reduce(im):return im.resize((im.width//3,im.height//3),Image.Resampling.LANCZOS)
def text(im,x,y,s,size=22,color=ink,bold=False):
    font=ImageFont.truetype(str(here/'fonts'/('ArchivoBlack-Regular.ttf' if bold else 'BarlowSemiCondensed-SemiBold.ttf')),size*3)
    ImageDraw.Draw(im).text((x*3,y*3),s,font=font,anchor='mm',fill=color)
def dot(im,x,y,r,col):
    ImageDraw.Draw(im).ellipse(tuple(round(t*3) for t in (x-r,y-r,x+r,y+r)),fill=col)
def polar(x,y,r,t):
    a=math.radians(280*t-140)
    return x+math.sin(a)*r,y-math.cos(a)*r*.97
def stroke(im,p,q,w,c):
    ImageDraw.Draw(im).line(tuple(int(t*3) for t in (*p,*q)),fill=c,width=w*3)
names=['OUTPUT','INPUT','MIX','FEEDBACK','ENGINE','TIME','BLUR','DRIFT','DRIVE','SUP | COM','HPF','LPF','WIDTH','REVERSE','RECORD','ERASE']
cols=[[1,0,2,3],[4,5,6,7],[8,9,10,11],[12,14,13,15]]
choices={4:['Duo 2.5','Duo 9.5','Duo 22','Quad 2.5','Quad 8.5','Quad 11.5','Hall I','Hall II','Hall III','Grain I','Grain II','Grain III'],
         10:['Off','80 Hz','250 Hz','700 Hz'],11:['Off','8 kHz','4 kHz','1.6 kHz'],13:['Off','On'],14:['Off','On'],15:['A','B']}
layer=canvas(1280,628)
text(layer,337,62,'DRIFTZ',54,ink,True)
text(layer,338,97,'S T E R E O   M E M O R Y',22)
gc_mark.stamp(layer,894*3,35*3,133*3,(38,22,32))
for i,(x,y,r) in knobs.items():
    if i==4:
        for j in range(12):
            dot(layer,*polar(x,y,70,j/11),3+j%3,ink)
        for j,s in enumerate(['II','IIII','HALL','GRAIN']):
            text(layer,*polar(x,y,104,(1+3*j)/11),s)
    else:
        text(layer,x,y+54, 'FB' if i==3 else names[i])
        for j in range(7):dot(layer,*polar(x,y,45,j/6),2.4 if j%3==0 else 1.6,ink)
for i,x in feet.items():
    text(layer,x,247,names[i])
for c,group in enumerate(cols):
    x=68+292*c
    if c:stroke(layer,(x-11,396),(x-11,587),1,'#80616e')
    for r,i in enumerate(group):
        y=407+56*r
        if r:stroke(layer,(x+3,y-28),(x+267,y-28),1,'#695361')
        text(layer,x+105,y,names[i],22,'#fff1dd')
        ImageDraw.Draw(layer).rounded_rectangle(((x+161)*3,(y-18)*3,(x+267)*3,(y+18)*3),radius=17,fill='#140f19',outline='#705365',width=3)
desk.alpha_composite(reduce(layer))
desk.convert('RGB').save(out/'panel.png')
defs=[]
children=[]
def bounds(*v):return ' '.join(str(int(x)) for x in v)
def bind(i,x,y,w,h,strip,n,deck=False):
    key=('deck' if deck else 'pedal')+str(i)
    sub=[entry('focus','Focus',obj(('version',1),('backgroundColour','16ffffff'),('outlineColour','ffffcede'),('backgroundInset',1.),('outlineThickness',2.)),bounds(0,0,w,h),'No','Show','WhenFocussed'),
         entry('dial','Knob',knob_filmstrip_data(strip,n),bounds(0,0,48,48) if deck else bounds(0,0,w,h),'No','Show','Always')]
    if deck:sub.append(entry('value','Label',label_data('Value','ffffb8cf',24.,'horizontallyCentred verticallyCentred',weight='SemiBold'),bounds(161,1,106,46),'No','Show','Always'))
    acts=[action('Mouse Down','Q-Link','Data',''),action('Double Click','Show Overlay','Data','knob overlay'),action('Enter Pressed','Show Overlay','Data','knob overlay')]
    defs.append((key,component_definition(acts,sub,'00000000')))
    children.append(entry(key,key,obj(('version',1),('handleName','Data')),bounds(x,y,w,h),'Yes','Hide','Always',remap=[('Data','Parameter %d'%i)]))
def strip(name,frames):
    w,h=frames[0].size
    im=Image.new('RGBA',(w,h*len(frames)))
    for j,f in enumerate(frames):im.paste(f,(0,j*h))
    im.save(out/name)
for i,(x,y,r) in knobs.items():
    k=r+10
    n=12 if i==4 else 81
    frames=[]
    for j in range(n):
        im=canvas(2*k,2*k)
        t=j/(n-1)
        stroke(im,polar(k,k,6 if i in (0,1,4) else 21,t),polar(k,k,r+1,t),6,'#fffbe9')
        frames.append(reduce(im))
    name='dial%d.png'%i
    strip(name,frames)
    bind(i,x-k,y-k,2*k,2*k,name,n)
for i,x in feet.items():
    frames=[]
    n=len(choices[i])
    for j in range(n):
        im=canvas(160,104)
        for b in range(2 if n==4 or i==15 else 1):
            u=80+(b*2-1)*52 if n==4 or i==15 else 132
            on=(b==j if i==15 else j&(1<<b))
            col='#ff234e' if i==14 else '#ffc857' if i in (10,11) else '#32fadb'
            dot(im,u,65,9,ink)
            dot(im,u,65,6,col if on else '#51404b')
            dot(im,u-2,63,2,'white' if on else '#99818a')
            if on:
                halo=canvas(160,104)
                dot(halo,u,65,12,col)
                halo=halo.filter(ImageFilter.GaussianBlur(23))

                glow=Image.new("RGBA",halo.size,col)
                glow.putalpha(halo.getchannel("A"))
                im=Image.alpha_composite(glow,im)
        frames.append(reduce(im))
    name='foot%d'%i
    if n==4:
        strip(name+'.png',frames)
        bind(i,x-80,230,160,104,name+'.png',n)
    else:
        for j,f in enumerate(frames):f.save(out/(name+str(j)+'.png'))
        children.append(entry(name,'Button',button_data(name+'1.png',name+'0.png',1,1),bounds(x-80,230,160,104),'No','Hide','Always',remap=[('Data','Parameter %d'%i)]))
Image.open(art/'deck_128.png').resize((48,48*128),Image.Resampling.LANCZOS).save(out/'mini.png')
for c,group in enumerate(cols):
    for r,i in enumerate(group):bind(i,68+c*292,383+56*r,270,48,'mini.png',128,True)
defs.append(('knob overlay',overlay_component('KnobOverlay',knob_overlay_data(False),'ff372633')))
tab=obj(('version',1),('tabName','STATION'),('fnKeyIndex',0),('fnKeySubIndex',0),('componentDefinition',component_definition([],children,'ff372633',bg_image='panel.png')),('qlinkBoundsData',[bounds(64+c*292,379,278,224) for c in range(4)]))
info=obj(('version',1),('type','CompleteDescription'))
page=obj(('version',1),('componentDefinitions',obj(('version',2),('importFiles',[]),('localComponentDefinitions',[obj(('key',k),('value',v)) for k,v in defs]))),('replacementStrings',[obj(('key','Parameter %d'%i),('value',s)) for i,s in choices.items()]),('info',info),('tabs',[tab]))
q=Obj(('Q-Link %d'%j,cols[(j-1)%4][3-(j-1)//4]) for j in range(1,17))
maps=obj(('version',4),('info',info),('Screen Mode Q-Links',obj(('version',4),('map',[obj(('Tab',1),('SubTab',1),('Bank Direction','Column'),('Q-Links',q))]))),('Program Mode Q-Links',q))
for file,data in [('TUI',obj(('pageData',page))),('Q-Links',maps)]:
    (out/(file+'.json')).write_text(dump_json(data)+'\n')



