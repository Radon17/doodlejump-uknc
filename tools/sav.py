"""Build the standalone RT-11 memory image. CPU page data precedes the packed PPU."""
from collections import defaultdict,deque
from pathlib import Path
import struct
import json
from vm2 import asm


def pack_ppu(raw):
    words=struct.unpack('<%dH'%(len(raw)//2),raw)
    recent=defaultdict(lambda:deque(maxlen=32))
    i=begin=0
    packed=[]
    def literals(stop):
        if stop>begin:
            packed.append(stop-begin)
            packed.extend(words[begin:stop])
    while i<len(words):
        length=1
        for prev in reversed(recent[words[i:i+3]]):
            n=0
            while i+n<len(words) and words[prev+n]==words[i+n]:
                n+=1
            if n>length and n>=3:
                length=n
                distance=(i-prev)*2
            if n>=256:
                break
        if length>1:
            literals(i)
            assert 0<distance<=32768
            packed.extend([65536-distance,length])
            begin=i+length
        for n in range(i,i+length):
            recent[words[n:n+3]].append(n)
        i+=length
    literals(i)
    packed.append(0)
    return struct.pack('<%dH'%len(packed),*packed)


def make_sav(src,start,defs,data,streams,original_symbols):
    # Relocate the CPU-side streams for the SAV only. No absolute disk sectors.
    addrs=dict(defs)
    tables=bytearray()
    for name,payload in streams.items():
        addrs[name]=(1024+len(tables))//2
        tables.extend(payload)
    code,symbols=asm(src,start,addrs)
    assert all(symbols[name]==v for name,v in original_symbols.items() if name not in streams)
    raw=code+data
    assert start+len(raw)<=symbols['savea']<32768
    packed=pack_ppu(raw)
    defs=dict(start=start,packed=(1024+len(tables))//2,stubwords=0)
    loader,labels=asm('src/rt11.s',512,defs)
    defs['stubwords']=(512+len(loader)-labels['stub'])//2
    loader,labels=asm('src/rt11.s',512,defs)
    assert 0<len(loader)<448 and 0o74000+defs['stubwords']*2<0o100000
    body=loader.ljust(512,b'\0')+tables+packed
    size=512+len(body)
    blocks=(size+511)//512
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
