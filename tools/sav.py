"""Build the standalone RT-11 memory image. CPU page data precedes the packed PPU."""
from collections import defaultdict,deque,Counter
from pathlib import Path
import struct
import json
from vm2 import asm


def pack_ppu(raw):
    # Frequent words occupy one byte. Runs of literals and two lengths
    # of back references are chosen for minimum size, from the end.
    top=192
    data=struct.unpack('<%dH'%(len(raw)//2),raw)
    n=len(data)
    prev=defaultdict(lambda:deque(maxlen=32))
    matches=[]
    for i in range(n):
        best=near=0
        pairs=[]
        for j in reversed(prev[data[i:i+2]]):
            l=2
            while l<255 and i+l<n and data[j+l]==data[i+l]:l+=1
            if l<=best:continue
            pairs.append((i-j,l))
            best=l
            if best>128:break
        matches.append(pairs)
        prev[data[i:i+2]].append(i)
    order=Counter(data).most_common(top)
    for k in range(2):
        lookup={v:j for j,(v,_) in enumerate(order)}
        cost=[0]*(n+1)
        token=[None]*n
        for i in reversed(range(n)):
            price=min((1+2*l+cost[i+l],l,-1) for l in range(1,min(16,n-i)+1))
            if data[i] in lookup:price=min(price,(1+cost[i+1],1,0))
            for d,lim in matches[i]:
                for l in range(2,lim+1):
                    amt=2 if d<=1024 and l<=12 else 4
                    price=min(price,(amt+cost[i+l],l,d))
            cost[i],l,d=price
            token[i]=(l,d)
        res=bytearray(struct.pack('<%dH'%top,*[v for v,_ in order]))
        lits=Counter()
        i=0
        while i<n:
            length,dist=token[i]
            if dist<=0:lits.update(data[i:i+length])
            if dist==0:res.append(lookup[data[i]])
            elif dist<0:
                res.append(top+length-1)
                res.extend(raw[i*2:(i+length)*2])
            elif dist<=1024 and length<=12:
                res.extend([top+16+4*(length-2)+(dist-1)//256,(dist-1)%256])
            else:res.extend([252,length,dist&255,dist>>8])
            i+=length
        res.append(255)
        order=lits.most_common(top)
    return res+bytes(len(res)%2)


def make_sav(start,raw,compressed,worker):
    # CPU tables are packed backwards; the PPU program is packed forwards.
    packed=pack_ppu(raw)
    defs=dict(worker=worker,start=start,packed=(1024+len(compressed))//2,stubwords=0)
    loader,labels=asm('src/rt11.s',512,defs)
    defs['stubwords']=(512+len(loader)-labels['stub'])//2
    loader,labels=asm('src/rt11.s',512,defs)
    assert 0<len(loader)<=512 and 0o74000+defs['stubwords']*2<0o100000
    body=loader.ljust(512,b'\0')+compressed+packed
    size=512+len(body)
    blocks=(size+511)//512
    print('Packed PPU',len(packed),'blocks',blocks)
    assert blocks<=96
    header=bytearray(512)
    # RT-11 conventional block zero. PC, SP, JSW, USR swap, last occupied word.
    struct.pack_into('<5H',header,0o40,labels['saventry'],0o1000,0,0o1000,size-2)
    for n in range(blocks):
        header[0o360+n//8]|=0x80>>(n%8)
    sav=(header+body).ljust(blocks*512,b'\0')
    Path('dist/DOODLE.SAV').write_bytes(sav)
    Path('build/rt').mkdir(exist_ok=True)
    Path('build/rt/ppu.bin').write_bytes(raw)
    Path('build/rt/sav.json').write_text(json.dumps(labels,indent=2))
    print('RT-11: PPU %d -> %d, loader %d, %d blocks, %d bytes'%(len(raw),len(packed),len(loader),blocks,len(sav)))
    return body,labels
