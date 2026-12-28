"""Recompose visible tiles in the active display independently, without
touching emulated RAM. Restore the saved pixel stack on a private copy."""
import numpy as np
from pathlib import Path
import json
s=json.loads(Path("build/symbols.json").read_text())
def errors(name):
    planes=np.frombuffer(Path(name).read_bytes(),dtype=np.uint8,offset=33280).reshape(3,65536).copy()
    pp=planes[0].view('<u2')
    link=int(pp[211])
    if link not in range(0xb200,0xbc00) and link not in range(0xf200,0xfc00):return None
    bank='b' if link>=0xf200 else 'a'
    base=s['page'+bank]
    start=(link-s['tag'+bank]-2)//8
    stack=s['save'+bank]//2
    end=int(pp[stack])//2
    for i in range(end-3,stack,-3):
        q,p,k=map(int,pp[i:i+3])
        planes[:,q]=[p&255,k&255,k>>8]
    screen=planes[:,base:base+12800].reshape(3,320,40)
    expected=np.zeros_like(screen)

    cache=s['cache'+bank]//2
    tiles=[]
    for im,loc in pp[cache:cache+30].reshape(-1,2):
        if not im:continue
        row,col=divmod(int(loc)-base,40)
        h,w=map(int,pp[im//2:im//2+2])
        pixels=pp[im//2+2:im//2+2+h*w*3].reshape(h,w,3)
        mask=pixels[:,:,0].astype('u1')
        pic=np.array([pixels[:,:,1],pixels[:,:,2]&255,pixels[:,:,2]>>8],'u1')
        rr=np.arange(row,row+h)%320
        dst=expected[:,rr,col:col+w]
        expected[:,rr,col:col+w]=(dst&~mask)|pic
        tiles.append((row,col,h,w,int(im)))
    diff=(screen!=expected).any(axis=0)
    diff[:,:8]=False
    diff[:,32:]=False
    diff[(np.arange(320)-start)%320>=268]=False
    ys,xs=np.where(diff)
    if len(ys):
        return bank,start,len(ys),(int(min(ys)),int(max(ys)),int(min(xs)),int(max(xs))),tiles
if __name__=='__main__':
    from play import Machine
    m=Machine()
    n=checked=0
    seq=json.loads(Path('build/inputs.json').read_text())
    for i,keys in enumerate(seq):
        m.run(1,keys)
        m.cmd('d build/debug.uknc')
        if m.mem('state')!=2:continue
        checked+=1
        dif=errors('build/debug.uknc')
        if dif:
            if n<12:print(i,dif[:4])
            if not n:print(dif[4])
            n+=1
    m.close()
    print(n,'bad /',checked,'active frames')
    assert checked>0 and n==0
