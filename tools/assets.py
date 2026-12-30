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
# YRGB indices F 0 E A 1 9 B C. Brightness selected by the display controller.
colors=[(255,255,223),(0,0,0),(255,255,0),(0,255,0),(0,0,96),(0,0,223),(0,255,223),(255,0,0)]
def show(a,file):
    palette=np.array(colors,'uint8')
    Image.fromarray(palette[a]).save('build/'+file+'.png')
def paste(a,b,x,y):
    piece=a[y:y+len(b),x:x+b.shape[1]]
    np.copyto(piece,b,where=b<8)
def stardust(a):
    # Both sides stay clear of the binder. Keep the low plane at zero
    # so the CPU can paint and erase the trails while the PPU is busy.
    from random import Random
    h=len(a)
    for side in range(2):
        rng=Random(154+side)
        x0=280*side
        for y in range(1,h-2,5):
            x=x0+rng.randrange(1,39)
            a[y+rng.randrange(3),x]=rng.choice((6,6,6,6,0,0))
        for x,y,r,c in ((11,14,1,6),(32,47,2,6),(7,70,1,6),(24,123,1,2),(37,148,1,6)):
            x=x0+(39-x if side else x)
            y=(y+39*side)%160
            a[y-r:y+r+1,x]=a[y,x-r:x+r+1]=c
            a[y,x]=0

def orbit(a):
    # The CPU draws the moving comets in low-bit-clear cells. Everything
    # inside these two 40-pixel margins uses an even ink, including planets.
    stardust(a)
    def disk(x,y,rows):
        for j,row in enumerate(rows):
            for i,c in enumerate(row):
                if c!='.':a[y+j,x+i]='WDYGKSCR'.index(c)
    disk(5,35,(
        '..........KKKKKKK.....',
        '........KKWWYYYKKKK...',
        '.......KWWWYYYYYYKK...',
        '......KWWYYYYYYKKCKK..',
        '......KWYYYYKKCCWKKK..',
        '.....KYYYYKCCWWKKYKK..',
        '....KKYYKCCWWKKYYKK...',
        '..KCKKKCCWWKKYYKKKK...',
        '.KCKKCCWWKKYYKKKCK....',
        'KCCWWKKKKKKKKKCCK.....',
        'KCCKKKKKCCCCCCKK......',
        '.KK...KKKKKKKK........'))
    disk(299,103,(
        '.....KKKKKK....',
        '...KKWWCCCCKK..',
        '..KWWWCCCCCCCK.',
        '.KWCCCCCCCCCKK.',
        '.KCCKKKCCCCCKK.',
        'KCCCKKKKKCCCKKK',
        'KCCCCCKKKKKKKCK',
        'KCCCCCCCCKKKKCK',
        '.KCCKCCCCCKKCK.',
        '.KCCKKKKKKKKCK.',
        '..KCCKKKKKKCK..',
        '...KKCCCCCKK...',
        '.....KKKKK.....'))
    disk(16,123,(
        '..YYY....',
        '.YWW.....',
        'YWW......',
        'YW.......',
        'YY.......',
        'YY.....Y.',
        '.YY...Y..',
        '..YYYY...'))
    for x,y in [(30,87),(305,17),(288,66),(8,145)]:
        a[y-3:y+4,x]=2
        a[y,x-2:x+3]=2
        a[y-1:y+2,x]=a[y,x-1:x+2]=0
    assert not (a[:,:40]&1).any() and not (a[:,280:]&1).any()


def ribbon(a):
    # All reflective studs must be independent of the object-specific ink.
    # Ink 5 is reserved for the centre of the playing area.
    for side in (a,a[:,::-1]):
        for i,row in enumerate(side):
            # Two narrow stripes form the shape of the notebook spine.
            row[42:60]=0
            row[42:55]=4
            row[47:49]=6
            row[49:51]=1
            row[52]=2
            row[53]=0
            j=i%20
            if 6<=j<=12:
                art=(
                    '...KKKKKKKKKKKKK...',
                    '..KWWWWWWWWWWWKK...',
                    '.KWCCCCCWWCCCCCDK..',
                    '.KCCDDDDCCCCCCDDK..',
                    '..KDDDDDDDDDDDKK...',
                    '...KKKKKKKKKKKK....',
                    '.......KKKKKK......',
                )[j-6]
                for x,c in enumerate(art,42):
                    if c!='.':row[x]='WDYGKSCR'.index(c)

