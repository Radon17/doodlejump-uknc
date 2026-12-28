"""Boot unmodified disks using variants of the PPU read path in UKNCBTL."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import struct
import subprocess as sp
from PIL import Image

parser=argparse.ArgumentParser()
parser.add_argument('--rt11', action='store_true',help='Test the RT-11SJ volume separately')
rt11=parser.parse_args().rt11
filename='dist/DOODLE-RT11.DSK' if rt11 else 'dist/DOODLE.DSK'
out=Path('build/rt/photo-check' if rt11 else 'build/photo-check')
out.mkdir(parents=True,exist_ok=True)
modes={0:'normal',1:'rom',2:'a12',4:'seeds',5:'rom-seeds',6:'combined'}
def run(root, label, mode):
    disk=root/filename
    symbols=json.loads((root/'build/symbols.json').read_text())
    prefix=out/(label+'-'+modes[mode])
    snap=prefix.with_suffix('.uknc')
    raw=prefix.with_suffix('.raw')
    play=out/(prefix.name+'-game.raw')
    delay=560 if rt11 else 220
    commands=(f'f 56 k 030 1 f 4 k 030 0 f 6 k 0153 1 f 4 k 0153 0 f {delay} '
              f's {raw} d {snap} r 0 {symbols["state"]} 1 '
              f'k 0153 1 f 3 k 0153 0 f 50 r 0 {symbols["state"]} 1 '
              f'r 0 {symbols["frames"]} 1 s {play}\n')
    p=sp.run(['build/faults.exe',disk,'build/rom.bin'],input=commands,
             env={**os.environ,'UKNC_READ_TEST':str(mode)},capture_output=True,
             text=True,timeout=20,check=True,creationflags=getattr(sp,'CREATE_NO_WINDOW',0))
    menu,game,frames=map(int,p.stdout.split())
    assert menu==1 and game==2 and frames>0, (prefix,p.stdout,p.stderr)
    stats=dict((k,int(v)) for k,v in re.findall(r'(\w+)=(\d+)',p.stderr))
    assert stats['mode']==mode
    if mode==6:
        # Count accesses only up to the menu, before the first Enter in it.
        pre=sp.run(['build/faults.exe',disk,'build/rom.bin'],input=commands.split(' s ')[0]+'\n',
                   env={**os.environ,'UKNC_READ_TEST':str(mode)},capture_output=True,
                   text=True,timeout=20,check=True,creationflags=getattr(sp,'CREATE_NO_WINDOW',0))
        stats.update(('menu_'+k,int(v)) for k,v in re.findall(r'(\w+)=(\d+)',pre.stderr))
        assert stats['menu_words']==(5 if label=='old' else 0), stats
    data=snap.read_bytes()
    assert struct.unpack_from('<H',data,33280+0o272)[0]==symbols['head']
    visible=b''.join(data[33280+i*65536+32768:33280+i*65536+32768+11520] for i in range(3))
    for image in (raw,play):
        im=Image.frombytes('RGB',(640,288),image.read_bytes(),'raw','BGRX')
        im.resize((640,576),Image.Resampling.NEAREST).save(image.with_suffix('.png'))
    return visible,raw.read_bytes(),play.read_bytes(),stats

results={}
volumes=[('rt11',Path('.'))] if rt11 else [('old',Path('build/before-hw')),('new',Path('.'))]
for label,root in volumes:
    digest=hashlib.sha256((root/filename).read_bytes()).hexdigest()
    results[label]={'sha256':digest}
    for mode,name in modes.items():
        mem,screen,game,stats=run(root,label,mode)
        if not mode:
            reference,frame,field=mem,screen,game
        delta=[sum(x!=y for x,y in zip(mem[k:k+11520],reference[k:k+11520]))
               for k in range(0,34560,11520)]
        stats['wrong_menu_bytes']=delta
        results[label][name]=stats
        print(label,name,stats,flush=True)
        if label!='old':
            assert screen==frame and game==field and mem==reference
            assert stats['reads']==stats['words']==0
        elif mode:
            if mode & 4: assert stats['words']>=5 and delta[1]>0 and delta[2]>0
            else: assert delta[1:]==[0,0]
            if mode & 3: assert delta[0]>0
        else:
            assert stats['reads']>0
(out/'results.json').write_text(json.dumps(results,indent=2))
