"""Sample the compiled game after each page flip, in native UKNC pixels."""
import hashlib
import struct
from pathlib import Path
import numpy as np
from glints import sprite_rgb
from animations import setup, fixture_data, ram, screen
from play import Machine, s, signed

# SHA-256 of native RGB on paper. Navy outlines and two locally shaded wood tones.
# The shared green landing must use the exact same reference as pl0.
reference={
    'pl0':'76994f31237d39c33984367504470862fbb9ab8f5aa7d9a61093d47c0db54648',
    'pl1':'64261b6c0c0d77587f27823b62ba7f36a53f8dbee26c68a4f2ef4792594cbfe7',
    'pl2':'bd8b7ea77828550b1b56d02eb29641f2c577c39bc19d8431b28b52ca0ef6977e',
    'pl3':'072465fea17e9021d8640f2fcdd65bada6f48ad0c62cd714d3f6cfeed83df951',
    'pl4':'2fb132e97e86741f6fbbe54d5dc8ecb413c520a2a5f799ee9e3c5412bba1af0c',
    'pl5':'4722f218d2d0075996e064839d6e6f0052163dab0be7855cf296c4bf0070caad',
}
tiles=[('pl0',52,8),('pl0',94,8),('pl3',130,8),('pl4',164,12),
       ('pl5',202,14),('pl1',26,8),('pl2',72,8)]

def sample(base,kind,scroll=0):
    data=fixture_data(base,kind,-1)
    def put(sym,*v):
        addr=s[sym] if isinstance(sym,str) else sym
        struct.pack_into('<%dH'%len(v),data,ram+addr,*(x&65535 for x in v))
    put('field',*([0]*75))
    put('scroll',scroll)
    put('px',320,232,0,1)
    put('sx',160)
    put('top',-18)
    for i,(k,y,h) in enumerate(tiles):
        put(s['field']+10*i,80,y,s[k],2 if k=='pl1' else 0,10 if h>8 else 0)
    put('enemy',208,94,s[kind],0,0)
    path=Path('build/animation/landings.uknc')
    path.write_bytes(data)
    m=Machine(str(path))
    try:
        m.cmd('c %d'%(1 if m.mem('rgbmode') else 3))
        for tick in range(6):
            m.cmd('b %d'%s['loop'])
            image=sprite_rgb(screen(m))
            shot={}
            for i,(k,y,h) in enumerate(tiles):
                x=m.mem(s['field']+10*i)
                top=20+y+8-h
                shot['shared' if i==1 else k]=image[top:top+h,x:x+32].copy()
            yield shot,m.mem(s['field']+50)%8,m.mem('link')>=s['tagb']
    finally:
        m.close()

def start_rgb():
    """Use the game menu to prepare the alternate hardware wiring."""
    m=Machine('dist/DOODLE.uknc')
    path=Path('build/animation/rgb-landings.uknc')
    try:
        m.key('U')
        m.key('R')
        m.key('esc')
        assert m.mem('rgbmode')==1 and m.mem('selected')==0
        m.key('enter')
        for _ in range(80):
            if m.mem('state')==2:break
            m.run()
        assert m.mem('state')==2
        m.run(7)
        m.cmd('b %d'%s['loop'])
        m.cmd('d '+str(path))
    finally:
        m.close()
    return bytearray(path.read_bytes())


def check_shirt(base):
    """Verify the gold cheek and the two shadow cells across a byte split."""
    from classic import sprite
    from assets import play_colors
    path=Path('build/animation/shirt.uknc')
    for pose,side,offset in [('left',-1,12),('right',1,6),('up',1,8)]:
        for dy in (1,-12):
            for phase in range(4):
                data=fixture_data(base,'obj_blob',side)
                def put(name,*v):
                    struct.pack_into('<%dH'%len(v),data,ram+s[name],*(i&65535 for i in v))
                put('field',*([0]*75))
                x=160+2*phase
                put('sx',x)
                put('px',2*x,230,0,dy)
                put('cool',6 if pose=='up' else 0)
                # Cross the end of the display ring in the middle of the shirt.
                put('scroll',320-(230+dy-10+(2 if dy<0 else 0)+2))
                path.write_bytes(data)
                m=Machine(str(path))
                try:
                    m.cmd('c %d'%(1 if m.mem('rgbmode') else 3))
                    m.cmd('b %d'%s['loop'])
                    pic=sprite_rgb(screen(m))
                    art=sprite('dr_'+pose+('odskok' if dy<0 else ''))
                    h,w=art.shape
                    top=m.mem('py')+20-h
                    expected=np.array(play_colors+[(0,0,0)],'u1')[art]
                    assert (art==1).sum()==(25 if 'up' in pose else 24)
                    expected[art==1]=(128,128,0)
                    got=pic[top:top+h,x-offset:x-offset+w]
                    mask=art!=8
                    assert np.array_equal(got[mask],expected[mask]),(pose,dy,phase,np.argwhere((got!=expected).any(2)&mask))
                finally:
                    m.close()


