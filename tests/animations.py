"""Replay each selected animation on the compiled VM2 game.

Only the starting positions are changed in a copy of an in-game snapshot.
The game detects collisions, draws the sprites and plays their sounds.
"""
from pathlib import Path
import struct
import numpy as np
from glints import sprite_rgb
from PIL import Image
from test import start, Machine, s
from visual import errors

out=Path('build/animation')
out.mkdir(exist_ok=True)
ram=512+32768

def setup():
    m=start()
    try:
        m.run(7)
        # Capture between updates so changing the initial pose cannot
        # interrupt the renderer or an in-progress collision test.
        m.cmd('b %d'%s['loop'])
        m.cmd('d build/animation/base.uknc')
    finally:
        m.close()
    data=bytearray((out/'base.uknc').read_bytes())
    # The boot loader expands the CPU resident maps in reverse order.
    expected=Path('build/tables.bin').read_bytes()
    actual=np.frombuffer(data,'u1',offset=ram).reshape(3,65536)[1:].T.tobytes()
    # The worker now owns the region from cardfrom to the title continuation.
    cut=s['cardfrom']*2
    tail=s['tail']*2
    assert actual[1024:cut]==expected[:cut-1024]
    assert actual[tail:1024+len(expected)]==expected[tail-1024:]
    for offset,addr,count in [('cardfrom','endcard','cardwords'),('titlefrom','splash','titlewords')]:
        pos=s[offset]*2-1024
        assert actual[s[addr]*2:2*(s[addr]+s[count])]==expected[pos:pos+2*s[count]]
    pp=np.frombuffer(data,'u1',offset=ram,count=65536)
    n=s['tilewords']
    off=s['tiles']
    assert np.array_equal(pp[off:off+n],np.frombuffer(Path('build/game.bin').read_bytes(),dtype='u1',offset=off-1024,count=n))
    raw=Path('build/game.bin').read_bytes()
    cut=s['staticwords']*2
    hi=raw[off+n-1024:off+n-1024+cut]+raw[s['spillbase']-1024:]
    cpu_start=s['cpuatlas']*2
    pixels=np.frombuffer(actual,dtype='u1',count=n*2,offset=cpu_start).reshape(-1,4)
    assert pixels[:,2:].tobytes()==hi
    assert (pixels[:,:2]==pp[off+1:off+n:2,None]).all()
    return data

def fixture_data(base,kind,side=1):
    b=base.copy()
    def put(sym,*args):
        p=s[sym] if isinstance(sym,str) else sym
        struct.pack_into('<%dH'%len(args),b,ram+p,*(a&65535 for a in args))
    put('field',*([0]*75))
    put('oldfoe',0)
    put('facing',side)
    put('top',-18)
    put('px',320,161,0,4)
    put('sx',160)
    for i,(x,y,item) in enumerate([(80,46,'pl1'),(216,82,'pl0'),(96,117,'pl2'),
                                 (208,149,'pl0'),(80,202,'pl3'),(200,231,'pl0'),(144,255,'pl0')]):
        put(s['field']+10*i,x,y,s[item],2 if item=='pl1' else 0,0)
    if kind.startswith('pl_'):
        put(s['field']+70,144,192,s[kind])
    elif kind=='obj_ufo':
        put('enemy',144,98,s[kind])
        put('px',312,174,0,-8)
        put('sx',156)
    elif kind=='obj_hole':
        put('enemy',152,103,s[kind])
        put('px',312,151,0,-8)
        put('sx',156)
    else:
        put('enemy',144,104,s[kind])
        put('py',207,0,1)
    return b

def fixture(base,kind,side=1):
    b=fixture_data(base,kind,side)
    f=out/(kind+'.uknc')
    f.write_bytes(b)
    return Machine(str(f))

def crossing(base,kind,side,split=True):
    """A blue moving ledge passes through the lowest rows of a hazard."""
    data=fixture_data(base,'pl_jet',side)
    def put(sym,*args):
        struct.pack_into('<%dH'%len(args),data,ram+s[sym],*args)
    put('enemy',72,20,s[kind],s['paira'] if split else 1,0)
    if split:
        full='lit_ufo' if kind=='obj_ufo' else kind
        h,w,p=struct.unpack_from('<3H',data,ram+s[full])
        # Platform y=46, hazard y=20. Both scroll the same distance.
        put('paira',26,w,p,h-26,w,p+26*w)
        put('lastpair',s['paira'])
    return data


def check_crossing(base):
    for kind in ('obj_ufo','obj_hole'):
        reference=[]
        for split in (False,True):
            img=out/'crossing.uknc'
            img.write_bytes(crossing(base,kind,1,split))
            m=Machine(str(img))
            try:
                for i in range(24):
                    # Compare after an actual page swap on both code paths,
                    # independent of how long the slower full overlay took.
                    m.cmd('b %d'%s['loop'])
                    a=np.asarray(screen(m))
                    if not split:reference.append(a)
                    else:assert np.array_equal(a,reference[i]),(kind,i)
            finally:
                m.close()
        print('PASS',kind,'moving platform, full overlay and split match for 24 frames')


