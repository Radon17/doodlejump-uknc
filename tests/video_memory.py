"""Check the menu and both scroll rings directly, without using the runtime decoder."""
from pathlib import Path
from struct import unpack_from
import sys
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from keymap import guide
from assets import cover, label, paste, sprite, stardust
from title import motion, hover, stars, light, glows
import json
from functools import lru_cache

symbols=json.loads(Path('build/symbols.json').read_text())


@lru_cache(maxsize=1)
def background():
    a=cover()
    stardust(a[:160])
    a[160:264,:40]=a[:104,:40]
    a[160:264,280:]=a[:104,280:]
    return a


@lru_cache(None)
def night_art():
    from sky import templates
    return templates(0)

def trails(menu,clock,blue=None):
    """Expand the stroke artwork independently of both VM2 loops and ports."""
    art,labels=night_art()
    x0,t=(0 if clock&128 else 280),clock%128
    def stroke(at,x,y,ink,count=None):
        if count is None:count=art[at]
        for j in range(count):
            u,v=unpack_from('<bb',art,at+1+j*2)
            col=x+u//2
            if 0<=col<40:
                menu[y+v//2,x0+col]=ink if v&1 else 0
    def comet(name,n,cy,icy=False):
        x,y,heat,length=unpack_from('<bbBB',art,labels[name+'walk']+4*n)
        x//=2
        y=cy+y//2
        ink=6 if icy else 2
        stroke(labels[name+'tail'],x,y,ink,length)
        stroke(labels['shine'+str(heat//2)],x,y,ink)
        if icy:
            x=min(x,x*2)
            a,b,u,m=(13,26,11,.78) if name=='icy' else (17,34,13,1.12)
            for col in range(max(0,x+a),min(40,x+b)):
                row=cy+round((u-col)*m)
                if (blue is None or blue[row]) and menu[row,x0+col]==4:
                    menu[row,x0+col]=5
    if t<42:
        comet('icy',t,140,True)
        comet('twin',t,119)
    elif t<82:
        x0=280-x0
        if t<61:comet('flare',t-42,188)
        elif t<77:stroke(labels['fan'+str(t-60)],14,190,2)
    else:
        comet('long',t-82,83,True)


def palette_image(menu):
    from assets import colors
    # Illustration and keyboard guide differ only at index 1.
    palette=np.array(colors,np.uint8)
    image=palette[menu]
    image[:128][menu[:128]==1]=(128,128,0)
    return image


def reference(phase,choice=0,silent=0,rgb=0,clock=None):
    menu=background().copy()
    guide(menu)
    label(menu, 'ВЫКЛ' if silent else 'ВКЛ ', 168, 169, 2)
    label(menu, 'RGB' if rgb else 'GRB', 144, 202, 2)
    for row in range(16):
        menu[row+(138,168,201)[choice],64:65+min(row,15-row)]=7
    h=motion[phase]
    hero=sprite('dr_rightodskok' if h>=6 else 'dr_right')
    menu[45:115,64:104]=0
    paste(menu,np.repeat(np.repeat(hero,2,0),2,1),68,69-h)
    paste(menu,sprite('wing'+str(phase%16)),216,hover[phase])
    rotor=(0,1,2,3,3,4,5,0)[phase%8]
    paste(menu,sprite('hat'+str(rotor)),152,100)
    if 27<=phase<45:
        paste(menu,sprite('ball'),104+8*(phase-27),85)
    for i,(x,y) in enumerate(stars):
        menu[y:y+7,8*x:8*x+8]=glows[light[(phase//2+7*i)%32]]
    trails(menu,phase if clock is None else clock)
    return menu


def check(planes):
    # The hidden page can be half drawn. Check the entire visible page
    # against the expected pose using the display controller's real link.
    front=unpack_from('<H',planes[0],symbols['head']+78)[0]-12802
    phase=unpack_from('<H',planes[0],symbols['shown'])[0]
    assert 0<=phase<64 and front==(0xc000 if phase%2 else 0x8000),(phase,front)
    clock=unpack_from('<H',planes[0],symbols['shownsky'])[0]
    menu=reference(phase,clock=clock)
    for k, plane in enumerate(planes):
        assert len(plane) == 65536
        data = np.frombuffer(plane, np.uint8, count=288*40, offset=front)
        ref = np.packbits((menu >> k) & 1, bitorder='little')
        bad = np.flatnonzero(data != ref)
        if bad.size:
            y, x = divmod(int(bad[0]), 40)
            raise AssertionError(f'Plane {k}: {bad.size} wrong bytes, first at x={8*x} y={y}')

    for page in [0x8000, 0xc000]:
        tags = page + 40*320
        for line in range(320):
            actual = unpack_from('<4H', planes[0], tags + 8*line)
            palette={128:(0xce0f,0xad91)}.get(line,(0xff00,0x16))
            link=tags+8*((line+1)%320)+(6 if line==127 else 2)
            expected=(*palette,page+40*line,link)
            assert actual == expected, (hex(page), line, actual, expected)


if __name__ == '__main__':
    img = Path('dist/DOODLE.uknc').read_bytes()
    # Board.cpp / Memory.cpp, UKNCBTL image layout. PPU controller at 160+3*64.
    control = unpack_from('<H', img, 160+3*64+11*2)[0]
    assert control == 0o1001, f'Unexpected 177054 = {control:06o}'
    ram = img[512+32768:]
    check([ram[n:n+65536] for n in range(0, 3*65536, 65536)])
    print('UKNCBTL: 177054 = 001001, 34560 menu bytes and 640 scanline tags OK')
    if len(sys.argv) > 1:
        raw = Path(sys.argv[1]).read_bytes()
        check([raw[0x20000:0x30000], raw[0:0x20000:2], raw[1:0x20000:2]])
        print('EmuStudio model: 34560 menu bytes and 640 scanline tags OK')
