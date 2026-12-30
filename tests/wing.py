"""W3 palette on VM2. Test every pose from a live shot, including shared rows."""
from pathlib import Path
import struct
import hashlib
import numpy as np
from glints import sprite_rgb
from platforms import setup,start_rgb,fixture_data,Machine,s,ram,screen,reference
from classic import frames
from assets import play_colors

def replay(base,wood=0,st=0,kind='pl3',hit=True):
    data=fixture_data(base,'obj_blob',1)
    def put(sym,*v):
        addr=s[sym] if isinstance(sym,str) else sym
        struct.pack_into('<%dH'%len(v),data,ram+addr,*(int(x)&65535 for x in v))
    put('field',*([0]*75))
    put('field',192,238,s['pl0'],0,0)
    put('px',416,222,0,2)
    put('sx',208)
    put('top',-32)
    put('frames',0)
    put('scroll',st)
    put('enemy',72,75,s['obj_bug'],0,0)
    if hit:put('bullets',88,145)
    if wood:put(s['field']+10,176,wood,s[kind],0,32 if kind!='pl3' else 0)
    path=Path('build/animation/bat.uknc')
    path.write_bytes(data)
    m=Machine(str(path))
    shots=[]
    rows=0
    try:
        m.cmd('c %d'%(1 if m.mem('rgbmode') else 3))
        for tick in range(20 if hit else 16):
            m.cmd('b %d'%s['loop'])
            pic=sprite_rgb(screen(m))
            shots.append(pic)
            if wood:
                h=frames[kind][0].shape[0]
                log=pic[wood+28-h:wood+28,176:208]
                assert hashlib.sha256(log.tobytes()).hexdigest()==reference[kind],(kind,tick,'wood')
            if hit and tick>=3:
                assert m.mem('hitstep')==tick-2
                key='batfall'+str(tick-3)
            else:
                assert m.mem('enemy',3)[2]==s['obj_bug']
                key='wing'+str(tick)
            art,_,dx,dy=frames[key]
            h,w=art.shape
            x,y=72+dx,95+dy
            got=pic[y:y+h,x:x+w]
            # The first and last wood rows keep the outline.
            # Only pen 5 may darken, and only on a row occupied by wood.
            idx=art.copy()
            assert set(np.unique(idx))=={0,2,4,5,6,7,8}
            if wood:
                shape=frames[kind][0]
                # Timber starts one row below the top edge. A hit can take place before
                # or after a page swap, so check both sides of the wrap.
                y0=wood+28-len(shape)
                onwood=(np.arange(h)+y>=y0+1)&(np.arange(h)+y<y0+len(shape)-1)
                shared=(idx==5)&onwood[:,None]
                rows+=int(shared.any(axis=1).sum())
                idx[shared]=4
            mask=idx!=8
            expected=np.array(play_colors+[(0,0,0)],dtype='u1')[idx]
            wrong=mask&(got!=expected).any(axis=-1)
            assert not wrong.any(),(key,wood,kind,st,int(wrong.sum()),np.argwhere(wrong)[0])
    finally:m.close()
    return np.stack(shots),rows

def hazard(base,kind,with_hit,st):
    # Force an overlapping hazard to exercise both palette owners independently.
    data=fixture_data(base,'obj_blob',1)
    def put(sym,*v):
        struct.pack_into('<%dH'%len(v),data,ram+s[sym],*(int(x)&65535 for x in v))
    put('field',*([0]*75))
    put('field',192,238,s['pl0'],0,0)
    put('px',416,222,0,2)
    put('sx',208)
    put('top',-32)
    put('frames',0)
    put('scroll',st)
    put('enemy',176,61,s[kind],0,0)
    if with_hit:put('hitseq',s['batfallseq'],72,75,0)
    path=Path('build/animation/bat-next.uknc')
    path.write_bytes(data)
    m=Machine(str(path))
    shots=[]
    try:
        m.cmd('c %d'%(1 if m.mem('rgbmode') else 3))
        for tick in range(17):
            m.cmd('b %d'%s['loop'])
            pic=sprite_rgb(screen(m))
            shots.append(pic[:,176:216])
            if not with_hit:continue
            assert m.mem('hitstep')==tick+1
            art,_,dx,dy=frames['batfall'+str(tick)]
            h,w=art.shape
            x,y=72+dx,95+dy
            got=pic[y:y+h,x:x+w]
            mask=art!=8
            normal=np.array(play_colors+[(0,0,0)],dtype='u1')[art]
            dim=(art==5)&(got==play_colors[4]).all(axis=-1)
            assert not (dim&((np.arange(h)+y<81)|(np.arange(h)+y>=109))[:,None]).any()
            assert np.array_equal(got[mask&~dim],normal[mask&~dim]),(kind,tick,st)
    finally:m.close()
    return np.stack(shots)

def check_hazards():
    for base in (setup(),start_rgb()):
        for kind in ('obj_ufo','obj_hole'):
            for scroll in (0,247):
                solo=hazard(base,kind,False,scroll)
                shared=hazard(base,kind,True,scroll)
                assert np.array_equal(solo,shared),(kind,scroll)
    print('PASS W3, incoming U3 and D1 remain identical during a previous hit')

if __name__=='__main__':
    check_hazards()
    a,b=setup(),start_rgb()
    total=0
    for hit in (False,True):
        for wood,st,kind in [(0,0,'pl3'),(0,242,'pl3'),(66,0,'pl3'),(115,220,'pl3'),
                             (96,221,'pl3'),(74,241,'pl3'),(83,242,'pl3'),
                             (86,241,'pl4'),(86,242,'pl5')]:
            first,rows=replay(a,wood,st,kind,hit)
            second,rows2=replay(b,wood,st,kind,hit)
            assert np.array_equal(first,second),(wood,st,kind,hit)
            assert rows==rows2
            total+=rows
    assert total>0
    print('PASS W3, all 16 wing and 17 fall poses, GRB/RGB, wood, ring wrap, shared rows',total)