def screen(m):
    m.cmd('s build/animation/screen.rgb')
    m.mem('state')
    im=Image.frombytes('RGB',(640,288),(out/'screen.rgb').read_bytes(),'raw','BGRX')
    return Image.fromarray(np.asarray(im)[:,::2])

def moving_pixels(art):
    """Foreground colours do not depend on the displayed scanline palette."""
    from assets import play_colors
    assert not (art==5).any()
    return np.array(play_colors+[(0,0,0)],'u1')[art]


def match_sprites(images,poses):
    # Check every visible sprite pixel in order. Other pixels belong to
    # scenery, which can legitimately show through the mask.
    import sys
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
    from classic import frames as sprites
    index=0
    for name,x,y in poses:
        art,_,dx,dy=sprites[name]
        h,w=art.shape
        mask=art!=8
        if not mask.any():continue
        expect=moving_pixels(art)[mask]
        while index<len(images):
            frame=sprite_rgb(images[index])
            index+=1
            if np.array_equal(frame[y+dy:y+dy+h,x+dx:x+dx+w][mask],expect):
                break
        else:raise AssertionError(('missing pose',name))


def capture_poses(kind,contact):
    """Predict screen poses from the last free world position, not capdx/dy."""
    x,y,v,side,ex,ey=contact
    x&=~1
    y+=20
    ey+=20
    if v<=-9:y+=2
    prefix='left_' if side<0 else ''
    if kind=='obj_hole':
        rx=x-ex-(32 if side<0 else 0)
        ry=y-ey-21
        name='dr_'+('left' if side<0 else 'right')+('odskok' if v<=-9 else '')
        yield name,x-(12 if side<0 else 6),y-23
        for i in range(1,25):
            weight=max(0,16-i)
            yield prefix+'suck'+str(i),ex+(rx*weight+8)//16,ey+(ry*weight+8)//16
    else:
        for i,weight in enumerate([16,15,13,10,7,4,2,0]):
            tx=ex+20+((x-ex-20)*weight+8)//16
            ty=ey+47+((y-ey-47)*weight+8)//16
            yield prefix+'pull'+str(i//2),tx,ty
        for i in range(6,34):
            yield 'grab'+str(i),ex,ey


def run(base,kind,n,check=True):
    m=fixture(base,kind)
    frames=[]
    trace=[]
    contact=None
    try:
        for i in range(n):
            shoot=kind in ('obj_bug','obj_blob') and 13<=i<15
            m.run(1,['space'] if shoot else [])
            v,objs=m.view()
            state=m.mem('state')
            if v('captick') and contact is None:
                from play import signed
                contact=(v('sx'),v('py'),signed(v('vy')),signed(v('facing')),*objs[-1][:2])
            for bank,limit in [('savea',s['saveb']),('saveb',s['rawhole'])]:
                p=m.mem(bank)
                assert p==0 or s[bank]<p<=limit,(i,bank,p)
            trace.append((state,v('frames'),v('py'),v('somersault'),v('flight'),
                          v('jetmode'),v('hitstep'),v('captick'),objs[7][4],v('score')))
            if state==5:break
            frames.append(screen(m))
            if check and (state==2 or 1<v('captick')<24):
                m.cmd('d build/animation/check.uknc')
                m.mem('state')
                diff=errors(out/'check.uknc')
                assert not diff,(kind,i,diff)
    finally:
        m.close()
    cols=np.array(trace).T
    if kind=='pl_trampoline':assert set(range(1,17))<=set(cols[3])
    if kind=='pl_spring':assert cols[8].max()==6 and cols[9].max()>240
    if check and kind=='pl_jet':
        match_sprites(frames,[('pl_jet',144,194)])
    if kind in ('pl_jet','pl_hat'):
        assert cols[4].max()==(50 if kind=='pl_jet' else 36)
        assert cols[5].max()==(kind=='pl_jet')
    if kind in ('obj_bug','obj_blob'):assert cols[6].max()==17
    if kind in ('obj_hole','obj_ufo'):
        assert cols[7].max()>=(61 if kind=='obj_ufo' else 24) and state==5
        if check:match_sprites(frames,capture_poses(kind,contact))
    print('PASS',kind,len(frames),'frames')
    return frames,trace

cases={'pl_spring':34,'pl_trampoline':52,'pl_hat':47,'pl_jet':51,
       'obj_bug':59,'obj_blob':59,'obj_hole':65,'obj_ufo':100}
if __name__=='__main__':
    base=setup()
    check_crossing(base)
    for kind,n in cases.items():
        run(base,kind,n)
