from pathlib import Path
from vm2 import asm
from sav import make_sav
import json
out=Path('dist')
out.mkdir(exist_ok=True)
Path('build').mkdir(exist_ok=True)
start=1024
from assets import pack,pages
data,assets=pack()
table,streams=pages()
assets['runtable']=len(data)
data+=table
defs={**assets,**dict.fromkeys(streams,0)}
src='src/game.s'
code,labels=asm(src,start,defs)
local=len(code)+start
defs={n:v+local for n,v in assets.items()}
sz=len(code)+len(data)
symbol_limit=labels['savea']
assert sz+start<=symbol_limit,sz
assert labels['saveb']+1100<=31300
extra=b''
for n,page in streams.items():
    defs[n]=(512+sz+len(extra))//2
    extra+=page
code,symbol=asm(src,start,defs)
make_sav(src,start,defs,data,streams,symbol)
game=code+data+extra
assert len(game)%2==0 and len(game)<=53760
print(f'Code {len(code)}, assets {len(data)}, PPU end {sz+start}, disk payload {len(game)}')
Path('build/symbols.json').write_text(json.dumps(symbol,indent=2))
Path('build/game.bin').write_bytes(game)
count=(len(game)+511)//512
defs=dict(start=start,words=sz//2,stubwords=0,payload=count*256)
boot,s=asm('src/boot.s',0,defs)
defs['stubwords']=(len(boot)-s['stub'])//2
boot,s=asm('src/boot.s',0,defs)
assert len(boot)<=448
Path('build/boot.json').write_text(json.dumps(s,indent=2))
(out/'DOODLE.DSK').write_bytes((boot.ljust(512,b'\0')+game).ljust(819200,b'\0'))