def notebook(height,margin=True):
    a=np.zeros((height,W),np.uint8)
    if not margin:return a
    # Night sky on an even index. White, gold and ice use only the two
    # CPU planes, leaving the low plane undisturbed through every trail.
    a[:,:49]=4
    a[:,271:]=4
    a[:,47:49]=a[:,271:273]=1
    a[:,49:51]=a[:,269:271]=6
    a[:,51]=a[:,268]=1
    if height==160:orbit(a)
    for side in [0,1]:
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
    # Keep both bindings in the sky ink, even across the title palette split.
    a[a==1]=4
    if height in (20,160):ribbon(a)
    return a
from classic import sprite
# Seven permanent game inks. Pen 5 defaults to blue before a local material.
play_colors=[colors[0],(128,128,0),colors[2],colors[3],colors[4],colors[5],colors[6],colors[7]]

from pixels import bitmap,character as hero,large,ledge,bat,beam,jet,cap,blob,pit,debris
green=ledge(32,8)
blue=ledge(32,8,6)
white=ledge(32,8,0)
brown=ledge(32,8,4)
brown[0:3,15:17]=brown[3:5,16:18]=brown[5:,15:17]=1
ufo=beam()
bug=bat()
from letters import label,score_rows
from horizon import panel
from title import wordmark, VERSION, BUILD
def box(a,x,y,w,h,fill=0):
    a[y+2:y+h+2,x+2:x+w+2]=1
    a[y:y+h,x:x+w]=1
    a[y+1:y+h-1,x+1:x+w-1]=fill
def keybox(a,x,y,w,h,fill=0):
    # Round off the corners at the native resolution, with a small ink shadow.
    corners=(5,3,2,1,1,0)
    for i in range(h):
        edge=corners[min(5,i,h-i-1)]
        a[y+i+2,x+edge+2:x+w-edge+2]=1
    for i in range(h):
        d=min(i,h-i-1)
        edge=corners[min(5,d)]
        a[y+i,x+edge:x+w-edge]=1
        if d:
            inner=(0,5,3,2,2,1)[min(5,d)]
            a[y+i,x+inner:x+w-inner]=fill
    if fill:
        a[y+2,x+6:x+13]=a[y+3,x+4:x+6]=a[y+4:y+6,x+3]=0

def cover():
    a=notebook(288)
    # Twinkling sprites have a clear cell in both margins.
    a[:,:42]=a[:,278:]=4
    # Keep the version outside the binding and the twinkling cells.
    a[266:277,278:316]=4
    major,minor=VERSION.split('.')
    label(a,major,280,268,c=6)
    a[274,285]=6
    label(a,minor,287,268,c=6)
    label(a,BUILD,294,268,c=0)
    wordmark(a)
    a[a==5]=7
    # The upper scene uses the game indices, with navy outlines on pen 4.
    a[:128][a[:128]==1]=4
    hero=sprite('dr_right')
    paste(a,np.repeat(np.repeat(hero,2,0),2,1),68,69)
    # A wider B2 ledge for the double-size hero.
    base=sprite('pl0')
    long=np.repeat(base,[1,1,2,2,2,1,1,1],axis=0)
    long=np.concatenate((long[:,:12],np.repeat(long[:,12:13],16,axis=1),long[:,12:]),axis=1)
    paste(a,long,62,115)
    paste(a,base,216,114)
    paste(a,sprite('pl1'),146,116)
    keybox(a,78,133,164,26,3)
    label(a,'ИГРАТЬ',None,139,2)
    keybox(a,78,163,164,26)
    label(a,'ЗВУК',104,169,2)
    keybox(a,78,193,164,32)
    label(a,'ЦВЕТ',87,202,2)
    for i,(name,ink) in enumerate(zip('RGB',(7,3,5))):
        x=187+17*i
        a[197:210,x:x+13]=1
        a[198:209,x+1:x+12]=ink
        label(a,name,x+4,213)
    keybox(a,69,229,182,55)
    a[242,80:240:3]=1
    # Reserve the top line and right column for the live keyboard guide.
    for i,action in enumerate(('ВЛЕВО','ВПРАВО','ВЫСТРЕЛ','ПАУЗА')):
        for j,ch in enumerate(action):label(a,ch,81+j*8,245+i*9)
    return a
