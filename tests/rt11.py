"""Cold boot of the RT-11 volume, and R DOODLE from the keyboard on a second volume."""
from pathlib import Path
import hashlib
import json
import struct
from play import Machine, s
from test import shot
from video_memory import check
from rt11_disk import entries

tmp=Path('build/rt')
sav=Path('dist/DOODLE.SAV').read_bytes()
disk=Path('dist/DOODLE-RT11.DSK')
def verify_file():
    cfg=json.loads((tmp/'sav.json').read_text())
    assert len(sav)%512==0 and struct.unpack_from('<HH',sav,0o40)==(512,512)
    high=struct.unpack_from('<H',sav,0o50)[0]
    assert len(sav)-512 <= high < len(sav)
    for n in range(128):
        assert bool(sav[0o360+n//8] & (0x80>>(n%8)))==(n<len(sav)//512)
    packed=sav[cfg['packed']*2:]
    lookup=struct.unpack_from('<192H',packed)
    p=384
    local=[]
    while True:
        t=packed[p];p+=1
        if t==255:break
        if t<192:local.append(lookup[t])
        elif t<208:
            n=t-191
            local.extend(struct.unpack_from('<%dH'%n,packed,p))
            p+=n*2
        else:
            if t==252:
                n,d=struct.unpack_from('<BH',packed,p)
                p+=3
            else:
                assert t<252
                n=2+(t-208)//4
                d=1+(t&3)*256+packed[p];p+=1
            assert 0<d<=len(local)
            for _ in range(n):local.append(local[-d])
    assert struct.pack('<%dH'%len(local),*local)==(tmp/'ppu.bin').read_bytes()
    contents={name:data for name,_,data,_ in entries(disk.read_bytes())}
    assert contents['DOODLE.SAV']==sav
    assert b'R DOODLE\r\n' in contents['STARTS.COM'] and 'RT11SJ.SYS' in contents
    print('PASS SAV header, bitmap, packing, catalog and exact RT-11 file bytes')

def until(m,mode,n):
    for _ in range(n):
        if m.mem(0o272)==s['head'] and m.mem('state')==mode:
            return
        m.run()
    raise AssertionError(('timeout',mode,m.mem('state'),m.mem(0o272)))

def test_run(path,auto):
    m=Machine('build/rom.bin',str(path))
    try:
        m.run(56)
        m.cmd('k 030 1 f 4 k 030 0 f 6 k 0153 1 f 4 k 0153 0')
        if auto:
            m.run(220)
            shot(m,'RT11-boot')
        else:
            m.run(460)
            assert m.mem(0o272)!=s['head']
            # UKNC keyboard matrix in LAT mode.
            for code in (0o74,0o113,0o57,0o75,0o75,0o57,0o56,0o33):
                m.cmd(f'k {code} 1 f 3 k {code} 0 f 3')
            shot(m,'RT11-command')
            m.key('enter')
        until(m,1,280)
        m.run(5)
        m.cmd('d build/rt/check.uknc')
        assert m.mem('selected')==0
        ram=(tmp/'check.uknc').read_bytes()
        assert struct.unpack_from('<H',ram,374)[0]==0o1001
        check([ram[33280+i*65536:33280+(i+1)*65536] for i in range(3)])
        shot(m,'RT11-menu')
        m.key('U')
        assert m.mem('selected')==2
        m.key('R')
        assert m.mem('rgbmode')==1
        m.key('L')
        m.key('down')
        assert m.mem('rgbmode')==m.mem('selected')==0
        m.key('enter')
        until(m,2,80)
        m.run(10)
        m.run(5,['U','R'])
        assert m.mem('cool')>0 and m.mem('sx')>160
        m.run(6)
        assert m.mem('frames')>10
        shot(m,'RT11-game')
        m.key('esc')
        assert m.mem('state')==3
        f=m.mem('frames')
        m.run(6)
        assert m.mem('frames')==f
        m.key('enter')
        m.run(5)
        assert m.mem('state')==2 and m.mem('frames')>f
        m.cmd('a build/rt/sound.raw')
        m.key('esc')
        m.key('esc')
        until(m,1,70)
        assert len(set((tmp/'sound.raw').read_bytes()))==2
        print('PASS',path,'menu + 640 scanline tags, color switch, shoot+right, pause, resume, sound, return')
    finally:
        m.close()

verify_file()
test_run(tmp/'prompt.dsk',False)
test_run(disk,True)
print('SAV',hashlib.sha256(sav).hexdigest())
print('DSK',hashlib.sha256(disk.read_bytes()).hexdigest())
