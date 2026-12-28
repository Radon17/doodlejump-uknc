"""Check propeller cap placement on the UKNCBTL display in both directions."""
from pathlib import Path
from struct import pack_into

import numpy as np
from PIL import Image
from play import Machine, s


def flight_fixture():
    m = Machine('dist/DOODLE.uknc')
    try:
        m.key('enter')
        for _ in range(90):
            m.run()
            if m.mem('state') == 2:
                break
        assert m.mem('state') == 2
        m.run(6)
        m.cmd('d build/hat_base.uknc')
    finally:
        m.close()
    # Give the hero the propeller in a scratch copy of RAM bank 0.
    ram = 512 + 32768
    fixture = bytearray(Path('build/hat_base.uknc').read_bytes())
    pack_into('<H', fixture, ram+s['flight'], 48)
    pack_into('<H', fixture, ram+s['jetmode'], 0)
    Path('build/hat_flight.uknc').write_bytes(fixture)


def check_frame(m, side):
    # The active page saves the hero and the cap last, 3 saved addresses per scanline.
    link = m.mem('link')
    bank = 'a' if link < s['tagb'] else 'b'
    addr = s['save'+bank]
    pixels = m.mem(addr, (m.mem(addr)-addr)//2)[1::3]
    scroll = (link-s['tag'+bank])//8
    height = m.mem('dr_rightodskok')

    def xy(address):
        y, x = divmod(address-s['page'+bank], 40)
        return x*8, 20+(y-scroll)%320

    assert len(pixels) >= (height+12)*3
    _, top = xy(pixels[-(height+12)*3])
    x, y = xy(pixels[-12*3])
    assert top-y == 7, (side, top, y)
    m.cmd('s build/hat.rgb')
    m.mem('frames')  # wait for the screen dump
    rgb = Image.frombytes('RGB', (640,288), Path('build/hat.rgb').read_bytes(), 'raw', 'BGRX')
    image = np.asarray(rgb)[:,::2]
    # The video driver draws horizontal phases 0, 2, 4 and 6.
    for phase in range(0,8,2):
        cap = image[y:y+14,x+phase:x+phase+16]
        if np.all(cap[7,3:7] == (255,0,0)) and np.all(cap[7,8:13] == (0,255,0)):
            break
    else:
        raise AssertionError('cap does not cover the crown')
    assert not cap[10].any()  # black brim
    assert np.all(cap[11,3:13] == (255,255,0))  # clear forehead
    eye = 4 if side == 'left' else 9
    assert not cap[12:14,[eye,eye+2]].any()
    assert np.all(cap[12:14,eye+1] == (255,255,0))
    blade = int(np.all(cap[2,1:5] == (255,255,0)))
    crop = image[y-2:y+height+9,x+phase-6:x+phase+22]
    Image.fromarray(crop).resize((280,10*len(crop)),0).save(f'build/hat_{side}_{blade}.png')
    return blade


def run():
    flight_fixture()
    for side, key in [('left','L'), ('right','R')]:
        m = Machine('build/hat_flight.uknc')
        try:
            m.run(4,[key])
            seen = set()
            for _ in range(12):
                m.run(1,[key])
                seen.add(check_frame(m, side))
            assert seen == {0,1}
        finally:
            m.close()
    print('Propeller cap OK in both directions and both rotor phases')


if __name__ == '__main__':
    run()
