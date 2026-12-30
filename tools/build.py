"""Assemble the CPU worker, PPU and both launchers from a single layout."""
from pathlib import Path
import json, struct
from vm2 import asm
from sav import make_sav
from sky import templates
from classic import atlas,tables,pack_maps,words
from assets import pack,pages,star_map
from horizon import program, BAR, LIST, RETURN
from title import animation_data, VERSION, BUILD
print(f'UKNC {VERSION}-{BUILD}')
out=Path('dist')
out.mkdir(exist_ok=True)
Path('build').mkdir(exist_ok=True)
start=1024
src='src/game.s'
sound,offsets=pack()
table,streams=pages()
offsets['runtable']=len(sound)
sound+=table

# A cell has *two* four-byte forms. Only one ships in the file. On startup
# the PPU builds the CPU's mask/planes 1+2 copy in space vacated by screens.
def layout(local):
    pixels,maps,defs,spill=atlas(local)
    defs['animdata']=local+len(pixels)
    pixels+=tables(defs)
    defs.update({n:v+local+len(pixels) for n,v in offsets.items()})
    data=pixels+sound
    defs['spillbase']=local+len(data)
    data+=spill
    extra=bytearray(maps)
    pos=1024+len(maps)
    cpu,_=asm('src/cpu.s',pos,dict(remote=0,buffa=0,buffb=0,**templates(0)[1]))
    defs['worker']=pos
    defs['mcmd']=704//2
    defs['kick']=736//2
    trail,tracks=templates(pos+len(cpu))
    stars,planets=star_map()
    defs['skyart']=(pos+len(cpu)+len(trail))//2
    defs['orbitart']=defs['skyart']+len(stars)//2
    trail+=stars+planets
    area=pos+len(cpu)+len(trail)
    defs['cpuatlas']=area//2
    a=area+defs['tilewords']*2
    b=a+1900
    cpu,ct=asm('src/cpu.s',pos,dict(remote=area-2*defs['tiles'],buffa=a,buffb=b,**tracks))
    assert pos+len(cpu)+len(trail)==area and ct['cmd']==2*defs['mcmd']
    assert (ct['skypos'],ct['skyframe'],ct['job'])==(752,754,756)
    defs.update(buffa=a//2,buffb=b//2,cpuspare=0)
    extra+=cpu+trail
    # Plane 0 holds row tags here. The other two planes can contain data.
    # Split the splash only between complete stream records. 8000 has
    # zero run length and denotes a continuation in the low planes.
    card=streams['endcard']
    assert len(card)<=5120
    title=streams['splash']
    off=0
    while off<7160:
        token=struct.unpack_from('<H',title,off)[0]
        off+=4 if token&0x8000 else 2
    assert off+4<=7168
    defs.update(endcard=0xb200,splash=0xf200,cardfrom=512+len(extra)//2,cardwords=len(card)//2)
    extra+=card
    defs.update(titlefrom=512+len(extra)//2,titlewords=off//2+2)
    continuation=512+(len(extra)+off+4)//2
    tail=max(continuation,(b+1900)//2)
    extra+=title[:off]+words(0x8000,tail)
    extra+=bytes(2*(tail-continuation))
    defs['cpuspare']=2*tail-(b+1900)
    defs['tail']=tail
    assert defs['cpuspare']>=0 and 1024+len(extra)<=57344, (a,b,defs['cpuspare'])
    extra+=title[off:]
    for n in ('paper','hud','stopbar'):
        defs[n]=512+len(extra)//2
        extra+=streams[n]
    for mode,rgb in (('bandgrb',False),('bandrgb',True)):
        defs[mode]=512+len(extra)//2
        extra+=program(rgb)
    return defs,data,extra

defs,_,_=layout(start)
defs.update(mapend=0,streamend=0,introdata=0,introwords=0)
code,_=asm(src,start,defs)
defs,data,extra=layout(start+len(code))
art=animation_data()
defs.update(introdata=512+len(extra)//2,introwords=0,mapend=0,streamend=0)
_,symbol=asm(src,start,defs)
title='src/title.s'
base=symbol['savea']
menu,pre=asm(title,base,{**symbol,**dict.fromkeys(art,0)})
p=base+len(menu)
for key,block in art.items():
    symbol[key]=p
    p+=len(block)
assert p<=pre['blank'],p
assert pre['blank']+320<=pre['portrait']
menu,menu_symbols=asm(title,base,symbol)
menu+=b''.join(art.values())
assert len(menu)%2==0 and base+len(menu)==p
assert menu_symbols['portrait']-24*20>=menu_symbols['blank']
assert menu_symbols['portrait']+(46+24)*20<=32768
extra+=menu
defs['introwords']=len(menu)//2
print('Menu',len(menu),'CPU total',len(extra),'spare',64512-len(extra),'below I/O',defs['cpuspare'])
compressed=pack_maps(extra,defs['tiles'])
defs.update(mapend=512+len(extra)//2,streamend=512+len(compressed)//2)
code,symbol=asm(src,start,defs)
symbol={**menu_symbols,**symbol}
raw=code+data
print('Code',len(code),'PPU end',len(raw)+start,'limit',symbol['savea'],'CPU tables',len(extra),'packed',len(compressed))
print('Resident end',symbol['spillbase'],'atlas',symbol['tilewords'],symbol['staticwords'])
assert symbol['spillbase']<=symbol['rawsplit'] and start+len(raw)<=0o74000
# The two wood poses occupy consecutive CPU maps and share the released
# high-plane staging area. The draw queue reuses the loader dictionary.
h,w,p=struct.unpack_from('<HHH',raw,symbol['pl4']-start)
j,k,q=struct.unpack_from('<HHH',raw,symbol['pl5']-start)
assert (h,w,j,k,q-p)==(12,4,14,4,48)
assert symbol['rawsplit']+4*(h*w+j*k)==symbol['savea']
assert symbol['glinta']==symbol['tagb']+320*8 and symbol['glintb']==symbol['glinta']+512 and symbol['glintb']+512==65536
assert symbol['bar']==BAR and symbol['hudtags']==LIST and symbol['head']+152==RETURN
assert symbol['link']+10<=symbol['queue'] and symbol['queue']+15*6<=672
assert symbol['savea']+1668<=symbol['saveb'] and symbol['saveb']+1668<=symbol['rawhole']
for key,lo,hi in [('obj_hole','rawhole','rawlens'),('lit_ufo','rawlens','rowaddr')]:
    height,width=struct.unpack_from('<HH',raw,symbol[key]-start)
    assert 4*height*width==symbol[hi]-symbol[lo]
assert symbol['rowaddr']+2*320==32768
body,labels=make_sav(start,raw,compressed,symbol['worker'])
assert labels['holdtag']==symbol['link']+2 and labels['holdtag']%8==0
Path('build/symbols.json').write_text(json.dumps(symbol,indent=2))
Path('build/game.bin').write_bytes(raw)
Path('build/tables.bin').write_bytes(extra)
count=(len(body)+511)//512
assert count<=105
defs=dict(stub=labels['stub'],stubwords=labels['stubwords'],payload=count*256,worker=symbol['worker'])
boot,s=asm('src/boot.s',0,defs)
assert len(boot)<=448
Path('build/boot.json').write_text(json.dumps(s,indent=2))
(out/'DOODLE.DSK').write_bytes((boot.ljust(512,b'\0')+body).ljust(819200,b'\0'))
