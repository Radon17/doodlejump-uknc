"""Replay a keyboard route from tests/play.py 1750 36. No emulated RAM writes."""
import json
from pathlib import Path
import numpy as np
from glints import sprite_rgb
from animations import screen
from play import Machine, s
from classic import sprite
from assets import play_colors

phases={s[name]:2*i for i,name in enumerate(('pl1','move2','move4','move6'))}


def positions(m):
    # Physics can be a step ahead. Read the cache of the displayed page.
    link=m.mem('link')
    bank='b' if link>=s['tagb'] else 'a'
    scroll=(link-s['tag'+bank])//8
    words=m.mem('cache'+bank,30)
    # The last cache entry points to the stationary upper part of U3.
    desc=words[-2]
    if desc not in (s['paira'],s['pairb']):return
    if m.mem(desc+4)!=m.mem(s['lit_ufo']+4):return

    def xy(addr):
        row,col=divmod(addr-s['page'+bank],40)
        y=(row-scroll)%320
        return 8*col,y-320 if y>=268 else y

    ex,ey=xy(words[-1])
    for key,addr in zip(words[:-2:2],words[1:-2:2]):
        if key in phases:
            x,y=xy(addr)
            yield ex,ey,x+phases[key],y


def shared(frame,bx,by,ex,ey):
    # Reconstruct the U3 beam from the stationary edge and its moving rings.
    art=sprite('lit_ufo').copy()
    phase=((frame-1)&15)//2
    rings=sprite('beam'+str(phase))
    inside=art[18:34,8:32]
    ink=rings!=8
    inside[ink]=rings[ink]
    platform=sprite('pl1')
    y,x=np.where(art!=8)
    x+=ex
    y+=ey
    overlap=(y>=by)&(y<by+8)&(x>=bx)&(x<bx+32)&(y>=ey+16)&(y>=0)&(y<268)
    x,y=x[overlap],y[overlap]
    cover=platform[y-by,x-bx]!=8
    x,y=x[cover],y[cover]
    return x,y,art[y-ey,x-ex],platform[y-by,x-bx]


def run():
    route=json.loads(Path('build/inputs.json').read_text())
    m=Machine('dist/DOODLE.uknc')
    hits=[]
    try:
        for keys in route:
            m.run(1,keys)
            if m.mem('state')!=2:continue
            for ex,ey,bx,by in positions(m):
                if not (ey+8<by<ey+34 and ex-32<bx<ex+40):continue
                tick=m.mem('frames')
                x,y,fg,bg=shared(tick,bx,by,ex,ey)
                if not len(x):continue
                picture=sprite_rgb(screen(m))
                expected=np.array(play_colors,'u1')[fg]
                assert np.array_equal(picture[20+y,x],expected),(tick,bx,by,ex,ey)
                hits.append((tick,len(x),int((fg!=bg).sum())))
    finally:
        m.close()
    assert any(h[-1] for h in hits),'Run tests/play.py 1750 36 first'
    print('PASS beam over blue platform, frames',len(hits),'shared pixels',sum(h[1] for h in hits))
    return hits


if __name__=='__main__':
    run()
