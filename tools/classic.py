"""Compile the selected UKNC pixel art into resident tiles and CPU-side maps."""
from pathlib import Path
import struct
import numpy as np
from collections import defaultdict,deque

INK='WDYGKSCR.'
def load():
    frames={}
    path=Path(__file__).resolve().parents[1]/'resources'/'colour.txt'
    for block in path.read_text('utf8').strip().split('\n\n'):
        if block.startswith('#'):continue
        header,*rows=block.splitlines()
        name,kind,*args=header.split()
        assert name not in frames
        if kind=='=':
            target,x,y=args
            b,p,_,_=frames[target]
        else:
            x,y=args
            p=int(kind)
            assert p in (1,2,4)
            b=np.array([[INK.index(c) for c in r] for r in rows],'u1')
        frames[name]=(b,p,int(x),int(y))
    return frames

frames=load()
# D2 uses the left and right edges of the hole as its two reference points.
# The opening of L2 is separate from the beam so it can start anywhere.
for key,(b,p,x,y) in list(frames.items()):
    if key.startswith(('pull','suck')):
        pivot=32 if key.startswith('suck') else 0
        frames['left_'+key]=(b[:,::-1],4 if key in ('suck0','suck1') else 1,pivot-x-b.shape[1],y)

# Cache the stationary walls of the U3 beam with the hull. Only the
# 24-pixel wide rings need a save-under and restore on every frame.
beams=np.stack([frames['beam'+str(i)][0] for i in range(8)])
common=(beams==beams[0]).all(axis=0)
border=np.where(common,beams[0],8)
frames['lit_ufo']=(np.vstack([frames['obj_ufo'][0],border]),1,0,0)
# The fast U3 loop draws only the two non-empty cells on these rows.
lens=frames['lit_ufo'][0]
assert lens.shape==(34,40) and (lens[18:32].reshape(14,5,8)[:,[0,2,4]]==8).all()
for i,beam in enumerate(beams):
    moving=np.where(common,8,beam)
    assert (moving[:2]==8).all() and (moving[:, :8]==8).all() and (moving[:,32:]==8).all()
    frames['beam'+str(i)]=(moving[2:,8:32],1,8,18)
# The hero, shots and equipment keep fixed colours. W3, including its
# tumble, shares pen 5 with scenery. The PPU checks it on each row.
for key,(art,*_) in frames.items():
    if key.startswith(('wing','batfall')):
        # The PPU recolours only pen 5 using the two low bit planes.
        assert set(np.unique(art))=={0,2,4,5,6,7,8} and p==1
    enemy=key.startswith(('wing','beam','batfall')) or (key.startswith('eye') and key[3:].isdigit())
    if not enemy and key not in ('pl1','pl3','pl4','pl5','move2','move4','move6','lit_ufo','obj_ufo','obj_hole'):
        assert not (art==5).any(),key

def sprite(name):return frames[name][0]

