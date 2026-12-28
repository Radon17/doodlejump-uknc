"""Build native VM2 bitplanes and sprite masks with the UKNC resources."""
import struct
from pathlib import Path
from collections import Counter
from itertools import groupby
from PIL import Image
import numpy as np

resources=Path(__file__).resolve().parents[1]/'resources'
def words(*v):return struct.pack('<'+'H'*len(v),*v)
W=320
# YRGB indices F 0 E A 6 C B 1. Brightness selected by the display controller.
colors=[(255,255,223),(0,0,0),(255,255,0),(0,255,0),(128,128,0),(255,0,0),(0,255,223),(0,0,96)]
def show(a,file):
    palette=np.array(colors,'uint8')
    if file=='splash':palette[4]=(0,0,223)
    Image.fromarray(palette[a]).save('build/'+file+'.png')
def paste(a,b,x,y):
    piece=a[y:y+len(b),x:x+b.shape[1]]
    np.copyto(piece,b,where=b<8)
def typeset(a,s,x,y,w,h,c=1,stroke=0,edge=1):
    raw=np.frombuffer((resources/(s+'.mask')).read_bytes(),dtype=np.uint8)
    m=np.unpackbits(raw.reshape(h,-1),axis=1,bitorder='little',count=w).astype(bool)
    if stroke:
        for dy in range(-stroke,stroke+1):
            for dx in range(-stroke,stroke+1):
                if dx*dx+dy*dy<=stroke*stroke+1:a[y+dy:y+h+dy,x+dx:x+w+dx][m]=edge
    a[y:y+h,x:x+w][m]=c
def notebook(height,margin=True):
    a=np.zeros((height,W),np.uint8)
    if not margin:return a
    # Deep blue binding, star field, uneven paper and a quiet play area.
    a[:,:49]=7
    a[:,271:]=7
    a[:,47:49]=a[:,271:273]=1
    a[:,49:51]=a[:,269:271]=6
    a[:,51]=a[:,268]=1
    for side in [0,1]:
        for yy in range(0,height,160):
            def dot(x,y,c):
                if yy+y<height:a[yy+y,319-x if side else x]=c
            for x,y in [(9,7),(30,14),(14,43),(32,64),(8,73),(15,95),(40,106),(26,116),(16,147),(5,134),(31,151),(38,34)]:
                dot(x,(y+59*side)%160,0)
            for x,y,c in [(14,23,2),(27,91,6),(8,123,0),(35,52,0)]:
                y=(y+69*side)%145+6
                r=3 if c==2 else 2
                for d in range(-r,r+1):
                    dot(x+d,y,c)
                    dot(x,y+d,c)
                if c==2:
                    for d in [1,-1]:
                        dot(x+d,y+1,c)
                        dot(x+d,y-1,c)
                    dot(x,y,0)
        for y in range(9,height-4,20):
            def strip(x0,x1,ofs,c):
                if side:a[y+ofs,320-x1:320-x0]=c
                else:a[y+ofs,x0:x1]=c
            for dy in [-2,-1,0,1,2]:
                d=abs(dy)//2
                strip(53+d,59-d,dy,1)
                strip(43+d,56-d,dy,1)
            strip(44,55,-1,0)
            strip(43,56,0,6)
    return a
from pixels import bitmap,character as hero,large,ledge,bat,beam,jet,cap,blob,pit,debris
green=ledge(32,8)
blue=ledge(32,8,6)
white=ledge(32,8,0)
brown=ledge(32,8,4)
brown[0:3,15:17]=brown[3:5,16:18]=brown[5:,15:17]=1
ufo=beam()
bug=bat()
from letters import label
def box(a,x,y,w,h,fill=0):
    a[y+2:y+h+2,x+2:x+w+2]=1
    a[y:y+h,x:x+w]=1
    a[y+1:y+h-1,x+1:x+w-1]=fill
def cover():
    a=notebook(288)
    typeset(a,'doodle',85,7,150,30,5,1)
    typeset(a,'jump',109,40,104,30,5,1)
    paste(a,bug,213,71)
    paste(a,large(),74,65)
    paste(a,ledge(53,12),68,115)
    paste(a,green,208,114)
    paste(a,cap(),216,103)
    box(a,78,133,164,26,3)
    label(a,'ИГРАТЬ',None,139,2)
    box(a,78,163,164,26)
    label(a,'ЗВУК',104,169,2)
    box(a,78,193,164,32)
    label(a,'ЦВЕТ',87,202,2)
    # Reserve index 4 for bright blue in the menu only. The physical
    # order of the test patches and letters must never follow the switch.
    a[a==4]=3
    for i,(name,ink) in enumerate(zip('RGB',(5,3,4))):
        x=187+17*i
        a[197:210,x:x+13]=1
        a[198:209,x+1:x+12]=ink
        label(a,name,x+4,213)
    box(a,69,231,182,51)
    for i,(key,action) in enumerate([('↑ ↓   ENTER','ВЫБОР'),('← →   A D','ДВИЖЕНИЕ'),
                                    ('↑   ПРОБЕЛ','ВЫСТРЕЛ'),('ESC   P','ПАУЗА')]):
        label(a,key,78,236+i*11)
        label(a,action,168,236+i*11)
    return a
