"""Verify the display lists, meteor pixels and colour budget on a live run."""
from pathlib import Path
import numpy as np
from colors import screen
from video_memory import trails
from assets import notebook, play_colors
from test import start, s

def silhouettes():
    def read(name):
        shapes={}
        path=Path(__file__).resolve().parents[1]/'resources'/name
        for block in path.read_text('utf8').strip().split('\n\n'):
            if block.startswith('#'):continue
            header,*rows=block.splitlines()
            key,kind,*args=header.split()
            if kind=='=':
                other,x,y=args
                p,mask,_,_=shapes[other]
            else:
                x,y=args
                p=int(kind)
                mask=tuple(''.join('.' if c=='.' else '#' for c in r) for r in rows)
            shapes[key]=(p,mask,x,y)
        return shapes
    shapes=read('colour.txt')
    assert shapes==read('classic.txt')
    from classic import sprite
    for suffix in ('','odskok'):
        assert np.array_equal(sprite('dr_left'+suffix),sprite('dr_right'+suffix)[:,::-1])
    print('PASS unchanged masks, phases and offsets for',len(shapes),'sprite poses')


def run():
    silhouettes()
    m=start()
    sky=np.tile(notebook(160),(2,1))
    edges=np.r_[0:40,280:320]
    palette=np.asarray(play_colors,'u1')
    assert tuple(palette[4])==(0,0,96) and tuple(palette[7])==(255,0,0)
    pages=set()
    counts=set()
    shades=set()
    try:
        # Trigger C2 with the keyboard. Both rings cross the seam.
        for n in range(1,59):
            m.run(1,['L'] if 19<=n<=29 else [])
            assert m.mem('state')==2
            picture=screen(m)
            link=m.mem('link')
            bank='b' if link>=s['tagb'] else 'a'
            page=s['page'+bank]
            tag=s['tag'+bank]
            assert (link-tag)%8==6
            scroll=(link-tag)//8
            pages.add((bank,scroll==0))
            frame=(m.mem('frames')-1)&65535
            expected=sky[(scroll+np.arange(268))%320].copy()
            m.cmd('d build/raster.uknc')
            m.mem('state')
            data=Path('build/raster.uknc').read_bytes()
            tags=np.frombuffer(data,'<u2',offset=33280+tag,count=1280).reshape(320,4)
            blue=((tags[(scroll+np.arange(268))%320,1]>>4)&15)==9
            trails(expected,frame,blue)
            diff=picture[20:,edges]!=palette[expected[:,edges]]
            assert not diff.any(),(n,frame,scroll,np.argwhere(diff)[0])
            assert np.all(tags[:,0]==0xce4f)
            assert np.all((tags[:,1]&0xff0f)==0xad01)
            assert np.array_equal(tags[:,2],page+40*np.arange(320))
            assert np.array_equal(tags[:,3],tag+8*((np.arange(320)+1)%320)+6)
            shades.update((tags[:,1]>>4)&15)
            rgb=picture.astype('u4')@np.array([65536,256,1],'u4')
            counts.add(np.unique(rgb).size)
            assert all(len(set(line))<=8 for line in rgb)
        assert len(pages)==4 and max(counts)>=16 and {2,5,6,9,11}<=shades
        print('PASS both 320-row lists, both meteor tracks, up to',max(counts),'colours per frame')
    finally:
        m.close()

if __name__=='__main__':
    run()
