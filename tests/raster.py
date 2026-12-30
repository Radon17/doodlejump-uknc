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
    print('PASS original resource masks, phases and offsets for',len(shapes),'sprite poses')


def check_field(data,bank,scroll,tags,picture):
    from glints import rule_links,LIGHT
    lit=rule_links(tags,bank)
    base=s['page'+bank]
    addresses=s['tag'+bank]
    aux=s['glint'+bank]
    planes=np.frombuffer(data,'u1',offset=33280).reshape(3,65536)
    bursts=planes[0,aux:aux+512].view('<u2').reshape(16,4,4)
    for k,group in enumerate(bursts):
        for j,item in enumerate(group):
            y=20*k+8+j
            link=aux+32*k+8*(j+1)+2 if j<3 else addresses+8*(y+1)+6
            mask=int(LIGHT[k%4,j])
            grb=(mask&1)|((mask&2)<<1)|((mask&4)>>1)
            assert tuple(item)==(0xff00,0x10+grb,base+40*y,link),(bank,k,j,item)
    rows=(scroll+np.arange(268))%320
    # The scroll link always enters via an explicit palette. Landing
    # inside a burst skips its remaining rows on this first turn.
    lights=lit[rows]
    start=(scroll-8)%20
    if start<4:lights[:4-start]=6
    bits=planes[:,base:base+12800].reshape(3,320,40)[:,rows]
    p,q,r=np.unpackbits(bits,axis=2,bitorder='little')
    ink=p+2*q+4*r
    words=tags[rows,:2].astype('u4')
    values=((words[:,0]+65536*words[:,1])[:,None]>>(4*ink))&15
    level=np.where(values&8,255,128)
    expected=np.stack([(level-32*((lights[:,None]&mask)==0))*((values&bit)>0)
                       for mask,bit in ((4,2),(2,4),(1,1))],axis=2)
    assert np.array_equal(expected,picture[20:]),(bank,scroll,np.argwhere(expected!=picture[20:])[0])
    return int((lights!=6).sum())



def material_colours():
    """Inspect one real game frame, excluding the paper and brightness bits."""
    from classic import sprite
    from glints import sprite_rgb
    m=start()
    try:
        # Match the checked-in comparison at the 30th completed step.
        for _ in range(32):
            if m.mem('frames')>=30:break
            if m.mem('frames')==18:m.cmd('k 0116 1')
            m.cmd('b %d'%s['loop'])
        assert (m.mem('frames'),m.mem('sx'),m.mem('py'),m.mem('scroll'))==(30,100,119,295)
        frame=sprite_rgb(screen(m))
        for kind,x,y,n in [('dr_left',88,116,7),('pl0',112,102,6),('obj_ufo',200,91,8)]:
            art=sprite(kind)
            h,w=art.shape
            cell=frame[y:y+h,x:x+w]
            colours=np.unique(cell[art!=8],axis=0)
            assert len(colours)==n,(kind,colours)
            if kind=='obj_ufo':
                assert all(tuple(rgb) in set(map(tuple,colours)) for rgb in
                           ((0,128,96),(128,0,96),(0,0,223),(255,0,0)))
        print('PASS 7 hero, 6 green ledge, 8 saucer inks without brightness variants')
    finally:
        m.close()


def run():
    from glints import sprite_rgb
    silhouettes()
    material_colours()
    m=start()
    sky=np.tile(notebook(160),(2,1))
    edges=np.r_[0:40,280:320]
    palette=np.asarray(play_colors,'u1')
    assert tuple(palette[4])==(0,0,96) and tuple(palette[7])==(255,0,0)
    pages=set()
    counts=set()
    field_counts=set()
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
            diff=sprite_rgb(picture)[20:,edges]!=palette[expected[:,edges]]
            assert not diff.any(),(n,frame,scroll,np.argwhere(diff)[0])
            assert np.all(tags[:,0]==0xce6f)
            assert np.all((tags[:,1]&0xff0f)==0xad01)
            assert np.array_equal(tags[:,2],page+40*np.arange(320))
            assert check_field(data,bank,scroll,tags,picture)>=18
            shades.update((tags[:,1]>>4)&15)
            rgb=picture.astype('u4')@np.array([65536,256,1],'u4')
            counts.add(np.unique(rgb).size)
            field_counts.add(np.unique(rgb[20:]).size)
            assert all(len(set(line))<=8 for line in rgb)
        assert len(pages)==4 and max(counts)>=40 and max(field_counts)>=28 and {2,5,6,9,11}<=shades
        print('PASS both 320-row lists, both meteor tracks, up to',max(counts),'colours per frame,',max(field_counts),'in the field')
    finally:
        m.close()

if __name__=='__main__':
    run()
