"""Cold boot, input, audio, pause, failure and retry on the real VM2 core."""
from pathlib import Path
import sys
from play import Machine,s,signed
from PIL import Image
import numpy as np
from visual import errors

def check_score_font(m):
    # One packed plane. Compare the ten digit glyphs after cold boot.
    rows=np.array(m.mem('digit0',50),dtype='<u2').view('u1').reshape(10,10)
    assert len(set(map(bytes,rows)))==10
    for i,glyph in enumerate(rows):
        assert glyph.all() and not (glyph&0x81).any(),i
        # A doubled stroke makes a solid 2x2 block. Vertical stems may repeat.
        common=glyph[1:]&glyph[:-1]
        assert not (common&(common>>1)).any(),i
    print('PASS score font: ten distinct 8x10 digits, single-pixel strokes')

def shot(m,name):
    f='build/'+name+'.rgb'
    m.cmd('s '+f)
    m.mem('state')
    a=Image.frombytes('RGB',(640,288),Path(f).read_bytes(),'raw','BGRX')
    a.resize((640,576),Image.Resampling.NEAREST).save('dist/'+name+'.png')
    return a
def start():
    m=Machine('dist/DOODLE.uknc')
    m.run(3,['enter']);m.run(1)
    for i in range(70):
        if m.mem('state')==2:return m
        m.run()
    raise AssertionError('no game')
def test():
    rom=Path(sys.argv[1] if len(sys.argv)>1 else '../ukncbtl/emulator/res/uknc_rom_orig.bin').read_bytes()
    assert len(rom) in (32256,32768)
    Path('build/rom.bin').write_bytes(rom.ljust(32768,b'\0'))
    # Same key-down and release events as UKNCBTL /boot1.
    m=Machine('build/rom.bin','dist/DOODLE.DSK')
    m.run(56)
    m.cmd('k 030 1 f 4 k 030 0 f 6 k 0153 1 f 4 k 0153 0')
    # Save the menu after the same idle time as the previous build.
    # The bonus generator uses the 50 Hz counter at the first keypress.
    m.run(90)
    for _ in range(280):
        if m.mem(0o272)==s['head'] and m.mem('state')==1:break
        m.run()
    assert m.mem('state')==1 and m.mem(0o272)==s['head']
    m.run(48)
    m.cmd('d dist/DOODLE.uknc d build/first.uknc')
    check_score_font(m)
    menu=shot(m,'Menu')
    m.close()
    assert Path('dist/DOODLE.uknc').stat().st_size==229888
    m=Machine('dist/DOODLE.uknc')
    assert m.mem('state')==1
    m.cmd('s build/loaded.rgb')
    m.key('down')
    assert m.mem('selected')==1
    assert Path('build/loaded.rgb').read_bytes()==Path('build/Menu.rgb').read_bytes()
    m.key('enter')
    assert m.mem('silent')==1
    m.key('U')
    assert not m.mem('selected')
    m.run(3,['enter']);m.run(50)
    assert m.mem('state')==2
    m.cmd('a build/mute.raw')
    m.close()
    assert not any(Path('build/mute.raw').read_bytes())
    print('PASS disk, snapshot, arrow navigation and mute')
    m=start()
    m.run(11)
    assert 160<=m.mem('py')<=178
    m.run(5,['U','R'])
    assert m.mem('sx')>160 and m.mem('cool')>0
    field=shot(m,'Play')
    assert len(field.getcolors())>=9
    m.run(4)
    assert m.mem('vx')==0
    m.key('esc')
    assert m.mem('state')==3
    frame=m.mem('frames')
    m.run(27)
    assert frame==m.mem('frames')
    m.key('enter')
    assert m.mem('state')==2
    m.run(4)
    assert frame<m.mem('frames')
    m.key('P')
    assert m.mem('state')==3
    m.key('esc');m.run(24)
    assert m.mem('state')==1
    m.cmd('a build/sound.raw')
    m.close()
    pcm=np.fromfile('build/sound.raw','u1')
    assert len(set(pcm))==2 and np.count_nonzero(np.diff(pcm))>100
    print('PASS jump, shoot+right, braking, pause, resume, return, one-bit audio')
    m=start()
    m.run(4)
    m.run(4,['A','space'])
    assert m.mem('cool')>0 and m.mem('sx')<160
    m.run(4,['D'])
    assert m.mem('vx')==12
    m.run(3)
    x=m.mem('sx')
    # Release the tap before taking the rightward run into the beam.
    m.run(1,['L']);m.run(1)
    assert x-7<=m.mem('sx')<x
    m.run(22,['R'])
    assert m.mem('state') in (4,5) and 210<=m.mem('sx')<=230  # UFO beam
    m.close()
    m=start()
    m.run(22,['R'])
    assert m.mem('state')==2 and 64<=m.mem('sx')<145
    m.close()
    print('PASS A+D, simultaneous fire, taps, UFO beam, horizontal wrap')
    m=start()
    m.run(11);m.run(15,['R']);m.run(102)
    assert m.mem('state')==5
    score=m.mem('score')
    assert score>0 and score==m.mem('best')
    shot(m,'Result')
    m.key('enter');m.run(40)
    assert m.mem('state')==2 and m.mem('best')==score
    m.close()
    print('PASS fall, high score, restart')
    m=start()
    m.run(18)
    # Aim for the centre of C2, keeping 47 emulator ticks in total.
    for _ in range(29):
        m.run(1,['L'] if m.mem('sx')>103 else [])
    assert 90<=m.mem('sx')<=102
    assert m.mem('score')>240
    assert 0<m.mem('scroll')<320
    assert m.mem('head')==0 and m.mem(0o272)==s['head']
    assert m.mem(s['head']+78)==s['hudtags']+6
    assert m.mem('link')&7==6
    m.cmd('d build/verify.uknc')
    m.close()
    assert errors('build/verify.uknc') is None
    print('PASS spring, display list, fixed score panel and VRAM')

    # Play the first two jumps with no memory edits. At the second apex
    # either stay above white or clear it and fall onto the cracked ledge.
    m=start()
    m.run(32)
    v,p=m.view()
    assert p[6][2]==s['pl2'] and v('py')<p[6][1] and signed(v('vy'))>0
    m.run()
    v,p=m.view()
    assert p[6][2]==0 and v('py')==p[6][1] and signed(v('vy'))==-12
    m.close()
    m=start()
    m.run(26)
    m.run(11,['R'])
    m.run()
    v,p=m.view()
    assert p[4][2]==s['pl3'] and v('py')<p[4][1] and signed(v('vy'))>0
    for image in ('pl4','pl5','pl5',None):
        m.run()
        v,p=m.view()
        assert p[4][2]==(s[image] if image else 0)
        assert v('py')>p[4][1] and signed(v('vy'))>0
    m.run(2)
    v,p=m.view()
    assert v('py')==p[1][1] and signed(v('vy'))==-12
    m.close()
    print('PASS first contact: white bounces once, cracked breaks and drops through')
if __name__=='__main__':test()
