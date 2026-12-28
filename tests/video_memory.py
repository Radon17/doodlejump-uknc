"""Check the menu and both scroll rings directly, without using the runtime decoder."""
from pathlib import Path
from struct import unpack_from
import sys
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from assets import cover, label


def check(planes):
    menu = cover()
    label(menu, 'ВКЛ ', 168, 169, 2)
    label(menu, 'GRB', 144, 202, 2)
    for row in range(16):
        menu[row+138, 64:65+min(row, 15-row)] = 5

    for k, plane in enumerate(planes):
        assert len(plane) == 65536
        data = np.frombuffer(plane, np.uint8, count=288*40, offset=0x8000)
        ref = np.packbits((menu >> k) & 1, bitorder='little')
        bad = np.flatnonzero(data != ref)
        if bad.size:
            y, x = divmod(int(bad[0]), 40)
            raise AssertionError(f'Plane {k}: {bad.size} wrong bytes, first at x={8*x} y={y}')

    for page in [0x8000, 0xc000]:
        tags = page + 40*320
        for line in range(320):
            actual = unpack_from('<4H', planes[0], tags + 8*line)
            expected = (0xff00, 0x16, page + 40*line, tags + 8*((line+1) % 320) + 2)
            assert actual == expected, (hex(page), line, actual, expected)


if __name__ == '__main__':
    img = Path('dist/DOODLE.uknc').read_bytes()
    # Board.cpp / Memory.cpp, UKNCBTL image layout. PPU controller at 160+3*64.
    control = unpack_from('<H', img, 160+3*64+11*2)[0]
    assert control == 0o1001, f'Unexpected 177054 = {control:06o}'
    ram = img[512+32768:]
    check([ram[n:n+65536] for n in range(0, 3*65536, 65536)])
    print('UKNCBTL: 177054 = 001001, 34560 menu bytes and 640 scanline tags OK')
    if len(sys.argv) > 1:
        raw = Path(sys.argv[1]).read_bytes()
        check([raw[0x20000:0x30000], raw[0:0x20000:2], raw[1:0x20000:2]])
        print('EmuStudio model: 34560 menu bytes and 640 scanline tags OK')
