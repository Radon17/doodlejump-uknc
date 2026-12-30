"""X02. Native 320-pixel status strip with its own UKNC raster program."""
import struct
import numpy as np
from letters import label

# Each of the first 18 rows loads either eight YRGB entries (RGB order
# here) or a three-bit attenuation mask. A setting persists until replaced.
# Row 18 restores the game parameters. Row 19 restores the menu palette.
ROWS = (
    '1F9BE53C', 4, 6, 2, 1, 5, 7,
    '1FDBE93C', 3, 1, 5,
    '1F5BE930', 7, 3,
    '103D5B79', 2, 6, 4,
)
BAR = 0xbc00
LIST = BAR + 800
RETURN = 256 + 152

def wiring(code, rgb):
    if rgb:return code
    return (code & 9) | ((code & 4) >> 1) | ((code & 2) << 1)

def program(rgb):
    tags=bytearray()
    for y,row in enumerate(ROWS):
        if isinstance(row,str):
            palette=sum(wiring(int(c,16),rgb)<<(4*i) for i,c in enumerate(row))
            a,b=palette & 65535,palette >> 16
        else:
            a,b=0xff00,0x17 ^ wiring(row,rgb)
        if y+1==len(ROWS):
            link=RETURN+2
        else:
            link=LIST+8*(y+1)+(6 if isinstance(ROWS[y+1],str) else 2)
        tags+=struct.pack('<4H',a,b,BAR+40*y,link)
    assert len(tags)==144 and LIST+len(tags)<=0xc000
    return tags

def landscape():
    # Black cutouts separate the cobalt silhouettes. The centre remains
    # empty on all digit rows: the live score only changes plane zero.
    a=np.zeros((20,320),'u1')
    a[19]=4
    a[18]=1
    a[17,49:271]=2
    a[16,51:269]=7
    for side in range(2):
        view=a[:,:56] if not side else a[:,::-1][:,:56]
        for x,y,ink in [(3,2,1),(15,3,3),(44,9,4),(30,1,1),(34,4,2),
                        (49,3,6),(5,9,3),(38,10,1),(12,7,4),(52,8,3)]:
            view[y,x]=ink
        for x,y in [(8,4),(40,5)]:
            view[y-1:y+2,x]=view[y,x-1:x+2]=6
            view[y,x]=1
        for x in range(52):
            y=min(11+abs(x-3)//2,10+abs(x-11)//2,
                  12+abs(x-32)//2,10+abs(x-42)//2,15+abs(x-49)//2)
            view[min(16,y):17,x]=2
            view[min(17,y+2):18,x]=5
            edge=min(12+x//2,13+abs(x-9)//2,12+abs(x-37)//2,15+abs(x-46)//2)
            view[min(18,edge):19,x]=7
        # Reflected violet ridge, broken by two glints on the water.
        for y in range(14,18):
            rock=view[y,:52]
            rock[rock==7]=1
            rock[rock==2]=4
            if y>=15:
                view[y,17+(y-15)*3:23+(y-15)*2]=6
                view[y,29-(y-15)*2:32-(y-15)*2]=5
        view[18,:52]=1
        # Two shaded red/orange stars on either side of the display.
        for x,y in [(15,3),(46,7)]:
            view[y-1:y+2,x]=view[y,x-1:x+2]=7
            view[y,x]=4
    # A tilted ring wraps behind the sunlit part of the planet.
    for y,r in enumerate((2,4,5,5,6,6,6,5,5,4,2),2):
        x=24
        a[y,x-r:x+r+1]=4
        if y>=7:a[y,x+r-(y-6):x+r+1]=2
        if y>=10:a[y,x-r:x+r+1]=2
    a[3,22:25]=a[4,20:22]=a[5,20]=1
    for i,lo,hi in [(3,31,37),(4,30,31),(4,36,37),(5,33,36),(6,30,33),
                    (7,27,30),(8,23,27),(9,20,23),(10,16,20),(11,12,16),
                    (10,12,13),(9,13,16),(8,16,18)]:
        a[i,lo:hi]=1
    for x in range(17,31):
        a[9+(26-x)//3,x]=5
    # Crescent and polar cap.
    for y,r in enumerate((2,4,5,5,6,6,6,5,5,4,2),2):
        a[y,296-r:297+r]=3
        a[y,296-r+max(1,6-abs(y-6)):297+r]=6 if y<7 else 5
    a[4,293:295]=a[5,292:294]=a[6,292]=1
    a[9,294:298]=a[8,296:299]=6
    a[6,300:303]=a[5,301:305]=1
    return a

def panel(pause=False):
    a=landscape()
    if pause:
        a[1:16,16:304]=0
        label(a,'ПАУЗА',19,2,2)
        a[14:16,16:304]*=5   # white switches to cyan at the ridge
        label(a,'ВК   ПРОДОЛЖИТЬ',107,5)
        label(a,'АР2   МЕНЮ',238,5)
    else:
        label(a,'СЧЕТ',64,5,c=3)
        label(a,'РЕКОРД',149,5,c=3)
        a[4:13,245:247]=a[4:13,249:251]=4
        a[4:5,245:247]=a[4:5,249:251]=1
        a[11:13,245:247]=a[11:13,249:251]=2
        assert not a[3:13,96:144].any() and not a[3:13,192:240].any()
    return a