def check_crossings(base):
    """Keep every opaque hero pixel fixed when another object occupies its rows."""
    from classic import sprite
    # Independent reference, sampled in the emulator's RGB colour space.
    palette=np.array([(255,255,223),(128,128,0),(255,255,0),(0,255,0),
                      (0,0,96),(0,0,223),(0,255,223),(255,0,0)],'u1')
    path=Path('build/animation/row-crossing.uknc')
    kinds=('pl0','pl1','pl2','pl3','pl_spring','pl_trampoline','pl_hat','pl_jet',
           'obj_ufo','obj_blob','obj_bug','obj_hole')
    # A distant object shares the scanlines on both ascent and descent.
    # Also jump directly through each landing, with and without recoil.
    cases=[(kind,False,0) for kind in kinds]
    cases.extend((kind,True,cool) for kind in kinds[:4] for cool in (0,6))
    count=0
    for kind,overlap,cool in cases:
        for side in (-1,1):
            data=fixture_data(base,'obj_blob',side)
            def put(name,*v):
                struct.pack_into('<%dH'%len(v),data,ram+s[name],*(i&65535 for i in v))
            put('field',*([0]*75))
            put('scroll',0 if side<0 else 320-174)
            put('px',312,212,0,-12)
            put('sx',156)
            put('top',-32)
            put('cool',cool)
            if kind.startswith('pl'):
                put('field',144 if overlap else 80,171,s[kind],2 if kind=='pl1' else 0,0)
            else:
                put('enemy',72,159,s[kind],0,0)
            path.write_bytes(data)
            m=Machine(str(path))
            pages=set()
            try:
                m.cmd('c %d'%(1 if m.mem('rgbmode') else 3))
                for tick in range(12 if overlap else 22):
                    m.cmd('b %d'%s['loop'])
                    pic=sprite_rgb(screen(m))
                    assert m.mem('state')==2
                    # These sky columns lie just outside the stars and meteor tracks.
                    assert (pic[20:,[40,41,278,279]]==(0,0,96)).all(),(kind,side,tick)
                    if kind=='obj_hole':
                        assert (pic[20+159+14,72+16]==(0,0,0)).all()
                    pages.add(m.mem('link')>=s['tagb'])
                    pose='dr_left' if side<0 else 'dr_right'
                    offset=12 if side<0 else 6
                    if m.mem('cool')>=3:
                        pose='dr_up'
                        offset=8
                    if signed(m.mem('vy'))<=-9:pose+='odskok'
                    art=sprite(pose)
                    h,w=art.shape
                    x=(m.mem('sx')&~1)-offset
                    y=m.mem('py')+20-h
                    got=pic[y:y+h,x:x+w]
                    mask=art!=8
                    assert (art==1).sum()==(25 if 'up' in pose else 24) and not (art==5).any()
                    assert np.array_equal(got[mask],palette[art[mask]]),(kind,side,overlap,tick,pose)
                    count+=1
                assert len(pages)==2
            finally:
                m.close()
    print('PASS',count,'full hero frames through',len(kinds),'platform, bonus and enemy rows')


def check_red(base):
    """Check all five C2 poses on the same scanlines as the U3 beam."""
    from classic import sprite
    data=fixture_data(base,'obj_blob',1)
    def put(name,*v):
        struct.pack_into('<%dH'%len(v),data,ram+s[name],*(i&65535 for i in v))
    put('field',*([0]*75))
    put('scroll',320-168)
    put('px',312,171,0,1)
    put('sx',156)
    put('top',-32)
    put('field',144,184,s['pl_spring'],0,0)
    put('enemy',72,158,s['obj_ufo'],0,0)
    path=Path('build/animation/red.uknc')
    path.write_bytes(data)
    m=Machine(str(path))
    names={s[k]:k for k in ('pl_spring','sp_press','sp_low','sp_mid','sp_tall')}
    seen=set()
    pages=set()
    try:
        m.cmd('c %d'%(1 if m.mem('rgbmode') else 3))
        for tick in range(10):
            m.cmd('b %d'%s['loop'])
            pic=sprite_rgb(screen(m))
            page='b' if m.mem('link')>=s['tagb'] else 'a'
            pages.add(page)
            name=names[m.mem('cache'+page)]
            seen.add(name)
            for key,addr,count in ((name,'field',7),('obj_ufo','enemy',106)):
                x,y=m.mem(addr,2)
                art=sprite(key)
                h,w=art.shape
                y+=20+(8-h if addr=='field' else 0)
                region=pic[y:y+h,x:x+w]
                if addr=='field':
                    # The paper-coloured cap glint must never split the wire.
                    wire=art[3:-8]
                    ink=wire!=8
                    assert np.isin(wire[ink],(4,6)).all(),key
                    from assets import play_colors
                    assert np.array_equal(region[3:-8][ink],np.asarray(play_colors,'u1')[wire[ink]]),(tick,key)
                mask=art==7
                assert mask.sum()==count and (region[mask]==(255,0,0)).all(),(tick,key)
    finally:
        m.close()
    assert len(pages)==2 and seen==set(names.values()),seen
    print('PASS bright red hull and all five spring poses on shared rows')


def check_platforms(base):
    phases=set()
    pages=set()
    for kind in ('obj_ufo','obj_bug','obj_blob','obj_hole'):
        for scroll in (0,320-30,320-99,320-133):
            for shot,phase,page in sample(base,kind,scroll):
                pages.add(page)
                phases.add(phase)
                for name,pixels in shot.items():
                    key='pl0' if name=='shared' else name
                    digest=hashlib.sha256(pixels.tobytes()).hexdigest()
                    assert digest==reference[key],(kind,scroll,phase,page,name,digest)
    assert phases=={0,2,4,6} and len(pages)==2
    print('PASS 6 platform poses, 4 blue shifts, green beside all 4 foes, both pages and ring wrap')

if __name__=='__main__':
    for base in (setup(),start_rgb()):
        check_platforms(base)
        check_shirt(base)
        check_red(base)
        check_crossings(base)
    print('PASS GRB and RGB, three directions, both leg poses and four horizontal shifts')
