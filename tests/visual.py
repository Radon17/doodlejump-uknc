"""Recompose visible tiles in the active display independently, without
touching emulated RAM. Restore the saved pixel stack on a private copy."""
import numpy as np
from pathlib import Path
import json
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from classic import sprite,frames
s=json.loads(Path("build/symbols.json").read_text())
def errors(name):
    planes=np.frombuffer(Path(name).read_bytes(),dtype=np.uint8,offset=33280).reshape(3,65536).copy()
    pp=planes[0].view('<u2')
    link=int(pp[211])
    if link not in range(0xb200,0xbc00) and link not in range(0xf200,0xfc00):return None
    bank='b' if link>=0xf200 else 'a'
    base=s['page'+bank]
    tags=s['tag'+bank]
    # Only the second nibble in the second word (colour 5) is variable.
    if pp[s['state']//2]==2:
        rows=pp[tags//2:tags//2+320*4].reshape(320,4)
        lo,hi=(0xae6f,0xcb01) if pp[s['rgbmode']//2] else (0xce6f,0xad01)
        from glints import rule_links
        rule_links(rows,bank)
        assert np.all(rows[:,0]==lo) and np.all((rows[:,1]&0xff0f)==hi),bank
    assert (link-tags)%8==6
    start=(link-tags-6)//8
    stack=s['save'+bank]//2
    end=int(pp[stack])//2
    assert end==0 or stack<end<=stack+834,(bank,stack,end)
    for i in range(end-2,stack,-2):
        p,q=map(int,pp[i:i+2])
        planes[0,q]=p&255
    shared=planes[1:,:32768].T.copy().reshape(-1).view('<u2')
    stack=s['buff'+bank]
    end=int(shared[stack])//2
    assert end==0 or stack<end<=stack+950,(bank,stack,end)
    for i in range(end-2,stack,-2):
        q,k=map(int,shared[i:i+2])
        planes[1:,q]=[k&255,k>>8]
    screen=planes[:,base:base+12800].reshape(3,320,40)
    expected=np.zeros_like(screen)

    cache=s['cache'+bank]//2
    tiles=[]
    for im,loc in pp[cache:cache+30].reshape(-1,2):
        if not im:continue
        row,col=divmod(int(loc)-base,40)
        h,w=map(int,pp[im//2:im//2+2])
        addr=int(pp[im//2+2])
        if addr>=32768:
            # Verify the direct PPU frames independently of their encoding.
            key=next(k for k in frames if im==s[k])
            art=sprite(key)
            mask=np.full((h,w),255,dtype='u1')
            pic=np.array([np.packbits((art>>i)&1,axis=1,bitorder='little') for i in range(3)])
        else:
            lo,hi=planes[1:,addr:addr+h*w].astype('<u2')
            ptr=(lo+(hi<<8))//2
            # The low word remains on the PPU. The mirrored mask and
            # high planes use four bytes per cell in the CPU dictionary.
            idx=np.where(ptr,ptr,s['tiles']//2).astype(int)-s['tiles']//2
            pixels=np.stack((pp[ptr],shared[s['cpuatlas']+2*idx+1]),axis=1)
            pixels[ptr==0]=0
            pixels=pixels.reshape(h,w,2)
            mask=(pixels[:,:,0]>>8).astype('u1')
            pic=np.array([pixels[:,:,0]&255,pixels[:,:,1]&255,pixels[:,:,1]>>8],'u1')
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
