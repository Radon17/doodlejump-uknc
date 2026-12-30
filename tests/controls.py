"""Exercise the D02 key editor with UKNC scan codes, without modifying RAM."""
from pathlib import Path
import numpy as np
from PIL import Image
from play import Machine, buttons
from video_memory import background
from keymap import defaults, guide, names, prompts
from assets import colors

UST, K1, K2, AR2, VK = 0o152, 0o10, 0o11, 6, 0o153
LEFT, RIGHT, UP, SPACE = 0o116, 0o133, 0o154, 0o113
# Front-row keys Ф, В and the upper arrow, plus П for pause.
layout = [0o47, 0o71, UP, 0o53]


def press(m, code):
    m.cmd(f'k {code} 1 f 3 k {code} 0 f 4')
    assert m.mem('state') == 1, code


def check_guide(m, heading, rows, cursor=None):
    """Check all four key names, captions and the cursor on both pages."""
    want = background().copy()
    guide(want, heading, rows)
    if cursor is not None:
        for i, width in enumerate((1,2,3,4,3,2,1)):
            want[245+9*cursor+i,74:74+width] = 7
    want = np.array(colors, np.uint8)[want[233:280,72:248]]
    pages = set()
    for _ in range(4):
        m.run()
        m.cmd('s build/key-guide.rgb')
        pages.add(m.mem('shown') % 2)
        pic = Image.frombytes('RGB', (640,288), Path('build/key-guide.rgb').read_bytes(), 'raw','BGRX')
        got = np.asarray(pic)[233:280,144:496:2]
        assert np.array_equal(got, want), (heading, rows, np.argwhere(got!=want)[0])
    assert len(pages)==2


def editor(m):
    check_guide(m, 0, defaults)
    press(m, UST)
    check_guide(m, 1, [prompts[0]], 0)
    press(m, VK)
    check_guide(m, 1, [prompts[2]], 0)
    press(m, RIGHT)
    for code in (RIGHT, SPACE):
        press(m, code)
        assert m.mem('editing') == 4
        check_guide(m, 1, ['→',prompts[1]], 1)
    press(m, AR2)
    assert m.mem('bindings',4)==[0]*4
    check_guide(m, 0, defaults)
    press(m, K1)
    chosen = []
    for i,code in enumerate(layout):
        press(m, code)
        chosen.append(names[code])
        if i<3:
            check_guide(m, 1, chosen+[prompts[0]], i+1)
    check_guide(m, 2, chosen)
    assert not m.mem('bindings')
    press(m, VK)
    assert m.mem('bindings',4)==layout
    check_guide(m, 0, chosen)
    press(m, UST)
    for code in [LEFT, RIGHT, UP, 0o30]:
        press(m, code)
    assert m.mem('editing')==10
    press(m, AR2)
    assert m.mem('bindings',4)==layout
    check_guide(m, 0, chosen)
    print('PASS assignment, warnings, both pages, confirmation and cancellation')


def play(m):
    buttons.update(zip(('goL','goR','fire','pause'),layout))
    m.key('enter')
    for _ in range(80):
        m.run()
        if m.mem('state')==2:break
    assert m.mem('state')==2
    m.run(4,['R','space'])
    assert m.mem('sx')==160 and not m.mem('held') and not m.mem('cool')
    m.run(5,['goR','fire'])
    assert m.mem('sx')>160 and m.mem('held') and m.mem('cool')
    m.run(5,['goL','fire'])
    assert m.mem('left') and not m.mem('right') and m.mem('held')
    m.run(5)
    assert not any(m.mem(n) for n in ('left','right','held','vx'))
    m.key('pause')
    assert m.mem('state')==3
    m.key('pause')
    assert m.mem('state')==2
    m.key('esc')
    assert m.mem('state')==3
    m.key('esc')
    m.run(42)
    assert m.mem('state')==1 and m.mem('bindings',4)==layout
    check_guide(m,0,[names[c] for c in layout])
    press(m, UST)
    press(m, K2)
    assert not any(m.mem('bindings',4))
    check_guide(m,0,defaults)
    print('PASS custom move, fire, release, pause, return, defaults')


def key_names(m):
    for code, name in names.items():
        press(m,UST)
        press(m,code)
        assert m.mem('draft')==code
        check_guide(m,1,[name,prompts[0]],1)
        press(m,AR2)
    print('PASS',len(names),'assignable keys and glyphs')



def record():
    from colors import screen
    frames = []
    m = Machine('dist/DOODLE.uknc')
    try:
        # Keep the game running for the whole clip, including key releases.
        for code, count in [(None,30),(UST,26),(layout[0],23),(layout[1],23),
                            (layout[2],23),(layout[3],36),(VK,36)]:
            for i in range(count):
                if code and i in (0,3):
                    m.cmd(f'k {code} {int(i==0)}')
                m.run()
                assert m.mem('state')==1
                image = Image.fromarray(screen(m)).resize((640,576),Image.Resampling.NEAREST)
                frames.append(image)
                if i==12 and code==layout[1]:
                    image.save('dist/Controls.png')
        assert m.mem('bindings',4)==layout
    finally:
        m.close()
    frames[0].save('dist/Controls.gif',save_all=True,append_images=frames[1:],
                   duration=40,loop=0,disposal=1)
    with Image.open('dist/Controls.gif') as clip:
        step = 0
        for i in range(clip.n_frames):
            clip.seek(i)
            for _ in range(clip.info['duration']//40):
                assert clip.convert('RGB').tobytes() == frames[step].tobytes()
                step += 1
        assert step == len(frames)
    print('PASS',step,'frames of the live controls menu')


if __name__=='__main__':
    m = Machine('dist/DOODLE.uknc')
    try:
        editor(m)
        play(m)
        key_names(m)
    finally:
        m.close()
    record()