def over():
    a=notebook(144)
    box(a,69,3,181,137)
    label(a,'ИГРА ОКОНЧЕНА',None,14,2,c=5)
    label(a,'СЧЕТ',100,44,2)
    label(a,'РЕКОРД',76,67,2)
    box(a,84,95,151,20,3)
    label(a,'ENTER   ЕЩЕ РАЗ',None,102)
    label(a,'ESC   В МЕНЮ',None,123)
    return a
def panel(pause=False):
    a=np.zeros((20,320),np.uint8)
    a[17:19]=1
    a[18,::7]=1
    a[16,::9]=1
    if pause:
        label(a,'ПАУЗА',19,2,2)
        label(a,'ENTER   ПРОДОЛЖИТЬ',99,5)
        label(a,'ESC   МЕНЮ',238,5)
    else:
        label(a,'СЧЕТ',64,5)
        label(a,'РЕКОРД',149,5)
        a[4:13,245:247]=a[4:13,249:251]=1
    return a

def packs(a):
    assert a.shape[1]%8==0
    planes=[np.packbits((a>>i)&1,axis=1,bitorder='little').astype(int).ravel() for i in range(4)]
    return list(zip(*planes))
def runs(a):
    # A run contains complete bytes of all three planes. No video readback.
    for (p0,p1,p2,mask),g in groupby(packs(a)):
        assert not mask
        count=sum(1 for _ in g)
        while count:
            size=min(count,127)
            yield (size<<8 | int(p0),int(p1) | int(p2)<<8)
            count-=size

def stream(records, common):
    buf=bytearray()
    for pair in records:
        if pair in common:
            buf+=words(common[pair])
        else:
            buf+=words(0x8000|pair[0],pair[1])
    return buf+words(0)
def mask(a,shifts=1):
    h,w=a.shape
    cols=(w+7+(shifts-1)*2)//8
    result=bytearray(words(h,cols))
    for k in range(shifts):
        q=np.full((h,cols*8),8,np.uint8)
        paste(q,a,k*2,0)
        for p,x,y,m in packs(q):
            mask=255-m
            result+=words(mask*257,p,x+256*y)
    return result
def raw(a):
    return b''.join(words(p,x+256*y) for p,x,y,_ in packs(a))
def pack():
    data=bytearray()
    pos={}
    def add(n,b):
        pos[n]=len(data)
        data.extend(b)
    platforms=[green,blue,white,brown,debris(0),debris(1)]
    for i,a in enumerate(platforms):
        add('pl'+str(i),mask(a))
    for j in [2,4,6]:
        a=np.full((8,40),8,np.uint8)
        paste(a,blue,j,0)
        add('move'+str(j),mask(a))
    for n in ('right','left','up','leftodskok','rightodskok'):
        add('dr_'+n,mask(hero(n),4))
    spring=np.full((9,8),8,np.uint8)
    spring[:]=np.array([[int(t) for t in s] for s in ['81111118','81777718','88111188','81177718','88111188','81777718','88111188','81111118','81777718']])
    for n,a in [('ufo',ufo),('bug',bug),('blob',blob()),('hole',pit()),('hat',cap()),('spin',cap(1)),('jet',jet(1)[:,1:10]),('exhaust',jet(2)[:,1:10])]:
        add('obj_'+n,mask(a,4 if n in ('hat','spin','jet','exhaust') else 1))
    trampoline=bitmap("""
..11111111111111..
.1600066666666661.
155555555555555551
.1111111111111111.
..17.1......1.71..
...11........11...
..111........111..
""")
    for n,b in [('spring',spring),('trampoline',trampoline),('hat',cap()),('jet',jet())]:
        a=np.full((len(b)+8,32),8,np.uint8)
        paste(a,b,(32-b.shape[1])//2,0)
        paste(a,green,0,len(b))
        add('pl_'+n,mask(a))
    ball=np.full((5,5),8,np.uint8)
    ball[:]=[[8,1,1,1,8],[1,0,0,5,1],[1,0,5,5,1],[1,5,5,1,1],[8,1,1,1,8]]
    add('ball',mask(ball,4))
    for i in range(10):
        a=np.zeros((10,8),np.uint8)
        label(a,str(i),1,0)
        a=a[[0,1,1,2,3,3,4,5,5,6]]
        add('digit'+str(i),raw(a))
    for n in ('jump','feder','trampoline','lomise','pucanje','pada','monsterpogodak','bijeli','propeller1','jetpack1'):
        samples=(resources/(n+'.snd')).read_bytes()
        assert samples and len(samples)%2==0
        add('snd_'+n,words(len(samples)//2)+samples)
    for n,t in [('on','ВКЛ '),('off','ВЫКЛ'),('grb','GRB'),('rgb','RGB')]:
        a=np.zeros((14,48),np.uint8)
        label(a,t,8 if n in ('rgb','grb') else 0,0,2)
        add('txt_'+n,np.packbits(a,axis=1,bitorder='little').tobytes())
    print('Local assets',len(data))
    return data,pos
def pages():
    pages={}
    for n,a in [('splash',cover()),('endcard',over()),('paper',notebook(320)),('hud',panel()),('stopbar',panel(True))]:
        show(a,n)
        pages[n]=list(runs(a))
    # Positive tokens are byte offsets, biased by four to reserve zero for EOF.
    common=Counter(pair for records in pages.values() for pair in records).most_common(80)
    offsets={pair:(i+1)*4 for i,(pair,_) in enumerate(common)}
    table=b''.join(words(*pair) for pair,_ in common)
    return table,{name:stream(records,offsets) for name,records in pages.items()}