def compact_hit():
    # Preserve the pivot and every wing/body pixel. X3 keeps the contact
    # burst, then short sparks close to the wings instead of long trails.
    core=sprite('batfall9')
    poses=((1,12,5),(1,16,5),(1,20,5),(0,12,8),(0,16,7),(0,20,6),
           (0,0,0),(0,4,20),(0,8,20),(3,8,16),(3,12,16),(3,8,16),
           (2,8,20),(2,4,20))
    for i,(turn,x0,y0) in enumerate(poses,3):
        name='batfall'+str(i)
        old,p,x,y=frames[name]
        img=np.rot90(core,turn)
        h,w=img.shape
        assert np.array_equal(old[y0:y0+h,x0:x0+w][img!=8],img[img!=8])
        xpad=x0%8
        a=np.full((h,xpad+w),8,'u1')
        a[:,xpad:]=img
        # The last spark moves away from the head, clear of the mask.
        if i<=5:
            dx=xpad+15+i-3
            dy=6-i
            assert (a[dy-1:dy+2,dx-1:dx+2]==8).all()
            a[dy-1:dy+2,dx]=a[dy,dx-1:dx+2]=4
            a[dy,dx]=2
        frames[name]=(a,p,x+x0-xpad,y+y0)
    # E2a tumbles with the same timing. The last three distant stars
    # and the detached speed lines are outside its actual silhouette.
    side=sprite('eyefall4')[9:29,10:34]
    for i,left in ((3,14),(4,10),(5,14)):
        name='eyefall'+str(i)
        old,p,x,y=frames[name]
        assert np.array_equal(old[9:29,left:left+24][side!=8],side[side!=8])
        pad=left%8
        a=np.full((20,24+pad),8,'u1')
        a[:,pad:]=side
        dx=pad+22
        dy=6-i
        assert (a[dy-1:dy+2,dx-1:dx+2]==8).all()
        a[dy-1:dy+2,dx]=a[dy,dx-1:dx+2]=4
        a[dy,dx]=2
        frames[name]=(a,p,x+left-pad,y+9)
    for i in range(6,17):
        name='eyefall'+str(i)
        old,p,x,y=frames[name]
        if i<=9:
            left,top=((20,6),(16,5),(20,4),(0,0))[i-6]
            img=sprite('eyefall9')
            assert np.array_equal(old[top:top+24,left:left+20],img)
            left-=left%8
            img=old[top:top+24,left:]
        else:
            top=20 if 12<=i<=14 else 18
            assert np.all(old[11:top]==8)
            left=8*(int(np.where(old[top:]!=8)[1].min())//8)
            img=old[top:,left:]
        frames[name]=(img,p,x+left,y+top)

compact_hit()


def words(*v):return struct.pack('<%dH'%len(v),*(x&65535 for x in v))

def atlas(base):
    # A pointer in CPU RAM represents eight adjacent pixels. The PPU fetches
    # one pointer per cell via VADR/V12, with no reads from its ROM window.
    index={}
    tiles=bytearray()
    headers=bytearray()
    descriptors={}
    shared={}
    maps=bytearray()
    direct=[]
    # Only these cells need both words permanently on the PPU. The
    # remaining colour words are copied once, then reused by the menu.
    resident=('wing','hat','ball','obj_hole','obj_ufo','lit_ufo','pl4','pl5')
    ordered=sorted(frames,key=lambda name:not name.startswith(resident))
    common=0
    for name in ordered:
        b,p,x,y=frames[name]
        key=(b.shape,b.tobytes(),p)
        if key in shared:
            descriptors[name]=shared[key]
            continue
        descriptors[name]=shared[key]=len(headers)
        w=(b.shape[1]+(8-8//p)+7)//8
        assert 1<=w<=6
        if name in ('pl1','move2','move4','move6','pl0','pl2','pl3','pl_spring','pl_trampoline','pl_hat','pl_jet',
                    'sp_press','sp_mid','sp_tall','sp_low','tr_lo','tr_mid','tr_hi','tr_top'):
            # These always move over bare paper. Each phase overwrites all
            # its cells, so the renderer can clear only the trailing edge.
            assert p==1 and b.shape[1]==w*8
            direct.append((len(headers)+4,b))
            headers.extend(words(len(b),w,0))
            continue
        headers.extend(words(len(b),w,512+len(maps)//2))
        for phase in range(p):
            x0=phase*(8//p)
            dst=np.full((len(b),w*8),8,'u1')
            dst[:,x0:x0+b.shape[1]]=b
            for row in dst.reshape(-1,8):
                idx=row.tobytes()
                if idx not in index:
                    alpha,red,green,blue=[sum(1<<j for j,v in enumerate(idx) if v&bit) for bit in (8,1,2,4)]
                    index[idx]=len(tiles)
                    tiles+=words(red+256*(255-alpha),green+256*blue)
                maps+=words(index[idx]//2)
        if name.startswith(resident):common=len(index)
    start=base+len(headers)
    ptr=np.frombuffer(maps,dtype='<u2')
    empty=ptr==index[bytes([8])*8]//2
    ptr+=start
    ptr[empty]=0
    grid=np.frombuffer(tiles,dtype='<u2').reshape(-1,2)
    lo,vhigh=grid.T
    tiles=bytearray(lo.tobytes()+vhigh[:common].tobytes())
    for offset,b in direct:
        # Taller direct sprites share the complete green base. An odd
        # address marks a narrow (16-pixel) attachment above the base.
        ptr=start+len(tiles)
        if len(b)>8:
            assert b.shape[1]==32 and (b[-8:]==sprite('pl0')).all()
            b=b[:-8]
            if (b[:,:8]==8).all() and (b[:,24:]==8).all():
                b=b[:,8:24]
                ptr+=1
        struct.pack_into('<h',headers,offset,-ptr)
        for row in b.reshape(-1,8):
            lo,mid,hi=(sum(1<<j for j,v in enumerate(row) if v&bit) for bit in (1,2,4))
            tiles+=words(lo,mid+256*hi)
    symbols={k:base+i for k,i in descriptors.items()}
    symbols.update(tiles=start,tilewords=len(index)*2,staticwords=common,highbase=2*len(index))
    symbols.update(obj_bug=symbols['wing0'],obj_blob=symbols['eye0'])
    return headers+tiles,bytes(maps),symbols,vhigh[common:].tobytes()

def tables(symbols):
    buf=bytearray()
    def seq(name,items,offsets=False):
        symbols[name]=symbols['animdata']+len(buf)
        for key in items:
            buf.extend(words(symbols[key],*frames[key][2:]) if offsets else words(symbols[key]))
    for tag,num in [('wing',16),('eye',64),('beam',8),('flip',16),
                    ('suck',25),('left_suck',25),('batfall',17),('eyefall',17)]:
        seq(tag+'seq',[tag+str(i) for i in range(num)],tag not in ('beam','eye','grab'))
    seq('grabseq',['grab'+str(i) for i in range(6,34)])
    for side in ('','left_'):
        seq(side+'pullseq',[side+'pull'+str(i) for i in (0,0,1,1,2,2,3,3)],True)
    # A two-blade propeller repeats after half a revolution. Alternate
    # the diagonal poses on successive sweeps to retain all six drawings.
    spin=(0,1,3,4,0,2,3,5)
    seq('hatseq',['hat'+str(spin[i%8]) for i in reversed(range(36))])
    seq('fireseq',['fire'+str(i%9) for i in reversed(range(50))])
    # Ignore the X3 stars and speed lines in the palette check.
    assert symbols['eyefallseq']==symbols['batfallseq']+6*17
    symbols['batink']=symbols['animdata']+len(buf)
    for i in range(17):
        pix=sprite('batfall'+str(i))
        rows=np.where(pix==5)[0]
        buf.extend((int(rows.min()),int(rows.max()-rows.min()+1)))
    return buf

def pack_maps(data,tiles):
    # Expand from the top down after the PPU has been installed. The input
    # occupies the low end of the destination. Never overwrite unread input.
    assert len(data)%2==0 and 1024+len(data)<=65536
    items=struct.unpack('<%dH'%(len(data)//2),data)[::-1]
    # A greedy long match can hide two cheaper short references. Collect
    # candidates first, then choose a minimum word count from each suffix.
    # A new cell is often next to another new cell or transparency.
    # Encode two such pointers in one word, in reverse expansion order.
    def adjacent(a,b):
        ptr=a or b
        if ptr&1 or not tiles<=ptr<tiles+8192:return 0
        k=(ptr-tiles)//2
        if a==0:return 0x7000+k
        if b==0:return 0x6000+k
        if a-b==2:return 0x5000+k
        return 0
    # Screen records often start with 80xx..87xx. The range 4800..4fff
    # sits above every cell pointer, so reserve it for these literals.
    def escaped(v):
        return 0x4800<=v<0xf800 and not 0x8000<=v<0x8800
    near=defaultdict(lambda:deque(maxlen=512))
    matches=[]
    for pos in range(len(items)):
        best=short=(0,0)
        key=items[pos:pos+2]
        for prev in reversed(near[key]):
            limit=min(len(items)-pos,2047)
            n=2
            while n<limit and items[prev+n]==items[pos+n]:n+=1
            if n>best[0]:best=n,pos-prev
            if pos-prev<=4096 and n>short[0]:short=n,pos-prev
            if n>=256:break
        matches.append((short,best))
        near[key].append(pos)
    cost=[0]*(len(items)+1)
    step=[None]*len(items)
    for pos in range(len(items)-1,-1,-1):
        choice=(1+escaped(items[pos])+cost[pos+1],-1,0)
        if pos+1<len(items):
            pair=adjacent(items[pos],items[pos+1])
            if pair:choice=min(choice,(1+cost[pos+2],-2,-pair))
        (small,nearby),(large,distance)=matches[pos]
        for n in range(2,min(small,8)+1):
            choice=min(choice,(1+cost[pos+n],-n,nearby))
        for n in range(max(3,min(small,8)+1),large+1):
            choice=min(choice,(2+cost[pos+n],-n,distance))
        cost[pos],neg,delta=choice
        step[pos]=-neg,delta
    tokens=[]
    pos=0
    while pos<len(items):
        length,distance=step[pos]
        if length==1:
            value=items[pos]
            if escaped(value):tokens.append(0xf000)
            tokens.append(value-0x3800 if 0x8000<=value<0x8800 else value)
        elif distance<0:tokens.append(-distance)
        elif length<=8 and distance<=4096:
            tokens.append(0x8000|((length-2)<<12)|(distance-1))
        else:
            tokens.extend((0xf000|length,distance))
        pos+=length
    assert len(tokens)==cost[0]
    decoded=[]
    i=0
    while i<len(tokens):
        v=tokens[i];i+=1
        if v<0x4800 or v>=0xf800:decoded.append(v)
        elif v<0x5000:decoded.append(v+0x3800)
        elif v<0x8000:
            ptr=tiles+2*(v&4095)
            decoded.extend(((ptr,ptr-2),(ptr,0),(0,ptr))[(v>>12)-5])
        elif v==0xf000:
            decoded.append(tokens[i]);i+=1
        else:
            d=(v&4095)+1
            n=(v>>12)-6
            if v>0xf000:
                d=tokens[i];i+=1
                n=v&4095
            for _ in range(n):decoded.append(decoded[-d])
        assert len(items)-len(decoded)>=len(tokens)-i
    assert tuple(decoded)==items
    return words(*reversed(tokens))