def over():
    a=notebook(144)
    box(a,69,3,181,137)
    label(a,'ИГРА ОКОНЧЕНА',None,14,2,c=7)
    label(a,'СЧЕТ',100,44,2)
    label(a,'РЕКОРД',76,67,2)
    box(a,84,95,151,20,3)
    label(a,'ВК   ЕЩЕ РАЗ',None,102)
    label(a,'АР2   В МЕНЮ',None,123)
    return a
def score_digit(i):
    # Each row of the game score is one byte in plane 0.
    rows=np.frombuffer(bytes.fromhex(score_rows[i]),dtype=np.uint8)
    return np.unpackbits((rows<<1).reshape(10,1),axis=1)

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
    for i in range(10):
        add('digit'+str(i),np.packbits(score_digit(i),axis=1,bitorder='little').tobytes())
    for n in ('jump','feder','trampoline','lomise','pucanje','pada','monsterpogodak','bijeli','propeller1','jetpack1','usaugateufo'):
        samples=(resources/(n+'.snd')).read_bytes()
        assert samples and len(samples)%2==0
        if n in ('feder','trampoline','jump','jetpack1','propeller1','monsterpogodak','pucanje','lomise','bijeli'):
            bits=np.unpackbits(np.frombuffer(samples,'u1'),bitorder='little')
            # 12-bit reload. Continue a long pulse at the same level.
            runs=[]
            for level,span in groupby(bits):
                length=len(list(span))
                runs.extend((-2 if level else 2)*min(30,length-i) for i in range(0,length,30))
            packed=bytes(v&255 for v in runs+[0])
            add('snd_'+n,packed.ljust((len(packed)+1)&~1,b'\0'))
        else:
            add('snd_'+n,words(len(samples)//2)+samples)
    # Match the bit clock of the sample ISR, including interrupt latency.
    add('periods',words(*(136*n-44 for n in range(1,31))))
    for n,t in [('on','ВКЛ '),('off','ВЫКЛ'),('grb','GRB'),('rgb','RGB')]:
        a=np.zeros((14,48),np.uint8)
        label(a,t,8 if n in ('rgb','grb') else 0,0,2)
        add('txt_'+n,np.packbits(a,axis=1,bitorder='little').tobytes())
    print('Local assets',len(data))
    return data,pos
def pages():
    pages={}
    for n,a in [('splash',cover()),('endcard',over()),('paper',notebook(20)),('hud',panel()),('stopbar',panel(True))]:
        show(a,n)
        pages[n]=list(runs(a))
    # Positive tokens are byte offsets, biased by four to reserve zero for EOF.
    common=Counter(pair for records in pages.values() for pair in records).most_common(65)
    offsets={pair:(i+1)*4 for i,(pair,_) in enumerate(common)}
    table=b''.join(words(*pair) for pair,_ in common)
    return table,{name:stream(records,offsets) for name,records in pages.items()}

def star_map():
    # The title and game share the stars. Only the game expands planets.
    field=np.full((160,W),4,'u1')
    stardust(field)
    stars=packs(field)
    orbit(field)
    def layer(changes):
        return b''.join(words(i,x+256*y) for i,(_,x,y,_) in changes)+words(0)
    return (layer((i,v) for i,v in enumerate(stars) if v[1] or v[2]!=255),
            layer((i,v) for i,v in enumerate(packs(field)) if v!=stars[i]))
